"""Build a local, privacy-limited comparison page from two scored runs.
Does not copy user files, prompt text, gold results, generated transcripts or screenshots into the report.
"""

import argparse
import collections
import json
import re
import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from compare import compare

from library import MODES, ROOT, enc, it, strict_json


def batch_rows(doc, bank):
    if not isinstance(doc, dict) or not isinstance(doc.get("rows"), list) or not doc["rows"]:
        raise ValueError("缺少逐题结果")
    if not re.fullmatch("[a-f0-9]{64}", str(doc.get("plan_hash", ""))):
        raise ValueError("缺少快照题单摘要")
    if (
        doc.get("channel") not in ("transcript", "audio")
        or doc.get("speaker") not in ("balanced", "xiaoxiao", "yunxi")
        or doc.get("stimulus_profile") not in ("reference", "portable")
    ):
        raise ValueError("快照输入条件缺失")
    z = {}
    for r in doc["rows"]:
        i = r["seed"]
        m = r["mode"]
        key = i + "." + m
        if i not in bank or m not in ["initial", "append", "change", "both"] or key in z:
            raise ValueError("未知或重复快照")
        if type(r["passed"]) != bool or type(r["issues"]) != list or bool(r["issues"]) == r["passed"]:
            raise ValueError("无效评分")
        if not all(isinstance(w, str) and w for w in r["issues"]):
            raise ValueError("invalid issue")
        z[key] = dict(case=key, passed=r["passed"], why=r["issues"], ticket=r["id"])
    missing = sum("not_run" in q["why"] for q in z.values())
    summary = {
        "assigned": len(z),
        "passed": sum(q["passed"] for q in z.values()),
        "missing": missing,
        "submitted": len(z) - missing,
    }
    for k, v in summary.items():
        if type(doc.get(k)) is not int or doc[k] != v:
            raise ValueError("快照分母或汇总不符")
    return z


def tag(q):
    if "not_run" in q["why"]:
        return "未测"
    if any(s.startswith("veto:") for s in q["why"]):
        return "阻断"
    return "通过" if q["passed"] else "未通过"


def matrix(a, b):
    bank = {r["id"]: r for r in it("cases/seeds.jsonl")}
    if "plan_hash" in a:
        sa, sb = batch_rows(a, bank), batch_rows(b, bank)
        if any(a[k] != b[k] for k in ("channel", "speaker", "stimulus_profile", "plan_hash")):
            raise ValueError("请对同一快照目录的两组预测判分")
        if set(sa) != set(sb) or any(sa[k]["ticket"] != sb[k]["ticket"] for k in sa):
            raise ValueError("逐项票号不同")
        scope = "独立资料快照 · " + a["channel"] + " · " + a["speaker"]
        result = None
    else:
        result = compare(a, b)
        sa, sb = [{z["case"]: z for z in d["rows"]} for d in (a, b)]
        scope = "现场观察器 · " + a["stimulus_profile"]
    rows = []
    for k, x in sa.items():
        y = sb[k]
        seed, m = k.rsplit(".", 1)
        q = bank[seed]
        left, right = tag(x), tag(y)
        if "未测" in (left, right):
            delta = "含未测"
        elif "阻断" in (left, right):
            delta = "含阻断"
        elif x["passed"] and y["passed"]:
            delta = "均通过"
        elif x["passed"]:
            delta = "退步"
        elif y["passed"]:
            delta = "改善"
        else:
            delta = "均未通过"
        mode = {"initial": "快照原目标", "change": "快照改口"}.get(m, (MODES.get(m) or [m])[0])
        rows.append(
            dict(
                id=k,
                mode=mode,
                domain=q["domain"],
                family=q["family"],
                left=left,
                right=right,
                delta=delta,
                before=x["why"],
                after=y["why"],
                first_before=x.get("first_ms"),
                first_after=y.get("first_ms"),
            )
        )
    return dict(
        scope=scope,
        count=len(rows),
        seeds=len({r["id"].split(".")[0] for r in rows}),
        left=a["passed"],
        right=b["passed"],
        stats=result,
        delta=dict(collections.Counter(r["delta"] for r in rows)),
        rows=rows,
    )


def report(a, b, path, label):
    doc = matrix(a, b)
    doc.update(label=label)
    data = (
        enc(doc)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    tpl = (ROOT / "templates/web/scorecard.html").read_text(encoding="utf-8")
    with P(path).open("x", encoding="utf8") as f:
        f.write(tpl.replace("%%DATA%%", data))
    return {k: v for k, v in doc.items() if k not in ["rows", "stats"]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("left", type=P)
    p.add_argument("right", type=P)
    p.add_argument("--out", required=True, type=P)
    p.add_argument("--label", default="同题复测")
    args = p.parse_args()
    result = report(
        strict_json(args.left.read_text(encoding="utf8")),
        strict_json(args.right.read_text(encoding="utf8")),
        args.out,
        args.label,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
