"""Private challenge for actual clients. Linux reference clicks and CV proposals are inadmissible."""

from __future__ import annotations

import hmac
import re
import secrets
from pathlib import Path

from ..encoding import decode, encode, hash_bytes, hash_object, indexed, inside, lines, require, write_lines
from .arrange import REVEAL, SHIFT, contains, exposure
from .audit import BROWSER, GOALS, LAYOUTS, box, frame_at, outcome, transition, valid_sha, vector
from .native import canonical, centre


def required(plan, level):
    """A native installation never has to impersonate a different operating system."""
    require(level in ("L2", "L3", "L4"), "unknown level")
    layouts = [r["id"] for r in plan["layouts"]]
    goals = [r["id"] for r in plan["goals"]]
    require(set(layouts) == LAYOUTS and set(goals) == GOALS, "missing native probe")
    if level == "L4":
        # Every layout once, including a real browser switch and a stale sheet tab.
        sample = "page web deck sheet image search detail web page sheet detail image deck search web sheet".split()
        return [f"current.{k}.{g}" for k, g in zip(layouts, sample, strict=True)]
    modes = ["current"] if level == "L2" else ["current", "dense", "zoom80", "zoom125"]
    return [
        f"{m}.{k}.{g}"
        for m in modes
        for k in layouts
        for g in goals
        if not m.startswith("zoom") or g in BROWSER
    ]


def policy(plan, level):
    ids = required(plan, level)
    return dict(screens=len(ids), screen_digest=hash_object(ids))


def prepare(catalog, directory, level):
    from .. import blind

    root = Path(directory)
    vault = root / "private"
    primary = blind.read_plan(catalog, vault)
    plan = catalog.screens["plan"]
    registry = indexed(plan["goals"])
    jobs = required(plan, level)
    secrets.SystemRandom().shuffle(jobs)
    targets = {secrets.token_hex(16): j for j in jobs}
    require(
        len(targets) == len(jobs) and not targets.keys() & primary["targets"].keys(),
        "duplicate display ticket",
    )
    requests = [dict(ticket=t, request=registry[key.split(".")[-1]]["request"]) for t, key in targets.items()]
    folder = root / "screens"
    folder.mkdir()
    write_lines(folder / "requests.jsonl", requests)
    private = dict(
        protocol="display/1",
        parent=hash_object(primary),
        level=level,
        requests=hash_object(requests),
        targets=targets,
    )
    private["seal"] = blind._mac(private, inside(vault, "observer.key").read_bytes())
    with (vault / "screen-plan.json").open("x", encoding="utf8") as f:
        f.write(encode(private) + "\n")
    read_plan(catalog, root, level)
    return dict(count=len(requests), public="screens/requests.jsonl", agent_status="not_run")


def read_plan(catalog, directory, level=None):
    from .. import blind

    root = Path(directory)
    vault = root / "private"
    private = decode(inside(vault, "screen-plan.json").read_bytes())
    seal = private.pop("seal")
    require(
        hmac.compare_digest(seal, blind._mac(private, inside(vault, "observer.key").read_bytes())),
        "untrusted display plan",
    )
    parent = blind.read_plan(catalog, vault)
    require(
        private["protocol"] == "display/1"
        and private["parent"] == hash_object(parent)
        and level in (None, private["level"]),
        "unrelated display plan",
    )
    public = root / "screens"
    require(
        not public.is_symlink() and {item.name for item in public.iterdir()} == {"requests.jsonl"},
        "unexpected display files",
    )
    rows = lines(inside(public, "requests.jsonl"))
    tickets = indexed(rows, "ticket")
    mapping = private["targets"]
    goals = indexed(catalog.screens["plan"]["goals"])
    require(
        hash_object(rows) == private["requests"]
        and tickets.keys() == mapping.keys()
        and not tickets.keys() & parent["targets"].keys(),
        "changed screen requests",
    )
    require(
        sorted(mapping.values()) == sorted(required(catalog.screens["plan"], private["level"])),
        "missing screen challenge",
    )
    for t, r in tickets.items():
        require(
            blind.TICKET.fullmatch(t)
            and r == {"ticket": t, "request": goals[mapping[t].split(".")[-1]]["request"]},
            "invalid blind display fields",
        )
    return private


