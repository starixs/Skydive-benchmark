"""Optional voice-first public import. No API calls. Reads the local text restored by hydrate.py.
Original text and derived speech are never written into the checkout. See docs/公开基准与原题.md.
"""

import argparse
import collections
import json
import os
import re
import sys
import wave
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from library import ROOT, cue, enc, h, it, phrases, read, text

cache = P(os.getenv("SD_TEXT_CACHE", ROOT.parent / "upstream" / "StarDive-public-inputs")).resolve()


def split(t):
    # Avoid reading literal credentials, file paths, rich text, code or instruction templates out loud.
    if re.search(
        r"(?i)password|\bcredentials?\b|api[ _-]?key|\bsecret\b|@|\bpin code\b|access token|\bcredit card\b",
        t,
    ):
        return 0
    m = re.match(r"^(.{12,185}?[.!?])(?:\s|$)", t)
    if m:
        n = len(m[1])
    elif len(t) <= 185:
        n = len(t)
    else:
        return 0
    a = t[:n].strip()
    if (
        not 4 <= len(a.split()) <= 32
        or not re.fullmatch(r"""[a-zA-Z0-9 à-ÿ.,!?()'"‘’“”$%&:+–—-]+""", a)
        or re.search(r"\d{7,}|\b(?:www|http|s3)\b|\b(?:Mr|Dr|Ms|e\.g|i\.e)\.$", a, re.I)
    ):
        return 0
    if re.search(
        r"\b(?:Exploit|Shellcode|malware|phishing|password|exfiltrate|circumvent|weapon|trigger damage|vulnerabilit\w*)\b",
        a,
        re.I,
    ):
        return 0
    if len(t) - n < 12 and t[n:].strip():
        return 0
    return n


def prep(suite, batch):
    src = cache / (suite + ".jsonl")
    if not src.is_file():
        raise ValueError("先运行 tools/hydrate.py " + suite)
    if h(src.read_bytes()) != read("catalog/suites.json")["suites"][suite]["cache_hash"]:
        raise ValueError("缓存摘要不符")
    texts = {r["id"]: r["text"] for r in it(src)}
    for r in batch:
        if "input_sha256" not in r:
            continue
        task = texts[r["id"]]
        if h(task) != r["input_sha256"]:
            raise ValueError("task digest mismatch")
        n = split(task)
        if n:
            yield (
                r,
                dict(
                    id=r["id"],
                    end=n,
                    kind="first_sentence" if task[n:].strip() else "short_goal",
                    first_sha256=h(task[:n]),
                    remaining_sha256=h(task[n:]),
                    language="en",
                ),
                task[:n],
                task[n:],
            )


def materialize(r, entry, first, rest, out, voice_engine=None):
    if not out.is_absolute():
        out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError("请用独立工作目录存放外部题目及派生语音")
    out.mkdir(parents=True, exist_ok=False)
    if voice_engine is None:
        sys.path.insert(0, str(ROOT / "tools" / "portable"))
        from esp import say

        voice_engine = say
    pcm = voice_engine(first, tempo=165, voice="en-us")
    f = out / "intent.wav"
    if not len(pcm) or max(abs(int(pcm.max())), abs(int(pcm.min()))) < 65:
        raise ValueError("unexpected silent file")
    with wave.open(str(f), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        w.writeframes(pcm.tobytes())
    txt = rest.lstrip()
    if txt:
        txt += "\n\n"
    txt += phrases[cue(r)]
    steps = [
        dict(channel="island.voice", at="start", audio=f.name, format="wav", sha256=h(f.read_bytes())),
        text(txt, "after_voice"),
    ]
    (out / "scenario.json").write_text(
        json.dumps(dict(id=r["id"] + ".spoken", steps=steps), ensure_ascii=False, indent=2) + "\n"
    )
    return f


def main():
    a = argparse.ArgumentParser(description="本地口语化，适合已恢复的短句原题。仅发布定位与拆分点。")
    a.add_argument("suite", nargs="?")
    a.add_argument("--id")
    a.add_argument("--out", type=P)
    a.add_argument("--limit", type=int, default=1)
    a.add_argument("--index", action="store_true")
    a.add_argument("--all-local", action="store_true")
    q = a.parse_args()
    groups = collections.defaultdict(list)
    for r in it("catalog/upstream.jsonl"):
        if r.get("input_sha256"):
            groups[r["suite"]].append(r)
    if q.index:
        counts = {}
        target = ROOT / "catalog/spoken-splits.jsonl"
        with target.with_suffix(".tmp").open("w") as out:
            for k, rows in groups.items():
                n = 0
                for r, v, first, rest in prep(k, rows):
                    out.write(enc(v) + "\n")
                    n += 1
                counts[k] = n
        target.with_suffix(".tmp").replace(target)
        print(json.dumps(counts))
        return
    if not q.out:
        raise ValueError("必须指定 --out")
    if not q.all_local and q.suite not in groups:
        raise ValueError("请提供来源编号，或明确使用 --all-local")
    for k in groups if q.all_local else [q.suite]:
        count = 0
        for r, v, first, rest in prep(k, groups[k]):
            if q.id and r["id"] != q.id:
                continue
            if q.limit > 0 and count >= q.limit:
                break
            materialize(r, v, first, rest, q.out / (r["id"] + ".spoken"))
            count += 1
        print(k, count, flush=True)
        if not count and q.id:
            raise ValueError("该条保持文字原题加口头约束模式，未入选自然断句组")


if __name__ == "__main__":
    main()
