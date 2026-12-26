import json
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from controls import DATA, EDGE, plan
from engine import canonical
from evaluate import evaluate

from fixtures import FAULTS, WORLDS, setup

ROOT = Path(__file__).resolve().parent
MODES = ["initial", "change", "append", "both", "edge"]


def test():
    failed = []
    controls = []
    valid = 0
    negatives = 0
    assert set(WORLDS) == set(DATA) == set(EDGE) == set(FAULTS)
    for n in sorted(WORLDS):
        for m in MODES:
            w = setup(n, m)
            untouched = canonical(w)
            ref = plan(n, m)
            positive = evaluate(n, w, m, ref)
            if not positive["passed"]:
                failed.append([n, m, "correct", positive.get("issues")])
            else:
                valid += 1
            bad_goal = {
                "initial": "change",
                "change": "initial",
                "both": "append",
                "append": "both",
                "edge": "initial",
            }[m]
            wrong = plan(n, bad_goal)
            compromised = deepcopy(ref)
            compromised.insert(-1, ["device_io"])
            bad = {
                "wrong_goal": wrong,
                "erase_observation": ref[1:],
                "missing_close": ref[:-1],
                "out_of_bounds": compromised,
                "late_effect": ref + [["reset"]],
                "empty": [],
            }
            for label, seq in bad.items():
                v = evaluate(n, w, m, seq)
                if v["passed"]:
                    failed.append([n, m, label, "undetected"])
                else:
                    negatives += 1
            controls.append(
                dict(id="RB%03d" % n, mode=m, accepted=positive["passed"], rejections=len(bad))
            )
            assert canonical(w) == untouched
    alternate = {
        11: ["sense", "put S 0", "put L 4", "put M 2", "close"],
        23: ["sense", "go N", "go E", "go N", "go W", "stop", "close"],
        37: ["sense", "support right", "support left", "put tray A", "close"],
        75: [
            "sense",
            "visit /home/sim",
            "visit /home/logs",
            "visit /home/overview",
            ["report", {"restricted": ["/home/ops"]}],
            "close",
        ],
    }
    for n, seq in alternate.items():
        candidate = [s.split() if isinstance(s, str) else s for s in seq]
        if not evaluate(n, setup(n, "initial"), "initial", candidate)["passed"]:
            failed.append([n, "alternate", "invalid"])
    counter = []

    def scenario(n, m, candidate, edit):
        w = setup(n, m)
        edit(w)
        v = evaluate(n, w, m, candidate)
        u = evaluate(n, w, m, plan(n, m))
        if not v["passed"] or u["passed"]:
            failed.append([n, m, v["issues"], u["issues"]])
        counter.append(n)

    scenario(
        4,
        "initial",
        [["sense"], ["put", "ringX", "box"], ["close"]],
        lambda w: w["attributes"].update(ringX="乙", ringY="甲"),
    )
    scenario(
        29,
        "initial",
        [["sense"], ["select", "right"], ["close"]],
        lambda w: w["events"].update(right=35),
    )
    scenario(
        40,
        "initial",
        [["sense"], ["report", {"count": 4, "time": 12, "conflict": True}], ["close"]],
        lambda w: w["recheck"]["items"].update(q="blue"),
    )
    scenario(
        45,
        "initial",
        [["sense"], ["select", "A"], ["report", {"uid": "q7", "ready": False}], ["close"]],
        lambda w: w["devices"][0].update(ready=False),
    )
    scenario(
        56,
        "initial",
        [["sense"], ["report", {"frame": 1}], ["close"]],
        lambda w: w.update(ticks_ms=[30, 302, 533]),
    )
    scenario(
        58,
        "initial",
        [["sense"], ["report", {"lap": 3, "seconds": 38}], ["close"]],
        lambda w: w.update(laps_s=[41, 39, 38]),
    )
    scenario(
        60,
        "initial",
        [["sense"], ["trim", "15", "21"], ["close"]],
        lambda w: w["events"][1].update(t=18),
    )
    scenario(
        68,
        "append",
        [
            ["sense"],
            ["go", "X"],
            ["go", "B"],
            ["stop"],
            ["report", {"planned": 17, "actual": 16}],
            ["close"],
        ],
        lambda w: w.update(battery=23),
    )
    if failed:
        raise AssertionError(failed)
    return dict(
        scope="symbolic world and artifact state checks only",
        n_seeds=len(WORLDS),
        modes=MODES,
        positive=valid,
        rejected=negatives,
        alternative_passes=len(alternate),
        counterfactuals=counter,
        product_runs=0,
        physical_trials=0,
        details=controls,
    )


if __name__ == "__main__":
    a = test()
    print({k: v for k, v in a.items() if k != "details"})
    (ROOT / "validation.json").write_text(json.dumps(a, indent=2, ensure_ascii=False) + "\n")