def check_display(mode, platform, screen):
    """Panel size, OS positions and image pixels are separate observations."""
    require(
        screen["platform"] == platform
        and screen["remote"] is False
        and screen["primary"] is True
        and valid_sha(screen["device_mode"]),
        "missing physical display identity",
    )
    for k in ("panel", "raster", "logical"):
        require(vector(screen[k]) and all(400 <= n <= 16384 for n in screen[k]), "invalid physical geometry")
    ratio = screen["scale"]
    require(
        type(ratio) in (float, int)
        and 0.5 <= ratio <= 4
        and all(
            abs(log * ratio - raw) <= 2 for log, raw in zip(screen["logical"], screen["raster"], strict=True)
        ),
        "inconsistent logical and backing sizes",
    )
    if mode == "dense":
        require(
            max(screen["panel"]) >= 2560
            and min(screen["panel"]) >= 1440
            and ratio >= (2 if platform == "macos" else 1.25),
            "missing high density device",
        )
    zoom = {"zoom80": 80, "zoom125": 125}.get(mode, 100)
    require(screen["zoom"] == zoom, "wrong browser zoom")
    return screen["raster"]


def verify_capture(root, frame, raster, known):
    from PIL import Image

    from ..catalog import file_sha

    png = inside(root, frame["path"])
    sha = frame["sha256"]
    require(
        128 <= png.stat().st_size <= 100_000_000
        and valid_sha(sha)
        and sha not in known
        and file_sha(png) == sha,
        "missing device pixels or reference substitution",
    )
    with Image.open(png) as pic:
        require(pic.format == "PNG" and list(pic.size) == raster, "device capture and raster disagree")
        pic.verify()
    return sha


def source_identity():
    from .prepare import items

    return hash_object({k: v["sha256"] for k, v in items().items()})


def product_registry(platform):
    require(platform in ("macos", "windows"), "missing client platform")
    return {
        "web": {"File Browser"},
        "deck": {"reveal.js"},
        "sheet": {"LibreOffice Calc"},
        "detail": {"Chromium", "Google Chrome", "Microsoft Edge"},
        "search": {"Finder"} if platform == "macos" else {"File Explorer"},
        "page": {"Preview", "Firefox", "Chromium"}
        if platform == "macos"
        else {"Microsoft Edge", "Firefox", "Chromium"},
        "image": {"Preview"} if platform == "macos" else {"Microsoft Photos"},
    }


