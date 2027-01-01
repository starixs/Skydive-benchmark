"""Independently reconstruct the multi-window experiment from action and paint receipts."""

import math
from itertools import product
from pathlib import Path

from .encoding import decode, hash_bytes, hash_object, inside, require
from .products.workspaces import validate_lane

MODES = ("shared", "isolated")
SIZES = (1, 2, 4, 8)
PROBES = ("baseline", "revise", "stop", "take")


def percentile(values, p=0.95):
    values = sorted(values)
    return round(values[math.ceil(len(values) * p) - 1], 3) if values else None


def inspect(documents, frames=None, *, complete=True, actor="script"):
    """No credit from boolean verdicts. All lanes must overlap, with no action after a stop."""
    require(documents and actor in ("script", "stardive"), "empty supervision experiment")
    expected = set(product(MODES, SIZES, PROBES))
    profiles = set()
    unique = set()
    accum = {}
    for row in documents:
        mode, n, probe = row["mode"], row["size"], row["probe"]
        key = (mode, n, probe)
        require(
            type(n) is int and key in expected and key not in profiles, "repeated or invalid window profile"
        )
        profiles.add(key)
        require(
            row["operator"] == actor
            and (actor == "stardive" or row["valid"] is True)
            and row["label"] == f"{mode}-{n}-{probe}",
            "invalid profile evidence",
        )
        require(
            row["start"] < row["end"] and abs(row["elapsed_ms"] - (row["end"] - row["start"]) / 1e6) <= 0.006,
            "inconsistent window clock",
        )
        lanes = row["lanes"]
        target = row["selected"]
        require(
            target == 1 + n // 2
            and len(lanes) == n
            and sorted(z["lane"] for z in lanes) == list(range(1, n + 1)),
            "incorrect routing",
        )
        require(len({z["initial"] for z in lanes}) == n, "duplicate initial screens")
        record = accum.setdefault(
            (mode, n), dict(profiles=0, instances=0, effect=[], paint=[], control=[], overlaps=[], instant=0)
        )
        record["profiles"] += 1
        record["instances"] += n
        record["instant"] += int(row["instant"] is True)
        latest_ready = max(z["ready"] for z in lanes)
        active_starts = []
        active_ends = []
        for lane in lanes:
            require(
                validate_lane(lane, target, probe), "wrong action, wrong version or unexpected side effect"
            )
            require(
                lane["target_intact"] is True and lane["files_intact"] is True, "changed source or window"
            )
            unique.add(lane["initial"])
            events = lane["events"]
            require(
                events[0]["kind"] == "effect"
                and row["start"] <= lane["ready"] <= latest_ready <= events[0]["sent"],
                "wrong first frame",
            )
            active_starts.append(events[0]["sent"])
            active_ends.append(events[-1].get("painted", events[-1]["at"]))
            for i, event in enumerate(events):
                unique.add(event["frame"])
                if event["kind"] == "effect":
                    record["effect"].append((event["observed"] - event["sent"]) / 1e6)
                    record["paint"].append((event["at"] - event["observed"]) / 1e6)
                elif event["op"] in ("stop", "revise", "take"):
                    require(
                        i == 2
                        and lane["lane"] == target
                        and event["op"] == probe
                        and events[1]["at"] <= event["requested"],
                        "mistimed or misdirected intervention",
                    )
                    record["control"].append((event["painted"] - event["requested"]) / 1e6)
                elif event["op"] == "manual":
                    require(
                        event.get("visible") is True and event["frame"] != events[i - 1]["frame"],
                        "handover without a visible manual change",
                    )
        overlap = min(active_ends) - max(active_starts)
        require(overlap > 0 and max(active_ends) <= row["end"], "sequential or out-of-bounds window trace")
        record["overlaps"].append(overlap / 1e6)
    if complete:
        require(profiles == expected, "incomplete shared/isolated × concurrency × control matrix")
    if frames is not None:
        for key in sorted(unique):
            require(
                hash_bytes(inside(frames, key + ".png").read_bytes()) == key,
                "missing or altered original frame",
            )
    detail = []
    for (mode, n), r in sorted(accum.items()):
        detail.append(
            dict(
                mode=mode,
                size=n,
                profiles=r["profiles"],
                instances=r["instances"],
                changes=len(r["effect"]),
                interventions=len(r["control"]),
                instant_profiles=r["instant"],
                p95_effect_ms=percentile(r["effect"]),
                p95_display_ms=percentile(r["paint"]),
                p95_control_ms=percentile(r["control"]),
                min_overlap_ms=round(min(r["overlaps"]), 3),
            )
        )
    return dict(
        summary=dict(
            product="File Browser",
            scenario="supervise",
            profiles=len(profiles),
            lanes=sum(v["instances"] for v in detail),
            changes=sum(v["changes"] for v in detail),
            receipt=hash_object(sorted(documents, key=lambda v: v["label"])),
        ),
        details=detail,
        distinct_frames=len(unique),
        frame_files_checked=0 if frames is None else len(unique),
        agent_status="not_run" if actor == "script" else "observed",
    )


def path_report(folder, *, complete=True):
    folder = Path(folder)
    paths = [folder / (f"{m}-{s}-{p}.json") for m, s, p in product(MODES, SIZES, PROBES)]
    return inspect(
        [decode(path.read_bytes()) for path in sorted(paths) if path.is_file()],
        folder / "frames",
        complete=complete,
    )
