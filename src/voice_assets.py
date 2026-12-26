"""Stable clip keys and local 16-kHz PCM utilities. Original Chinese is handled by tools/edge/."""

import array
import concurrent.futures
import hashlib
import json
import subprocess
import sys
import tempfile
import unicodedata
import wave
from pathlib import Path

root = Path(__file__).resolve().parents[1]
media = root / "media" / "zh-CN"
from functools import lru_cache


@lru_cache(maxsize=1)
def inventory():
    # Clip identifiers are retained across TTS migrations; they are not content hashes of the waveform.
    with (root / "catalog/utterances.jsonl").open(encoding="utf8") as f:
        return {(r["text"], r["actor"]): r["clip"] for r in map(json.loads, f)}


def spec(text, actor="owner"):
    text = unicodedata.normalize("NFC", text).strip()
    if actor != "english":
        key = (
            inventory().get((text, actor))
            or hashlib.sha256(("stardive|" + actor + "|" + text).encode()).hexdigest()[:22]
        )
        return dict(clip=key, text=text, actor=actor, file="media/zh-CN/" + key + ".wav")
    speaker = "Samantha"
    tempo = 180 + int(hashlib.sha256((text + actor).encode()).hexdigest()[:2], 16) % 24
    ident = hashlib.sha256((text + "|" + speaker + "|" + str(tempo)).encode()).hexdigest()[:22]
    return dict(
        clip=ident,
        text=text,
        actor=actor,
        speaker=speaker,
        rate=tempo,
        file="media/en-US/" + ident + ".wav",
    )


def inspect(f):
    with wave.open(str(f)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()) == (
            1,
            2,
            16000,
            "NONE",
        )
        seq = array.array("h", w.readframes(w.getnframes()))
        if sys.byteorder != "little":
            seq.byteswap()
        assert w.getnframes() == len(seq)
    peak = max(abs(max(seq)), abs(min(seq)))
    t = len(seq) / 16000
    if not (0.15 < t < 120 and peak > 80):
        raise ValueError((str(f), t, peak))
    return dict(seconds=round(t, 4), peak=peak, sha256=hashlib.sha256(f.read_bytes()).hexdigest())


def render(r):
    if r["actor"] != "english":
        raise ValueError("Chinese voice uses tools/edge/render.py")
    file = root / r["file"]
    file.parent.mkdir(parents=True, exist_ok=True)
    if file.exists():
        try:
            return {**r, **inspect(file)}
        except Exception:
            pass
    for i in range(3):
        try:
            with tempfile.TemporaryDirectory(dir=file.parent) as d:
                f = Path(d) / "o.wav"
                args = [
                    "/usr/bin/say",
                    "-v",
                    r["speaker"],
                    "-r",
                    str(r["rate"]),
                    "-o",
                    str(f),
                    "--file-format=WAVE",
                    "--data-format=LEI16@16000",
                    "-f",
                    "-",
                ]
                q = subprocess.run(args, input=r["text"].encode(), capture_output=True, timeout=40)
                if q.returncode:
                    raise ValueError(str(q.stderr[:150]))
                info = inspect(f)
                f.replace(file)
                return {**r, **info}
        except Exception as e:
            err = str(e)
    print("ERROR", r["clip"], err[:70], file=sys.stderr, flush=True)
    return {**r, "error": err}


def render_all(records, dest, threads=4):
    records = list({r["clip"]: r for r in records}.values())
    media.mkdir(parents=True, exist_ok=True)
    print("clips", len(records), flush=True)
    n = 0
    with concurrent.futures.ThreadPoolExecutor(threads) as pool, open(dest, "w") as out:
        for j, q in enumerate(pool.map(render, records)):
            out.write(json.dumps(q, ensure_ascii=False) + "\n")
            out.flush()
            n += int("error" in q)
            if (j + 1) % 50 == 0:
                print(j + 1, "errors", n, flush=True)
    print("finished", len(records), n, flush=True)
    return n


if __name__ == "__main__":
    records = [json.loads(line) for line in open(sys.argv[1]) if line.strip()]
    sys.exit(bool(render_all(records, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)))
