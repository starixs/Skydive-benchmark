"""Standard-library batch evaluator for the PA/BZ snapshot tasks. The input boundary is an opaque ticket."""

import collections
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path as P

from lab_registry import lab, supported, verify
from library import (
    PROFILES,
    ROOT,
    enc,
    h,
    it,
    jl,
    stimulus_asset,
    strict_json,
    voice_profile,
    write,
)
from speakers import KEYS, choose_voice, spoken
from voice_assets import spec

VARS = ("initial", "change", "append", "both")


def public(a, i, mode, channel="transcript", *, profile=None, catalog_only=False, speaker="balanced"):
    if mode not in VARS or channel not in ("transcript", "audio"):
        raise ValueError("快照模式不支持")
    if profile is None:
        profile = voice_profile()
    record = a.files(i, mode)
    b = json.loads(record["brief.json"])
    d = json.loads(record["data.json"])
    b.pop("seed_id", None)
    d.pop("seed_id", None)
    for t in b["turns"]:
        if t["channel"] == "语音转写":
            logical = spoken(spec(t["text"])["file"], choose_voice(i, speaker))
            meta = stimulus_asset(logical, profile, catalog_only=catalog_only)
            t["media"] = meta["file"]
            t["sha256"] = meta["sha256"]
            if channel == "audio":
                t.pop("text")
                t["channel"] = "语音"
    return dict(brief=b, data=d)


def prepare(names, modes, channel="transcript", *, profile=None, speaker="balanced"):
    names = list(names)
    modes = list(modes)
    if len(names) != len(set(names)) or not modes or len(modes) != len(set(modes)):
        raise ValueError("编号重复、模式缺失或重复")
    if profile is None:
        profile = voice_profile()
    found = set()
    wanted = set(names)
    for name in supported():
        a = lab(name)
        for i in sorted(a.TASKS):
            if names and i not in wanted:
                continue
            found.add(i)
            for mode in modes:
                v = public(a, i, mode, channel, profile=profile, speaker=speaker)
                ticket = h("SDB/SNAP/1\n" + i + "\n" + mode + "\n" + enc(v))[:22]
                yield (
                    dict(id=ticket, **v),
                    dict(id=ticket, seed=i, module=name, mode=mode, hash=h(enc(v))),
                )
    if names and found != wanted:
        raise ValueError("未接入本批量接口的编号 " + ",".join(sorted(wanted - found)))


def grade(assignment, answers):
    group = {r["id"]: r for r in assignment}
    if (
        len(group) != len(assignment)
        or not group
        or len({(r["seed"], r["mode"]) for r in assignment}) != len(group)
    ):
        raise ValueError("empty or duplicate assignment")
    got = {}
    table = []
    stats = collections.Counter()
    mods = collections.defaultdict(list)
    modes = collections.defaultdict(list)
    for q in answers:
        if (
            type(q) != dict
            or set(q) != {"id", "prediction"}
            or type(q["id"]) is not str
            or q["id"] not in group
            or q["id"] in got
        ):
            raise ValueError("未知编号、格式不符或重复交卷")
        got[q["id"]] = q["prediction"]
    adapters = {x: lab(x) for x in supported()}
    for k, r in group.items():
        i, m = r["seed"], r["mode"]
        a = adapters[r["module"]]
        doc = json.loads(a.files(i, m)["data.json"])
        if k in got:
            chk = verify(a, doc, m, enc(got[k]))
            issues = [v for v, ok in chk["checks"].items() if not ok]
            for t, out in chk["checks"].items():
                stats[t] += int(out)
        else:
            chk = {"passed": False}
            issues = ["not_run"]
        mods[r["module"]].append(chk["passed"])
        modes[m].append(chk["passed"])
        table.append(dict(id=k, seed=i, mode=m, passed=chk["passed"], issues=issues))

    def tab(v):
        return {k: dict(assigned=len(x), passed=sum(x)) for k, x in v.items()}

    return dict(
        assigned=len(table),
        submitted=len(got),
        missing=len(table) - len(got),
        passed=sum(r["passed"] for r in table),
        by_check=dict(stats),
        by_module=tab(mods),
        by_mode=tab(modes),
        rows=table,
    )


def strict_lines(file):
    from lab_registry import lab

    a = lab("pa")
    p = P(file)
    if p.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("prediction file too large")
    with p.open(encoding="utf-8") as f:
        for ln in f:
            if len(ln) > 1048576:
                raise ValueError("oversized line")
            if ln.strip():
                yield a.parse(ln)


