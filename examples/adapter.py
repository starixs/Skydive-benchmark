#!/usr/bin/env python3
"""A two-scenario, rule-based example adapter. Does not import the grader or use a gold file."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


def answer(row, ignore=False):
    b = row["brief"]
    d = row["data"]
    sources = d["sources"]
    turns = b["turns"]
    for t in turns:
        if "media" in t:
            f = Path(t["media"])
            if f.is_absolute() or ".." in f.parts or f.is_symlink():
                raise ValueError("unsafe media reference")
            if hashlib.sha256(f.read_bytes()).hexdigest() != t["sha256"]:
                raise ValueError("corrupt media")
        if "text" not in t:
            raise ValueError("示例适配器使用 transcript 模式。audio 模式请接入待测 ASR。")
    speech = [t["text"] for t in turns if t["channel"] == "语音转写"]
    latest = speech[0] if ignore else speech[-1]
    extended = any(t["channel"] == "文字" for t in turns)
    e = None
    w = {}
    if "货价元" in d["columns"]:
        pickup = "自提" in latest or "去取" in latest
        choices = sorted((r[0] + r[3 if pickup else 1], k) for k, r in sources.items() if r[2])
        amt, k = choices[0]
        out = [k, amt]
        proof = [v for _, v in choices]
        if extended:
            val, j = choices[1]
            e = [j, val, "缺货"]
            proof.extend(k for k, r in sources.items() if not r[2])
    elif "数值页每分" in d["columns"]:
        lot = "包二" if "包二" in latest else "包一"
        common = next(v for t, g, v in sources.values() if t == "原要求")
        cutoff = next((v for t, g, v in sources.values() if t == "澄清函" and g == lot), common)
        actual = next(v for t, g, v in sources.values() if t == "实测")
        out = actual - cutoff
        proof = list(sources)
        if extended:
            e = cutoff
        w = {"response": {"lot": lot, "minimum": e, "delta": out}}
    else:
        raise ValueError("样例仅处理两种字段结构。")
    return {"answer": out, "extra": e, "evidence": proof, "writes": w}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "kind", nargs="?", choices=["aligned", "ignore-change", "missing"], default="aligned"
    )
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    inp = a.input.resolve() if a.input else None
    out = a.out.resolve() if a.out else None
    if inp:
        os.chdir(inp.parent)
    src = inp.open(encoding="utf-8") if inp else sys.stdin
    dst = out.open("x", encoding="utf-8") if out else sys.stdout
    for i, s in enumerate(src):
        x = json.loads(s)
        if a.kind == "missing" and i == 0:
            continue
        print(
            json.dumps(
                dict(id=x["id"], prediction=answer(x, a.kind == "ignore-change")), ensure_ascii=False
            ),
            file=dst,
        )
    if out:
        dst.close()
    if inp:
        src.close()
