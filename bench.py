#!/usr/bin/env python3
"""Offline authoring, inspection, replay and scoring for StarDiveBench. No paid or live OS actions."""

import argparse
import copy
import json
import random
import re
import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parent / "src"))
import collections

from judge import blank, score
from library import (
    MODES,
    PROFILES,
    ROOT,
    enc,
    expected,
    find,
    h,
    it,
    jl,
    public,
    read,
    split,
    stimulus_pin,
    subdivision,
    track,
    view,
    voice_profile,
)
from media import asset, bytes_for
from speakers import KEYS, assign, default_voice


def display(x):
    print(json.dumps(x, ensure_ascii=False, indent=2))


def build_step(step, folder, i):
    t = step.copy()
    if "wav" in t:
        data, ext, cooked = bytes_for(t)
        name = ("input-%02d" % (i + 1)) + ext
        (folder / name).write_bytes(data)
        t.pop("wav")
        t["audio"] = name
        t["format"] = ext[1:]
        t["sha256"] = h(data)
        if cooked and t.pop("pause_ms", 0):
            t.pop("pause_fraction")
            t["silence_baked_in"] = True
    return t


def physical(t):
    for r in t["steps"]:
        if "wav" not in r:
            continue
        f, meta = asset(r["wav"])
        logical = r.pop("wav")
        # The derived English recording is private to the local cache, outside ROOT.
        # Use the route exposed by tools/serve.py, not a fictitious checkout filename.
        audio_ref = (
            "upstream/StarDive-public-inputs/speech/" + f.name
            if logical.startswith("original-speech/")
            else meta["file"]
        )
        r.update(audio=audio_ref, format=f.suffix[1:], sha256=meta["sha256"])
    return t


def selected(case, voice="balanced"):
    a = view(case)
    if voice != "balanced":
        assign(a["steps"], case, voice)
    return a