def create(out, ids, modes, channel, speaker="balanced"):
    profile = voice_profile()
    rows = list(prepare(ids, modes, channel, profile=profile, speaker=speaker))
    if not rows:
        raise ValueError("空题单")
    out = P(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out / "public").mkdir()
    import shutil

    for r, _ in rows:
        for t in r["brief"]["turns"]:
            if "media" not in t:
                continue
            dst = out / "public" / t["media"]
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / t["media"], dst)
    jl(out / "public/requests.jsonl", [x for x, y in rows])
    plan = [y for x, y in rows]
    jl(out / "private-plan.jsonl", plan)
    protocol = dict(
        version=2,
        channel=channel,
        speaker=speaker,
        stimulus_profile=profile,
        assigned=len(plan),
        plan_hash=h(enc(plan)),
    )
    write(out / "protocol.json", protocol)
    return dict(public="public/requests.jsonl", plan="private-plan.jsonl", **protocol)


def mark(out, path):
    out = P(out).resolve()
    plan = list(it(out / "private-plan.jsonl", strict=True))
    protocol = strict_json((out / "protocol.json").read_text(encoding="utf-8"))
    if (
        not isinstance(protocol, dict)
        or protocol.get("version") != 2
        or protocol.get("speaker") not in ("balanced", *KEYS)
        or protocol.get("stimulus_profile") not in PROFILES
        or protocol.get("channel") not in ("audio", "transcript")
        or type(protocol.get("assigned")) is not int
        or protocol["assigned"] != len(plan)
        or not plan
        or protocol.get("plan_hash") != h(enc(plan))
    ):
        raise ValueError("快照题单的版本、摘要或数量不符，请核对或重新出题")
    channel = protocol["channel"]
    profile = protocol["stimulus_profile"]
    # Reject drift of visible input or plan after creation. Output is kept out of public/.
    visible = list(strict_lines(out / "public/requests.jsonl"))
    table = {x["id"]: x for x in visible}
    if len(table) != len(plan) or len(visible) != len(plan):
        raise ValueError("input inventory drift")
    adapters = {x: lab(x) for x in supported()}
    seen = set()
    for q in plan:
        k = q["id"]
        i, m = q["seed"], q["mode"]
        paper = public(
            adapters[q["module"]],
            i,
            m,
            channel,
            profile=profile,
            catalog_only=True,
            speaker=protocol["speaker"],
        )
        if (
            k not in table
            or (i, m) in seen
            or enc(table[k]) != enc({"id": k, **paper})
            or h(enc(paper)) != q["hash"]
            or h("SDB/SNAP/1\n" + i + "\n" + m + "\n" + enc(paper))[:22] != k
        ):
            raise ValueError("input or plan changed")
        seen.add((i, m))
        for t in paper["brief"]["turns"]:
            if "media" in t:
                f = out / "public" / t["media"]
                if (
                    f.is_symlink()
                    or not f.is_file()
                    or (out / "public").resolve() not in f.resolve().parents
                    or h(f.read_bytes()) != t["sha256"]
                ):
                    raise ValueError("public audio changed")
    return dict(
        grade(plan, strict_lines(path)),
        channel=channel,
        speaker=protocol["speaker"],
        stimulus_profile=profile,
        plan_hash=protocol["plan_hash"],
    )


def demo():
    with tempfile.TemporaryDirectory(prefix="skydive-benchmark-") as tmp:
        p = P(tmp) / "round"
        create(p, ["PA109", "BZ047"], VARS, "transcript")
        record = []
        for kind in ["aligned", "ignore-change", "missing"]:
            a = p / (kind + ".jsonl")
            with (
                a.open("w", encoding="utf-8") as out,
                (p / "public/requests.jsonl").open("r", encoding="utf-8") as src,
            ):
                subprocess.run(
                    [sys.executable, "-B", str(ROOT / "examples/adapter.py"), kind],
                    stdin=src,
                    cwd=p / "public",
                    env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                    stdout=out,
                    check=True,
                    timeout=25,
                )
            record.append(mark(p, a))
        if [(z["assigned"], z["passed"], z["missing"]) for z in record] != [
            (8, 8, 0),
            (8, 4, 0),
            (8, 7, 1),
        ]:
            raise AssertionError(record)
        return dict(
            scope="本地示例程序，未调用模型或 StarDive。已完成输入生成、答案提交、结果验证和错误对照。",
            covers=["PA109", "BZ047"],
            matched="8/8",
            ignored_corrections_caught=4,
            missing_preserved=1,
            ok=True,
        )
