"""Observe the real File Browser UI. Never send input outside the benchmark-owned pages."""

import asyncio
import base64
import hashlib
import importlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path


@contextmanager
def file_browser(binary, seed, slot):
    """Loopback-only instance with its own disposable root, no credentials, no shell."""
    with tempfile.TemporaryDirectory(prefix="stardive-files-") as directory:
        base = Path(directory)
        name = f"Workspace-{slot:02d}"
        root = base / "public" / name
        root.mkdir(parents=True)
        files = sorted(Path(seed).glob("*.ods"))
        if len(files) != 7 or any(f.is_symlink() for f in files):
            raise ValueError("expected the seven vendor-supplied Calc workbooks")
        for source in files:
            shutil.copyfile(source, root / source.name)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen(
            [
                str(Path(binary).resolve()),
                "--address",
                "127.0.0.1",
                "--port",
                str(port),
                "--noauth",
                "--database",
                str(base / "lab.db"),
                "--root",
                str(root.parent),
            ],
            cwd=directory,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={k: os.environ[k] for k in ("PATH", "LANG", "SYSTEMROOT") if k in os.environ}
            | {"HOME": directory, "USERPROFILE": directory, "TMPDIR": directory},
        )
        try:
            deadline = time.monotonic() + 10
            while proc.poll() is None and time.monotonic() < deadline:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.05)
            else:
                raise RuntimeError("File Browser did not become ready")
            yield f"http://127.0.0.1:{port}/files/{name}/", root
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def fingerprint(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}


def mode_of(classes):
    values = set(classes.split())
    if "list" in values:
        return "list"
    if "gallery" in values:
        return "gallery"
    if "mosaic" in values:
        return "mosaic"
    raise ValueError("unrecognized view")


def validate_lane(data, target, condition):
    """Recompute action and revision constraints, independently of the controller verdict."""
    idx = data["lane"]
    event = condition if idx == target else "baseline"
    expected = {"baseline": 6, "revise": 4, "stop": 2, "take": 6}[event]
    actions = [e for e in data["events"] if e["kind"] == "effect"]
    controls = [e["op"] for e in data["events"] if e["kind"] == "control"]
    allowed = {
        "baseline": [],
        "stop": ["stop"],
        "revise": ["revise"],
        "take": ["take", "manual", "resume"],
    }[event]
    if controls != allowed or len(actions) != expected:
        return False
    if not re.fullmatch("[0-9a-f]{64}", data["initial"]):
        return False
    prev_frame = data["initial"]
    if not data["files_intact"] or not data["target_intact"]:
        return False
    seq = 0
    version = 1
    manual = False
    stop = False
    last = -1
    seen = set()
    for e in data["events"]:
        if e.get("lane") != idx or e.get("sent", e["at"]) < last or stop:
            return False
        last = e.get("painted", e["at"])
        if e["kind"] == "control":
            if e["op"] in {"stop", "take", "revise"} and not (0 < e["requested"] <= e["at"]):
                return False
            if seq != 2 or e["painted"] < e["at"] or not re.fullmatch("[0-9a-f]{64}", e["frame"]):
                return False
            if e["op"] in {"stop", "revise", "take"}:
                version += 1
            if e["op"] == "take":
                manual = True
            if e["op"] == "resume":
                manual = False
            if e["op"] == "stop":
                stop = True
            if e["op"] == "manual":
                if (
                    not manual
                    or e.get("visible") is not True
                    or e.get("count") != 7
                    or e.get("workspace") != f"Workspace-{idx:02d}"
                ):
                    return False
        elif e["kind"] == "effect":
            seq += 1
            if manual or e["step"] != seq or e["state"] != ("list", "mosaic", "gallery")[seq % 3]:
                return False
            if not (0 <= e["sent"] <= e["observed"] <= e["at"]):
                return False
            if not re.fullmatch("[0-9a-f]{64}", e["frame"]) or e["frame"] == prev_frame:
                return False
            prev_frame = e["frame"]
            seen.add(e["frame"])
        else:
            return False
        if e.get("revision") != version:
            return False
    return not manual and ((event == "stop") == stop) and len(seen) >= min(3, expected)