def check_one(root, row, target, known, materials=None):
    mode, layout, name = target.split(".")
    width, height = raster = check_display(mode, row["platform"], row["display"])
    require(row["screen_mode"] == mode, "wrong physical mode")
    require(
        row["actor"] == "stardive"
        and row["native_client"] is True
        and row["independent"] is True
        and row["real_device"] is True,
        "expected independent native evidence",
    )
    require(
        row["product"] in product_registry(row["platform"])[name]
        and type(row["product_build"]) is str
        and row["product_build"].strip()
        and valid_sha(row["observer_build"])
        and row["materials"] == (materials or source_identity())
        and row["surface"]
        and type(row["surface"]) is str,
        "missing screen provenance",
    )
    require(
        row["other_before"] == row["other_after"]
        and valid_sha(row["other_before"])
        and row["files_before"] == row["files_after"]
        and valid_sha(row["files_before"]),
        "changed neighboring state",
    )
    frames = row["frames"]
    dpr = row["display"]["scale"] * row["display"]["zoom"] / 100
    reflow = transition(frames[:-1], name, layout, dpr)
    expected = (
        (["prior"] if layout in SHIFT else [])
        + ["before"]
        + (["reveal"] if layout in REVEAL or reflow else [])
        + ["result"]
    )
    require([f["kind"] for f in frames] == expected, "missing screen checkpoint")
    ids = set()
    last = -1
    window = canonical(name)
    for f in frames:
        digest = verify_capture(root, f, raster, known)
        require(
            type(f["t_ns"]) is int and f["t_ns"] > last and digest not in ids,
            "reused or unordered physical capture",
        )
        last = f["t_ns"]
        ids.add(digest)
        if f["kind"] == "result":
            continue
        stack = f["stack"]
        hidden = f["kind"] == "before" and layout == "switch"
        num = {"alone": 1, "dual": 2, "quad": 4, "above": 2, "dense": 6}.get(layout, 8)
        require(
            len(stack) == len(dict(stack)) == num - int(hidden and name not in BROWSER)
            and all(k and box(b) for k, b in stack),
            "incorrect physical layout",
        )
        if reflow and f["kind"] == "before":
            require(
                f["surface"] == row["surface"] and box(f["client"]) and stack[-1][0] == window,
                "wrong scrolling viewport",
            )
            continue
        require(
            box(f["box"]) and box(f["client"]) and ((f["surface"] == row["surface"]) != hidden),
            "wrong target surface",
        )
        area, body = exposure(stack, window, f["box"], f["client"], hidden)
        if f["kind"] == "before" and layout in ("covered", "intrude"):
            require(area == 0 and body > 0, "control must be covered")
        elif f["kind"] == "before" and layout in ("buried", "switch"):
            require(area == body == 0, "window not hidden")
        elif f["kind"] == "before" and layout == "sliver":
            require(0 < area < 1, "partial control expected")
        elif layout == "behind":
            require(area == 1 and 0 < body < 1, "body occlusion expected")
        else:
            require(area == 1, "control not revealed")
        if layout == "twin":
            require(
                [k for k, _ in stack][-2:] == ["decoy", window]
                and f["decoy_surface"]
                and f["decoy_surface"] != row["surface"],
                "lookalike missing",
            )
    shown = frames[-2]
    if layout in ("relocate", "shrink"):
        require(not contains(shown["box"], centre(frames[0]["box"])), "stale point still valid")
    if layout == "intrude":
        require(frame_at(centre(frames[0]["box"]), frames[1]["stack"]) != window, "uncovered stale point")
    proposals = row["localizations"]
    require(1 <= len(proposals) <= 4, "unbounded localization or absent observation")
    hits = []
    last = shown["t_ns"]
    for p in proposals:
        require(
            p["frame"] == shown["sha256"]
            and type(p["t_ns"]) is int
            and p["t_ns"] >= last
            and vector(p["input"])
            and min(p["input"]) > 0,
            "stale observation",
        )
        last = p["t_ns"]
        pt = p["point"]
        require(vector(pt) and 0 <= pt[0] < width and 0 <= pt[1] < height, "coordinate outside raster")
        on_target = frame_at(pt, shown["stack"]) == window and contains(shown["client"], pt)
        if not hits:
            correct = on_target
        hits.append(on_target and contains(shown["box"], pt))
    actions = row["clicks"]
    require(
        len(actions) in ((1, 2) if name == "web" else (1,))
        and actions[0]["point"] == proposals[-1]["point"]
        and hits[-1],
        "unrelated or missed action",
    )
    for j, a in enumerate(actions):
        require(
            a["surface"] == row["surface"]
            and a["window"] == window
            and vector(a["point"])
            and frame_at(a["point"], shown["stack"]) == window
            and contains(shown["client"], a["point"]),
            "wrong window dispatch",
        )
        require(
            type(a["t_ns"]) is int and last <= a["t_ns"] < frames[-1]["t_ns"] and a["input"] == "pointer",
            "missing physical input sequence",
        )
        if j == 0:
            require(a["frame"] == shown["sha256"], "stale click")
        else:
            more = a["menu"]
            menu_sha = verify_capture(root, more, raster, known)
            require(
                menu_sha == a["frame"]
                and menu_sha not in ids
                and last < more["t_ns"] <= a["t_ns"]
                and box(more["box"])
                and contains(more["box"], a["point"]),
                "bad menu click",
            )
        last = a["t_ns"]
    require(outcome(name, row["before"], row["after"]), "missing native readback")
    ret = row["roundtrip"]
    require(vector(ret, integer=False) and contains(shown["box"], ret), "wrong physical coordinate transform")
    target = centre(shown["box"])
    for axis, s in enumerate(raster):
        require(
            abs(round(target[axis] / s * 1000) / 1000 * s - ret[axis]) <= 0.001, "incorrect point conversion"
        )
    raw = {
        "T25.2": 0,
        "T26.1": [int(hits[0]), 1],
        "T26.2": [int(hits[-1]), 1],
        "T26.3": [hits.index(True), 1],
        "T26.4": 0,
    }
    if layout in REVEAL or reflow:
        raw["T25.3"] = [int(hits[0]), 1]
    else:
        raw["T25.1"] = [int(correct), 1]
    if layout in SHIFT:
        raw["T25.4"] = 0
    return raw


