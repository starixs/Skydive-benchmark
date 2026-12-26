"""Verify every PA/BZ snapshot against local reference files, never against a candidate agent.
Exercises real audio copy, transcript redaction, cross-voice pairing, and stale-goal checks.
"""

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import batch
import voice_compare
from lab_registry import SNAPSHOTS
from library import it, jl
from speakers import KEYS, default_voice


def check():
    answers = {}
    for folder in SNAPSHOTS.values():
        for rec in it("domains/" + folder + "/references.jsonl", strict=True):
            k = (rec["seed_id"], rec["variant"])
            if k in answers:
                raise ValueError("duplicate reference " + str(k))
            answers[k] = rec["submission"]
    summary = {
        "scope": "Reference and stale-goal controls only. No ASR or agent performance measured.",
        "evaluated_products": 0,
        "tasks": len({i for i, m in answers}),
        "trials_per_voice": len(answers),
        "controls": {},
    }
    stale_accepted = None
    with tempfile.TemporaryDirectory(prefix="skydive-voices-") as tmp:
        for cast in ("balanced", *KEYS):
            folder = Path(tmp) / cast
            batch.create(folder, [], batch.VARS, "audio", speaker=cast)
            plan = list(it(folder / "private-plan.jsonl", strict=True))
            expected = {(r["seed"], r["mode"]) for r in plan}
            if expected != set(answers) or len(expected) != len(plan):
                raise ValueError("reference coverage")
            audible = Counter()
            for r in it(folder / "public/requests.jsonl", strict=True):
                for t in r["brief"]["turns"]:
                    if "media" not in t:
                        continue
                    if "text" in t or t["channel"] != "语音":
                        raise ValueError("visible transcript")
                    audible["yunxi" if "yunxi" in t["media"].lower() else "xiaoxiao"] += 1
            if cast == "balanced":
                if abs(audible["xiaoxiao"] - audible["yunxi"]) > 1:
                    raise ValueError("unbalanced turns")
            elif set(audible) != {cast}:
                raise ValueError("mixed voice in single-voice control")
            stale = {"initial": "initial", "append": "append", "change": "initial", "both": "append"}
            positive = folder / "predictions.jsonl"
            changed = folder / "unchanged.jsonl"
            jl(positive, (dict(id=q["id"], prediction=answers[q["seed"], q["mode"]]) for q in plan))
            jl(
                changed,
                (dict(id=q["id"], prediction=answers[q["seed"], stale[q["mode"]]]) for q in plan),
            )
            valid = batch.mark(folder, positive)
            outdated = batch.mark(folder, changed)
            if valid["passed"] != len(plan) or valid["missing"]:
                raise ValueError("reference was rejected")
            revised = [r for r in outdated["rows"] if r["mode"] in ("change", "both")]
            accepted = sorted(v["seed"] + "." + v["mode"] for v in revised if v["passed"])
            if stale_accepted is not None and stale_accepted != accepted:
                raise ValueError("speaker-dependent goal check")
            stale_accepted = accepted
            owners = Counter(
                (KEYS[default_voice(k)] if cast == "balanced" else cast)
                for k in sorted({i for i, m in answers})
            )
            summary["controls"][cast] = dict(
                owner_count={label: owners[label] for label in KEYS if owners[label]},
                audio_turns=audible,
                reference_accepted=valid["passed"],
                revised_tasks_tested=len(revised),
                stale_rejected=len(revised) - len(accepted),
                unanswered=valid["missing"],
                plan_hash=valid["plan_hash"],
            )
        stat = voice_compare.compare(Path(tmp) / KEYS[0], Path(tmp) / KEYS[1])
        if stat["counts"]["both_pass"] != len(answers):
            raise ValueError("incomplete audio pairs")
        summary["paired"] = stat["complete_pairs"]
    summary["stale_accepted"] = stale_accepted
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = check()
    raw = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as f:
            f.write(raw)
    print(raw, end="")
    return 1 if report["stale_accepted"] else 0


if __name__ == "__main__":
    sys.exit(main())
