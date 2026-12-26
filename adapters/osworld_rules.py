"""Use exactly three pure functions, from one digest-pinned OSWorld file.
The world is synthetic. These fixtures only test the adapter and the joint predicate, not an agent.
"""

import ast
import hashlib
import json
from pathlib import Path

from osworld import read, source

DIGEST = "006c99d1b633ff68ea1390125d18cfcefecf9c6e22b8af3fdabbfe7330b97e44"


def metrics():
    path = source / "desktop_env/evaluators/metrics/general.py"
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected revision of OSWorld metric implementation")
    fs = [
        n
        for n in ast.parse(data).body
        if isinstance(n, ast.FunctionDef)
        and n.name in {"match_in_list", "exact_match", "check_include_exclude"}
    ]
    if len(fs) != 3:
        raise AssertionError("metrics not found")
    from typing import Dict, List

    env = {
        "__builtins__": {"str": str, "float": float, "all": all, "print": lambda *a: None},
        "List": List,
        "Dict": Dict,
    }
    exec(compile(ast.Module(body=fs, type_ignores=[]), str(path), "exec"), env)
    return {f.name: env[f.name] for f in fs}


def projections():
    m = metrics()
    cards = {
        r["id"]: r
        for r in map(
            json.loads,
            (Path(__file__).resolve().parents[1] / "catalog" / "osworld.jsonl").read_text().splitlines(),
        )
    }
    for item, app, path, mode, spec, sha in read():
        ident = item["id"]
        pc = cards[ident]
        if (pc["sha256"], pc["voice"]) != (sha, spec["file"]):
            raise ValueError("changed task definition")
        ev = item["evaluator"]
        key = ev["func"]
        if not isinstance(key, str) or key not in m:
            continue
        rules = ev["expected"]["rules"]
        if key == "exact_match":
            good = rules["expected"]
            bad = "__not_equal__"
        elif key == "match_in_list":
            good = rules["expected"][0]
            bad = "__not_listed__"
        else:
            good = " ".join(rules.get("include") or ["ok"])
            bad = (rules.get("exclude") or ["__incomplete__"])[0]
        fn = m[key]
        if (fn(good, rules), fn(bad, rules)) != (1.0, 0.0):
            raise AssertionError(ident)
        yield dict(
            id="os-" + ident,
            prompt=spec["text"],
            voice=spec["file"],
            group=app,
            metric=key,
            method=fn,
            rules=rules,
            good=good,
            bad=bad,
            target="初版工作副本",
            alternate="修订工作副本",
            change="改在修订副本里完成，原来的副本不要再动。",
        )


if __name__ == "__main__":
    from collections import Counter

    print(json.dumps(Counter(r["metric"] for r in projections())))