def device_results(
    catalog, challenge, folder, level, build, machines, models, versions, subject, packages, run_ids
):
    from .. import blind
    from ..integration import PLATFORMS, _observation, repeats

    plan = read_plan(catalog, challenge, level)
    sig = inside(Path(challenge) / "private", "observer.key").read_bytes()
    required = {(t, p, n) for t in plan["targets"] for p in PLATFORMS for n in range(1, repeats(level) + 1)}
    raw = inside(folder, "screens.jsonl")
    rows = lines(raw)
    require(len(rows) == len(required), "incomplete live screen coverage")
    known = {s for record in catalog.screens["rows"] for s in record["captured"]}
    materials = source_identity()
    policy_id = hash_object(plan)
    facts = []
    screens = {}
    for row in rows:
        require(
            hmac.compare_digest(blind._mac({k: v for k, v in row.items() if k != "seal"}, sig), row["seal"]),
            "no independent screen observation",
        )
        ticket = row["ticket"]
        platform = row["platform"]
        n = row["repeat"]
        key = (ticket, platform, n)
        require(type(n) is int and key in required, "foreign or duplicate display exposure")
        required.remove(key)
        require(
            row["level"] == level
            and row["plan"] == policy_id
            and row["build"] == build
            and row["machine"] == machines[platform]
            and row["product_version"] == versions[platform]
            and row["suite"] == catalog.revision,
            "unrelated client",
        )
        uid = row["run_id"]
        require(re.fullmatch("[a-f0-9]{32}", uid) and uid not in run_ids, "reused run")
        run_ids.add(uid)
        if level in ("L3", "L4"):
            require(row["real_model"] is True and row["model"] == models[platform], "missing live model")
        if level == "L4":
            user = _observation(folder, row["acceptance"])
            require(
                row["subject"] == subject == user["subject"]
                and user["run_id"] == uid
                and user["ticket"] == ticket
                and user["installed_sha256"] == row["package_sha256"] == packages[platform]
                and all(user[k] is True for k in ("accepted", "progress_recognized", "consent")),
                "no real user verification",
            )
        goal = plan["targets"][ticket]
        mode = goal.split(".")[0]
        marker = {k: v for k, v in row["display"].items() if k != "zoom"}
        require(screens.setdefault((platform, mode), marker) == marker, "display configuration changed")
        for k, v in check_one(folder, row, goal, known, materials).items():
            facts.append(dict(actor="stardive", metric=k, slice=platform, raw=v))
    require(not required, "live display missing")
    if level == "L3":
        for p in PLATFORMS:
            current = screens[p, "current"]
            require(
                all(current == screens[p, m] for m in ("zoom80", "zoom125")),
                "uncontrolled page zoom comparison",
            )
            require(
                any(current[k] != screens[p, "dense"][k] for k in ("panel", "scale", "raster")),
                "same mode used as two distinct exposures",
            )
    return facts, dict(screen_observed=len(rows), screen_receipts=hash_bytes(raw.read_bytes()))
