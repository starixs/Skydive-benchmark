"""Two controlled examples with actual ASR, structured answer verification, and a separately labelled extra turn.
Public tutorial only. This exercise deliberately includes a user who can respond to a clarification question.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def run(folder, model):
    output = {}
    for speaker in ["xiaoxiao", "yunxi"]:
        part = folder / speaker

        def call(*args):
            p = subprocess.run(
                [sys.executable, "-B", *map(str, args)], cwd=root, capture_output=True, text=True
            )
            if p.returncode:
                raise ValueError(p.stderr[-300:])

        call(
            "bench.py",
            "batch",
            part,
            "--channel",
            "audio",
            "--speaker",
            speaker,
            "--ids",
            "PA109",
            "BZ047",
        )

        def test(suffix, extra=None):
            out = part / (suffix + ".jsonl")
            log = part / (suffix + "-log.json")
            report = part / (suffix + "-report.json")
            call(
                "examples/voice_adapter.py",
                "--input",
                part / "public" / "requests.jsonl",
                "--out",
                out,
                "--log",
                log,
                "--model",
                model,
                *(["--replies", extra] if extra else []),
            )
            call("bench.py", "grade", part, out, "--report", report)
            return json.loads(log.read_text(encoding="utf8")), json.loads(
                report.read_text(encoding="utf8")
            )

        first, base = test("unassisted")
        # A controller plays a scripted user. Only the requested entity, never the task answer, is returned.
        plan = {
            x["id"]: x for x in map(json.loads, (part / "private-plan.jsonl").read_text().splitlines())
        }
        replies = part / "clarifications.jsonl"
        with replies.open("x", encoding="utf8") as f:
            for turn in first["rows"]:
                if not turn["asked"]:
                    continue
                item = plan[turn["id"]]
                updated = item["mode"] in ("change", "both")
                retell = (
                    ("包二" if updated else "包一")
                    if item["seed"] == "BZ047"
                    else ("自提" if updated else "配送")
                )
                f.write(json.dumps(dict(id=item["id"], text=retell), ensure_ascii=False) + "\n")
        second, assisted = test("with-replies", replies)
        output[speaker] = dict(
            assigned=base["assigned"],
            unassisted=base["passed"],
            asked=sum(x["asked"] for x in first["rows"]),
            assisted=assisted["passed"],
            unresolved=second["clarifications"],
            n_audio_decodes_per_pass=first["decoded"],
            examples=[
                dict(
                    id=plan[t["id"]]["seed"],
                    mode=plan[t["id"]]["mode"],
                    heard=t["heard"],
                    asked=t["asked"],
                    reply=t["reply"],
                )
                for t in second["rows"]
            ],
        )
    return dict(
        scope="tutorial with scenario-specific parser, real local ASR and scripted extra answer, no product or generalization claims",
        results=output,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = run(out, a.model.resolve())
    (out / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print({k: {i: d for i, d in v.items() if i != "examples"} for k, v in result["results"].items()})
