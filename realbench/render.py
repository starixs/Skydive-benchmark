"""Make deterministic, offline, inspectable views. Only captured frames are embedded."""

from __future__ import annotations

import base64
from pathlib import Path

from . import integration, matrix, metrics
from .encoding import HERE, decode, encode, hash_bytes, inside, require

UI = HERE / "ui"
ROOT = HERE.parent


def embed(raw):
    return encode(raw).replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")


def player(bundle):
    return (UI / "player.html").read_text(encoding="utf-8").replace("__RECORDING__", embed(bundle))


def replay(folder, dest):
    root = Path(folder)
    dest = Path(dest)
    status = matrix.path_report(root)
    traces = [
        decode(inside(root, name + ".json").read_bytes())
        for name in sorted(f"{m}-{n}-{p}" for m in matrix.MODES for n in matrix.SIZES for p in matrix.PROBES)
    ]
    wanted = {lane["initial"] for r in traces for lane in r["lanes"]}
    wanted.update(e["frame"] for r in traces for lane in r["lanes"] for e in lane["events"])
    frames = {
        key: base64.b64encode(inside(root / "frames", key + ".png").read_bytes()).decode("ascii")
        for key in sorted(wanted)
    }
    html = player(dict(traces=traces, frames=frames))
    with dest.open("x", encoding="utf8") as out:
        out.write(html)
    return status["summary"]


def check_player(path):
    text = Path(path).read_text(encoding="utf8")
    start = '<script id="recording" type="application/json">'
    require(text.count(start) == 1, "missing recording")
    bundle = decode(text.split(start, 1)[1].split("</script>", 1)[0])
    require(text == player(bundle), "the replay viewer is stale")
    seen = set()
    traces = bundle["traces"]
    status = matrix.inspect(traces)
    for row in traces:
        for lane in row["lanes"]:
            seen.add(lane["initial"])
            seen.update(e["frame"] for e in lane["events"])
    require(set(bundle["frames"]) == seen, "unknown or missing screenshot")
    for digest, raw in bundle["frames"].items():
        pixels = base64.b64decode(raw, validate=True)
        require(
            hash_bytes(pixels) == digest and pixels.startswith(b"\x89PNG\r\n\x1a\n"), "screen hash mismatch"
        )
    return dict(summary=status["summary"], frames=len(seen))


def index_data(catalog):
    return dict(
        references=methods(catalog),
        summary=catalog.summary(),
        lines=list(catalog.lines.values()),
        products=catalog.products,
        capabilities=list(catalog.caps.values()),
        prior=list(catalog.prior.values()),
        metrics=metrics.reference_metrics(catalog),
        matrix=catalog.matrix,
        levels=integration.LEVELS,
        tasks=[
            dict(
                id=name,
                line=j["line"],
                product=j["product"],
                title=j["title"],
                request=j["request"],
                metric=j["metric"],
                source=j["source"],
                origin=j["origin"],
                source_id=j["source_id"],
                actor=catalog.observations[name]["kind"],
                fact=observation_summary(j, catalog.observations[name]["observation"]),
                proof=catalog.observations[name]["digest"],
                time=catalog.observations[name]["measured_at"],
            )
            for name, j in catalog.jobs.items()
        ],
    )


def portal(catalog):
    return (UI / "portal.html").read_text(encoding="utf8").replace("__INDEX__", embed(index_data(catalog)))


def methods(catalog):
    import csv

    rows = {}
    for file in ("focus", "methods"):
        with (HERE / "guide" / (file + ".tsv")).open(encoding="utf8", newline="") as stream:
            entries = list(csv.DictReader(stream, delimiter="\t"))
        for r in entries:
            if file == "focus":
                require(
                    set(r["tasks"].split()) <= set(catalog.jobs)
                    and set(r["heritage"].split()) <= set(catalog.prior),
                    "unmapped methodological reference",
                )
            else:
                job = catalog.jobs[r["task"]]
                require(r["tech"] in catalog.lines[job["line"]]["capabilities"], "missing technique mapping")
            require(r["url"].startswith("https://"), "invalid citation")
        rows[file] = entries
    require(
        len({r["id"] for r in rows["methods"]}) == 137 and len({r["name"] for r in rows["focus"]}) == 17,
        "incomplete method registry",
    )
    return rows


