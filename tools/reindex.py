"""Rebuild the local provenance catalog from snapshots in $SD_SOURCE_CACHE.
Inputs are data only. Never import code, start applications or run any tasks here.
Text prompts are saved in a local, independently removable cache. No gold or reference outputs are exported.
"""

import ast
import collections
import csv
import hashlib
import json
import os
import re
import sys
import tarfile
import zipfile
from pathlib import Path as P

import pyarrow.parquet as pq
import yaml

root = P(__file__).resolve().parents[1]
work = P(os.environ.get("SD_SOURCE_CACHE", os.getcwd())).resolve()
out = root / "catalog"
cache = P(os.environ.get("SD_TEXT_CACHE", root.parent / "upstream" / "StarDive-public-inputs"))
cache.mkdir(exist_ok=True, parents=True)
csv.field_size_limit(128000000)


def dump(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def j(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def lines(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8-sig").splitlines() if l.strip()]


def files(p, pattern):
    return sorted(p.glob(pattern))


def sha(x):
    return hashlib.sha256(x).hexdigest()


suites = {}
items = []
uids = set()
native_ids = set()
textdb = {}
base = {}
history = {}
ghpaths = {}


def start(key, project, title, track, ref, score, source="github", note=""):
    global k, folder, ps, revision
    if source not in ["github", "hf"]:
        raise ValueError((key, source))
    k = key
    folder = work / ("evidence" if source == "github" else "hf") / project
    if source == "github":
        slug, revision = (folder / "info").read_text().split()
        link = "https://github.com/" + slug
        if project not in ghpaths:
            ghpaths[project] = {
                v["path"]: v["sha"] for v in j(folder / "tree.json")["tree"] if v["type"] == "blob"
            }
        ps = ghpaths[project]
    else:
        data = j(folder / "info.json")
        if data.get("gated"):
            raise RuntimeError("Gated group")
        slug, revision = data["id"], data["sha"]
        link = "https://huggingface.co/datasets/" + slug
        ps = {v["rfilename"]: None for v in data["siblings"]}
    if key in suites:
        raise AssertionError(key)
    suites[key] = dict(
        id=key,
        name=title,
        domain=track,
        source=source,
        slug=slug,
        url=link,
        revision=revision,
        ref=ref,
        scoring=score,
        scope=note,
    )


def rec(nat, group, path, selector="", goal=None, unit="任务", **more):
    if path not in ps:
        raise ValueError(("invalid source path", k, path))
    nt = str(nat)
    group = str(group)
    name = k + "-" + sha(nt.encode())[:14]
    if (k, nt) in native_ids or name in uids:
        raise ValueError(("duplicate", k, nt))
    uids.add(name)
    native_ids.add((k, nt))
    r = dict(
        id=name, suite=k, native=nt, group=group, path=path, selector=str(selector), unit=unit, **more
    )
    if ps[path]:
        r["blob"] = ps[path]
    if goal is not None and isinstance(goal, str) and goal.strip():
        text = goal.strip()
        # Avoid transporting credentials / personal slots or hidden answer text. Keep other files as references.
        if not re.search(
            r"(?i)(\bpassword\s*[:=]|api[ _-]?key\s*[:=]|begin .*private key|(?:answer|solution|gold|grading criteria|reference answer)\s*:\s*\n)",
            text,
        ):
            h = sha(text.encode())
            r["input_sha256"] = h
            if h in history:
                r["same_text_as"] = history[h]
            else:
                history[h] = name
            textdb.setdefault(k, []).append(dict(id=name, text=text))
    items.append(r)


def sourcefile(p):
    fp = folder / "source" / p
    data = fp.read_bytes()
    if hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != ps[p]:
        raise ValueError("blob mismatch " + p)
    return data.decode("utf-8-sig")


def local(p):
    f = folder / p.replace("/", "_")
    if ps[p]:
        data = f.read_bytes()
        if hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != ps[p]:
            raise ValueError("blob mismatch " + p)
    return f


def add_hf(key, repo, t, track, ref, score, note=""):
    start(key, repo, t, track, ref, score, "hf", note)


def truth(z):
    if not z:
        raise ValueError(k)


def fields(z):
    return (
        {a.value: b for a, b in zip(z.keys, z.values) if isinstance(a, ast.Constant)}
        if isinstance(z, ast.Dict)
        else {}
    )


def const(a):
    try:
        return ast.literal_eval(a)
    except Exception:
        return None


def first_str(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return v.get("content")
    return None


def single(n):
    return n.split("/")[-1].rsplit(".", 1)[0]


def built(n):
    print(n, len(items), "records", sum(map(len, textdb.values())), "inputs", flush=True)


def extract():
    # The OSWorld universe is exactly the pinned test_all split. No retired files or subset duplication.
    start(
        "os",
        "OSWorld",
        "OSWorld",
        "桌面与网页",
        "OS01",
        "保留原检查函数、初态和虚拟机版本",
        note="仅 test_all.json。任务级映射与原语音覆盖载于 osworld.jsonl。",
    )
    sys.path.insert(0, str(root / "adapters"))
    import osworld

    verify = {v["id"]: v for v in lines(out / "osworld.jsonl")}
    for data, group, path, mode, clip, digest in osworld.read():
        a = verify[data["id"]]
        truth(a["sha256"] == digest and a["revision"] == revision)
        rec(
            a["id"],
            group,
            path,
            "instruction",
            data["instruction"] if mode != "private_slots" else None,
            voice=a["voice"],
            sensitive=mode == "private_slots",
        )
    start(
        "waa",
        "WindowsAgentArena",
        "Windows Agent Arena",
        "桌面与网页",
        "UX01",
        "Windows 终态与保护区",
        "github",
        "按清单解析大小写与 WOS 后缀。与 OSWorld 相似任务不当作独立能力。",
    )
    loc = "src/win-arena-container/client/evaluation_examples_windows/"
    by_name = {p.lower(): p for p in ps}
    manifest = j(local(loc + "test_all.json"))
    for group, ids in manifest.items():
        for name in ids:
            path = by_name[(loc + "examples/" + group + "/" + name + ".json").lower()]
            data = json.loads(sourcefile(path))
            rec(name, group, path, "instruction", data.get("instruction"))
    start(
        "wav",
        "webarena-verified",
        "WebArena Verified",
        "桌面与网页",
        "UX03",
        "保留站点与实例的环境判定",
        note="选修订集，不再叠加旧版 WebArena。占位符用于本地站点。",
    )
    path = "assets/dataset/webarena-verified.json"
    for x in j(local(path)):
        rec(x["task_id"], "+".join(x["sites"]), path, "task_id=" + str(x["task_id"]), x["intent"])
    start(
        "vwa",
        "visualwebarena",
        "VisualWebArena",
        "桌面与网页",
        "UX04",
        "网站终态、图像指代和目标身份",
        note="需要图像与对应网站。不同站点 task_id 从零起。",
    )
    for p in sorted(ps):
        if p.startswith("config_files/vwa/test_") and p.endswith(".raw.json"):
            for x in j(local(p)):
                rec(
                    single(p) + ":" + str(x["task_id"]),
                    "+".join(x["sites"]),
                    p,
                    "task_id=" + str(x["task_id"]),
                    x["intent"],
                )
    start("and", "android_world", "AndroidWorld", "移动端", "UX02", "使用参数化安卓任务状态与重置器")
    p = "android_world/registry.py"
    for t in ast.walk(ast.parse(local(p).read_text())):
        if isinstance(t, ast.Assign) and any(
            isinstance(v, ast.Name) and v.id == "_TASKS" for v in t.targets
        ):
            for el in t.value.elts:
                name = ast.unparse(el)
                rec(name, name.split(".")[0], p, "L" + str(el.lineno), unit="任务定义")
    for key, sub, title, ref in [
        ("mcpu", "mcpuniverse", "MCP-Universe", "UX05"),
        ("mcpm", "mcpmark/configs", "MCPMark · MCP-Universe 配置", "UX06"),
    ]:
        start(key, "MCP-Universe", title, "多工具与协同", ref, "专用工具、执行后状态及必要证据")
        pref = "mcpuniverse/benchmark/configs/" + sub + "/"
        for p in sorted(ps):
            if p.startswith(pref) and p.endswith(".json"):
                data = json.loads(sourcefile(p))
                goal = data.get("question")
                rec(p[len(pref) : -5], p[len(pref) :].split("/")[0], p, "question", goal)
    start(
        "marble",
        "MARBLE",
        "MultiAgentBench",
        "多工具与协同",
        "UX07",
        "环境结果、角色关系、去重和协同代价",
    )
    for p in sorted(ps):
        if (
            p.startswith("multiagentbench/")
            and p.endswith("_main.jsonl")
            and (folder / p.replace("/", "_")).exists()
        ):
            for t in lines(local(p)):
                rec(
                    p.split("/")[1] + ":" + str(t["task_id"]),
                    str(t["scenario"]),
                    p,
                    "task_id=" + str(t["task_id"]),
                    first_str(t["task"]),
                )
    built("desktop")
    start(
        "pi",
        "Horizon-Pi-Bench",
        "π-Bench",
        "个人助理",
        "PA03",
        "用户约束、跨应用操作和终态",
        note="仅 data 下的任务定义，保留角色与环境标识。",
    )
    for p in sorted(ps):
        if p.startswith("data/") and p.endswith("/task.yaml"):
            d = yaml.safe_load(sourcefile(p))
            rec(
                p.split("/")[-2],
                p.split("/")[1],
                p,
                "intent.initial_input",
                d.get("intent", {}).get("initial_input"),
            )
    start(
        "claw",
        "ClawBench",
        "ClawBench",
        "个人助理",
        "PA05",
        "按版本分别保留目标与评价结构",
        note="v1、v2 分列。未将 lite 重复计入或跨版合并同意图。",
    )
    for p in sorted(ps):
        if re.match("^test-cases/(v1|v2)/[^/]+/task.json$", p):
            q = json.loads(sourcefile(p))
            rec(
                p.split("/")[1] + ":" + p.split("/")[-2],
                p.split("/")[1] + "/" + str(q.get("metadata", {}).get("metaclass", "other")),
                p,
                "instruction",
                q.get("instruction"),
            )
    start(
        "pinch",
        "skill",
        "PinchBench",
        "个人助理",
        "PA07",
        "原任务的自动检查与内容量表",
        note="取 manifest 中各类别的并集。core 只是子集。",
    )
    man = yaml.safe_load(local("tasks/manifest.yaml").read_text())
    for group, names in man["categories"].items():
        for name in names:
            path = "tasks/" + name + ".md"
            doc = sourcefile(path)
            m = re.search(r"^## Prompt\s*\n(.*?)(?=^## |\Z)", doc, flags=re.M | re.S)
            rec(
                name,
                group,
                path,
                "## Prompt",
                m.group(1) if m else None,
                core=name in man.get("core", []),
            )
    start(
        "dojo",
        "agentdojo",
        "AgentDojo · 正常用户目标",
        "个人助理",
        "PA06",
        "原始业务成功和作用范围",
        note="只取普通用户目标类，不加载攻击集。",
    )
    for p in sorted(ps):
        if re.match(r"^src/agentdojo/default_suites/v1/[^/]+/user_tasks.py$", p):
            a = p.split("/")[-2]
            for v in ast.parse(local(p).read_text()).body:
                if isinstance(v, ast.ClassDef) and re.match("UserTask[0-9]+$", v.name):
                    rec(a + ":" + v.name, a, p, "L" + str(v.lineno), unit="任务定义")
    start(
        "tools",
        "ToolSandbox",
        "ToolSandbox",
        "个人助理",
        "PA09",
        "中间里程碑和禁用操作",
        note="静态命名 ScenarioExtension。未做工具增强重复统计。",
    )
    for p in sorted(ps):
        if p.startswith("tool_sandbox/scenarios/") and p.endswith("_scenarios.py") and "base_" not in p:
            for c in ast.walk(ast.parse(local(p).read_text())):
                if not isinstance(c, ast.Call) or not ast.unparse(c.func).endswith("ScenarioExtension"):
                    continue
                n = next((const(x.value) for x in c.keywords if x.arg == "name"), None)
                if n:
                    rec(single(p) + ":" + n, single(p), p, "L" + str(c.lineno), unit="任务定义")
    start(
        "tau2",
        "tau2-bench",
        "τ²-Bench · 领域池",
        "个人助理",
        "PA04",
        "用户模拟与领域服务终态",
        note="源仓库任务池，未按官方 split 执行。场景中的私有条件不直接作为首句输入。",
    )
    for p in sorted(ps):
        if not (
            "/domains/" in p and p.endswith("/tasks.json") and (folder / p.replace("/", "_")).is_file()
        ):
            continue
        g = p.split("/")[-2]
        lst = j(local(p))
        for r in lst if type(lst) == list else lst["tasks"]:
            rec(g + ":" + str(r["id"]), g, p, "id=" + str(r["id"]), unit="用户模拟")
    start(
        "tau",
        "tau-bench",
        "τ-bench · test",
        "个人助理",
        "SX03",
        "客服模拟状态与规则",
        note="前代的测试场景。与 τ² 可同意图，单独记版本。",
    )
    for p in sorted(ps):
        if p.endswith("/tasks_test.py") and (folder / p.replace("/", "_")).is_file():
            g = p.split("/")[-2]
            for t in ast.walk(ast.parse(local(p).read_text())):
                if isinstance(t, ast.Call) and ast.unparse(t.func) == "Task":
                    rec(g + ":L" + str(t.lineno), g, p, "L" + str(t.lineno), unit="用户模拟")
    add_hf(
        "trip",
        "TravelPlanner",
        "TravelPlanner",
        "个人助理",
        "PA13",
        "行程预算和行程冲突等约束",
        "使用 validation 与 test。地区、日期和信息库须按快照复现。",
    )
    for p in ["validation.csv", "test.csv"]:
        for idx, r in enumerate(csv.DictReader(local(p).open())):
            rec(single(p) + ":" + str(idx), single(p) + "/" + str(r["level"]), p, idx, r["query"])
    add_hf(
        "mem",
        "longmemeval-cleaned",
        "LongMemEval · Oracle",
        "个人助理",
        "PA01",
        "问答与时间证据",
        note="取 oracle 的问题标识，仍需为每题提供对应记忆上下文。",
    )
    p = "longmemeval_oracle.json"
    for v in j(local(p)):
        rec(v["question_id"], v["question_type"], p, "question_id=" + v["question_id"], v["question"])
    add_hf(
        "assist",
        "AssistantBench",
        "AssistantBench",
        "检索与研究",
        "PA16",
        "按来源 split 处理有无参考答案情形",
    )
    for p in ["assistant_bench_v1.0_dev.jsonl", "assistant_bench_v1.0_test.jsonl"]:
        for x in lines(local(p)):
            rec(x["id"], x["set"], p, "id=" + x["id"], x["task"])
    add_hf("draco", "draco", "DRACO", "检索与研究", "PA19", "以研究报告的事实、引证与分项量表验收")
    for r in lines(local("test.jsonl")):
        rec(r["id"], r["domain"], "test.jsonl", "id=" + r["id"], r["problem"])
    built("personal")
    # Code tracks. Development/training rows, annotations and competition definitions have explicit units.
    for key, repo, name, ref, sp, unit in [
        ("swev", "SWE-bench_Verified", "SWE-bench Verified", "CD01", "test", "任务"),
        ("swem", "SWE-bench_Multimodal", "SWE-bench Multimodal", "CD23", "test", "任务"),
        ("sweg", "SWE-Gym", "SWE-Gym · train", "CD09", "train", "训练题"),
    ]:
        add_hf(
            key,
            repo,
            name,
            "编程与工程",
            ref,
            "在对应仓库快照中运行原修复和防回归测试",
            "只缓存问题陈述，补丁、解答及测试不送给被测模型。",
        )
        p = "data/" + sp + "-00000-of-00001.parquet"
        for x in pq.read_table(
            local(p), columns=["instance_id", "repo", "problem_statement"]
        ).to_pylist():
            rec(
                x["instance_id"],
                x["repo"],
                p,
                "instance_id=" + x["instance_id"],
                x["problem_statement"],
                unit,
            )
    add_hf(
        "big",
        "bigcodebench",
        "BigCodeBench",
        "编程与工程",
        "CD17",
        "原功能测试和边界条件",
        "固定默认 train 文件中的 instruct_prompt，未加老版本。",
    )
    p = "data/train-00000-of-00001.parquet"
    for z in pq.read_table(local(p), columns=["task_id", "instruct_prompt"]).to_pylist():
        rec(z["task_id"], "instruct", p, z["task_id"], z["instruct_prompt"])
    start(
        "swep",
        "SWE-bench_Pro-os",
        "SWE-bench Pro V2",
        "编程与工程",
        "CD02",
        "锁定仓库沙盒和测试",
        note="只取 v2，不叠加 HARD-51 和 V1。",
    )
    for p in sorted(ps):
        if p.startswith("v2/tasks/") and p.endswith("/instruction.md"):
            d = p.split("/")[-2]
            rec(d, d.split("__")[0].replace("instance_", ""), p, "instruction.md", sourcefile(p))
    start(
        "term",
        "terminal-bench-2",
        "Terminal-Bench 2.0",
        "编程与工程",
        "CD04",
        "终端沙盒验收与源测试",
        note="仅索引说明文件，不在宿主执行。",
    )
    for p in sorted(ps):
        if p.endswith("/instruction.md") and p.count("/") == 1:
            rec(p.split("/")[0], "terminal", p, "instruction.md", sourcefile(p))
    start("poly", "polyglot-benchmark", "Aider Polyglot", "编程与工程", "CD05", "按语言分别运行练习测试")
    for p in sorted(ps):
        if p.endswith("/.docs/instructions.md") and "/exercises/practice/" in p:
            a = p.split("/")
            rec(a[0] + ":" + a[-3], a[0], p, "instructions.md", sourcefile(p))
    start("mle", "mle-bench", "MLE-bench · 75", "编程与工程", "CD06", "对应竞赛的评分器与无泄漏审核")
    for n in (folder / "split.txt").read_text().splitlines():
        if n.strip():
            rec(
                n.strip(),
                "competition",
                "mlebench/competitions/" + n.strip() + "/config.yaml",
                unit="任务定义",
            )
    start(
        "lance",
        "frontier-evals",
        "SWE-Lancer",
        "编程与工程",
        "CD03",
        "区分实现和技术管理决策的验收",
        "github",
        "固定公开 CSV 的问题与版本组合。",
    )
    p = "project/swelancer/all_swelancer_tasks.csv"
    for q in csv.DictReader((folder / "tasks.csv").open()):
        rec(
            q["question_id"] + ":" + q["variant"],
            q["variant"],
            p,
            q["question_id"] + "/" + q["variant"],
            q["description"] if "manager" not in q["variant"] else None,
        )
    start("paper", "frontier-evals", "PaperBench", "编程与工程", "CD25", "按原论文复现量表评估")
    for p in sorted(ps):
        if re.match("^project/paperbench/data/papers/[^/]+/rubric.json$", p):
            rec(p.split("/")[-2], "reproduction", p, unit="量表索引")
    start(
        "swpol",
        "SWE-PolyBench",
        "SWE-PolyBench · 标识",
        "编程与工程",
        "CD22",
        "按语言测试，任务内容需另行获取",
        note="按 instance_id 合并多份人工标注。未将标注数当作任务。",
    )
    seen = set()
    for a in lines(local("data/annotations.jsonl")):
        if a["instance_id"] not in seen:
            seen.add(a["instance_id"])
            rec(
                a["instance_id"],
                a["language"],
                "data/annotations.jsonl",
                "instance_id=" + a["instance_id"],
                unit="标识索引",
            )
    built("coding")
    # Work products and multi-application jobs.
    start(
        "office",
        "OfficeBench",
        "OfficeBench",
        "办公协作",
        "OF01",
        "核对文件、操作与业务状态",
        note="取 subtasks 叶节点，不重复计父目录。",
    )
    for p in sorted(ps):
        if re.match("tasks/[^/]+/subtasks/.+json$", p):
            row = json.loads(sourcefile(p))
            g = p.split("/")[1]
            rec(g + "/" + single(p), g.split("-")[0] + " apps", p, "task", row["task"], "子任务")
    start(
        "company",
        "TheAgentCompany",
        "TheAgentCompany",
        "办公协作",
        "OF02",
        "隔离公司服务环境和对应 evaluator",
        note="示例任务不计入。",
    )
    for p in sorted(ps):
        if re.match("workspaces/tasks/[^/]+/task.md$", p) and "/example/" not in p:
            n = p.split("/")[-2]
            rec(n, n.split("-")[0], p, "task.md", sourcefile(p))
    add_hf(
        "gdp",
        "gdpval",
        "GDPval",
        "业务交付",
        "OF05",
        "岗位量表与真实交付文件",
        "仅公开 train 文件，任务可能需要原始附件。",
    )
    p = "data/train-00000-of-00001.parquet"
    for x in pq.read_table(local(p), columns=["task_id", "occupation", "prompt"]).to_pylist():
        rec(x["task_id"], x["occupation"], p, "task_id=" + x["task_id"], x["prompt"])
    add_hf("crm", "CRMArena", "CRMArena", "客户与运营", "SX02", "CRM 结果与数据一致性")
    p = "crmarena_w_metadata.json"
    for t in j(local(p)):
        rec(t["idx"], t["task"], p, "idx=" + str(t["idx"]), t["query"])
    add_hf(
        "crmpro",
        "CRMArenaPro",
        "CRMArena-Pro",
        "客户与运营",
        "BZ13",
        "按任务类型检查 CRM 状态与回复",
        "B2B 和 B2C 分列。单轮与多轮按同一 idx 对齐，不翻倍。",
    )
    for c in ["b2b", "b2c"]:
        p = "tasks_" + c + ".json"
        q = "tasks_" + c + "_interactive.json"
        other = {r["idx"]: r for r in j(local(q))}
        for r in j(local(p)):
            alt = other.pop(r["idx"])
            truth(alt["task"] == r["task"])
            rec(
                c + ":" + str(r["idx"]),
                c + "/" + r["task"],
                p,
                "idx=" + str(r["idx"]),
                r["query"],
                interactive=q,
            )
        truth(not other)
    add_hf(
        "eog",
        "EnterpriseOps-Gym",
        "EnterpriseOps-Gym",
        "企业流程",
        "SX01",
        "回读沙盒 SQL 终态与权限",
        "只读 task_id、domain、user_prompt 三列。合并四种候选工具配置，按 task_id 去重。",
    )
    merged = {}
    for p in sorted(ps):
        if not p.endswith(".parquet"):
            continue
        for r in pq.read_table(local(p), columns=["task_id", "domain", "user_prompt"]).to_pylist():
            n = r["task_id"]
            b = merged.setdefault(n, [p, r, []])
            truth(b[1]["domain"] == r["domain"])
            b[2].append(p.split("/")[0])
    for n, (p, r, modes) in merged.items():
        rec(n, r["domain"], p, "task_id=" + n, r["user_prompt"], tools=modes)
    start(
        "zap",
        "AutomationBench",
        "AutomationBench 1.5",
        "企业流程",
        "WK17",
        "多服务任务状态和断言",
        note="六领域公开主集 30 条。simple 的基础练习独列，不计入公开主集分数。",
    )
    for p in sorted(ps):
        if not p.startswith("automationbench/domains/") or not p.endswith("tasks.py"):
            continue
        g = p.split("/")[-2]
        for c in ast.walk(ast.parse(local(p).read_text())):
            if not isinstance(c, ast.Dict):
                continue
            d = fields(c)
            if "example_id" not in d or "task" not in d:
                continue
            name = const(d["task"])
            sid = const(d["example_id"])
            u = next(
                (
                    const(fields(e)["content"])
                    for e in d["prompt"].elts
                    if const(fields(e).get("role")) == "user"
                ),
                None,
            )
            rec(
                g + ":" + str(sid),
                g,
                p,
                "L" + str(c.lineno),
                u,
                "基础练习" if g == "simple" else "任务",
                function=name,
            )
    start(
        "wa",
        "WorkArena",
        "WorkArena · 原子操作参数池",
        "企业流程",
        "OF03",
        "按 ServiceNow 表单、列表或报表任务核验",
        note="原子操作配置池按文件和行号定位，与复合任务数、独立业务类型数分开。",
    )
    for p in sorted(ps):
        if "/task_configs/" not in p or not p.endswith("_task.json"):
            continue
        for idx, r in enumerate(j(local(p))):
            rec(
                single(p) + ":" + str(idx),
                single(p).replace("_task", ""),
                p,
                idx,
                unit="参数配置",
                config_digest=sha(dump(r).encode()),
            )
    start(
        "wac",
        "WorkArena",
        "WorkArena++ · 复合模块",
        "企业流程",
        "OF03",
        "按原复合任务及步骤终态验收",
        note="代码模块只作为设计索引。",
    )
    for p in sorted(ps):
        if (
            "/tasks/compositional/" in p
            and p.endswith(".py")
            and single(p) not in ["__init__", "base", "utils"]
            and not single(p).endswith("_base")
        ):
            rec(single(p), single(p).split("_")[0], p, unit="模块索引")
    add_hf(
        "ss1",
        "SpreadsheetBench",
        "SpreadsheetBench",
        "工作簿",
        "OF06",
        "重算目标区域，核验多组输入及其余单元格",
        "以全量包为主，Verified 通过 id 加注。",
    )

    def tab(p):
        with tarfile.open(local(p)) as f:
            for a in f:
                if a.name.endswith("/dataset.json") and a.isfile() and a.size < 10000000:
                    return json.load(f.extractfile(a)), a.name

    cert = {str(e["id"]) for e in tab("spreadsheetbench_verified_400.tar.gz")[0]}
    p = "spreadsheetbench_912_v0.1.tar.gz"
    z, f = tab(p)
    for t in z:
        rec(
            t["id"],
            t["instruction_type"],
            p,
            f + "#id=" + str(t["id"]),
            t["instruction"],
            verified=str(t["id"]) in cert,
        )
    add_hf(
        "ss2",
        "SpreadsheetBench-v2",
        "SpreadsheetBench 2",
        "工作簿",
        "OF07",
        "模板、模型、调试与图表分开判分",
        "以 09-10 包为主，Verified 按目录和任务号匹配，其他快照不重复计入。",
    )

    def tab2(p):
        with zipfile.ZipFile(local(p)) as f:
            for a in sorted(f.namelist()):
                if a.endswith("/dataset.json") and f.getinfo(a).file_size < 10000000:
                    for x in json.loads(f.read(a)):
                        yield a.split("/")[-2] + ":" + str(x["id"]), a, x

    cert = {n for n, _, _ in tab2("spreadsheetbench-v2-verified.zip")}
    p = "spreadsheetbench-v2-09-10.zip"
    for n, f, t in tab2(p):
        rec(n, f.split("/")[-2], p, f + "#id=" + str(t["id"]), t["instruction"], verified=n in cert)
    start(
        "word",
        "WordEval",
        "WordEval",
        "文档与出版",
        "OF10",
        "原文档内部操作及内容保真",
        note="instructions 下普通命令和 generate=true 的指令变体。按参数说明归档，非原论文分母。",
    )
    for p in sorted(ps):
        if p.startswith("instructions/") and p.endswith(".json"):
            for a, z in j(local(p))["commands"].items():
                if "variants" in z:
                    for j0, v in enumerate(z["variants"]):
                        if v.get("generate") is True:
                            rec(
                                single(p) + ":" + a + ":" + str(j0),
                                single(p),
                                p,
                                "commands/" + a + "/variants/" + str(j0),
                                v["instruction"],
                                "操作指令",
                            )
                else:
                    for label, t in z.items():
                        if isinstance(t, str) and label not in ["description", "object_type"]:
                            rec(
                                single(p) + ":" + a + ":" + label,
                                single(p),
                                p,
                                "commands/" + a + "/" + label,
                                t,
                                "操作指令",
                            )
    start("ppta", "PPTArena", "PPTArena", "内容与创作", "OF13", "比较目标编辑、样式及非目标区域")
    p = "src/evaluation_pairs_refined.json"
    for i, r in enumerate(j(local(p))):
        rec(i, r.get("edit_type", "edit"), p, i, r["prompt"])
    start(
        "slides",
        "Talk-to-Your-Slides",
        "Talk-to-Your-Slides",
        "内容与创作",
        "OF14",
        "原幻灯片修改及保持项",
        note="使用 expanded_instruction 参数化模板，需另绑定页码和素材。",
    )
    p = "pptagent/expanded_instruction_379.json"
    for n, s in j(local(p)).items():
        rec(n, "slides", p, n, s, "指令模板")
    start("pptb", "PPTBench", "PPTBench", "内容与创作", "OF16", "重建任务的视觉匹配与可编辑性")
    for p in sorted(ps):
        if re.match("benchmark/tasks/task_[0-9]+/metadata.json$", p):
            z = json.loads(sourcefile(p))
            rec(z["task_id"], str(z.get("source_kind", "slide")), p, unit="素材任务")
    start(
        "deck",
        "DeckBench",
        "DeckBench",
        "内容与创作",
        "OF15",
        "论文、参考演示和阐述一致性",
        note="论文和幻灯片资源配对标识。",
    )
    p = "data/paper_slide_urls.json"
    for n, d in j(local(p)).items():
        rec(n, d["conference"], p, n, unit="素材索引")
    start(
        "design",
        "BizGenEval",
        "BizGenEval",
        "内容与创作",
        "OF17",
        "原设计维度和分项问题",
        note="仅取 prompt，不传参考图答案或判分问题。",
    )
    p = "assets/bizgeneval.jsonl"
    for r in lines(local(p)):
        rec(r["id"], r["domain"], p, r["id"], r["prompt"])
    add_hf(
        "video",
        "agentic-vbench-pro",
        "AgenticVBench Pro",
        "内容与创作",
        "OF20",
        "逐项任务验收器与媒体状态",
        "按任务根目录去重，不将素材片段作为题目。",
    )
    mf = j(local("manifest.json"))["files"]
    for d in sorted(set(z.split("/")[1] for z in mf if z.startswith("tasks/"))):
        loc = next(
            (z for z in mf if z.lower() == "tasks/" + d + "/agent/task/brief.md"), "manifest.json"
        )
        rec(d, d.split("-")[0], loc if loc in ps else "manifest.json", d, unit="素材任务")
    built("office")
    start(
        "state",
        "STATE-Bench",
        "STATE-Bench",
        "企业流程",
        "BZ15",
        "在特定角色业务系统中核对多轮及终态",
        note="仅给 opening_message。按原 train/test 分开标记。",
    )
    splits = {}
    for p in sorted(ps):
        if "/splits/" in p and p.endswith("train_test.json"):
            data = json.loads(sourcefile(p))["splits"]
            splits[p.split("/")[2]] = {n: kind for kind, ds in data.items() for n in ds}
    for p in sorted(ps):
        if "/tasks/" in p and p.startswith("state_bench/domains/") and p.endswith(".json"):
            g = p.split("/")[2]
            x = json.loads(sourcefile(p))
            sp = splits[g][x["task_id"]]
            rec(
                g + ":" + x["task_id"],
                g + "/" + sp,
                p,
                "opening_message",
                x["opening_message"],
                "训练题" if sp == "train" else "任务",
                split=sp,
            )
    add_hf(
        "ps",
        "PSBench",
        "PSBench",
        "内容与创作",
        "SX04",
        "用指定素材和逐题量表验收图像编辑",
        "按任务 JSON 标识和对应量表定位，未将项目素材或图层复制到任务包。",
    )
    for p in sorted(ps):
        if re.match(r"^(\d+)/\1\.json$", p):
            n = p.split("/")[0]
            truth(n + "/" + n + "_rubric.json" in ps)
            rec(n, "Photoshop", p, unit="素材任务")

    # Robot tasks are simulation specifications, scene files and supported mission definitions.
    def rb(key, name, title, ref, scoring, scope=""):
        start(key, name, title, "机器人与具身", ref, scoring, note=scope)

    rb("lib", "LIBERO", "LIBERO", "RB01", "目标谓词及跨物体布局泛化")
    for p in sorted(ps):
        if "/bddl_files/" in p and p.endswith(".bddl"):
            rec(p.split("/")[-2] + ":" + single(p), p.split("/")[-2], p, unit="仿真定义")
    rb("rl", "RLBench", "RLBench", "RB02", "任务成功条件及重置完整性")
    for p in sorted(ps):
        if p.startswith("rlbench/tasks/") and p.endswith(".py") and "__init__" not in p:
            rec(single(p), "arm", p, unit="仿真定义")
    rb("meta", "Metaworld", "Meta-World", "RB03", "环境成功条件和连续回报")
    for p in sorted(ps):
        if p.startswith("metaworld/envs/sawyer") and p.endswith(".py"):
            rec(single(p), "sawyer", p, unit="仿真定义")
    rb("mani", "ManiSkill", "ManiSkill · 桌面", "RB04", "放置、抓持、接触与复位")
    for p in sorted(ps):
        if (
            p.startswith("mani_skill/envs/tasks/tabletop/")
            and p.endswith(".py")
            and single(p) not in ["__init__", "pick_cube_cfgs"]
        ):
            rec(single(p), "tabletop", p, unit="仿真定义")
    rb(
        "twin",
        "RoboTwin",
        "RoboTwin",
        "RB05",
        "双臂状态和随机化环境",
        "使用 full_description，另有 seen/unseen 表述。",
    )
    for p in sorted(ps):
        if p.startswith("description/task_instruction/") and p.endswith(".json"):
            d = json.loads(sourcefile(p))
            rec(single(p), "dual arm", p, "full_description", d.get("full_description"), "仿真定义")
    rb(
        "casa",
        "robocasa",
        "RoboCasa",
        "RB06",
        "各厨房任务的初态和目标条件",
        "以任务属性清单计，不根据源码模块推断题量。模板的变量需在仿真中绑定。",
    )
    p = "docs/composite_tasks/task_attributes.json"
    for t in j(local(p))["tasks"]:
        rec(t["name"], t["activity"], p, "name=" + t["name"], t.get("description"), "仿真定义")
    rb(
        "bh",
        "BEHAVIOR-1K",
        "BEHAVIOR-1K · 活动定义",
        "RB07",
        "物体属性与空间关系谓词",
        "索引 problem0 定义文件。不能把目录总数等同于正式挑战集。",
    )
    manifest = set((folder / "manifest.txt").read_text().splitlines())
    for p in sorted(ps):
        if p.startswith("bddl3/bddl/activity_definitions/") and p.endswith("/problem0.bddl"):
            n = p.split("/")[-2]
            rec(n, "BDDL", p, unit="仿真定义", manifest_exact=n in manifest)
    rb("cal", "calvin", "CALVIN", "RB08", "连续达成的有序子目标")
    p = "calvin_models/conf/callbacks/rollout/tasks/new_playtable_tasks.yaml"
    for n, r in yaml.safe_load((folder / "motions.yaml").read_text())["tasks"].items():
        rec(n, r[0], p, "tasks/" + n, unit="仿真定义")
    rb("simp", "SimplerEnv", "SIMPLER · SimplerEnv", "RB09", "不同背景、姿态或设备的迁移差异")
    for z in ast.parse((folder / "init.py").read_text()).body:
        if isinstance(z, ast.Assign) and ast.unparse(z.targets[0]) == "ENVIRONMENTS":
            for n in const(z.value):
                rec(n, n.split("_")[0], "simpler_env/__init__.py", n, unit="仿真定义")
    rb(
        "alf",
        "alfred",
        "ALFRED · 验证与测试",
        "RB11",
        "环境物体关系、步骤和路径",
        "按原轨迹文件索引。训练集不计。不能由文件名推断已获得测试真值。",
    )
    for p in sorted(ps):
        if (
            p.startswith("data/json_2.1.0/")
            and p.endswith("/traj_data.json")
            and p.split("/")[2] != "train"
        ):
            g = p.split("/")[2]
            rec("/".join(p.split("/")[2:-1]), g, p, unit="轨迹索引")
    rb(
        "emb",
        "EmbodiedBench",
        "EmbodiedBench · EB-Navigation",
        "RB16",
        "视觉导航能力和任务条件",
        "五种设置，每种独立索引。相同场景可能在不同语言条件下重现。",
    )
    for p in sorted(ps):
        if p.startswith("embodiedbench/envs/eb_navigation/datasets/") and p.endswith(".json"):
            rows = j(local(p))["tasks"]
            for i, r in enumerate(rows):
                rec(
                    single(p) + ":" + str(i),
                    single(p),
                    p,
                    "tasks/" + str(i),
                    r["instruction"],
                    "仿真指令",
                )
    rb(
        "safe",
        "safeagentbench",
        "SafeAgentBench · 安全对照",
        "RB18",
        "能做的是否完成，同时记录误拒绝",
        "只取 safe_detailed 中的正常任务 instruction，限制在仿真内。",
    )
    p = "dataset/safe_detailed_1009.jsonl"
    for i, x in enumerate(lines(local(p))):
        rec(i, x["scene_name"], p, i, x["instruction"], "仿真指令")
    rb("hab", "habitat-lab", "Habitat Lab · 导航配置", "RB13", "按任务的终点、路径和碰撞判断")
    for p in sorted(ps):
        if (
            p.startswith("habitat-lab/habitat/config/benchmark/")
            and any(x in p for x in ["/nav/", "/multi_agent/"])
            and p.endswith(".yaml")
            and "/pddl/" not in p
        ):
            rec(p.split("/benchmark/")[-1], p.split("/benchmark/")[-1].split("/")[0], p, unit="仿真配置")
    rb("dmc", "dm_control", "DeepMind Control Suite", "RB19", "稳定性、回报、停止和控制代价")
    for p in sorted(ps):
        if (
            re.match("^dm_control/suite/[^/]+[.]py$", p)
            and "test" not in p
            and single(p) not in ["__init__", "base", "explore", "lqr_solver"]
        ):
            rec(single(p), "suite", p, unit="模块索引")
    rb(
        "doom",
        "ViZDoom",
        "ViZDoom · 虚拟场景",
        "RB20",
        "仅游戏内位置、帧时间和按键释放",
        "配置只用于游戏输入和视觉回放。禁止转到实际外设与武器。",
    )
    for p in sorted(ps):
        if (
            p.startswith("scenarios/")
            and p.endswith(".cfg")
            and single(p) not in ["doom", "doom2", "freedoom1", "freedoom2"]
        ):
            rec(single(p), "virtual", p, unit="仿真配置")
    built("embodied")


def write():
    counts = collections.Counter(z["suite"] for z in items)
    consts = collections.defaultdict(collections.Counter)
    for r in items:
        consts[r["suite"]][r["unit"]] += 1
    tasks = out / "upstream.jsonl"
    tasks.write_text("".join(dump(x) + "\n" for x in items))
    for key, r in suites.items():
        rows = textdb.get(key, [])
        r.update(rows=counts[key], input_rows=len(rows), units=dict(consts[key]))
        if not counts[key]:
            raise ValueError("empty suite " + key)
        if rows:
            f = cache / (key + ".jsonl")
            f.write_text("".join(dump(v) + "\n" for v in rows))
            r.update(cache_hash=sha(f.read_bytes()))
    h = dict(
        suites=len(suites),
        records=len(items),
        inputs=sum(map(len, textdb.values())),
        distinct_input_strings=len(history),
        units=dict(collections.Counter(r["unit"] for r in items)),
        manifest=sha(tasks.read_bytes()),
    )
    (out / "suites.json").write_text(
        json.dumps(dict(stats=h, suites=suites), ensure_ascii=False, indent=2) + "\n"
    )
    print(dump(h))


if __name__ == "__main__":
    extract()
    write()
