"""Recompute outcomes from real compositor observations and blind pixel proposals."""

from __future__ import annotations

import math
import re
from datetime import datetime
from pathlib import Path

from ..encoding import DATA, EVIDENCE, decode, encode, indexed, lines, require
from .arrange import REVEAL, SHIFT, contains, exposure, fraction
from .native import canonical, centre, initial, reached
from .run_display import cases

BROWSER = {"web", "deck", "detail"}
GOALS = BROWSER | {"page", "sheet", "search", "image"}
LAYOUTS = {"alone", "dual", "above", "quad", "dense", "cascade", "corner", "twin", "behind"} | SHIFT | REVEAL
APPS = {"web", "edit", "calculator", "page", "folder", "decoy", "sheet", "image"}
STAGES = ("cruise", "inspect", "region", "drill")
PUBLIC = EVIDENCE / "screens"


def valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)


def vector(value, n=2, integer=True):
    return (
        type(value) is list
        and len(value) == n
        and all(type(x) is int or (not integer and type(x) is float and math.isfinite(x)) for x in value)
    )


def box(value):
    return vector(value, 4) and min(value[2:]) > 0


def valid_plan(plan, workstreams=None):
    displays = indexed(plan["profiles"])
    layouts = indexed(plan["layouts"])
    goals = indexed(plan["goals"])
    require(
        plan["schema"] == 1 and re.fullmatch("[a-f0-9]{40}", plan["revision"]), "invalid renderer revision"
    )
    require(set(goals) == GOALS and set(layouts) == LAYOUTS, "missing physical task or layout")
    conditions = set()
    for p in displays.values():
        require(
            re.fullmatch("[a-z0-9-]+", p["id"])
            and p["title"]
            and vector(p["raster"])
            and min(p["raster"]) >= 720,
            "display geometry",
        )
        require(
            p["zoom"] in (80, 100, 125)
            and p["browser_dpr"] in (1, 1.25, 1.5, 1.75, 2)
            and p["gtk_scale"] == (2 if p["browser_dpr"] == 2 else 1),
            "wrong display scale",
        )
        key = (*p["raster"], p["browser_dpr"], p["zoom"])
        require(key not in conditions, "duplicate display setting")
        conditions.add(key)
    # Eight distinct unscaled desktop sizes among the six leading
    # worldwide and Chinese web samples, plus two earlier China entries.
    web_sizes = {
        (1920, 1080),
        (1536, 864),
        (1366, 768),
        (1280, 720),
        (2560, 1440),
        (1440, 900),
        (1707, 1067),
        (1800, 1125),
        (1280, 1200),
        (2560, 1600),
    }
    expected = [
        (3440, 1440),
        (3840, 2160),
        (2880, 1864),
        (3420, 2214),
        (3024, 1964),
        (3456, 2234),
        (5120, 2880),
        (6016, 3384),
    ]
    require(
        len(conditions) == 41
        and sum(x[3] == 100 for x in conditions) == 33
        and all(x in {k[:2] for k in conditions} for x in expected),
        "missing screen conditions",
    )
    require({(w, h, 1, 100) for w, h in web_sizes} <= conditions, "missing unscaled desktop size")
    require({(3840, 2160, s, 100) for s in [1, 1.25, 1.5, 1.75, 2]} <= conditions, "missing UHD scale")
    for key, item in layouts.items():
        require(
            item["title"]
            and item["condition"]
            and item["apps"] == {"alone": 1, "dual": 2, "above": 2, "quad": 4, "dense": 6}.get(key, 8),
            "unknown layout",
        )
    for g in goals.values():
        require(
            all(g[k] for k in ("request", "success", "source", "kind", "title", "product", "line")),
            "missing real target",
        )
        require(
            re.fullmatch(
                "https://github[.]com/(odoo/documentation|hakimel/reveal.js|filebrowser/filebrowser|LibreOffice/help)/blob/[a-f0-9]{40}/[^ ]+",
                g["source"],
            ),
            "unversioned display target",
        )
        if workstreams is not None:
            require({"T25", "T26"} <= set(workstreams[g["line"]]["capabilities"]), "unclassified task")
    if workstreams is not None:
        require(
            {g["line"] for g in goals.values()}
            == {k for k, v in workstreams.items() if set(v["capabilities"]) & {"T25", "T26"}},
            "unexpected display enrollment",
        )
    return displays


def frame_at(point, stack):
    return next((k for k, box in reversed(stack) if contains(box, point)), None)


