"""Build an immutable pair of voice banks from a completed openai-edge-tts run. No network calls."""

import argparse
import collections
import json
import os
import shutil
import sys
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from library import enc, h, it, read, track
from speakers import FOLDERS, KEYS, NAMES, PACKED, default_voice
from voice_assets import inspect


def pair_key(r):
    return r["clip"], r["speaker"]


def dump(f, obj):
    f.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def jlines(f, rows):
    f.write_bytes("".join(enc(v) + "\n" for v in rows).encode())


def link(a, b):
    if b.is_file():
        if h(a.read_bytes()) == h(b.read_bytes()):
            return
        raise ValueError("candidate location in use")
    try:
        os.link(a, b)
    except OSError:
        shutil.copyfile(a, b)


def package(d, dest, include_pcm=True, manifest=None):
    dest = dest.resolve()
    if dest == ROOT:
        raise ValueError("use an independent release staging directory")
    txt = {r["clip"]: r for r in it(manifest.resolve() if manifest else "catalog/utterances.jsonl")}
    pronunciation = read("catalog/pronunciation.json")
    expected = {(k, v) for k in txt for v in NAMES}
    meta = {pair_key(x): x for x in it(d / "rendered.jsonl")}
    final = {pair_key(x): x for x in it(d / "audit.jsonl")}
    if not set(meta) >= expected or not set(final) >= expected:
        raise ValueError("incomplete pair coverage")
    for name in ("catalog", "results", "media"):
        (dest / name).mkdir(exist_ok=True, parents=True)
    n = 0
    hours = []
    peaks = []
    for v, speaker in enumerate(NAMES):
        directory = dest / "media" / PACKED[v]
        directory.mkdir(exist_ok=True)
        if include_pcm:
            (dest / "media" / FOLDERS[v]).mkdir(exist_ok=True)
        waves = []
        audio = []
        asr = []
        duration = 0
        for k, t in sorted(txt.items()):
            r = meta[k, speaker]
            a = final[k, speaker]
            mp3 = d / "speech" / speaker / (k + ".mp3")
            wav = d / "pcm" / speaker / (k + ".wav")
            if (
                r["text_hash"] != h(t["text"])
                or h(mp3.read_bytes()) != r["sha256"]
                or r["sha256"] != a["mp3"]
            ):
                raise ValueError("voice content drift " + k)
            spoken = pronunciation.get(k, {}).get("spoken", t["text"])
            if r.get("tts_hash", r["text_hash"]) != h(spoken):
                raise ValueError("spoken form drift " + k)
            r["tts_hash"] = h(spoken)
            w = inspect(wav)
            if w != {f: a[f] for f in w} or abs(float(r["seconds"]) - w["seconds"]) > 0.001:
                raise ValueError(k)
            link(mp3, directory / mp3.name)
            if include_pcm:
                link(wav, dest / "media" / FOLDERS[v] / wav.name)
            waves.append(
                dict(
                    **t,
                    **w,
                    file="media/" + FOLDERS[v] + "/" + wav.name,
                    speaker=speaker,
                    engine=r["engine"],
                    speed=r["speed"],
                    sample_rate=16000,
                    mp3_sha256=r["sha256"],
                )
            )
            audio.append(dict(**r, file="media/" + PACKED[v] + "/" + mp3.name, profile="portable"))
            asr.append(a)
            duration += w["seconds"]
            peaks.append(w["peak"])
            n += 1
        jlines(dest / "catalog" / ("zh-audio.jsonl", "zh-yunxi.jsonl")[v], waves)
        jlines(dest / "catalog" / ("portable-audio.jsonl", "portable-yunxi.jsonl")[v], audio)
        jlines(dest / "results" / ("sensevoice.jsonl", "sensevoice-yunxi.jsonl")[v], asr)
        hours.append(duration / 3600)
    sid = {s["id"]: KEYS[default_voice(s["id"])] for s in it("cases/seeds.jsonl")}
    counts = collections.defaultdict(collections.Counter)
    for r in it("cases/seeds.jsonl"):
        counts[track(r)][sid[r["id"]]] += 1
    desc = dict(
        engine="travisvn/openai-edge-tts",
        revision=next(iter(meta.values()))["commit"],
        edge_tts=next(iter(meta.values()))["edge_tts"],
        language="zh-CN",
        speed=1.0,
        native_sample_rate=24000,
        pcm_sample_rate=16000,
        original_slots=len(txt),
        pronunciation_slots=len(set(pronunciation) & set(txt)),
        unique_strings=len({r["text"] for r in txt.values()}),
        mp3_files=n,
        pcm_derivatives=n,
        voice_hours={nm: round(hr, 4) for nm, hr in zip(NAMES, hours)},
        paired_clips=len(txt),
        unique_audio_hashes=len({meta[key]["sha256"] for key in expected}),
        by_voice={sp: len(txt) for sp in NAMES},
        non_silent=n,
        decoded=n,
        sha256_matches=n,
        min_pcm_peak=min(peaks),
        total_hours=round(sum(hours), 4),
        primary_count=dict(collections.Counter(sid.values())),
        by_track=counts,
    )
    if manifest:
        desc.pop("primary_count")
        desc.pop("by_track")
        dump(dest / "results/increment-check.json", desc)
    else:
        dump(dest / "results/portable-check.json", desc)
        dump(dest / "catalog/voice-assignments.json", sid)
    print(enc(desc))


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("candidate", type=P)
    q.add_argument("out", type=P)
    q.add_argument("--manifest", type=P)
    q.add_argument("--without-pcm", action="store_true")
    a = q.parse_args()
    package(a.candidate.resolve(), a.out, not a.without_pcm, a.manifest)
