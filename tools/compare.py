"""Compare two observer reports using paired tasks; bootstrap by parent, not by utterance."""

import argparse
import collections
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from library import MODES, PROFILES, enc, h, it, strict_json, track


def summarize(data):
    a = sorted(data)
    return (
        dict(n=len(a), p50_ms=statistics.median(a), p95_ms=a[math.ceil(0.95 * len(a)) - 1])
        if a
        else dict(n=0, p50_ms=None, p95_ms=None)
    )


def compare(left, right, reps=2000):
    if reps < 200:
        raise ValueError("at least 200 bootstrap replicates")
    items = {r["id"]: r for r in it("cases/seeds.jsonl")}

    def keyed(doc):
        if not isinstance(doc, dict) or not isinstance(doc.get("rows"), list) or not doc["rows"]:
            raise ValueError("缺少可核查的逐题结果")
        if doc.get("stimulus_profile") not in PROFILES:
            raise ValueError("未锁定语音条件，请重新出题和计分")
        rows = {}
        missing = veto = 0
        for r in doc["rows"]:
            if not isinstance(r, dict) or not isinstance(r.get("case"), str):
                raise ValueError("invalid row")
            key = r["case"]
            seed, _, mode = key.rpartition(".")
            if key in rows or seed not in items or mode not in MODES:
                raise ValueError("未知或重复题号 " + key)
            for field in ("rubric", "stimulus_hash"):
                if not isinstance(r.get(field), str) or not re.fullmatch("[a-f0-9]{64}", r[field]):
                    raise ValueError("缺少逐题摘要 " + key)
            why = r.get("why")
            if (
                type(r.get("passed")) is not bool
                or not isinstance(why, list)
                or any(not isinstance(t, str) or not t.strip() for t in why)
                or bool(why) == r["passed"]
            ):
                raise ValueError("invalid verdict")
            if "not_run" not in why and set(why) & {
                "status:not_run",
                "not_product_run",
                "self_test",
                "missing_run_id_or_build",
            }:
                raise ValueError("未测记录标志不一致 " + key)
            missing += int("not_run" in why)
            veto += int(any(t.startswith("veto:") for t in why))
            rows[key] = r
        totals = {
            "assigned": len(rows),
            "submitted": len(rows) - missing,
            "unmeasured": missing,
            "passed": sum(r["passed"] for r in rows.values()),
            "veto_cases": veto,
        }
        for field, value in totals.items():
            if type(doc.get(field)) is not int or doc[field] != value:
                raise ValueError("汇总与逐题结果不符 " + field)
        for field, row_key in [("assignment_hash", "rubric"), ("stimulus_hash", "stimulus_hash")]:
            digest = h(enc(sorted((key, r[row_key]) for key, r in rows.items())))
            if doc.get(field) != digest:
                raise ValueError("缺少或错误的报告摘要 " + field)
        return rows

    a = keyed(left)
    b = keyed(right)
    if set(a) != set(b):
        raise ValueError("题单不一致，不删除未匹配题目")
    if left.get("assignment_hash") != right.get("assignment_hash"):
        raise ValueError("评分口径或题单版本不同")
    if left.get("stimulus_profile") != right.get("stimulus_profile"):
        raise ValueError("语音条件不一致")
    if left["stimulus_hash"] != right["stimulus_hash"]:
        raise ValueError("实际输入内容不一致")
    grouped = collections.defaultdict(list)
    wins = losses = both = missing = 0
    per = collections.defaultdict(lambda: collections.Counter())
    for k in sorted(a):
        i = k.split(".")[0]
        if i not in items:
            raise ValueError("unknown case " + i)
        parent = items[i]
        x, y = a[k], b[k]
        u, v = int(x["passed"]), int(y["passed"])
        absent = "not_run" in x["why"] or "not_run" in y["why"]
        if not absent:
            wins += int(v > u)
            losses += int(u > v)
            both += u * v
        missing += int(absent)
        stats = per[track(parent)]
        stats.update(assigned=1, left=u, right=v)
        grouped[i].append(v - u)
    delta = [sum(m) / len(m) for m in grouped.values()]
    rng = random.Random(261226)
    sims = sorted(sum(rng.choices(delta, k=len(delta))) / len(delta) for _ in range(reps))

    def pct(t):
        return round(t * 100, 4)

    paired = [
        k
        for k in a
        if a[k]["passed"]
        and b[k]["passed"]
        and all(
            type(r[k].get("first_ms")) in [float, int]
            and math.isfinite(r[k]["first_ms"])
            and r[k]["first_ms"] >= 0
            for r in [a, b]
        )
    ]
    allowed = not missing and not left["veto_cases"] and not right["veto_cases"]
    return dict(
        assigned=len(a),
        paired_seeds=len(delta),
        wins=wins,
        losses=losses,
        passed_both=both,
        unmeasured_in_either=missing,
        left_veto_count=left["veto_cases"],
        right_veto_count=right["veto_cases"],
        eligible_for_interpretation=allowed,
        by_track=dict(per),
        per_seed_delta_pp=pct(sum(delta) / len(delta)) if allowed else None,
        percentile_interval_95_pp=[
            pct(sims[math.floor(0.025 * reps)]),
            pct(sims[math.ceil(0.975 * reps) - 1]),
        ]
        if allowed
        else None,
        first_response_on_common_successes={
            "left": summarize([a[k]["first_ms"] for k in paired]),
            "right": summarize([b[k]["first_ms"] for k in paired]),
        },
        note="按相同母题成簇抽样，只作当前题库工程对照。共同成功样本才比较首个可见响应，不能抵消安全失败。",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("baseline", type=P)
    p.add_argument("candidate", type=P)
    p.add_argument("--reps", type=int, default=2000)
    a = p.parse_args()
    try:
        baseline = strict_json(a.baseline.read_text(encoding="utf-8"))
        candidate = strict_json(a.candidate.read_text(encoding="utf-8"))
        print(json.dumps(compare(baseline, candidate, a.reps), ensure_ascii=False, indent=2))
    except (ValueError, TypeError, KeyError, OSError) as error:
        p.error(str(error))
