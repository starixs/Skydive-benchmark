"""Aggregate per-voice ASR and routing diagnostics for the actual release audio."""

import sys
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from asr_audit import edits, norm
from library import enc, it, read, write
from policies import revised
from speakers import KEYS, NAMES
from voice_assets import spec


def make_summary():
    texts = {r["clip"]: r for r in it("catalog/utterances.jsonl")}
    both = []
    groups = {}
    for j, key in enumerate(KEYS):
        expected = {r["clip"]: r for r in it("catalog/" + ["zh-audio", "zh-yunxi"][j] + ".jsonl")}
        data = list(it("results/" + ["sensevoice", "sensevoice-yunxi"][j] + ".jsonl"))
        values = {r["clip"]: r for r in data}
        if len(data) != len(texts) or set(values) != set(texts):
            raise ValueError("voice inventory")
        for r in data:
            k = r["clip"]
            x = norm(texts[k]["text"])
            y = norm(r["transcript"])
            if (
                r["chars"] != len(x)
                or edits(x, y) != r["edits"]
                or r["speaker"] != NAMES[j]
                or r["sha256"] != expected[k]["sha256"]
                or r["mp3"] != expected[k]["mp3_sha256"]
            ):
                raise ValueError("ASR source mismatch " + k)
        both.extend(data)
        errors = sum(r["edits"] for r in data)
        chars = sum(r["chars"] for r in data)
        group = dict(
            speaker=NAMES[j],
            clips=len(data),
            edits=errors,
            char_count=chars,
            cer=round(errors / chars, 6),
            exact=sum(r["edits"] == 0 for r in data),
            high_error_slots=sum(r["edits"] > 0.3 * r["chars"] for r in data),
        )
        for part in ["dev", "test"]:
            gold = read("cases/" + part + "-gold.json")
            observations = []
            non = []
            for c in it("cases/" + part + ".jsonl"):
                raw = c["utterance"]
                ctx = c["context"]
                who = "other" if any(n in ctx for n in ["旁人", "背景"]) else "owner"
                clip = spec(raw, who)["clip"]
                if raw.startswith("（"):
                    non.append(c["id"])
                    continue
                r = values[clip]
                s = r["transcript"]
                x = dict(
                    id=c["id"],
                    clip=clip,
                    heard=s,
                    ref=raw,
                    gold=gold[c["id"]],
                    clean=revised(ctx, raw),
                    asr=revised(ctx, s),
                )
                observations.append(x)
            group[part] = dict(
                n=len(observations),
                nonspoken=non,
                text=sum(r["clean"] == r["gold"] for r in observations),
                asr=sum(r["asr"] == r["gold"] for r in observations),
                changed=[r for r in observations if r["clean"] != r["asr"]],
            )
        groups[key] = group
    report = dict(
        engine="travisvn/openai-edge-tts",
        model="csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17",
        revision="2365baeacb507f821a0c8120fcee3d484dba7a07",
        itn=True,
        clips=len(both),
        slots=len(texts),
        char_count=sum(t["chars"] for t in both),
        edits=sum(t["edits"] for t in both),
        exact=sum(t["edits"] == 0 for t in both),
        per_voice=groups,
    )
    report["cer"] = round(report["edits"] / report["char_count"], 6)
    write("results/voice-summary.json", report)
    return report


if __name__ == "__main__":
    print(enc(make_summary()))
