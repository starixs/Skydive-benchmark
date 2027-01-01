"""Command line for operators, annotators, device adapters and CI."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from . import attestation, blind, integration, materials, matrix, metrics, run
from .catalog import Catalog
from .encoding import encode, inside, require
from .products.workspaces import run_matrix


def select_flags(p, *, all_option=True):
    p.add_argument("ids", nargs="*", metavar="ID")
    for arg, label in (
        ("line", "场景主线"),
        ("product", "原产品适配器"),
        ("tech", "技术能力"),
        ("prior", "旧主线追溯号"),
        ("role", "岗位"),
        ("industry", "行业"),
        ("kind", "证据类型 reference 或 component"),
    ):
        p.add_argument("--" + arg, help=label)
    if all_option:
        p.add_argument("--all", action="store_true", help="明确选择整个集合")


def picked(catalog, args, *, explicit=True):
    options = {k: getattr(args, k) for k in ("line", "product", "tech", "prior", "role", "industry", "kind")}
    filtered = bool(args.ids) or any(options.values())
    every = getattr(args, "all", False)
    require(not (every and filtered), "--all cannot narrow the plan")
    require(not explicit or every or filtered, "choose at least one ID, a filter or --all")
    return catalog.select(args.ids, **options)


def folder(p):
    p.add_argument(
        "--home",
        type=Path,
        default=Path(os.environ.get("BENCH_HOME", ".real-lab")),
        help="原材料和隔离程序目录",
    )


def output(p):
    p.add_argument("--out", type=Path, required=True, help="一个尚不存在的目录")


def parser():
    p = argparse.ArgumentParser(prog="bench.py", description="StarDive Benchmark · 原产品任务与独立验收")
    cmd = p.add_subparsers(dest="command", required=True)
    for name, text in [
        ("audit", "离线核对正式清单、每条主线、来源及原产品证据"),
        ("stats", "查看规模、角色和来源"),
        ("metrics", "分开汇总原产品、组件和评测器的可观测指标"),
        ("coverage", "列出技术能力与场景主线的非空交叉点"),
        ("status", "查看各级的可用证据和空缺"),
    ]:
        cmd.add_parser(name, help=text)
    li = cmd.add_parser("list", help="按任意一条轴检索任务")
    select_flags(li, all_option=False)
    li.add_argument("--json", action="store_true")
    inspect = cmd.add_parser("show", help="查看任务目标、版本、适用指标、测量及局限")
    inspect.add_argument("id")
    prep = cmd.add_parser("prepare", help="列出原始材料。显式指定 --fetch 后按摘要下载")
    select_flags(prep)
    folder(prep)
    prep.add_argument("--fetch", action="store_true")
    prep.add_argument("--build-editor", action="store_true")
    exe = cmd.add_parser("run", help="在原产品或已明确配置的 StarDive 本地组件上复跑")
    select_flags(exe)
    folder(exe)
    output(exe)
    exe.add_argument("--watch", action="store_true", help="在独立浏览器界面观察网页操作")
    audit = cmd.add_parser("verify-run", help="从运行目录重新判定，缺失或失败返回非零")
    audit.add_argument("directory", type=Path)
    sup = cmd.add_parser("supervise", help="在工作窗中观察、操作或复测 File Browser 原生界面")
    folder(sup)
    output(sup)
    sup.add_argument("--layout", choices=matrix.MODES)
    sup.add_argument("--size", choices=matrix.SIZES, type=int)
    sup.add_argument("--probe", choices=matrix.PROBES)
    sup.add_argument("--interactive", action="store_true")
    sup.add_argument("--workspace-only", action="store_true", help="浏览器只采集工作区，不含侧栏中的磁盘用量")
    chk = cmd.add_parser("verify-windows", help="重新读取完整 32 组时间线与实际截图")
    chk.add_argument("directory", type=Path)
    view = cmd.add_parser("replay", help="把实测工作窗录制生成本机离线回放")
    view.add_argument("directory", type=Path)
    view.add_argument("--html", type=Path, required=True)
    pack = cmd.add_parser("pack", help="导出独立盲包，只有 public 可交给答题端")
    select_flags(pack)
    output(pack)
    chk = cmd.add_parser("audit-pack", help="验证盲包字段、密封计划和目录隔离")
    chk.add_argument("directory", type=Path)
    grade = cmd.add_parser("grade", help="独立验证答题端交付物，不给出整机成绩")
    grade.add_argument("directory", type=Path)
    grade.add_argument("replies", type=Path)
    folder(grade)
    gate = cmd.add_parser("gate", help="运行指定级别门槛，缺实测证据时阻断")
    gate.add_argument("level", choices=[item[0] for item in integration.LEVELS])
    gate.add_argument("--challenge", type=Path)
    gate.add_argument("--observations", type=Path)
    target = cmd.add_parser("device-plan", help="生成指定等级完整的预注册盲包")
    target.add_argument("level", choices=("L2", "L3", "L4"))
    output(target)
    snap = cmd.add_parser("snapshot", help="从已提交的题库导出主仓离线证据")
    snap.add_argument("--file", type=Path, required=True)
    issue = cmd.add_parser("attest", help="独立复核设备、模型、验收记录后签发发布证明")
    for x in ("levels", "subject", "key", "file"):
        issue.add_argument("--" + x, type=Path, required=True)
    display = cmd.add_parser("screens", help="列出和复判实际桌面的屏幕条件、目标及各轮定位")
    display.add_argument("--profile")
    display.add_argument(
        "--pixels", choices=("p0", "p8", "p16", "p24", "p32"), help="按首帧控件短边分组，组名为下界"
    )
    display.add_argument("--layout")
    display.add_argument("--goal")
    display.add_argument("--list", action="store_true")
    verify = cmd.add_parser("verify-screens", help="从真实桌面记录重新核对坐标、遮挡及操作反馈")
    verify.add_argument("file", type=Path)
    regression = cmd.add_parser("compare-screens", help="比较同一组原始画面的新定位，逐例退步返回 1")
    regression.add_argument("file", type=Path)
    verify.add_argument("--captures", type=Path, help="另从原始截图复核全部摘要")
    return p


def supervise(catalog, args):
    home = args.home.resolve()
    task = catalog.jobs["FILE-supervise"]
    run.required_inputs(home, [task])
    build = run.attach_stardive(home)
    if args.interactive:
        require(not args.probe, "operator mode cannot pre-script an intervention")
    sizes = (args.size,) if args.size else ((2,) if args.interactive else matrix.SIZES)
    modes = (args.layout,) if args.layout else (("shared",) if args.interactive else matrix.MODES)
    conditions = (args.probe,) if args.probe else (("baseline",) if args.interactive else matrix.PROBES)
    complete = not (args.size or args.layout or args.probe or args.interactive)
    asyncio.run(
        run_matrix(
            inside(home, "filebrowser/filebrowser"),
            home / run.ODS,
            args.out,
            sizes=sizes,
            modes=modes,
            conditions=conditions,
            use_instant=True,
            interactive=args.interactive,
            workspace_only=args.workspace_only,
        )
    )
    if args.interactive:
        return dict(scope="operator_practice", scored=False, agent="not_run")
    result = matrix.path_report(args.out, complete=complete)
    return dict(result, full_matrix=complete, component_commit=build)


def dispatch(catalog, args):
    cmd = args.command
    from .displays import audit, device

    if cmd == "screens":
        source = catalog.screens
        group = [
            r
            for r in source["rows"]
            if all(getattr(args, k) in (None, r[k]) for k in ("profile", "goal", "layout", "pixels"))
        ]
        require(group, "no matching screen cases")
        if args.list:
            goals = {v["id"]: v for v in source["plan"]["goals"]}
            return [dict(trial=r, task=goals[r["goal"]]) for r in group]
        return dict(
            aggregate=audit.group(group),
            agent_status="not_run",
            conditions={
                k: [s for s in source["plan"][k + "s"] if any(r[k] == s["id"] for r in group)]
                for k in ("profile", "layout", "goal")
            },
        )
    if cmd == "compare-screens":
        return audit.compare(args.file, catalog.screens["plan"])
    if cmd == "verify-screens":
        return audit.recheck(catalog.screens["plan"], args.file, args.captures)
    if cmd in ("audit", "stats"):
        return catalog.summary()
    if cmd == "status":
        return [dict(name=name, **integration.gate(catalog, k)) for k, name, _ in integration.LEVELS]
    if cmd == "list":
        found = picked(catalog, args, explicit=False)
        if args.json:
            return found
        for job in found:
            print(job["id"], job["line"], job["product"], job["title"], sep="\t")
        return None
    if cmd == "show":
        j = catalog.jobs[args.id]
        scope = catalog.lines[j["line"]]
        return dict(
            task=j,
            scenario=scope,
            capabilities=[catalog.caps[k] for k in scope["capabilities"]],
            upstream=catalog.products[j["product"]],
            proof=catalog.observations[j["id"]],
            agent="not_run",
        )
    if cmd == "coverage":
        return metrics.by_line(catalog)
    if cmd == "metrics":
        return metrics.reference_metrics(catalog)
    if cmd == "gate":
        return integration.gate(catalog, args.level, args.challenge, args.observations)
    if cmd == "prepare":
        tasks = picked(catalog, args)
        if args.fetch:
            return dict(resources=materials.provision(args.home, tasks, vega_build=args.build_editor))
        require(not args.build_editor, "--build-editor also needs --fetch")
        return materials.plan(tasks)
    if cmd == "run":
        if args.watch:
            os.environ["BENCH_WATCH"] = "1"
        return run.execute(catalog, picked(catalog, args), args.home, args.out)
    if cmd == "verify-run":
        return run.recheck(catalog, args.directory)
    if cmd == "supervise":
        return supervise(catalog, args)
    if cmd == "verify-windows":
        return matrix.path_report(args.directory)
    if cmd == "replay":
        from .render import replay

        return replay(args.directory, args.html)
    if cmd == "snapshot":
        return attestation.write_snapshot(catalog, args.file)
    if cmd == "device-plan":
        ids = integration.required(catalog, args.level)
        return dict(
            blind.prepare(catalog, catalog.select(ids), args.out),
            display_plan=device.prepare(catalog, args.out, args.level),
            level=args.level,
            repeats=integration.repeats(args.level),
            platforms=integration.PLATFORMS,
        )
    if cmd == "attest":
        return attestation.sign(catalog, args.levels, args.subject, args.key, args.file)
    if cmd == "pack":
        return blind.prepare(catalog, picked(catalog, args), args.out)
    if cmd == "audit-pack":
        result = dict(requests=blind.audit_pack(catalog, args.directory))
        if (args.directory / "screens").exists() or (
            args.directory / "private" / "screen-plan.json"
        ).exists():
            result["screens"] = len(device.read_plan(catalog, args.directory)["targets"])
        return result
    if cmd == "grade":
        return blind.grade(catalog, args.directory, args.replies, args.home)
    raise ValueError("unknown subcommand")


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        catalog = Catalog()
        result = dispatch(catalog, args)
        if result is not None:
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return result.get("exit", 0) if isinstance(result, dict) else 0
    except Exception as exc:
        # Never echo an untrusted URL, transcript, private profile path or bearer token.
        if isinstance(exc, KeyError):
            message = "missing or unknown field / selector"
        elif (
            isinstance(exc, (ValueError, FileNotFoundError))
            and len(str(exc)) < 190
            and not any(s in str(exc) for s in ("http", "/Users/", "/home/", "?", "\n"))
        ):
            message = str(exc)
        else:
            message = "check the selected inputs and isolated environment"
        print(encode({"status": "blocked", "error": type(exc).__name__, "reason": message}), file=sys.stderr)
        return 2