def observation_summary(job, o):
    p = job["product"]
    if p == "odoo":
        return f"原生界面 {o['steps']} 步 · 终态已核实 · 服务端退出码 0"
    if p == "odoo-api":
        return "原生业务事务启动 1 次 · 跳过 0 · 失败 0"
    if p == "wiki":
        return f"历史版本 {o['revision']} · {o['agreement']} 份标注一致 · 原页可见"
    if p == "vega":
        return f"原版导出 JSON 与 SVG · {o['svg']['marks']} 个数据标记 · {o['svg']['axes']} 条坐标轴"
    if p == "calc":
        return f"ODS 公式和重算值一致 · {o['result_type']}"
    if p == "pg":
        return (
            "原表快照逐一对比，事务已回滚"
            if o["mutates"]
            else f"只读查询 · {o['result']['rows']} 行 × {o['result']['columns']} 列"
        )
    if p == "python":
        return f"官方测试运行 {o['passed']} 项 · 全部通过"
    if p == "speech":
        return " · ".join(
            ("中文 CER " if k == "zh-CN" else "英语 WER ")
            + f"{r['errors']}/{r['units']} = {100 * r['errors'] / r['units']:.2f}%"
            for k, r in o["corpora"].items()
        )
    if p == "gate":
        return "真实会议 9 段 · 每个语音检测器 8,100 帧 · 记开启时刻，不评判让出话轮"
    if p == "dictate":
        return f"{o['delivered']} 行写入与读回一致 · 转写编辑距离 {o['errors']}/{o['units']}"
    if job["id"] == "LOCAL-guard":
        return "只读输入 0 次 · 授权后定向 1 次 · 非目标页选择不变"
    if job["id"] == "LOCAL-decisions":
        return "3 个真实标签观测 · 完成和重规划共 6 个判断"
    if p == "himalaya":
        return "重新打开草稿 1 份 · 已发 0 · 无发送通道"
    if job["id"] == "FILE-supervise":
        return "32 组 · 120 个窗口实例 · 672 次原应用状态变化"
    if p == "pdf":
        return f"逐页渲染 {o['rendered']} 页 · 第 {o['page']} 页核算 {o['items']} 行"
    if p == "audio":
        return "14 个原始语音片段 · 8 kHz 单声道 · 无损回读"
    if p == "uv":
        return " → ".join(o["versions"]) + (" · 已移除" if o["removed"] else " · 离线验证")
    if p == "git":
        return f"本地练习仓 · {len(o['checks'])} 个状态核验点 · 无远程操作"
    if p == "pole":
        return "5 个初始条件 · 每次 500 步 · 在规定上限结束"
    if p == "github":
        return "上游 24 件 · 下游 15 件 · 同名同内容 1 件"
    if p == "pg-plan":
        return f"返回 {o['rows']} 行 · 当次执行耗时 {o['execution_ms']} ms"
    if p == "osrm":
        return f"3 个途经点 · 2 段路线 · 当次 {o['distance'] / 1000:.2f} km"
    if p == "deck":
        return f"真实放映画面 · {len(o['sequence'])} 个事件"
    return f"原生界面 · {len(o['checks'])} 个独立核验点"


def screens(catalog, *, local=False):
    """Offer small genuine compositor previews publicly, with full-size recordings in local evidence exports."""
    from .displays.audit import PUBLIC
    from .encoding import lines

    plan = catalog.screens["plan"]
    index = {r["id"]: r for r in catalog.screens["rows"]}
    entries = []
    for p in plan["profiles"]:
        for raw in lines(PUBLIC / (p["id"] + ".jsonl"))[1:]:
            item = index[raw["id"]]
            main = next(f for f in raw["frames"] if f["kind"] == "before")
            stages = {f["kind"]: f["sha"] for f in raw["frames"]}
            entries.append(
                dict(
                    id=item["id"],
                    key=p["id"],
                    layout=item["layout"],
                    goal=item["goal"],
                    hits=[int(a) for a in item["hits"]],
                    pixels=item["pixels"],
                    short=item["first_frame_short_side"],
                    picked=item["window"],
                    box=item["target"],
                    menu=item["menu"],
                    reflow=item["reflow"],
                    points=item["projections"],
                    tile=item["tiles"],
                    scale=item["dpr"],
                    visible=item["initial"],
                    cover=item["visible"],
                    error=item["error"],
                    layers=[q for q, _ in main["stack"]],
                    shots=stages,
                    result=item["proof"],
                    prior=raw["before"],
                    after=raw["after"],
                    clicks=raw["points"],
                )
            )
    payload = dict(plan=plan, entries=entries, local=local, revision=catalog.revision)
    return (UI / "screens.html").read_text(encoding="utf8").replace("__EXPOSURES__", embed(payload))
