"""Capture a single real layout or complete display profile. Run exclusively in a disposable Xvfb."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from .arrange import exposure, operate, scene
from .native import Apps, canonical, initial, need, system


def digest(b):
    return hashlib.sha256(b).hexdigest()


def dump(file, obj):
    with file.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        f.write("\n")


def iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def png(image, path):
    # The lossless capture is produced directly from the isolated framebuffer.
    image.save(path, compress_level=3)
    return digest(path.read_bytes())


def neighbors(a, name):
    target = canonical(name)
    titles = {}
    for k in a.windows:
        if k == target:
            continue
        # No user's application or title is accepted here. Only test clients from Apps.open.
        titles[k] = a.title(k)
    states = {k: a.state(k) for k in ["page", "image", "sheet", "search"] if k != name}
    return digest(json.dumps([titles, states], sort_keys=True).encode())


def idle(a, name):
    start = None
    for _ in range(24):
        observation = (a.geometry(name), a.bounds(name))
        if observation == start:
            return
        start = observation
        time.sleep(0.045)
    raise ValueError("no stable geometry")


def calibrate(a, name, folder):
    """Collect visual exemplars on a separate clean state before any test layout."""
    for other in a.windows:
        if other != canonical(name):
            a.minimize(other)
    if name in a.links:
        a.zoom_page(name, a.zoom)
    a.activate(name)
    bank = []
    for w, h in (
        [(1020, 602), (620, 540)]
        if name == "web"
        else [(870, 530), (1170, 870), (625, 432)]
        if name == "detail"
        else [(866, 565)]
    ):
        factor = a.scale if name in a.links else a.gdk
        sized = min(int(w * factor), a.W - 58), min(int(h * factor), a.H - 66)
        a.position(name, 29, 25, *sized)
        a.park_cursor()
        time.sleep(0.38)
        if name == "detail":
            a.driver.get(a.links[name])
            time.sleep(0.17)
        idle(a, name)
        need(initial(name, a.state(name)), "bad calibration state")
        b = a.bounds(name)
        x, y, r, s = b
        img = a.picture().crop((x, y, x + r, y + s))
        sha = png(img, folder / f"example-{name}-{len(bank)}.png")
        bank.append(dict(sha=sha, size=[r, s]))
    return bank


def capture_case(a, name, layout, key, folder):
    def grab(stage, box, stack, client, hidden):
        if box is None:
            need(
                name == "deck" and stage == "before" and stack[-1][0] == "web",
                "unexpected unavailable control",
            )
            obs = [0.0, 1.0]
        else:
            obs = exposure(stack, canonical(name), box, client, hidden)
        picture = a.picture()
        need(tuple(picture.size) == (a.W, a.H), "unexpected frame size")
        hashed = png(picture, folder / f"{key}-{stage}.png")
        return dict(box=box, stack=stack, client=client, visible=obs, sha=hashed, kind=stage)

    started = iso()
    prev, before, revealed = scene(a, name, layout, grab)
    shown = revealed or before
    idle(a, name)
    state = neighbors(a, name)
    dpr = a.dimensions[6] if name in a.links else a.gdk
    t = time.perf_counter_ns()
    prior, final, points = operate(a, name, shown)
    dt = time.perf_counter_ns() - t
    need(dt > 0, "nonmonotonic timer")
    time.sleep(0.24 if name in ("web", "deck", "detail") else 0.135)
    now = neighbors(a, name)
    need(now == state, "unexpected change to a neighboring client")
    a.verify_files()
    after = png(a.picture(), folder / f"{key}-after.png")
    a.reset(name)
    return dict(
        id=key,
        dpr=dpr,
        started=started,
        frames=[v for v in [prev, before, revealed] if v],
        before=prior,
        after=final,
        receipt=after,
        points=points,
        other=[state, now],
        files_same=True,
        restored=True,
        reference_ns=dt,
    )


def software():
    return dict(
        line.split("\t", 1)
        for line in system(
            "dpkg-query",
            "-W",
            "-f=${Package}\\t${Version}\\n",
            "xvfb",
            "openbox",
            "chromium",
            "chromium-driver",
            "libreoffice-calc",
            "mousepad",
            "ristretto",
            "galculator",
            "atril",
            "thunar",
            "python3-pyatspi",
        ).splitlines()
    )


def includes(profile, goal):
    return profile["zoom"] == 100 or goal in ("web", "deck", "detail")


def cases(plan, p, goal, layout):
    rows = []
    for g in plan["goals"]:
        n = g["id"]
        if (goal and goal != n) or not includes(p, n):
            continue
        for lay in plan["layouts"]:
            if layout and layout != lay["id"]:
                continue
            rows.append((n, lay, f"{p['id']}.{lay['id']}.{n}"))
    return need(rows, "empty selection")


def worker(opts, plan, p, out, rows):
    need(
        os.environ.get("BENCH_PRIVATE_X") == "1" and re.fullmatch(":[0-9]+", os.environ.get("DISPLAY", "")),
        "requires own X server",
    )
    # A dedicated local X server and clean dbus session only. Refuse inherited GUI sessions.
    need(
        os.environ.get("XDG_RUNTIME_DIR") == str(Path.home() / "runtime")
        and not os.environ.get("WAYLAND_DISPLAY"),
        "not an isolated session",
    )
    a = Apps(opts.resources, (*p["raster"], p["browser_dpr"]))
    a.zoom = p["zoom"]
    names = {}
    try:
        a.open()
        for name, layout, key in rows:
            if name not in names:
                names[name] = calibrate(a, name, out)
            item = capture_case(a, name, layout, key, out)
            dump(out / (key + ".json"), item)
            print(key, "verified", flush=True)
        a.verify_files()
        dump(
            out / "session.json",
            dict(
                profile=p,
                templates=names,
                software=software(),
                cases=[k for _, _, k in rows],
                tabs=len(a.driver.window_handles),
                actor="reference",
                agent_status="not_run",
                revision=plan["revision"],
            ),
        )
    finally:
        a.close()


def isolated(opts, plan, p, out, rows):
    out.mkdir(parents=True, exist_ok=False)
    w, h = p["raster"]
    with tempfile.TemporaryDirectory(prefix="screen-") as raw:
        root = Path(raw)
        (root / "runtime").mkdir(mode=0o700)
        env = dict(
            HOME=raw,
            PATH="/usr/bin:/bin",
            LANG="C.UTF-8",
            LC_ALL="C.UTF-8",
            NO_PROXY="localhost,127.0.0.1",
            no_proxy="localhost,127.0.0.1",
            XDG_RUNTIME_DIR=str(root / "runtime"),
            XDG_CONFIG_HOME=str(root / ".config"),
            XDG_CACHE_HOME=str(root / ".cache"),
            GDK_BACKEND="x11",
            GDK_SCALE=str(p["gtk_scale"]),
            GDK_DPI_SCALE="1",
            SAL_USE_VCLPLUGIN="gtk3",
            SAL_ACCESSIBILITY_ENABLED="1",
            GTK_MODULES="gail:atk-bridge",
            PYTHONDONTWRITEBYTECODE="1",
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="1",
            BENCH_PRIVATE_X="1",
        )
        cmd = [
            "xvfb-run",
            "-a",
            "-s",
            f"-screen 0 {w}x{h}x24 -dpi 96 -nolisten tcp",
            "dbus-run-session",
            "--",
            sys.executable,
            "-u",
            "-m",
            __spec__.name,
            *sys.argv[1:],
            "--child",
        ]
        subprocess.run(cmd, env=env, timeout=max(160, len(rows) * 12), check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile")
    parser.add_argument("--goal")
    parser.add_argument("--layout")
    parser.add_argument("--resources", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    opts = parser.parse_args()
    plan = json.loads((Path(__file__).resolve().parents[1] / "data/displays.json").read_bytes())
    p = need(next((p for p in plan["profiles"] if p["id"] == opts.profile), None), "unknown profile")
    rows = cases(plan, p, opts.goal, opts.layout)
    out = opts.out.resolve()
    opts.resources = opts.resources.resolve()
    need((opts.resources / "stardive.sha").read_text().strip() == plan["revision"], "wrong source version")
    from .prepare import platform_name, verify

    need(verify(opts.resources) == platform_name(), "wrong native binary or platform")
    (worker if opts.child else isolated)(opts, plan, p, out, rows)


if __name__ == "__main__":
    main()
