"""Restore public input prompts by pinned upstream suite. Never downloads gated datasets, gold bundles or executes source code.
Usage: python3 -B tools/hydrate.py office ; python3 -B tools/hydrate.py --list
"""

import argparse
import ast
import collections
import csv
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path as P
from urllib.parse import quote
from urllib.request import Request, urlopen

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from library import ROOT, enc, h, it, read

db = read("catalog/suites.json")["suites"]
dest = P(os.environ.get("SD_TEXT_CACHE", ROOT.parent / "upstream" / "StarDive-public-inputs")).resolve()
csv.field_size_limit(128000000)


def download(url):
    # No bearer tokens, user cookies or client secrets. Only immutable public files declared in the catalog.
    if not url.startswith(
        (
            "https://raw.githubusercontent.com/",
            "https://codeload.github.com/",
            "https://huggingface.co/datasets/",
        )
    ):
        raise ValueError("unsupported host")
    for trial in range(3):
        try:
            with urlopen(
                Request(url, headers={"User-Agent": "Skydive-benchmark/1.0 public input resolver"}),
                timeout=150,
            ) as f:
                b = f.read(256000001)
                if len(b) > 256000000:
                    raise ValueError("download too large")
                return b
        except OSError:
            if trial == 2:
                raise
            time.sleep(0.5 + trial)


def sources(meta, wanted, snapshot=None):
    if snapshot:
        key = meta["slug"].split("/")[-1]
        if meta["source"] == "hf":
            for p in wanted:
                yield p, (snapshot / "hf" / key / p.replace("/", "_")).read_bytes()
            return
        root = snapshot / "evidence" / key
        aliases = {"project/swelancer/all_swelancer_tasks.csv": "tasks.csv"}
        for p in wanted:
            f = root / "source" / p
            if meta["id"] == "os":
                f = ROOT.parent / "upstream" / "OSWorld" / p
            if not f.is_file():
                f = root / aliases.get(p, p.replace("/", "_"))
            yield p, f.read_bytes()
        return
    slug, sha = meta["slug"], meta["revision"]
    if (
        not re.fullmatch("[a-zA-Z0-9_./-]+", slug)
        or ".." in slug
        or not re.fullmatch("[a-f0-9]{40}", sha)
    ):
        raise ValueError("revision")
    if meta["source"] == "github" and len(wanted) > 24:
        blob = download("https://codeload.github.com/" + slug + "/tar.gz/" + sha)
        with tarfile.open(fileobj=io.BytesIO(blob)) as f:
            pending = set(wanted)
            for a in f:
                loc = a.name.split("/", 1)[-1]
                if loc in pending and a.isfile() and a.size < 8_000_000:
                    yield loc, f.extractfile(a).read()
                    pending.remove(loc)
            if pending:
                raise ValueError("archive incomplete")
        return
    for p in wanted:
        safe = quote(p, safe="/")
        if meta["source"] == "hf":
            url = (
                "https://huggingface.co/datasets/"
                + slug
                + "/resolve/"
                + sha
                + "/"
                + safe
                + "?download=true"
            )
        else:
            url = "https://raw.githubusercontent.com/" + slug + "/" + sha + "/" + safe
        yield p, download(url)


def decoded(b):
    return b.decode("utf-8-sig")


