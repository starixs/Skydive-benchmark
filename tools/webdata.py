"""Create the offline reviewer. Prompts from upstream stay in the separate, local-only cache."""

import collections
import json
import os
import sys
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from build import name

from lab_registry import recipe
from library import (
    CYBO,
    ROOT,
    cue,
    enc,
    find,
    h,
    it,
    legacy_steps,
    phrases,
    read,
    split,
    subdivision,
    track,
    write,
)
from speakers import FOLDERS, NAMES, default_voice
from voice_assets import spec

cache = P(os.environ.get("SD_TEXT_CACHE", ROOT.parent / "upstream" / "StarDive-public-inputs"))


def js(o):
    return (
        enc(o)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def labs():
    m = {}

    def add(module, ids, folder, scope, note, example=None):
        for sid in ids:
            if sid in m:
                raise ValueError("duplicate lab binding " + sid)
            doc = folder + "/README.md"
            link = (
                folder + "/index.html#" + sid
                if (ROOT / folder / "index.html").exists()
                and ('id="' + sid + '"') in (ROOT / folder / "index.html").read_text()
                else doc
            )
            m[sid] = dict(
                module=module,
                root=folder,
                entry=link,
                readme=doc,
                scope=scope,
                note=note,
                example=example or "",
            )

    for n, t in [("pa", "个人与研究"), ("biz", "企业业务")]:
        d = "domains/" + n + "/lab"
        add(
            t,
            [r["seed_id"] for r in read(d + "/tasks.json")],
            d,
            "初始、改口、文字追加、组合",
            "逐轮开放模拟资料，核对证据与拟议写入。",
            d + "/example/sources.html",
        )
    for n, t in [("office", "办公文件"), ("work", "协同流程"), ("creative_lab", "营销与创意")]:
        d = "domains/" + n + ("" if n.endswith("_lab") else "/lab")
        if (ROOT / d / "selected.jsonl").exists():
            add(
                t,
                [r["id"] for r in it(d + "/selected.jsonl")],
                d,
                "实验室指定组合",
                "在原始材料副本上完成，再按文件内容和保护条件验收。",
            )
    for n, t in [("code", "代码与配置"), ("ops", "企业职能")]:
        d = "domains/" + n + "/lab"
        add(
            t,
            list(read(d + "/episodes.json")),
            d,
            "实验室定义的阶段",
            "从工程或数据副本重算状态，检查未经要求的修改。",
            d + "/dashboard_reference.html" if n == "ops" else None,
        )
    d = "domains/code/lab/python_projects"
    add(
        "Python 小工程",
        list(read(d + "/episodes.json")),
        d,
        "初始与改口",
        "只运行自写参考实现和错误对照，外部代码需隔离。",
    )
    d = "domains/robot_lab"
    if (ROOT / d / "bindings.json").exists():
        add(
            "离线机器人仿真",
            list(read(d + "/bindings.json")),
            d,
            "初始、改口、异常",
            "校验逐步环境状态、越界和停止。无硬件执行。",
        )
    d = "domains/legacy_lab"
    if (ROOT / d / "README.md").exists():
        add(
            "四方向原始情境",
            sorted(set(r["id"][:3] for r in it("cases/legacy-interactions.jsonl"))),
            d,
            "每个问题的四个原始情境",
            "四个精确子编号分别验收。通用交互脚本另列。",
        )
    for folder, title, scope, note in [
        (
            "robot_more",
            "机器人专项补充",
            "原始、改口、追加、组合、异常",
            "重演物件关系、设备状态、图路径和时间轴，不连接实机。",
        ),
        ("code_more2", "编程独立实验", "参见分项说明", "用隔离工程和结构化规则复核。"),
        ("ops_more", "企业职能补充", "参见分项说明", "检查状态、业务输入和文件结果。"),
        ("biz_more", "业务协作扩展", "初始、改口、文字追加、组合", "核对来源、变化与最终结果。"),
        ("office_more2", "办公专业交付", "参见分项说明", "核实实际产物与来源。"),
        (
            "interaction_lab",
            "系统与交互",
            "初始、改口、故障",
            "使用事件流、访问范围与状态回读进行独立检查。",
        ),
        (
            "office_more",
            "更多办公实操",
            "参见分项说明",
            "在本地资料副本中复算数据、约束、交付和未授权影响。",
        ),
        ("pa_more", "个人与研究扩展", "参见分项说明", "按来源、时序和个人偏好校验答案与证据。"),
        ("code_more", "更多编程实操", "参见分项说明", "根据小工程、配置与测试结果验收。"),
    ]:
        path = "domains/" + folder
        if not (ROOT / path / "bindings.json").is_file():
            continue
        data = read(path + "/bindings.json")
        if not isinstance(data, dict):
            raise ValueError(folder)
        add(title, list(data), path, scope, note)
        if folder in ("office_more", "office_more2") and all(
            "module" in r and "readme" in r and "entry" in r for r in data.values()
        ):
            for i, r in data.items():
                m[i].update(r)
    for i, v in m.items():
        if (
            v["root"] in ["domains/pa_more", "domains/biz_more"]
            and (ROOT / v["root"] / "archive" / (i + ".html")).is_file()
        ):
            v["example"] = v["root"] + "/archive/" + i + ".html"
        v["commands"] = recipe(i, v)
        if v["entry"] == v["readme"] and (ROOT / v["root"] / "index.html").is_file():
            v["entry"] = v["root"] + "/index.html"
        if v["entry"] == v["readme"] and (ROOT / v["root"] / "guide.html").is_file():
            v["entry"] = v["root"] + "/guide.html"
    write("catalog/labs.json", m)
    return m


def stats_if(file, path=None):
    if not (ROOT / file).exists():
        return None
    v = read(file)
    return v if path is None else v[path]


def summary():
    res = {
        "pairs": stats_if("results/voice-pairs.json"),
        "micro": stats_if("results/voice-tutorial.json", "results"),
        "streams": stats_if("results/stream-checks.json"),
        "route": read("results/routes-test.json")["summary"],
        "state": read("results/state.json")["summary"],
        "runner": {},
        "asr": stats_if("results/voice-summary.json"),
        "stop": stats_if("results/listen-summary.json", "summary"),
        "snapshot": stats_if("results/snapshot-summary.json"),
        "format": stats_if("results/format-summary.json"),
        "verifier": read("results/observer-controls.json"),
    }
    for file in ["legacy-wav", "osworld-wav", "runner"]:
        z = list(it("results/duplex/" + file + ".jsonl"))
        res["runner"][file] = dict(
            n=len(z),
            positive=sum(r["checked"] and not r["negative"] for r in z),
            negative=sum(r["negative"] and not r["checked"] for r in z),
            errors=sum(r["trace_errors"] for r in z),
        )
    trials = list(it("results/duplex/all-types.jsonl"))
    res["runner"]["all-types"] = dict(
        n=len(trials),
        positive=sum(r["passing_state"] and not r["negative"] for r in trials),
        negative=sum(r["negative"] and not r["passing_state"] for r in trials),
        errors=sum(r["errors"] for r in trials),
    )
    return res


def webdata():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    d = ROOT / "templates" / "web"
    db = read("catalog/suites.json")["suites"]
    ss = read("catalog/summary.json")
    ls = labs()
    group = collections.defaultdict(list)
    spoken = {x["id"]: x for x in it("catalog/spoken-splits.jsonl")}
    for r in it("catalog/upstream.jsonl"):
        group[r["suite"]].append(
            [
                r["id"],
                r["native"],
                r["group"],
                r["path"],
                r["selector"],
                r["unit"],
                int("input_sha256" in r),
                r.get("voice", ""),
                cue(r),
                spoken.get(r["id"], {}).get("end", 0),
                default_voice(r["id"]),
            ]
        )
    (out / "suites").mkdir(exist_ok=True)
    for k, entries in group.items():
        (out / "suites" / (k + ".js")).write_text("window.SDS[" + js(k) + "]=" + js(entries) + ";\n")
        f = cache / (k + ".jsonl")
        if f.is_file() and db[k]["input_rows"]:
            if h(f.read_bytes()) != db[k]["cache_hash"]:
                raise ValueError("prompt cache changed " + k)
            payload = {r["id"]: r["text"] for r in it(f)}
            if set(payload) != set(x[0] for x in entries if x[6]):
                raise ValueError("cache mismatch")
            script = cache / (k + ".js")
            expected = "window.SDT[" + js(k) + "]=" + js(payload) + ";\n"
            if script.exists():
                if script.is_symlink() or script.read_text(encoding="utf8") != expected:
                    raise ValueError("prompt viewer cache mismatch " + k)
            else:
                script.write_text(expected, encoding="utf8")
    assets = (
        list(it("catalog/zh-audio.jsonl"))
        + list(it("catalog/zh-yunxi.jsonl"))
        + list(it("catalog/osworld-audio.jsonl"))
    )
    tm = {r["file"]: [r["seconds"], r.get("text", "")] for r in assets}
    words = {}
    refs = {}
    for w in it("cases/episodes.jsonl"):
        s, mode = w["id"].split(".")
        batch = []
        for ev in w["steps"]:
            v = enc(ev)
            if v not in words:
                words[v] = len(words)
            batch.append(words[v])
            if ev.get("wav") and ev["wav"] not in tm:
                raise ValueError(w["id"])
        refs.setdefault(s, {})[mode] = batch
    legacy = {}
    for r in it("cases/legacy-interactions.jsonl"):
        a = find("cases/legacy-examples.jsonl", r["id"], "case_id")
        legacy[r["id"]] = dict(**r, kind=a["kind"], example=a["example"], steps=legacy_steps(r))
    portable = not (ROOT / "media/en-US").is_dir()
    redirect = {}
    peaks = {}
    for i, f in enumerate(["portable-audio", "portable-yunxi"]):
        for r in it("catalog/" + f + ".jsonl"):
            old = "media/" + FOLDERS[i] + "/" + r["clip"] + ".wav"
            if old not in tm or r["speaker"] != NAMES[i]:
                raise ValueError(old)
            tm[old][0] = r["seconds"]
            redirect[old] = r["file"]
            peaks[old] = r["waveform"]
    if len(redirect) != sum("/zh-CN" in x for x in tm):
        raise ValueError("portable coverage")
    if not portable and (out / "peaks.js").is_file():
        old = json.loads((out / "peaks.js").read_text().split("=", 1)[1].strip().rstrip(";"))
        peaks.update({k: v for k, v in old.items() if "/en-US/" in k})
    (out / "peaks.js").write_text("window.SDPEAKS=" + js(peaks) + ";\n")
    ss["labs"] = len(ls)
    ss["labs_by_track"] = dict(
        collections.Counter(track(r) for r in it("cases/seeds.jsonl") if r["id"] in ls)
    )
    ss["speech_first"] = len(spoken)
    write("catalog/summary.json", ss)
    data = dict(
        portable=portable,
        redirect=redirect,
        stats=ss,
        rules=read("catalog/protocol.json"),
        labs=ls,
        rows=[
            dict(
                s,
                track=track(s),
                topic=name(s),
                section=subdivision(s),
                part=split(s),
                voice=default_voice(s["id"]),
            )
            for s in it("cases/seeds.jsonl")
        ],
        sources=list(it("catalog/sources.jsonl")),
        suites=db,
        legacy=legacy,
        turns=refs,
        lex=[json.loads(k) for k in words],
        media=tm,
        numbers=dict(
            zh=sum("/zh-" in k for k in tm),
            en=sum("/en-" in k for k in tm),
            hours=round(sum(a[0] for k, a in tm.items() if "/zh-CN" in k) / 3600, 2),
        ),
        scored=summary(),
        spoken=len(spoken),
        voices=read("results/portable-check.json"),
        goal_checks={
            x["id"]: x["check"]
            for x in it("cases/episodes-gold.jsonl")
            if x["objective"] in ["stopped", "revoked", "restored", "switched", "exception"]
        },
        cues={k: spec(v)["file"] for k, v in phrases.items()},
        cybo=CYBO,
    )
    (out / "bank.js").write_text("window.SD=" + js(data) + ";\n")
    write(
        "catalog/audio-summary.json",
        {
            **data["numbers"],
            "engine": "openai-edge-tts",
            "primary_by_voice": data["voices"]["primary_count"],
            "english_requires_cache": portable,
        },
    )
    if (d / "shell.html.in").is_file():
        doc = (
            (d / "shell.html.in")
            .read_text()
            .replace("<!--CSS-->", (d / "style.css").read_text())
            .replace("<!--JS-->", (d / "ui.js").read_text())
        )
        (ROOT / "legacy-index.html").write_text(doc)
    print(
        "offline bank",
        len(data["rows"]),
        "base rows",
        len(legacy),
        "original situations",
        len(ls),
        "with lab",
        data["numbers"],
    )


if __name__ == "__main__":
    webdata()
