"""Stable imports and command recipes for the authored task labs.
Only modules shipped in this checkout are imported; candidate code is never imported.
"""

import importlib.util
import re
import sys
from functools import lru_cache

from library import ROOT

SNAPSHOTS = {"pa": "pa/lab", "biz": "biz/lab", "pa_more": "pa_more", "biz_more": "biz_more"}


def supported():
    return tuple(
        n for n, folder in SNAPSHOTS.items() if (ROOT / "domains" / folder / "lab.py").is_file()
    )


@lru_cache(maxsize=4)
def lab(name):
    if name not in SNAPSHOTS:
        raise KeyError("unknown snapshot lab")
    d = ROOT / "domains" / SNAPSHOTS[name]
    local_names = sorted(s.stem for s in d.glob("*.py") if s.stem not in ["lab", "__init__"])
    backup = {s: sys.modules.pop(s, None) for s in local_names}
    sys.path.insert(0, str(d))
    try:
        loader = importlib.util.spec_from_file_location("skydive_lab_" + name, d / "lab.py")
        mod = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(mod)
        return mod
    finally:
        sys.path.pop(0)
        for key, old in backup.items():
            sys.modules.pop(key, None)
            if old is not None:
                sys.modules[key] = old


def verify(a, d, mode, answer):
    try:
        w = a.parse(answer)
    except (ValueError, TypeError, OverflowError, RecursionError):
        return dict(passed=False, checks=dict(schema=False))
    return a.evaluate(d, mode in ("change", "both"), mode in ("append", "both"), w)


def recipe(i, entry):
    if not re.fullmatch("[A-Z]{1,6}[0-9]{2,6}", i):
        raise ValueError(i)
    key = entry["root"].removeprefix("domains/")
    here = ROOT / "domains" / key
    dest = "trial-" + i
    location = "cd domains/" + key
    setup = []
    commands = []
    mode = "both"
    if key in SNAPSHOTS.values():
        setup = ["python3 -B bench.py batch runs/" + i + " --ids " + i + " --channel audio --modes both"]
        commands = [
            f"python3 -B lab.py prepare {i} both {dest} --turn 1",
            f"python3 -B lab.py advance {i} both {dest} --turn 2",
            f"python3 -B lab.py advance {i} both {dest} --turn 3",
            f"python3 -B lab.py score {i} both {dest}",
        ]
    elif key == "legacy_lab":
        mode = "2"
        commands = [
            f"python3 -B lab.py prepare {i}.2 {dest}",
            f"python3 -B lab.py observe {dest}",
            f"python3 -B lab.py advance {dest}",
            f"python3 -B lab.py score {dest}",
        ]
    elif key == "interaction_lab":
        commands = [
            f"python3 -B lab.py prepare {i} change {dest}",
            f"python3 -B lab.py observe {dest}",
            f"python3 -B lab.py advance {dest}",
            f"python3 -B lab.py score {dest}",
        ]
    elif key == "robot_lab":
        mode = "correction"
        commands = [
            f"python3 -I -B lab.py prepare {i} changed {dest}",
            f"python3 -I -B lab.py run {i} changed {dest}/plan.json executed-{i}",
            f"python3 -I -B lab.py verify {i} changed {dest}/plan.json executed-{i}",
        ]
    elif key == "robot_more":
        commands = [
            f"python3 -B lab.py prepare {i} both {dest}",
            f"python3 -B lab.py score {i} both {dest} --out result-{i}.json",
        ]
    elif key == "code/lab/python_projects":
        mode = "correction"
        commands = ["python3 -I -B trusted_demo.py", f"python3 -I -B preflight.py {i} tasks/{i}/repo"]
    elif key == "code/lab":
        commands = [
            f"python3 -I -B lab.py prepare {i} {dest}",
            f"python3 -I -B lab.py change {dest}",
            f"python3 -I -B lab.py append {dest}",
            f"python3 -I -B lab.py grade {dest}",
        ]
    elif key == "ops/lab":
        commands = [
            f"python3 -I -B lab.py prepare {i} {dest}",
            f"python3 -I -B lab.py message {i} change",
            f"python3 -I -B lab.py message {i} append",
            f"python3 -I -B lab.py grade {i} {dest}/repo --changed --append",
        ]
    elif key in ("work/lab", "office/lab"):
        file = next(
            (
                p
                for p in sorted((here / "cases" / i / "reference").iterdir())
                if p.name.startswith("result.")
            ),
            None,
        )
        if file:
            runner = "sh env.sh" if key == "office/lab" else "python3 -B"
            commands = [f"{runner} verify.py --case {i} --file cases/{i}/reference/{file.name}"]
    elif key == "creative_lab":
        commands = [f"python3 -B verify.py --case {i} --dir cases/{i}/reference"]
    elif key in ("office_more", "office_more2"):
        commands = [
            f"python3 -B lab.py prepare {i} " + ("both " if key == "office_more" else "") + dest,
            f"python3 -B lab.py advance {dest} 2",
            f"python3 -B lab.py advance {dest} 3",
            f"python3 -B lab.py score {dest}",
        ]
    elif key in ("code_more", "code_more2", "ops_more"):
        commands = [
            f"python3 -I -B lab.py prepare {i} ./{dest}",
            f"python3 -I -B lab.py messages {i} both",
            f"python3 -I -B lab.py grade {i} both ./{dest}/repo",
        ]
    return dict(
        audio=f"python3 -B bench.py pack {i}.{mode} runs/{i}-audio",
        snapshot=setup,
        workspace=[location] + commands,
    )
