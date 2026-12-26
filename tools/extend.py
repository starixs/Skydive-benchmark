"""Validate and compile a new text-only review pack. Never contacts TTS or edits production files."""

import argparse
import json
import sys
import tempfile
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from build import check

from library import (
    MODES,
    enc,
    expected,
    h,
    it,
    jl,
    public,
    safe_group,
    split,
    strict_json,
    track,
    write,
)
from speakers import KEYS, default_voice
from voice_assets import spec


def expansion(source, out):
    rows = list(it(P(source).resolve(), strict=True))
    dest = P(out).resolve()
    if not rows:
        raise ValueError("新增题库为空")
    if dest.exists():
        raise FileExistsError("请指定新的输出目录")
    current = list(it("cases/seeds.jsonl"))
    check(current + rows, {v["id"]: v for v in it("sources/registry.jsonl")})
    old = {s["clip"]: s for s in it("catalog/utterances.jsonl")}
    new = {}
    for s in rows:
        for k in ("prompt", "change", "append"):
            v = spec(s[k])
            if v["clip"] in old:
                continue
            if not 1 <= len(v["text"]) <= 180:
                raise ValueError("台词长度 " + s["id"])
            new[v["clip"]] = {k: v[k] for k in ("clip", "text", "actor")}
    if set(old) & set(new):
        raise ValueError("id collision")
    identifiers = set(new) | set(old)
    pub = []
    private = []
    spoken = []
    for s in rows:
        for m in MODES:
            p = public(s, m)
            pub.append(p)
            private.append(expected(s, m))
            copy = strict_json(enc(p))
            for e in copy["steps"]:
                if "wav" in e:
                    k = P(e.pop("wav")).stem
                    if k not in identifiers:
                        raise ValueError("unindexed speech " + k)
                    e["transcript"] = (new.get(k) or old[k])["text"]
            spoken.append(copy)
    # The controller alone sees the event schedule. No writes to the release bank.
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as parent:
        tmp = P(parent) / "review"
        tmp.mkdir()
        jl(tmp / "controller.jsonl", pub)
        jl(tmp / "transcript-preview.jsonl", spoken)
        jl(tmp / "rubrics.jsonl", private)
        jl(tmp / "new-utterances.jsonl", new.values())
        jl(tmp / "new-seeds.jsonl", rows)
        jl(
            tmp / "partitions.jsonl",
            (
                {
                    "id": s["id"],
                    "group": safe_group(s),
                    "partition": split(s),
                    "track": track(s),
                    "speaker": KEYS[default_voice(s["id"])],
                }
                for s in rows
            ),
        )
        result = dict(
            status="text_review_only",
            source_digest=h(P(source).read_bytes()),
            new_tasks=len(rows),
            scripts=len(pub),
            new_speech_slots=len(new),
            voice_renders_needed=2 * len(new),
            network=False,
            used_answer_keys_as_input=False,
        )
        write(tmp / "summary.json", result)
        tmp.rename(dest)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file", type=P)
    p.add_argument("out", type=P)
    q = p.parse_args()
    try:
        print(json.dumps(expansion(q.file, q.out), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