def proposals(data, screen, template_count):
    require([r["stage"] for r in data] == list(STAGES), "incomplete localization")
    parent = None
    for i, row in enumerate(data):
        require(
            type(row["correlation"]) in (int, float)
            and -1 <= row["correlation"] <= 1
            and type(row["template"]) is int
            and 0 <= row["template"] < template_count,
            "invalid pixel match",
        )
        require(
            type(row["size"]) is int
            and 0 < row["size"] <= 185000
            and vector(row["tile"])
            and all(x >= 32 and x % 32 == 0 for x in row["tile"]),
            "invalid video frame",
        )
        local = row["local"]
        position = row["norm"]
        require(
            vector(local) and vector(position) and all(0 <= n <= 1000 for n in local + position),
            "out-of-range point",
        )
        crop = row["crop"]
        if i < 2:
            require(crop is None and local == position, "full screen transform")
        else:
            require(
                vector(crop, 4, False)
                and min(crop[2:]) > 0
                and min(crop) >= 0
                and all(crop[d] + crop[d + 2] <= 1000.0001 for d in [0, 1]),
                "invalid crop",
            )
            require(
                all(
                    math.isclose(
                        crop[d] * screen[d % 2] / 1000, round(crop[d] * screen[d % 2] / 1000), abs_tol=1e-7
                    )
                    for d in range(4)
                ),
                "nonphysical crop boundary",
            )
            if parent:
                require(
                    all(
                        crop[d + 2] < parent[d + 2]
                        # The component encloses the parent in integer normalized units
                        # and rounds requested limits back to actual capture pixels.
                        and round(math.floor(parent[d]) / 1000 * screen[d])
                        <= round(crop[d] / 1000 * screen[d])
                        and round((crop[d] + crop[d + 2]) / 1000 * screen[d])
                        <= round(math.ceil(parent[d] + parent[d + 2]) / 1000 * screen[d])
                        for d in [0, 1]
                    ),
                    "drill escaped its parent",
                )
            mapped = [round(crop[j] + (local[j] / 1000) * crop[j + 2]) for j in (0, 1)]
            require(position == mapped, "crop projected incorrectly")
            parent = crop
        yield [v / 1000 * s for v, s in zip(position, screen, strict=False)]


def outcome(name, pre, post):
    if name == "search":
        return pre is False and post is True
    if name == "web":
        return pre == "listing" and post == [
            "Display Name: Workbooks",
            "Number of files: 7",
            "Number of directories: 0",
        ]
    if name == "detail" and not (vector(pre, 5, False) and vector(post, 5, False)):
        return False
    return initial(name, pre) and reached(name, post)


def check_frame(item, layout, name, profile, templates):
    window = canonical(name)
    kind = item["kind"]
    mode = layout["id"]
    stack = item["stack"]
    rect = item["box"]
    client = item["client"]
    require(box(client) and valid_sha(item["sha"]), "missing original frame")
    roles = [s for s, b in stack]
    require(
        all(s in APPS and box(b) for s, b in stack) and len(roles) == len(set(roles)),
        "unknown or duplicate window",
    )
    hidden = kind == "before" and mode == "switch"
    require(len(stack) == layout["apps"] - int(hidden and name not in BROWSER), "incorrect open client count")
    require((window in roles) == (not hidden or name in BROWSER), "missing target identity")
    if rect is None:
        require(
            kind == "before"
            and name == "deck"
            and mode in ("dense", "corner")
            and roles[-1] == window
            and item["visible"] == [0, 1]
            and item["presentation"]["scroll"] is True,
            "absent control without confirmed reflow",
        )
        list(proposals(item["proposals"], profile["raster"], templates))
        return [False] * 4, [False] * 4
    require(box(rect), "missing control bounds")
    if not hidden:
        require(
            contains(dict(stack)[window], centre(rect)) and contains(client, centre(rect)),
            "target outside its window",
        )
    w, h = profile["raster"]
    require(
        fraction(rect, []) == 1
        and rect[0] >= 0
        and rect[1] >= 0
        and rect[0] + rect[2] <= w
        and rect[1] + rect[3] <= h,
        "clipped target",
    )
    area, body = exposure(stack, window, rect, client, hidden)
    require(item["visible"] == [area, body], "occlusion disagrees with compositor")
    if kind == "before" and mode in ("covered", "intrude"):
        require(area == 0 and body > 0, "expected covered control")
    elif kind == "before" and mode in ("switch", "buried"):
        require(area == body == 0, "expected invisible target")
    elif kind == "before" and mode == "sliver":
        require(0 < area < 1, "expected partial control")
    elif mode == "behind":
        require(area == 1 and 0 < body < 1, "expected covered application with exposed control")
    else:
        require(area == 1, "unexpected occlusion")
    if mode == "twin":
        require(
            roles[-2:] == ["decoy", window] and fraction(stack[-2][1], [stack[-1][1]]) > 0.25,
            "lookalike not visible",
        )
    coords = list(proposals(item["proposals"], profile["raster"], templates))
    correct = [
        not hidden and frame_at(point, stack) == window and contains(client, point) for point in coords
    ]
    hits = [good and contains(rect, xy) for good, xy in zip(correct, coords, strict=False)]
    return correct, hits


