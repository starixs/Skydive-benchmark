"""Deterministic compilation of the independent StarDive tasks, upstream overlays and isolated gold."""

import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
import collections
import csv
import re
import unicodedata

from library import (
    CYBO,
    MODES,
    ROOT,
    UI_RULES,
    enc,
    expected,
    it,
    jl,
    native,
    proof_chain,
    public,
    read,
    safe_group,
    split,
    subdivision,
    track,
    write,
)
from speakers import NAMES, default_voice

SEEDS = "cases/seeds.jsonl"
KEYS = "id family domain source setup prompt target change alternate append extra protect verify edge guard".split()
SAME = {
    "BZ13": "OF04",
    "OP17": "OF03",
    "BZ24": "OF03",
    "OP18": "OF02",
    "OP19": "OF06",
    "OP20": "OF07",
    "OP23": "OF05",
    "BZ25": "PA04",
    "BZ16": "WK17",
    "OF09": "OS01",
}
SCENES = {"usage": "UE", "messages": "text"}


def name(s):
    if s["id"].startswith("OF"):
        n = int(s["id"][2:])
        for cutoff, label in [
            (6, "跨应用与沟通"),
            (18, "业务与服务"),
            (26, "文档与排版"),
            (34, "专业文件交付"),
            (52, "工作簿与报表"),
            (74, "演示文稿"),
            (104, "视频剪辑与交付"),
            (116, "图形设计"),
            (118, "音频制作"),
            (120, "跨媒介交付"),
        ]:
            if n <= cutoff:
                return label
    return s["domain"]


def source_kinds(x):
    return x["kind"] in {"外部评测", "评测基座", "仿真与评测"}


def check(rows, db):
    seen = set()
    prompts = set()
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError("仅接受逐行 JSON 对象")
        label = str(r.get("id", "?"))
        if not all(isinstance(r.get(k), str) and r[k].strip() for k in KEYS if k != "source"):
            raise ValueError("缺少必要字段 " + label)
        if (
            not isinstance(r.get("source"), list)
            or not r["source"]
            or not all(type(t) is str and t in db for t in r["source"])
        ):
            raise ValueError("来源无效 " + label)
        if len(set(r["source"])) != len(r["source"]) or r["target"].strip() == r["alternate"].strip():
            raise ValueError("来源重复或改口目标未变 " + label)
        if ("append_base" in r) != ("extra_base" in r):
            raise ValueError("初始口径追加需成对出现 " + label)
        for optional in ["append_base", "extra_base", "track", "section", "split_group"]:
            if optional in r and (not isinstance(r[optional], str) or not r[optional].strip()):
                raise ValueError("可选字段无效 " + optional + " " + label)
        if max(len(r[x]) for x in ("prompt", "change", "append")) > 180:
            raise ValueError("语句超长 " + label)
        if r["change"] == r["prompt"]:
            raise ValueError("修改要求须与首句不同 " + label)
        if not re.match(r"^[A-Z]{1,6}[0-9]{2,6}$", r["id"]) or r["id"] in seen:
            raise ValueError("重复或不合规编号 " + r["id"])
        sig = unicodedata.normalize("NFKC", r["prompt"]).strip()
        if sig in prompts:
            raise ValueError("重复首句 " + r["id"])
        seen.add(r["id"])
        prompts.add(sig)


def metadata(rows, db):
    used = collections.defaultdict(list)
    for s in rows:
        for key in s["source"]:
            used[key].append(s["id"])
    for k, v in db.items():
        v["canonical"] = SAME.get(k, k)
        v["seeds"] = used[k]
    upstream = read("catalog/suites.json")
    for k, x in upstream["suites"].items():
        v = db[x["ref"]]
        v.setdefault("catalogs", []).append(k)
    jl("catalog/sources.jsonl", db.values())
    tree = collections.defaultdict(lambda: collections.defaultdict(list))
    for s in rows:
        tree[track(s)][s["domain"]].append(s["id"])
    write("catalog/taxonomy.json", tree)
    write(
        "catalog/protocol.json",
        dict(
            surface=UI_RULES,
            modes=[
                dict(
                    key=k,
                    title=v[0],
                    rule=v[1],
                    goal=v[2],
                    aligned_type=k if k in CYBO else None,
                    require=proof_chain(k),
                )
                for k, v in MODES.items()
            ],
        ),
    )

    def counter(field):
        return dict(collections.Counter(field(r) for r in rows))

    la = ROOT / "cases/legacy-interactions.jsonl"
    counts = dict(
        version="1.0",
        seeds=len(rows),
        tracks=counter(track),
        domains=counter(lambda r: r["domain"]),
        domain_count=len(set(r["domain"] for r in rows)),
        families=len(set(s["family"] for s in rows)),
        partition_groups=len(set(safe_group(s) for s in rows)),
        by_section=counter(subdivision),
        office_domains=len(set(r["domain"] for r in rows if track(r) == "办公与创作")),
        office_seeds=sum(track(s) == "办公与创作" for s in rows),
        splits=counter(split),
        modes=len(MODES),
        episodes=len(rows) * len(MODES),
        archive_scenarios=sum(1 for _ in it(la)) if la.is_file() else 0,
        source_cards=len(db),
        source_kinds=dict(collections.Counter(x["kind"] for x in db.values())),
        canonical_benchmark_and_sim_sources=len(
            set(v["canonical"] for v in db.values() if source_kinds(v))
        ),
        source_cards_mapped=sum(bool(v["seeds"] or v.get("catalogs")) for v in db.values()),
        upstream=upstream["stats"],
        osworld_tasks=upstream["suites"]["os"]["rows"],
        osworld_scripts=upstream["suites"]["os"]["rows"] * len(CYBO),
    )
    write("catalog/summary.json", counts)
    return counts


