"""Verify the mp3 stream bytes, resample without speaking, and audit the two channels identically."""

import argparse
import io
import json
import sys
import time
import wave
from pathlib import Path as P

import numpy as np
import soundfile as sf
import soxr

ROOT = P(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from asr_audit import edits, norm
from library import enc, h, it

SPEAKERS = ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural")


def verify_model(asr_dir):
    import sherpa_onnx as sr

    for f, digest in [
        ("model.int8.onnx", "c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51"),
        ("tokens.txt", "f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc"),
    ]:
        if h((asr_dir / f).read_bytes()) != digest:
            raise ValueError("unexpected model " + f)
    return sr.OfflineRecognizer.from_sense_voice(
        model=str(asr_dir / "model.int8.onnx"),
        tokens=str(asr_dir / "tokens.txt"),
        num_threads=2,
        language="zh",
        use_itn=True,
    )


def decode(data):
    a, rate = sf.read(io.BytesIO(data), dtype="float32")
    if rate != 24000 or len(a) < 4000 or a.ndim != 1 or not np.isfinite(a).all():
        raise ValueError("not 24 kHz mono")
    pcm = soxr.resample(a, rate, 16000, quality="HQ")
    pcm = np.rint(np.clip(pcm, -1, 1) * 32767).astype("<i2")
    peak = int(np.max(np.abs(pcm.astype("int32"))))
    if peak < 100:
        raise ValueError("silent")
    raw = io.BytesIO()
    with wave.open(raw, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        out.writeframes(pcm.tobytes())
    return raw.getvalue(), peak, pcm.astype("float32") / 32768.0


def inference(engine, pcm, target):
    stream = engine.create_stream()
    start = time.monotonic()
    stream.accept_waveform(16000, pcm)
    engine.decode_stream(stream)
    txt = stream.result.text
    return dict(
        transcript=txt,
        edits=edits(norm(target), norm(txt)),
        chars=len(norm(target)),
        infer_ms=round((time.monotonic() - start) * 1000, 2),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("candidate", type=P)
    p.add_argument("--model", type=P)
    p.add_argument("--manifest", type=P)
    p.add_argument("--stream", action="store_true", help="Consume a currently running materialization")
    a = p.parse_args()
    d = a.candidate.resolve()
    if a.model:
        asr = verify_model(a.model)
    source = d / "rendered.jsonl"
    out = d / ("audit.jsonl" if a.model else "decode.jsonl")
    texts = {
        r["clip"]: r["text"]
        for r in it(a.manifest.resolve() if a.manifest else "catalog/utterances.jsonl")
    }
    total = len(texts) * 2
    for voice in SPEAKERS:
        (d / "pcm" / voice).mkdir(parents=True, exist_ok=True)
    done = {(r["clip"], r["speaker"]): r for r in it(out)} if out.exists() else {}
    start = time.monotonic()
    with source.open() as inp, out.open("a") as f:
        while True:
            offset = inp.tell()
            raw = inp.readline()
            if not raw.endswith("\n"):
                if not a.stream or len(done) >= total or time.time() - source.stat().st_mtime > 360:
                    break
                inp.seek(offset)
                time.sleep(0.8)
                continue
            r = json.loads(raw)
            key = r["clip"]
            name = r["speaker"]
            if key not in texts or name not in SPEAKERS or h(texts[key]) != r["text_hash"]:
                raise ValueError("unknown clip or voice")
            if (key, name) in done and done[key, name]["mp3"] == r["sha256"]:
                continue
            mp3 = (d / "speech" / name / (key + ".mp3")).read_bytes()
            if h(mp3) != r["sha256"]:
                raise ValueError("audio checksum")
            wav, peak, pcm = decode(mp3)
            target = d / "pcm" / name / (key + ".wav")
            target.write_bytes(wav)
            if abs(len(pcm) / 16000 - r["seconds"]) > 0.001:
                raise ValueError("duration")
            entry = dict(
                clip=key,
                speaker=name,
                mp3=r["sha256"],
                sha256=h(wav),
                peak=peak,
                seconds=round(len(pcm) / 16000, 4),
            )
            if a.model:
                entry.update(inference(asr, pcm, texts[key]))
            f.write(enc(entry) + "\n")
            f.flush()
            done[key, name] = entry
            if len(done) % 100 == 0:
                print("verified", len(done), total, round(time.monotonic() - start, 1), flush=True)
    if len(done) != total:
        raise SystemExit("rendering incomplete, resume after checking any failed items")
    print("complete", total, flush=True)


if __name__ == "__main__":
    main()