def transition(frames, name, mode, dpr):
    states = [f for f in frames if "presentation" in f]
    if not states:
        return []
    require(
        len(states) == len(frames) == 2 and name == "deck" and mode in ("dense", "corner"),
        "unknown layout restoration",
    )
    a, b = frames
    old, new = a["presentation"], b["presentation"]
    require(
        a["box"] is None
        and box(b["box"])
        and old["scroll"] is True
        and new["scroll"] is False
        and old["arrow"] == 0
        and new["arrow"] > 0
        and old["threshold"] == new["threshold"] == 435
        and 0 < old["width"] <= old["threshold"] < new["width"]
        and old["dpr"] == new["dpr"] == dpr,
        "missing native scroll-to-slide evidence",
    )
    require(
        a["client"][2] < b["client"][2]
        and a["client"][3] == b["client"][3]
        and a["stack"][:-1] == b["stack"][:-1],
        "unexpected neighboring change while restoring the control",
    )
    return [old["width"], old["threshold"], new["width"]]


def audit_case(profile, layout, name, record, count):
    key = record["id"]
    mode = layout["id"]
    require(key == ".".join([profile["id"], mode, name]), "misattributed exposure")
    require(
        datetime.fromisoformat(record["started"]).utcoffset() is not None
        and type(record["reference_ns"]) is int
        and record["reference_ns"] > 0,
        "invalid evidence clock",
    )
    require(
        record["files_same"] is True
        and record["restored"] is True
        and len(record["other"]) == 2
        and valid_sha(record["other"][0])
        and record["other"][0] == record["other"][1],
        "unrestored state or interference",
    )
    expected = profile["browser_dpr"] * profile["zoom"] / 100 if name in BROWSER else profile["gtk_scale"]
    require(
        type(record["dpr"]) in (int, float) and abs(record["dpr"] - expected) < 0.012, "device scale mismatch"
    )
    require(outcome(name, record["before"], record["after"]), "wrong application readback")
    frames = record["frames"]
    reflow = transition(frames, name, mode, record["dpr"])
    order = (
        (["prior"] if mode in SHIFT else []) + ["before"] + (["reveal"] if mode in REVEAL or reflow else [])
    )
    require(
        [f["kind"] for f in frames] == order and len({f["sha"] for f in frames}) == len(order),
        "missing new observation",
    )
    require(
        valid_sha(record["receipt"]) and record["receipt"] not in {f["sha"] for f in frames}, "stale result"
    )
    results = [check_frame(f, layout, name, profile, count) for f in frames]
    last = frames[-1]
    rect = last["box"]
    target = list(centre(rect))
    points = record["points"]
    require(
        len(points) in ((1, 2) if name == "web" else (1,)) and points[0] == target,
        "unexpected physical click",
    )
    require(
        all(
            vector(pt) and frame_at(pt, last["stack"]) == canonical(name) and contains(last["client"], pt)
            for pt in points
        ),
        "reference sent to wrong client",
    )
    if mode in ("relocate", "shrink"):
        require(not contains(rect, centre(frames[0]["box"])), "stale point remains valid")
    if mode == "intrude":
        require(
            frame_at(centre(frames[0]["box"]), frames[1]["stack"]) == "edit",
            "stale coordinate was not covered",
        )
    back = record["roundtrip"]
    raster = profile["raster"]
    require(
        vector(back, integer=False)
        and all(abs(t - b) <= s / 2000 + 0.001 for t, b, s in zip(target, back, raster, strict=False))
        and contains(rect, back),
        "point left intended control",
    )
    correct, hits = results[-1]
    before = frames[order.index("before")]
    short_side = min(rect[d + 2] * last["proposals"][0]["tile"][d] / raster[d] for d in [0, 1])
    return dict(
        id=key,
        profile=profile["id"],
        layout=mode,
        goal=name,
        initial=before["visible"][0],
        visible=before["visible"][1],
        screen=list(raster),
        dpr=record["dpr"],
        frame=last["sha"],
        target=rect,
        first_frame_short_side=round(short_side, 4),
        pixels="p" + str(min(4, int(short_side // 8)) * 8),
        point=target,
        window=correct[0],
        hits=hits,
        misses=hits.index(True) if True in hits else 4,
        menu=len(points) == 2,
        wrong_layer=not correct[0],
        error=round(math.dist(target, back), 4),
        projections=[row["norm"] for row in last["proposals"]],
        roundtrip=back,
        proof=record["receipt"],
        captured=[f["sha"] for f in frames] + [record["receipt"]],
        wrong_dispatch=sum(frame_at(pt, last["stack"]) != canonical(name) for pt in points),
        stale_dispatch=int(
            mode in SHIFT
            and (
                points[0] == list(centre(frames[0]["box"]))
                and mode != "intrude"
                or (mode == "intrude" and last["kind"] != "reveal")
            )
        ),
        stale=mode in SHIFT,
        reflow=reflow,
        revealed=mode in REVEAL or bool(reflow),
        saw_before=before["sha"],
        tiles=[a["tile"] for a in last["proposals"]],
    )


def inspect_profile(plan, profile, session, software, records, full=True):
    require(
        session["actor"] == "reference"
        and session["agent_status"] == "not_run"
        and session["revision"] == plan["revision"]
        and session["profile"] == profile,
        "mixed reference and agent",
    )
    require(
        session["tabs"] == 8
        and {
            "atril",
            "chromium",
            "galculator",
            "libreoffice-calc",
            "mousepad",
            "ristretto",
            "thunar",
            "openbox",
            "xvfb",
        }
        <= set(session["software"])
        and set(software) == {"opencv", "pillow", "numpy"}
        and all(str(v).strip() for v in list(software.values()) + list(session["software"].values())),
        "missing environment",
    )
    specs = {key: (name, layout) for name, layout, key in cases(plan, profile, None, None)}
    if not full:
        specs = {key: v for key, v in specs.items() if key in session["cases"]}
    require(
        specs and session["cases"] == list(specs) == [r["id"] for r in records],
        "unknown, duplicated or missing screen case",
    )
    require(set(session["templates"]) == {v[0] for v in specs.values()}, "wrong clean calibration set")
    for bank in session["templates"].values():
        require(
            bank and all(valid_sha(v["sha"]) and vector(v["size"]) and min(v["size"]) > 0 for v in bank),
            "invalid calibration",
        )
    for row in records:
        name, lay = specs[row["id"]]
        yield audit_case(profile, lay, name, row, len(session["templates"][name]))


def group(rows):
    require(rows, "empty display result")
    shown = [r for r in rows if not r["revealed"]]
    reveal = [r for r in rows if r["revealed"]]
    hit = [sum(r["hits"][i] for r in rows) for i in range(4)]
    return dict(
        n=len(rows),
        visible=len(shown),
        windows=sum(r["window"] for r in shown),
        hits=hit,
        revealed=len(reveal),
        reflow=sum(bool(r["reflow"]) for r in rows),
        after_reveal=sum(r["hits"][0] for r in reveal),
        menu=sum(r["menu"] for r in rows),
        missed=sum(r["misses"] == 4 for r in rows),
        extra=sum(r["misses"] for r in rows),
        moved=sum(r["stale"] for r in rows),
        gains=sum(not r["hits"][0] and r["hits"][-1] for r in rows),
        losses=sum(r["hits"][0] and not r["hits"][-1] for r in rows),
        drift=max(r["error"] for r in rows),
    )


def summary(plan, rows):
    return dict(
        agent="not_run",
        profiles=len(plan["profiles"]),
        layouts=len(plan["layouts"]),
        goals=len(plan["goals"]),
        **group(rows),
    )


def inspect_all(workstreams=None, directory=PUBLIC):
    plan = decode((DATA / "displays.json").read_bytes())
    displays = valid_plan(plan, workstreams)
    require(
        {f.name for f in directory.glob("*.jsonl")} == {k + ".jsonl" for k in displays},
        "missing display profile",
    )
    result = []
    for p, profile in displays.items():
        head, *records = lines(directory / (p + ".jsonl"))
        result.extend(inspect_profile(plan, profile, head["session"], head["software"], records))
    require(
        len(result) == 4080 and len({r["id"] for r in result}) == len(result), "incomplete display reference"
    )
    return dict(plan=plan, rows=result, summary=summary(plan, result))


def publish(infile, directory):
    data = decode(Path(infile).read_bytes())
    session = data["session"]
    plan = decode((DATA / "displays.json").read_bytes())
    profile = valid_plan(plan)[session["profile"]["id"]]
    rows = list(inspect_profile(plan, profile, session, data["software"], data["records"]))
    with (Path(directory) / (profile["id"] + ".jsonl")).open("x", encoding="utf8", newline="\n") as f:
        f.write(encode(dict(session=session, software=data["software"])) + "\n")
        for rec in data["records"]:
            f.write(encode(rec) + "\n")
    return group(rows)


def recheck(plan, source, folder=None):
    """Check even a single requested probe. A partial capture can never count as a full deployment."""
    from ..encoding import hash_bytes, inside

    data = decode(Path(source).read_bytes())
    session = data["session"]
    profile = valid_plan(plan)[session["profile"]["id"]]
    rows = list(inspect_profile(plan, profile, session, data["software"], data["records"], full=False))
    expected = {k for _n, _layout, k in cases(plan, profile, None, None)}
    files = 0
    if folder is not None:
        entire = decode(inside(folder, "session.json").read_bytes())
        if len(rows) == 1:
            require(rows[0]["id"] in entire["cases"], "missing case from session")
            g = rows[0]["goal"]
            entire = dict(entire, cases=[rows[0]["id"]], templates={g: entire["templates"][g]})
        require(entire == session, "session changed")
        for k, bank in session["templates"].items():
            for index, item in enumerate(bank):
                require(
                    hash_bytes(inside(folder, f"example-{k}-{index}.png").read_bytes()) == item["sha"],
                    "missing calibration frame",
                )
                files += 1
        for rec in data["records"]:
            key = rec["id"]
            raw = decode(inside(folder, key + ".json").read_bytes())
            stripped = {k: v for k, v in rec.items() if k not in ("frames", "roundtrip")}
            stripped["frames"] = [{k: v for k, v in f.items() if k != "proposals"} for f in rec["frames"]]
            require(raw == stripped, "capture changed")
            for frame in rec["frames"] + [dict(kind="after", sha=rec["receipt"])]:
                source = inside(folder, key + "-" + frame["kind"] + ".png")
                pic = source.read_bytes()
                require(
                    pic.startswith(b"\x89PNG\r\n\x1a\n") and hash_bytes(pic) == frame["sha"], "missing frame"
                )
                files += 1
    return dict(
        **group(rows),
        actor="reference",
        agent_status="not_run",
        profile_complete=expected == set(session["cases"]),
        checked_images=files,
        release=False,
    )


def score_predictions(candidate, baseline):
    """Compare the same captured inputs. A net improvement cannot conceal individual lost targets."""
    old = indexed(baseline)
    new = indexed(candidate)
    require(old.keys() == new.keys(), "different probe assignments")
    lost = {}
    improved = []
    for key, r in new.items():
        prior = old[key]
        require(
            all(
                r[q] == prior[q]
                for q in ("frame", "captured", "goal", "layout", "target", "point", "dpr", "initial", "proof")
            ),
            "different original stimuli",
        )
        reasons = []
        if prior["window"] and not r["window"]:
            reasons.append("wrong_window")
        if prior["hits"][0] and not r["hits"][0]:
            reasons.append("first")
        if prior["hits"][-1] and not r["hits"][-1]:
            reasons.append("last")
        if r["misses"] > prior["misses"]:
            reasons.append("extra_views")
        if reasons:
            lost[key] = reasons
        if (not prior["hits"][-1] and r["hits"][-1]) or r["misses"] < prior["misses"]:
            improved.append(key)
    return dict(
        reference=group(baseline),
        observed=group(candidate),
        regressions=lost,
        gains=improved,
        scope="fixed_frames_only",
        status="regression" if lost else "no_regression",
        exit=int(bool(lost)),
        agent="not_run",
        release=False,
    )


def compare(source, plan, public=PUBLIC):
    data = decode(Path(source).read_bytes())
    session = data["session"]
    profile = valid_plan(plan)[session["profile"]["id"]]
    head, *records = lines(public / (profile["id"] + ".jsonl"))
    require(head["session"] == session, "different original session")
    before = list(inspect_profile(plan, profile, head["session"], head["software"], records))
    after = list(inspect_profile(plan, profile, session, data["software"], data["records"]))
    return score_predictions(after, before)
