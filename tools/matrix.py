"""Freeze one binding per parent plus explicit, heterogeneous positive controls.
We never count a mutation, alternate plan, field-level check or multiple voices as a new user request.
"""

import collections
import csv
import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from library import ROOT, it, read, safe_group, split, subdivision, track, write
from speakers import default_voice


def proof_counts(key):
    d = "domains/" + key
    if key in ("pa/lab", "biz/lab", "pa_more", "biz_more", "interaction_lab"):
        r = read(d + "/validation.json")
        return r["positive_passed"], r["negative_rejected"], "validation.json"
    if key == "legacy_lab":
        r = read(d + "/validation.json")
        return r["reference_passes"], r["negative_controls_rejected"], "validation.json"
    if key == "robot_lab":
        r = read(d + "/results.json")
        return (
            sum(r["reference_status"].values()),
            sum(r["rejected_negatives_by_type"].values()),
            "results.json",
        )
    if key == "robot_more":
        r = read(d + "/validation.json")
        return r["positive"], r["rejected"], "validation.json"
    if key in ("code_more", "code_more2", "ops_more"):
        r = read(d + "/validation.json")
        return (
            r.get("positive_passes", r.get("reference_passed")),
            r.get("negative_rejections", r.get("negative_rejected")),
            "validation.json",
        )
    if key in ("ops/lab", "code/lab"):
        r = read(d + "/results.json")
        return (
            r.get("reference_functional_passes", r.get("reference_passes")),
            r["negatives_rejected"],
            "results.json",
        )
    if key == "code/lab/python_projects":
        r = read(d + "/results.json")["result_counts"]
        return r["pass"], r["reject"] + r["immutable_file_changed"], "results.json"
    if key in ("office/lab", "work/lab", "creative_lab"):
        s = read(d + "/selftest.json")["summary"]
        if key == "office/lab":
            return s["references_accepted"], s["negatives_rejected"], "selftest.json"
        return (
            s["reference_as_expected"],
            s["stale_as_expected"] + s["collateral_as_expected"],
            "selftest.json",
        )
    if key == "office_more":
        s = read(d + "/validation.json")["summary"]
        return s["positive"], s["negative"], "validation.json"
    if key == "office_more2":
        s = read(d + "/validation.json")["summary"]["controls"]
        return (
            s["reference_accepted"],
            sum(
                s[t]
                for t in [
                    "negative_rejected",
                    "early_rejected",
                    "empty_rejected",
                    "extra_file_rejected",
                    "input_mutation_rejected",
                ]
            ),
            "validation.json",
        )
    raise KeyError(key)


def audit():
    labs = read("catalog/labs.json")
    items = {s["id"]: s for s in it("cases/seeds.jsonl")}
    if set(labs) != set(items):
        raise ValueError("unbound parents")
    summary = {}
    scopes = collections.defaultdict(list)
    for k, v in labs.items():
        scopes[v["root"][8:]].append(k)
    for key, names in sorted(scopes.items()):
        positive, negative, report = proof_counts(key)
        source = "domains/" + key
        if key in ("pa/lab", "biz/lab", "pa_more", "biz_more"):
            source_ids = {r["seed_id"] for r in read(source + "/tasks.json")}
        elif key in ("office/lab", "work/lab", "creative_lab", "office_more", "office_more2"):
            source_ids = {r["id"] for r in it(source + "/selected.jsonl")}
        elif key in ("ops/lab", "code/lab", "code/lab/python_projects"):
            source_ids = set(read(source + "/episodes.json"))
        elif key == "legacy_lab":
            source_ids = {t["id"].split(".")[0] for t in it(source + "/interactions.jsonl")}
        else:
            source_ids = set(read(source + "/bindings.json"))
        if set(names) != source_ids or positive < len(names) or negative < len(names):
            raise ValueError("lab completeness " + key)
        summary[key] = dict(
            name=labs[names[0]]["module"],
            seeds=len(names),
            reference=positive,
            refused=negative,
            report=source + "/" + report,
            scope=labs[names[0]]["scope"] if key != "office_more2" else "改口后追加，逐题保留人审范围",
        )
    toc = collections.defaultdict(list)
    for s in items.values():
        toc[s["domain"]].append(s)
    with (ROOT / "catalog/执行与验收矩阵.csv").open("w", encoding="utf-8-sig", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(
            "编号 主线 工作组 任务域 题型 人声 分区 验收环境 场景支持 独立核验与局限 输入与说明 音频示例命令 实验命令示例 来源".split()
        )
        for i, r in items.items():
            lab = labs[i]
            q = lab["commands"]
            cw.writerow(
                [
                    i,
                    track(r),
                    subdivision(r),
                    r["domain"],
                    r["family"],
                    ["晓晓", "云希"][default_voice(i)],
                    split(r),
                    lab["module"],
                    lab["scope"],
                    lab["note"],
                    lab["entry"],
                    q["audio"],
                    "\n".join(q["workspace"]),
                    " ".join(r["source"]),
                ]
            )
    with (ROOT / "catalog/领域覆盖.csv").open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            "主线 工作组 领域 母题数 题型名称数 题目组数 开发 回归 挑战 晓晓 云希 实验室".split()
        )
        for domain, rows in toc.items():
            split_count = collections.Counter(split(r) for r in rows)
            y = sum(default_voice(r["id"]) for r in rows)
            out.writerow(
                [
                    track(rows[0]),
                    subdivision(rows[0]),
                    domain,
                    len(rows),
                    len(set(r["family"] for r in rows)),
                    len(set(safe_group(r) for r in rows)),
                    *[split_count[k] for k in ["dev", "regression", "challenge"]],
                    len(rows) - y,
                    y,
                    "、".join(sorted({labs[r["id"]]["module"] for r in rows})),
                ]
            )
    result = dict(
        scope="Distinct authored parents and preconstructed outcome checks. These counts measure coverage, never a product pass rate.",
        bound=len(labs),
        labs=len(summary),
        reference_controls=sum(t["reference"] for t in summary.values()),
        refusal_checks=sum(t["refused"] for t in summary.values()),
        by_lab=summary,
    )
    write("results/lab-matrix.json", result)
    return result


if __name__ == "__main__":
    print({k: v for k, v in audit().items() if k != "by_lab"})