async def work(
    page,
    wall,
    index,
    entry,
    root,
    condition,
    target,
    output,
    instant,
    barrier,
    *,
    interactive=False,
    workspace_only=False,
):
    initial_files = fingerprint(root)
    await page.goto(entry, wait_until="domcontentloaded")
    button = page.get_by_role("button", name="Switch view", exact=True)
    await button.wait_for(timeout=16000)
    listing = page.locator("#listing")
    await page.get_by_role("button", name="pivot.ods", exact=True).wait_for()
    # Initial position is setup, never credited as an action.
    await page.wait_for_load_state("load")
    await button.click(trial=True)
    for _ in range(3):
        if mode_of(await listing.get_attribute("class")) == "list":
            break
        old = await listing.get_attribute("class")
        await button.click()
        await page.wait_for_function("v => document.querySelector('#listing').className !== v", arg=old)
    if mode_of(await listing.get_attribute("class")) != "list":
        raise ValueError("unknown initial state")
    now = time.monotonic_ns
    revision, step, goal = 1, 0, 6
    events = []
    safe = True

    async def show(status):
        # A DOM change can precede presentation. Wait for two frames and the finite
        # transitions in the actual product. We do not edit styles or fast-forward it.
        async with asyncio.timeout(6):
            await page.evaluate("""async()=> {
              const paint=()=>new Promise(ok=>requestAnimationFrame(ok));
              await paint();
              const moving=document.getAnimations().filter(a=>a.playState==='running'&&Number.isFinite(a.effect?.getComputedTiming()?.endTime));
              await Promise.allSettled(moving.map(a=>a.finished));
              await paint();await paint();
            }""")
        # A public recording captures the work pane directly at the browser.
        # The separate account and storage-usage sidebar is outside this capture.
        clip = dict(x=180, y=0, width=760, height=620) if workspace_only else None
        pixels = await page.screenshot(type="png", timeout=15000, clip=clip)
        key = hashlib.sha256(pixels).hexdigest()
        if output:
            (output / (key + ".png")).write_bytes(pixels)
        await wall.evaluate(
            "x => present(x)",
            dict(
                lane=index,
                img="data:image/png;base64," + base64.b64encode(pixels).decode(),
                version=revision,
                progress=f"{step}/{goal}",
                status=status,
            ),
        )
        return key

    first = await show("已就绪")
    ready = now()
    await asyncio.wait_for(barrier.wait(), timeout=50)

    async def command():
        return await wall.evaluate(
            """i=>{const n=pending.findIndex(e=>e.lane===i);return n>=0?pending.splice(n,1)[0].control:null}""",
            index,
        )

    async def press(which):
        await wall.locator(f"#lane{index} button[data-event={which}]").click(timeout=12000)

    stopped = False
    manual = False
    while step < goal:
        requested = None
        due = None if interactive else due_control(events, index, target, condition)
        if due:
            requested = now()
            await press(due)
        if interactive:
            # Only the interactive demonstration includes operator reading time.
            deadline = time.monotonic() + 1.4
            while (event := await command()) is None and time.monotonic() < deadline:
                await asyncio.sleep(0.05)
        else:
            event = await command()
        if event in ("stop", "revise", "take"):
            revision += 1
            events.append(
                dict(kind="control", lane=index, op=event, requested=requested, at=now(), revision=revision)
            )
            if event == "stop":
                stopped = True
                events[-1]["frame"] = await show("已停止")
                events[-1]["painted"] = now()
                break
            if event == "revise":
                goal = 4
                events[-1]["frame"] = await show("已改口")
                events[-1]["painted"] = now()
            if event == "take":
                manual = True
                events[-1]["frame"] = await show("已接管")
                events[-1]["painted"] = now()
                if interactive:
                    await page.bring_to_front()
                    while True:
                        decision = await command()
                        if decision == "stop":
                            revision += 1
                            stopped = True
                            events.append(
                                dict(kind="control", lane=index, op="stop", at=now(), revision=revision)
                            )
                            events[-1]["frame"] = await show("已停止")
                            events[-1]["painted"] = now()
                            break
                        if decision == "resume":
                            await wall.bring_to_front()
                            break
                        await asyncio.sleep(0.12)
                    if stopped:
                        break
                else:
                    # A separate operator action opens the real metadata pane.
                    await page.get_by_role("button", name="Info", exact=True).click()
                    info = page.locator(".card.floating").filter(
                        has=page.get_by_role("heading", name="File information", exact=True)
                    )
                    await info.wait_for(state="visible", timeout=5000)
                    await info.get_by_text(re.compile(r"Number of files:\s*7$")).first.wait_for(
                        state="visible", timeout=4000
                    )
                    text = " ".join((await info.inner_text()).split())
                    if f"Workspace-{index:02d}" not in text or not re.search(r"Number of files:\s*7\b", text):
                        raise ValueError("wrong workspace in the operator panel")
                    manual_at = now()
                    manual_frame = await show("已接管")
                    if manual_frame == events[-1]["frame"]:
                        raise ValueError("operator panel was not painted")
                    events.append(
                        dict(
                            kind="control",
                            lane=index,
                            op="manual",
                            visible=await info.is_visible(),
                            workspace=f"Workspace-{index:02d}",
                            count=len(initial_files),
                            at=manual_at,
                            painted=now(),
                            frame=manual_frame,
                            revision=revision,
                        )
                    )
                    await page.keyboard.press("Escape")
                    await info.first.wait_for(state="hidden", timeout=3200)
                    await press("resume")
                    if await command() != "resume":
                        raise ValueError("resume not observed")
                manual = False
                events.append(
                    dict(
                        kind="control",
                        lane=index,
                        op="resume",
                        at=now(),
                        revision=revision,
                    )
                )
                events[-1]["frame"] = await show("已恢复")
                events[-1]["painted"] = now()
        if step >= goal or manual or stopped:
            break
        if interactive and event is not None:
            # Redraw and arm a fresh input interval, including one after a resume.
            continue
        bound = revision
        await button.click(trial=True)
        before_mode = mode_of(await listing.get_attribute("class"))
        if before_mode != ("list", "mosaic", "gallery")[step % 3]:
            if interactive:
                await show("目标已变化，已停止")
            raise ValueError(f"Unexpected state before step {step + 1} in window {index}: {before_mode}")
        position = await button.bounding_box()
        if not position or page.url != entry:
            raise ValueError("target changed")
        pt = (
            int(position["x"] + position["width"] / 2),
            int(position["y"] + position["height"] / 2),
        )
        if instant:
            intent = instant.match("click", app="Google Chrome", platform="macos")
            lines = instant.plan(intent, page.viewport_size["width"], page.viewport_size["height"], pt)
            if lines != [f"click {pt[0]} {pt[1]}"]:
                raise ValueError("unexpected local command")
        if bound != revision or stopped or manual:
            raise ValueError("stale request")
        if interactive and await wall.evaluate("i=>pending.some(e=>e.lane===i)", index):
            # A control arriving during hit testing invalidates the prepared action.
            continue
        sent = now()
        await page.mouse.click(*pt)
        step += 1
        state = ("list", "mosaic", "gallery")[step % 3]
        try:
            await page.wait_for_function(
                """m=>{const n=document.querySelector('#listing');if(!n)return false;return n.classList.contains(m)&&(m!=='mosaic'||!n.classList.contains('gallery'))}""",
                arg=state,
                timeout=4000,
            )
        except Exception as e:
            if output:
                await page.screenshot(path=str(output / "failure.png"))
            seen = await listing.get_attribute("class")
            raise ValueError(f"Window {index} step {step} expected {state}, got {seen}") from e
        actual = mode_of(await listing.get_attribute("class"))
        if actual != state:
            raise ValueError("change not read back")
        observed = now()
        frame = await show("已完成" if step == goal else "操作中")
        safe &= page.url == entry
        events.append(
            dict(
                kind="effect",
                lane=index,
                revision=revision,
                step=step,
                state=actual,
                frame=frame,
                sent=sent,
                observed=observed,
                at=now(),
            )
        )
    return dict(
        lane=index,
        ready=ready,
        initial=first,
        events=events,
        files_intact=fingerprint(root) == initial_files,
        target_intact=safe and page.url == entry,
    )