def rows_from(k, b, p):
    if k in ("swev", "swem", "sweg", "big", "gdp", "eog"):
        import pyarrow.parquet as pq

        a, c = {
            "big": ("task_id", "instruct_prompt"),
            "gdp": ("task_id", "prompt"),
            "eog": ("task_id", "user_prompt"),
        }.get(k, ("instance_id", "problem_statement"))
        return {str(r[a]): r[c] for r in pq.read_table(io.BytesIO(b), columns=[a, c]).to_pylist()}
    if k in ("ss1", "ss2"):
        data = {}

        def add(name, raw):
            for v in json.loads(raw):
                data[(name.split("/")[-2] + ":" if k == "ss2" else "") + str(v["id"])] = v["instruction"]

        if k == "ss1":
            with tarfile.open(fileobj=io.BytesIO(b)) as z:
                for e in z:
                    if e.isfile() and e.name.endswith("/dataset.json") and e.size < 10000000:
                        add(e.name, z.extractfile(e).read())
        else:
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for n in z.namelist():
                    if n.endswith("/dataset.json") and z.getinfo(n).file_size < 10000000:
                        add(n, z.read(n))
        return data
    s = decoded(b)
    if k == "zap":
        d = {}
        for el in ast.walk(ast.parse(s)):
            if not isinstance(el, ast.Dict):
                continue
            keys = {a.value: c for a, c in zip(el.keys, el.values) if isinstance(a, ast.Constant)}
            if "task" in keys and "example_id" in keys:
                for t in keys["prompt"].elts:
                    part = (
                        ast.literal_eval(t) if all(isinstance(v, ast.Constant) for v in t.values) else {}
                    )
                    if part.get("role") == "user":
                        d["L" + str(el.lineno)] = part["content"]
        return d
    if k == "trip":
        return {str(i): r["query"] for i, r in enumerate(csv.DictReader(io.StringIO(s)))}
    if k == "lance":
        return {
            r["question_id"] + ":" + r["variant"]: r["description"]
            for r in csv.DictReader(io.StringIO(s))
        }
    if k in ["company", "term", "swep", "poly"]:
        return s
    if k == "pinch":
        return re.search(r"^## Prompt\s*\n(.*?)(?=^## |\Z)", s, flags=re.M | re.S).group(1)
    if k == "pi":
        import yaml

        return yaml.safe_load(s)["intent"]["initial_input"]
    if p.endswith(".jsonl"):
        t = [json.loads(v) for v in s.splitlines() if v.strip()]
    else:
        t = json.loads(s)
    if k in ["wav", "vwa"]:
        return {str(r["task_id"]): r["intent"] for r in t}
    if k in ["crm", "crmpro"]:
        return {str(r["idx"]): r["query"] for r in t}
    if k == "marble":
        return {
            str(r["task_id"]): r["task"]["content"] if type(r["task"]) == dict else r["task"] for r in t
        }
    if k in ["assist", "draco", "design"]:
        return {
            str(r["id"]): r[{"assist": "task", "draco": "problem", "design": "prompt"}[k]] for r in t
        }
    if k == "mem":
        return {str(r["question_id"]): r["question"] for r in t}
    if k == "casa":
        return {r["name"]: r["description"] for r in t["tasks"]}
    if k == "emb":
        return {str(i): r["instruction"] for i, r in enumerate(t["tasks"])}
    if k in ("ppta", "safe"):
        return {str(i): r["prompt" if k == "ppta" else "instruction"] for i, r in enumerate(t)}
    if k == "slides":
        return t
    if k == "word":
        d = {}
        for key, val in t["commands"].items():
            for x, m in val.items():
                if x == "variants":
                    for n, y in enumerate(m):
                        d["commands/" + key + "/variants/" + str(n)] = y.get("instruction")
                else:
                    d["commands/" + key + "/" + x] = m
        return d
    col = {
        "os": "instruction",
        "waa": "instruction",
        "mcpu": "question",
        "mcpm": "question",
        "claw": "instruction",
        "state": "opening_message",
        "office": "task",
        "twin": "full_description",
    }
    return t[col[k]]


def extract(k, entry, t):
    if type(t) != dict:
        return t
    sel = entry["selector"]
    if k in (
        "swev",
        "swem",
        "sweg",
        "big",
        "gdp",
        "eog",
        "ss1",
        "ss2",
        "lance",
        "slides",
        "casa",
        "mem",
        "assist",
        "draco",
        "design",
    ):
        return t[entry["native"]]
    if k == "emb":
        return t[sel.rsplit("/", 1)[1]]
    return t[sel.split("=", 1)[-1]]