def unpack(case, folder, voice="balanced"):
    t = selected(case, voice)
    folder = P(folder)
    for q in t["steps"]:
        if "wav" in q:
            asset(q["wav"])
    folder.mkdir(exist_ok=False, parents=True)
    t["steps"] = [build_step(m, folder, i) for i, m in enumerate(t["steps"])]
    (folder / "scenario.json").write_text(
        json.dumps(t, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return dict(
        id=t["id"],
        files=[m.get("audio") for m in t["steps"] if m.get("audio")],
        scenario="scenario.json",
        gold_included=False,
    )


def feed(case, auto, pcm, voice="balanced"):
    # The controller supplies only the next trigger; it never gets to see a rubric as a prompt.
    import base64

    a = selected(case, voice)
    print(enc({"event": "init", "case": a["id"], "observation": a.get("initial", "")}), flush=True)
    for i, r in enumerate(a["steps"]):
        if not auto and i:
            print(enc({"event": "await_driver", "trigger": r["at"]}), file=sys.stderr, flush=True)
            if sys.stdin.readline().strip() != r["at"]:
                raise ValueError("未收到与本步对应的环境触发信号")
        row = copy.deepcopy(r)
        if "wav" in row and pcm:
            b, ext, cooked = bytes_for(row)
            row["format"] = ext[1:]
            row["sha256"] = h(b)
            row["audio_base64"] = base64.b64encode(b).decode("ascii")
            row.pop("wav")
            if cooked:
                row.pop("pause_ms", None)
                row.pop("pause_fraction", None)
                row["silence_baked_in"] = True
        if "wav" in row:
            physical({"steps": [row]})
        print(enc({"event": "deliver", "turn": i + 1, **row}), flush=True)
    print(enc({"event": "end"}))


def plan(rows, n, seed):
    # Prefer unrepresented task domains and alternate speakers whenever both are available.
    rng = random.Random(seed)
    pools = collections.defaultdict(list)
    used = collections.Counter()
    for r in sorted(rows, key=lambda x: x["id"]):
        pools[r["domain"], default_voice(r["id"])].append(r["id"])
    for group in pools.values():
        rng.shuffle(group)
    chosen = []
    start = seed % 2
    while len(chosen) < n and pools:
        voice = (start + len(chosen)) % 2
        options = [k for k in pools if k[1] == voice] or list(pools)
        min_count = min(used[k[0]] for k in options)
        d, k = rng.choice([a for a in options if used[a[0]] == min_count])
        chosen.append(pools[d, k].pop())
        used[d] += 1
        if not pools[d, k]:
            del pools[d, k]
    return chosen


def get_gold(cases):
    by_id = {}
    for i in cases:
        if "." not in i or i in by_id:
            raise ValueError("需指定不重复的完整试题编号 " + i)
        a, b = i.split(".", 1)
        if a not in seeds:
            raise ValueError("来源题使用原验收器或对应领域实验室")
        if b not in MODES:
            raise ValueError("原始子情境请使用四方向实验室")
        by_id[i] = expected(seeds[a], b)
    return list(by_id.values())


def observer_plan(golds, profile, *, catalog_only=False):
    if not golds:
        raise ValueError("空题单")
    cache = {}
    pins = {}
    records = []
    for g in golds:
        key = g["id"]
        mode = key.rsplit(".", 1)[1]
        pin = stimulus_pin(seeds[g["seed"]], mode, profile, catalog_only=catalog_only, cache=cache)
        pins[key] = pin
        records.append(dict(case=key, rubric=h(enc(g)), **pin))
    digest = h(enc(sorted(records, key=lambda r: r["case"])))
    return [dict(r, plan_hash=digest) for r in records], pins


def score_plan(assignment, traces=None):
    if not assignment or not all(isinstance(row, dict) for row in assignment):
        raise ValueError("题单为空或格式错误")
    profile = assignment[0].get("stimulus_profile")
    if profile not in PROFILES:
        raise ValueError("题单未锁定语音，请重新运行 plan")
    golds = get_gold([x["case"] for x in assignment])
    expected_rows, pins = observer_plan(golds, profile, catalog_only=True)
    if assignment != expected_rows:
        raise ValueError("题单范围、判据或语音摘要已变化")
    path = P(traces).resolve() if traces else None
    if path and path.name == "observer-template.jsonl":
        raise ValueError("不可把空白模板当作评测轨迹")
    return score(golds, it(path, strict=True) if path else [], path.parent if path else ROOT, pins=pins)


def main():
    parser = argparse.ArgumentParser(
        description="StarDiveBench — 只做本地出题和计分，不提交真实业务或驱动设备。"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stats")
    q = sub.add_parser("list")
    q.add_argument("query", nargs="?", default="")
    q.add_argument("--limit", default=24, type=int)
    q.add_argument("--track")
    q = sub.add_parser("external")
    q.add_argument("suite", nargs="?")
    q.add_argument("--native", default="")
    q.add_argument("--limit", type=int, default=12)
    q.add_argument("--ready", action="store_true")
    q = sub.add_parser("show")
    q.add_argument("case")
    q.add_argument("--speaker", choices=["balanced", "xiaoxiao", "yunxi"], default="balanced")
    q = sub.add_parser("rubric")
    q.add_argument("case")
    q = sub.add_parser("pack")
    q.add_argument("case")
    q.add_argument("--speaker", choices=["balanced", "xiaoxiao", "yunxi"], default="balanced")
    q.add_argument("out")
    q = sub.add_parser("feed")
    q.add_argument("case")
    q.add_argument("--speaker", choices=["balanced", "xiaoxiao", "yunxi"], default="balanced")
    q.add_argument("--auto", action="store_true")
    q.add_argument("--inline-audio", action="store_true")
    q = sub.add_parser("plan")
    q.add_argument("out")
    q.add_argument("--cases", nargs="+")
    q.add_argument("--track")
    q.add_argument("--section")
    q.add_argument("--domain")
    q.add_argument("--all", action="store_true")
    q.add_argument("--n", type=int, default=24)
    q.add_argument("--split", choices=["dev", "regression", "challenge"])
    q.add_argument("--seed", type=int, default=261226)
    q.add_argument(
        "--modes",
        nargs="+",
        choices=list(MODES),
        default=["control", "correction", "stop", "distractor"],
    )
    q = sub.add_parser("score")
    q.add_argument("plan")
    q.add_argument("traces", nargs="?")
    q.add_argument("--report")
    q = sub.add_parser("check")
    q.add_argument("--media", action="store_true")
    q.add_argument("--upstream", action="store_true")
    q = sub.add_parser("lint")
    q.add_argument("file")
    q = sub.add_parser("lab")
    q.add_argument("seed", nargs="?")
    q = sub.add_parser("selftest")
    sub.add_parser("demo", help="零依赖运行一轮带反例的端到端样例")
    q = sub.add_parser("batch", help="为可自动验收的 PA/BZ 资料快照生成盲输入")
    q.add_argument("out")
    q.add_argument("--speaker", choices=["balanced", "xiaoxiao", "yunxi"], default="balanced")
    q.add_argument("--ids", nargs="+", default=[])
    q.add_argument("--channel", choices=["transcript", "audio"], default="transcript")
    q.add_argument(
        "--modes",
        nargs="+",
        choices=["initial", "change", "append", "both"],
        default=["initial", "change", "append", "both"],
    )
    q = sub.add_parser("grade", help="从业务资料和提交结果独立判分")
    q.add_argument("directory")
    q.add_argument("predictions")
    q.add_argument("--report")
    q = sub.add_parser("spoken-list", help="列出复杂口语场景评测题（插入语/改口/抢答/未闭合/同音/旁人）")
    q.add_argument("--split", choices=["all", "dev", "test"], default="all")
    q.add_argument("--category", default="all")
    q = sub.add_parser("spoken-pack", help="为复杂口语场景生成盲测 public/requests.jsonl")
    q.add_argument("out")
    q.add_argument("--split", choices=["all", "dev", "test"], default="all")
    q.add_argument("--category", default="all")
    q = sub.add_parser("spoken-grade", help="对外部 Agent 提交的复杂口语预测 JSONL 进行 5 维工程判分")
    q.add_argument("directory")
    q.add_argument("predictions")
    q.add_argument("--report")
    sub.add_parser("spoken-selftest", help="校验复杂口语基准的 Oracle、反例与零 C4 元数据泄露门禁")
    args = parser.parse_args()
    if args.cmd in ["spoken-list", "spoken-pack", "spoken-grade", "spoken-selftest"]:
        import spoken_bench

        if args.cmd == "spoken-list":
            rows = spoken_bench.load_cases(split=args.split, category=args.category)
            for r in rows:
                first_txt = " | ".join(c["text"] for c in r["chunks"])
                print(r["id"], r["split"], r["category"], r["scene"]["app"], first_txt, sep="\t")
            print("匹配", len(rows), file=sys.stderr)
            return
        if args.cmd == "spoken-pack":
            return display(spoken_bench.pack(args.out, split=args.split, category=args.category))
        if args.cmd == "spoken-grade":
            res = spoken_bench.grade_pack(args.directory, args.predictions)
            if args.report:
                with P(args.report).open("x", encoding="utf-8") as f:
                    json.dump(res, f, indent=2, ensure_ascii=False, allow_nan=False)
            res.pop("rows")
            return display(res)
        return display(spoken_bench.selftest())
    if args.cmd in ["demo", "batch", "grade"]:
        import batch

        if args.cmd == "demo":
            return display(batch.demo())
        if args.cmd == "batch":
            if len(set(args.modes)) != len(args.modes):
                raise ValueError("重复模式")
            return display(
                batch.create(args.out, args.ids, args.modes, args.channel, speaker=args.speaker)
            )
        data = batch.mark(args.directory, args.predictions)
        if args.report:
            with P(args.report).open("x", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        data.pop("rows")
        return display(data)
    if args.cmd == "stats":
        return display(read("catalog/summary.json"))
    if args.cmd == "show":
        return display(physical(selected(args.case, args.speaker)))
    if args.cmd == "pack":
        return display(unpack(args.case, args.out, args.speaker))
    if args.cmd == "feed":
        return feed(args.case, args.auto, args.inline_audio, args.speaker)
    if args.cmd == "lab":
        a = read("catalog/labs.json")
        if args.seed:
            info = a.get(args.seed.split(".")[0])
            if not info:
                raise ValueError("此题有交互脚本与人工判据，暂无独立环境适配器。")
            from lab_registry import recipe

            return display(dict(info, commands=recipe(args.seed.split(".")[0], info)))
        return display(
            {
                k: sum(v["module"] == k for v in a.values())
                for k in sorted(set(v["module"] for v in a.values()))
            }
        )
    if args.cmd == "check":
        sys.path.insert(0, str(ROOT / "tools"))
        import verify_bundle

        return display(verify_bundle.check(args.media, args.upstream))
    if args.cmd == "selftest":
        from judge import controls

        return display(controls(it("cases/episodes-gold.jsonl")))
    if args.cmd == "lint":
        sys.path.insert(0, str(ROOT / "tools"))
        from build import check

        incoming = list(it(P(args.file).resolve()))
        check(list(seeds.values()) + incoming, {r["id"]: r for r in it("sources/registry.jsonl")})
        for s in incoming:
            for k in MODES:
                public(s, k)
                expected(s, k)
        return display(
            dict(added_if_compiled=len(incoming), scripts=len(incoming) * len(MODES), writes=0)
        )
    if args.cmd == "external":
        db = read("catalog/suites.json")["suites"]
        if not args.suite:
            for k, r in db.items():
                print(k, r["name"], r["rows"], r["input_rows"], sep="\t")
        else:
            if args.suite not in db:
                raise ValueError("unknown suite")
            n = 0
            for r in it("catalog/upstream.jsonl"):
                if (
                    r["suite"] != args.suite
                    or args.native.casefold() not in r["native"].casefold()
                    or args.ready
                    and not r.get("input_sha256")
                ):
                    continue
                if n < args.limit:
                    print(
                        r["id"],
                        r["group"],
                        r["native"],
                        r["unit"],
                        "可绑定" if r.get("input_sha256") else "需实例化",
                        sep="\t",
                    )
                n += 1
            print("匹配", n, file=sys.stderr)
        return
    if args.cmd == "list":
        n = 0
        for r in seeds.values():
            if args.track and args.track != track(r) or args.query.casefold() not in enc(r).casefold():
                continue
            if n < args.limit:
                print(r["id"], r["domain"], r["family"], r["prompt"], sep="\t")
            n += 1
        print("匹配", n, file=sys.stderr)
    elif args.cmd == "rubric":
        if re.match(r"^[A-D]\d{2}\.[1-4]$", args.case):
            return display(find("cases/legacy-interactions.jsonl", args.case))
        return display(get_gold([args.case])[0])
    elif args.cmd == "plan":
        if args.cases:
            case_ids = args.cases
        else:
            rows = [
                r
                for r in seeds.values()
                if (not args.track or track(r) == args.track)
                and (not args.domain or args.domain == r["domain"])
                and (not args.section or subdivision(r) == args.section)
                and (not args.split or split(r) == args.split)
            ]
            if not rows or args.n < 1:
                raise ValueError("没有匹配的任务")
            cids = plan(rows, len(rows) if args.all else args.n, args.seed)
            case_ids = [c + "." + k for c in cids for k in args.modes]
        golds = get_gold(case_ids)
        profile = voice_profile()
        assignment, pins = observer_plan(golds, profile)
        dest = P(args.out)
        dest.mkdir(parents=True, exist_ok=False)
        jl(dest.resolve() / "plan.jsonl", assignment)
        jl(dest.resolve() / "observer-template.jsonl", (blank(g, pins[g["id"]]) for g in golds))
        roles = collections.Counter(KEYS[default_voice(k)] for k in set(g["seed"] for g in golds))
        return display(
            dict(
                primary_voice_counts=roles,
                assigned=len(golds),
                seeds=len(set(g["seed"] for g in golds)),
                stimulus_profile=profile,
                plan_hash=assignment[0]["plan_hash"],
                plan=str(dest / "plan.jsonl"),
                observer_only=str(dest / "observer-template.jsonl"),
            )
        )
    elif args.cmd == "score":
        result = score_plan(list(it(P(args.plan).resolve(), strict=True)), args.traces)
        if args.report:
            with P(args.report).open("x", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False, allow_nan=False)
        result.pop("rows")
        display(result)


seeds = {r["id"]: r for r in it("cases/seeds.jsonl")}
if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print("无法完成，" + str(error), file=sys.stderr)
        sys.exit(2)