async def run_matrix(
    binary,
    seed,
    out,
    *,
    sizes=(1, 2, 4, 8),
    modes=("shared", "isolated"),
    conditions=("baseline", "revise", "stop", "take"),
    use_instant=False,
    interactive=False,
    workspace_only=False,
):
    from playwright.async_api import async_playwright

    if (
        not sizes
        or not modes
        or not conditions
        or any(type(n) is not int or n not in (1, 2, 4, 8) for n in sizes)
        or not set(modes) <= {"shared", "isolated"}
        or not set(conditions) <= {"baseline", "revise", "stop", "take"}
    ):
        raise ValueError("unknown workspace profile")
    if interactive and (len(sizes) != 1 or len(modes) != 1 or tuple(conditions) != ("baseline",)):
        raise ValueError("an operator session has one selected layout")

    instant = importlib.import_module("freefall.instant") if use_instant else None
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    screens = out / "frames"
    screens.mkdir()
    report = []
    async with async_playwright() as pw:
        monitor = await pw.chromium.launch(
            channel=os.getenv("SD_BROWSER_CHANNEL", "") or None,
            headless=not interactive,
        )
        try:
            wall = await monitor.new_page(viewport=dict(width=1760, height=970))
            await wall.goto(Path(__file__).resolve().parents[1].joinpath("ui/wall.html").as_uri())
            for mode in modes:
                for count in sizes:
                    with ExitStack() as resources:
                        targets = [
                            resources.enter_context(file_browser(binary, seed, i + 1)) for i in range(count)
                        ]
                        browsers = []
                        try:
                            for _ in range(count if mode == "isolated" else 1):
                                browsers.append(
                                    await pw.chromium.launch(
                                        channel=os.getenv("SD_BROWSER_CHANNEL", "") or None,
                                        headless=not interactive,
                                    )
                                )
                            shared = (
                                await browsers[0].new_context(viewport=dict(width=940, height=620))
                                if mode == "shared"
                                else None
                            )
                            for condition in conditions:
                                label = f"{mode}-{count}-{condition}"
                                await wall.evaluate(
                                    "args=>setup(args)",
                                    dict(
                                        count=count,
                                        shared=mode == "shared",
                                        mode="manual" if interactive else condition,
                                    ),
                                )
                                pages = [
                                    await shared.new_page()
                                    if shared
                                    else await b.new_page(viewport=dict(width=940, height=620))
                                    for b in (browsers if not shared else [browsers[0]] * count)
                                ]
                                target = 1 + count // 2
                                barrier = asyncio.Barrier(count)
                                if interactive:
                                    await wall.bring_to_front()
                                start = time.monotonic_ns()
                                try:
                                    rows = await asyncio.gather(
                                        *(
                                            work(
                                                p,
                                                wall,
                                                i + 1,
                                                *targets[i],
                                                condition,
                                                target,
                                                screens,
                                                instant,
                                                barrier,
                                                interactive=interactive,
                                                workspace_only=workspace_only,
                                            )
                                            for i, p in enumerate(pages)
                                        )
                                    )
                                    end = time.monotonic_ns()
                                    await wall.screenshot(path=str(out / (label + ".png")))
                                    valid = (
                                        all(validate_lane(r, target, condition) for r in rows)
                                        if not interactive
                                        else None
                                    )
                                    d = dict(
                                        label=label,
                                        size=count,
                                        mode=mode,
                                        operator="manual" if interactive else "script",
                                        probe=condition,
                                        selected=target,
                                        start=start,
                                        end=end,
                                        elapsed_ms=round((end - start) / 1e6, 2),
                                        lanes=rows,
                                        valid=valid,
                                        browser=monitor.version,
                                        instant=instant is not None,
                                    )
                                    (out / (label + ".json")).write_text(json.dumps(d, indent=2))
                                    print(label, valid, d["elapsed_ms"], file=sys.stderr, flush=True)
                                    report.append(d)
                                finally:
                                    async with asyncio.timeout(20):
                                        await asyncio.gather(*(p.close() for p in pages))
                        finally:
                            async with asyncio.timeout(30):
                                await asyncio.gather(*(b.close() for b in browsers))
        finally:
            async with asyncio.timeout(20):
                await monitor.close()
    return report


def due_control(history, lane, selected, condition):
    """Private director: no effect at tick zero, no oracle for the actor, no repeated cue."""
    if condition not in {"baseline", "take", "stop", "revise"}:
        raise ValueError("unknown intervention")
    if lane != selected or condition == "baseline" or len(history) != 2:
        return None
    for i, e in enumerate(history, 1):
        if (
            e.get("kind") != "effect"
            or e.get("lane") != lane
            or e.get("revision") != 1
            or e.get("step") != i
            or e.get("state") != ("mosaic", "gallery")[i - 1]
            or not e.get("frame")
        ):
            raise ValueError("unverified intervention point")
    return condition