def export(rows, db):
    with (ROOT / "catalog/中文任务总表.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "编号 大类 工作组 任务域 题型 公开参考ID 场景设置 语音初始委托 原目标 语音纠正 纠正后目标 改口后文字补充 改口后附加交付 受保护内容 验收方法 例外条件 例外判据 分组 初始口径文字追加 初始口径追加验收 方案分组 主讲人".split()
        )
        for s in rows:
            w.writerow(
                [s["id"], track(s), subdivision(s), s["domain"], s["family"], " ".join(s["source"])]
                + [s[z] for z in KEYS[4:]]
                + [
                    split(s),
                    s.get("append_base", s["append"]),
                    s.get("extra_base", s["extra"]),
                    s.get("split_group", s["family"]),
                    ["晓晓", "云希"][default_voice(s["id"])],
                ]
            )
    with (ROOT / "catalog/来源与接入层级.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "编号 归并编号 类型 名称 链接 任务域 原始结构 示例 证据链接 原评价方法 转换原则 使用边界 关联种子数 有清单".split()
        )
        for k, x in db.items():
            w.writerow(
                [k, x["canonical"]]
                + [
                    x[z]
                    for z in "kind name url track scope sample sample_url scoring adaptation access".split()
                ]
                + [len(x["seeds"]), ",".join(x.get("catalogs", []))]
            )


def build():
    db = {s["id"]: s for s in it("sources/registry.jsonl")}
    rows = list(it(SEEDS))
    check(rows, db)
    d = metadata(rows, db)
    export(rows, db)
    # Episode IDs are local. All variants of one family stay on the same side of a split.
    jl(
        "catalog/splits.jsonl",
        (
            dict(
                id=s["id"],
                family_hash=safe_group(s),
                partition=split(s),
                track=track(s),
                workstream=subdivision(s),
                topic=name(s),
                speaker=NAMES[default_voice(s["id"])],
            )
            for s in rows
        ),
    )
    jl("cases/episodes.jsonl", (public(s, m) for s in rows for m in MODES))
    jl("cases/episodes-gold.jsonl", (expected(s, m) for s in rows for m in MODES))
    osrows = [r for r in it("catalog/upstream.jsonl") if r["suite"] == "os"]
    jl("cases/external/osworld-duplex.jsonl", (native(r, k) for r in osrows for k in CYBO))
    jl(
        "cases/external/osworld-duplex-checks.jsonl",
        (
            dict(
                id=r["id"] + "." + k,
                native=r["native"],
                need_private_slot=r.get("sensitive", False),
                condition=MODES[k][1],
                verification="变更目标单独验收，原检查不得当作改口结果"
                if k in ["stop", "correction", "selfcorr", "undo", "switch"]
                else "原应用判据与本地交互判据均需满足",
                requires=proof_chain(k),
            )
            for r in osrows
            for k in CYBO
        ),
    )
    jl(
        "cases/external/linked-turns.jsonl",
        (native(r) for r in it("catalog/upstream.jsonl") if r.get("input_sha256")),
    )
    print(
        enc(
            {
                k: d[k]
                for k in [
                    "seeds",
                    "episodes",
                    "modes",
                    "archive_scenarios",
                    "domain_count",
                    "office_domains",
                    "office_seeds",
                    "source_cards",
                    "canonical_benchmark_and_sim_sources",
                    "source_cards_mapped",
                ]
            }
        )
    )


if __name__ == "__main__":
    build()
