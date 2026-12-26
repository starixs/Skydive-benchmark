"""Create optional case-specific English voice stimuli locally. Never fetch, execute or publish tasks."""

import argparse
import collections
import hashlib
import json
import sys
import tempfile
import wave
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from library import enc, it, strict_json
from spoken import ROOT, cache, prep

sys.path.insert(0, str(ROOT / "tools" / "portable"))


def check(f):
    with wave.open(str(f)) as w:
        if (w.getsampwidth(), w.getnchannels(), w.getframerate()) != (2, 1, 16000):
            raise ValueError("format")
        duration = round(w.getnframes() / w.getframerate(), 4)
        if not 0.2 <= duration <= 60:
            raise ValueError("duration")
    return dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(), seconds=duration)


def synth(first, f):
    import numpy as np

    from esp import say

    snd = say(first, tempo=165, voice="en-us")
    if len(snd) < 3200 or np.max(abs(snd.astype("int32"))) < 75:
        raise ValueError("empty voice")
    with tempfile.TemporaryDirectory(dir=f.parent) as t:
        d = P(t) / "v.wav"
        with wave.open(str(d), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            w.writeframes(snd.tobytes())
        check(d)
        d.replace(f)


def audit(keys):
    """Recheck the entire local cache using only the standard library. Do not send or record prompts."""
    groups = collections.defaultdict(list)
    selected = set(keys)
    for r in it("catalog/upstream.jsonl"):
        if "input_sha256" in r and r["suite"] in selected:
            groups[r["suite"]].append(r)
    if selected != set(groups):
        raise ValueError("未知来源或未恢复原题")
    rows = {r["id"]: r for r in it("catalog/spoken-splits.jsonl")}
    directory = (cache / "speech").resolve()
    if directory.parent != cache.resolve():
        raise ValueError("语音目录不能重定向")
    seen = {}
    total = collections.Counter()
    summary = {}
    for group in sorted(groups):
        idx = directory / (group + ".json")
        if idx.is_symlink():
            raise ValueError("索引路径异常")
        records = strict_json(idx.read_text(encoding="utf8"))
        mirror = idx.with_suffix(".js")
        if (
            mirror.is_symlink()
            or mirror.read_text(encoding="utf8")
            != "window.SDV[" + enc(group) + "]=" + enc(records) + ";\n"
        ):
            raise ValueError("语音试听索引与清单不符 " + group)
        checked = set()
        clips = set()
        for r, entry, first, rest in prep(group, groups[group]):
            if rows.get(r["id"]) != entry:
                raise ValueError("分句变化 " + r["id"])
            key = entry["first_sha256"]
            if key not in seen:
                wav = directory / (key + ".wav")
                if wav.is_symlink():
                    raise ValueError("拒绝间接音频引用")
                seen[key] = check(wav)
            if records.get(r["id"]) != dict(first=key, end=entry["end"], **seen[key]):
                raise ValueError("听辨文件与索引不符 " + r["id"])
            checked.add(r["id"])
            clips.add(key)
            total[entry["kind"]] += 1
        if checked != set(records):
            raise ValueError("语音清单覆盖不符 " + group)
        summary[group] = dict(rows=len(checked), unique_clips=len(clips))
    expected = {k for k in rows if k.split("-")[0] in selected}
    if len(expected) != sum(total.values()):
        raise ValueError("原始分句清单数量变化")
    return dict(
        scope="Locally generated English source overlays, excluded from Git. Cross-source clip hashes deduplicated.",
        suites=len(summary),
        text_rows=sum(total.values()),
        distinct_openings=len(seen),
        hours=round(sum(v["seconds"] for v in seen.values()) / 3600, 4),
        kind=total,
        verified_mono_hz=16000,
        by_suite=summary,
    )


def create(keys):
    if cache == ROOT or ROOT in cache.parents:
        raise ValueError("原题语音请留在项目外部的私有缓存")
    subjects = collections.defaultdict(list)
    for r in it("catalog/upstream.jsonl"):
        if "input_sha256" in r and r["suite"] in keys:
            subjects[r["suite"]].append(r)
    parts = {q["id"]: q for q in it("catalog/spoken-splits.jsonl")}
    directory = cache / "speech"
    directory.mkdir(exist_ok=True, parents=True)
    seen = {}
    n = 0
    for k in keys:
        if k not in subjects:
            raise ValueError("无可用文字，请使用 hydrate.py --list 查看可用清单")
        records = {}
        index = directory / (k + ".json")
        for row, entry, first, rest in prep(k, subjects[k]):
            if entry != parts[row["id"]]:
                raise ValueError("split drift")
            key = entry["first_sha256"]
            f = directory / (key + ".wav")
            if key not in seen:
                if not f.is_file():
                    synth(first, f)
                seen[key] = check(f)
            records[entry["id"]] = dict(first=key, end=entry["end"], **seen[key])
        payload = enc(records)
        index.write_text(payload)
        index.with_suffix(".js").write_text("window.SDV[" + enc(k) + "]=" + payload + ";\n")
        n += len(records)
        print(k, len(records), n, "rows", len(seen), "clips", flush=True)
    print("complete", n, len(seen), round(sum(v["seconds"] for v in seen.values()) / 3600, 3), "hours")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("suites", nargs="*")
    args.add_argument("--all-local", action="store_true")
    args.add_argument("--audit", action="store_true", help="仅复核本机已有的语音和分句索引，不合成")
    a = args.parse_args()
    keys = (
        list(dict.fromkeys(q["id"].split("-")[0] for q in it("catalog/spoken-splits.jsonl")))
        if a.all_local
        else a.suites
    )
    if not keys:
        args.error("至少指定一个来源，需要本地已恢复的题面")
    if a.audit:
        print(json.dumps(audit(keys), ensure_ascii=False, indent=2))
    else:
        create(keys)