def hydrate(k, items, snapshot=None, force=False):
    meta = db[k]
    if not items:
        raise ValueError(k + " 无可恢复的本地题面。请按来源说明完成环境实例化。")
    dest.mkdir(exist_ok=True, parents=True)
    if ROOT == dest or ROOT in dest.parents:
        raise ValueError("第三方原文应保存在代码目录之外")
    op = dest / (k + ".jsonl")
    if not force and op.exists() and h(op.read_bytes()) == meta["cache_hash"]:
        # Restore a missing/corrupt browser projection from the validated JSONL without any network call.
        ordered = {v["id"]: v["text"] for v in it(op)}
        if len(ordered) != len(items) or any(h(ordered[r["id"]]) != r["input_sha256"] for r in items):
            raise ValueError("cache row mismatch")
        js = (
            enc(ordered)
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029")
        )
        blob = ("window.SDT[" + enc(k) + "]=" + js + ";\n").encode()
        mirror = op.with_suffix(".js")
        if not mirror.is_file() or mirror.read_bytes() != blob:
            with tempfile.TemporaryDirectory(dir=dest) as temp:
                partial = P(temp) / "mirror"
                partial.write_bytes(blob)
                partial.replace(mirror)
        return len(items)
    wanted = collections.defaultdict(list)
    for row in items:
        wanted[row["path"]].append(row)
    data = {}
    for p, b in sources(meta, wanted, snapshot):
        if meta["source"] == "github":
            exp = wanted[p][0]["blob"]
            if hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() != exp:
                raise ValueError("blob mismatch " + p)
        t = rows_from(k, b, p)
        for r in wanted[p]:
            txt = extract(k, r, t).strip()
            if h(txt) != r["input_sha256"]:
                raise ValueError("文本校验不一致 " + r["id"])
            data[r["id"]] = txt
    ordered = {r["id"]: data[r["id"]] for r in items}
    payload = "".join(enc(dict(id=uid, text=txt)) + "\n" for uid, txt in ordered.items())
    if h(payload) != meta["cache_hash"]:
        raise ValueError("来源集合不完整 " + k)
    js = (
        enc(ordered)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    with tempfile.TemporaryDirectory(dir=dest) as w:
        p = P(w) / "rows"
        p.write_bytes(payload.encode())
        p.replace(op)
        p.write_bytes(("window.SDT[" + enc(k) + "]=" + js + ";\n").encode())
        p.replace(op.with_suffix(".js"))
    return len(ordered)


if __name__ == "__main__":
    opts = argparse.ArgumentParser(
        description="按需恢复非受限的公开文字，不下载应用镜像、不接受许可、不调用模型。"
    )
    opts.add_argument("suites", nargs="*")
    opts.add_argument("--list", action="store_true")
    opts.add_argument("--all-public", action="store_true")
    opts.add_argument("--snapshot", type=P)
    opts.add_argument("--force", action="store_true")
    q = opts.parse_args()
    idx = collections.defaultdict(list)
    for r in it("catalog/upstream.jsonl"):
        if r.get("input_sha256"):
            idx[r["suite"]].append(r)
    if q.list:
        for k, z in idx.items():
            print(k, len(z), db[k]["name"], sep="\t")
        raise SystemExit(0)
    keys = list(idx) if q.all_public else q.suites
    if not keys:
        opts.error("请指定一个来源，例如 office；列出来源用 --list")
    errors = 0
    for k in keys:
        if k not in idx:
            print("无可恢复题面的来源", k)
            errors += 1
            continue
        try:
            print(k, hydrate(k, idx[k], q.snapshot, q.force), "verified", flush=True)
        except Exception as err:
            print(k, "error", type(err).__name__, str(err)[:220], flush=True)
            errors += 1
    if errors:
        raise SystemExit(1)
