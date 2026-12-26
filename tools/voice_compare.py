"""Compare paired voice runs by goal and mode. Never treats two speakers as two tasks.
Re-grade original submissions using the issued input and verify that only the recordings vary.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import batch
from library import enc, h, it
from speakers import KEYS


def normalized_turns(folder):
    """After validation, replace audio paths with their logical clip ID. Keep the entire rest of the request."""
    normalized = {}
    for r in it(folder / "public/requests.jsonl", strict=True):
        ticket = r.pop("id")
        seen = False
        for t in r["brief"]["turns"]:
            if "media" in t:
                if "text" in t:
                    raise ValueError("对照不可包含参考转写")
                t["clip"] = Path(t.pop("media")).stem
                t.pop("sha256")
                seen = True
        if not seen:
            raise ValueError("试题缺少语音")
        normalized[ticket] = h(enc(r))
    return normalized


def load(folder, expected, filename):
    if Path(filename).name != filename or not filename.endswith(".jsonl"):
        raise ValueError("请指定答卷文件名")
    grade = batch.mark(folder, folder / filename)
    if grade["speaker"] != expected or grade["channel"] != "audio":
        raise ValueError(f"需要 --channel audio --speaker {expected} 出的同题试卷")
    evidence = normalized_turns(folder)
    table = {}
    for r in grade["rows"]:
        key = r["seed"] + "." + r["mode"]
        table[key] = dict(content=evidence[r["id"]], passed=r["passed"], issues=r["issues"])
    return grade, table


def compare(xiaoxiao, yunxi, filename="predictions.jsonl"):
    a, xa = load(Path(xiaoxiao).resolve(), "xiaoxiao", filename)
    b, ya = load(Path(yunxi).resolve(), "yunxi", filename)
    if a["stimulus_profile"] != b["stimulus_profile"] or xa.keys() != ya.keys():
        raise ValueError("题单或编码不同，不能归为同题换声")
    counts = Counter()
    rows = []
    for case in sorted(xa):
        x = xa[case]
        y = ya[case]
        if x["content"] != y["content"]:
            raise ValueError("除声音外还有输入差异 " + case)
        if "not_run" in x["issues"] or "not_run" in y["issues"]:
            label = "unpaired"
        elif x["passed"] and y["passed"]:
            label = "both_pass"
        elif x["passed"]:
            label = "xiaoxiao_only"
        elif y["passed"]:
            label = "yunxi_only"
        else:
            label = "both_fail"
        counts[label] += 1
        rows.append(
            dict(
                case=case,
                outcome=label,
                content_hash=x["content"],
                xiaoxiao=x["issues"],
                yunxi=y["issues"],
            )
        )
    assigned = len(rows)
    valid = assigned - counts["unpaired"]
    return dict(
        scope="paired audio comparison, no causal attribution; hold system version and environment constant",
        stimulus_profile=a["stimulus_profile"],
        assigned_pairs=assigned,
        complete_pairs=valid,
        distinct_tasks=len({r["case"].split(".")[0] for r in rows}),
        by_voice={
            voice: {k: grade[k] for k in ("assigned", "submitted", "passed", "missing", "plan_hash")}
            for voice, grade in zip(KEYS, (a, b))
        },
        counts={
            name: counts[name]
            for name in ("both_pass", "both_fail", "xiaoxiao_only", "yunxi_only", "unpaired")
        },
        paired_difference_x_minus_y=(counts["xiaoxiao_only"] - counts["yunxi_only"]) / valid
        if valid
        else None,
        rows=rows,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("xiaoxiao", type=Path)
    cli.add_argument("yunxi", type=Path)
    cli.add_argument("--answers", default="predictions.jsonl")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    try:
        value = compare(args.xiaoxiao, args.yunxi, args.answers)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
                f.write("\n")
            value.pop("rows")
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as e:
        cli.error(str(e))


if __name__ == "__main__":
    main()
