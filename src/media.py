"""Resolve a voice stimulus without shipping upstream recordings or depending on network TTS."""

import io
import os
import wave
from functools import lru_cache
from pathlib import Path as P

from library import ROOT, h, it
from speakers import FOLDERS, rendered


@lru_cache(maxsize=1)
def catalogs():
    data = {}
    for name in ("zh-audio", "zh-yunxi", "osworld-audio", "portable-audio", "portable-yunxi"):
        f = ROOT / "catalog" / (name + ".jsonl")
        if f.exists():
            for r in it(f):
                data[r["file"]] = r
    manifest = ROOT / "media/en-US/manifest.jsonl"
    if manifest.is_file():
        for r in it(manifest):
            if r.get("file", "").startswith("media/en-US/") and r["file"] in data:
                data[r["file"]] = r
    return data


def asset(logical, channel="auto"):
    if channel == "auto":
        channel = os.environ.get("SD_VOICE_PROFILE", "auto")
    if channel not in ("auto", "reference", "portable"):
        raise ValueError("unknown voice profile")
    p = P(logical)
    if logical.startswith("original-speech/"):
        import json
        import re

        if not re.fullmatch(
            r"original-speech/[a-z0-9]+/[a-z0-9]+-[a-f0-9]{14}/[0-9a-f]{64}\.wav", logical
        ):
            raise ValueError("invalid speech alias")
        _, suite, key, f = p.parts
        base = (
            P(os.getenv("SD_TEXT_CACHE", ROOT.parent / "upstream" / "StarDive-public-inputs")).resolve()
            / "speech"
        )
        idx = base / (suite + ".json")
        if not idx.is_file():
            raise ValueError("先运行 tools/source_audio.py " + suite)
        z = json.loads(idx.read_text())[key]
        q = (base / f).resolve()
        if q.parent != base or z["first"] != q.stem or h(q.read_bytes()) != z["sha256"]:
            raise ValueError("source audio changed")
        return q, dict(file="source_audio/" + f, sha256=z["sha256"], seconds=z["seconds"])
    if p.is_absolute() or ".." in p.parts or not logical.startswith("media/"):
        raise ValueError("invalid audio key")
    candidates = [logical]
    if p.parts[1] in FOLDERS:
        mp3 = rendered(logical)
        if channel == "portable":
            candidates = [mp3]
        elif channel == "auto":
            candidates = [mp3]
    for base in candidates:
        if base not in catalogs():
            continue
        path = (ROOT / base).resolve()
        if (ROOT / "media").resolve() not in path.parents or not path.is_file():
            continue
        got = catalogs()[base]
        if h(path.read_bytes()) != got["sha256"]:
            raise ValueError("刺激音频不符合当前清单 " + base)
        return path, got
    raise ValueError(
        "缺少对应音频。OSWorld 要求独立的原始任务目录并运行 python3 adapters/osworld.py --audio。中文可直接使用仓库中的 portable 版本。"
    )


def bytes_for(step):
    """Portable MP3 by default. The driver observes explicit pause markers. Reference mode embeds the silence in PCM."""
    f, meta = asset(step["wav"])
    if f.suffix == ".mp3":
        return f.read_bytes(), ".mp3", False
    with wave.open(str(f)) as w:
        if (w.getsampwidth(), w.getnchannels(), w.getframerate()) != (2, 1, 16000):
            raise ValueError("expected PCM mono 16kHz")
        pcm = w.readframes(w.getnframes())
    if step.get("pause_ms"):
        t = round(step["pause_fraction"] * len(pcm) / 2) * 2
        pcm = pcm[:t] + bytes(step["pause_ms"] * 32) + pcm[t:]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        w.writeframes(pcm)
    return buf.getvalue(), ".wav", bool(step.get("pause_ms"))


def as_wave(logical, dst):
    """Needed only by the upstream runner. Its own pinned dependencies supply numpy."""
    import shutil

    src, meta = asset(logical)
    if src.suffix == ".wav":
        shutil.copyfile(src, dst)
        return
    import subprocess

    if shutil.which("ffmpeg"):
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",
                "-i",
                str(src),
                "-ar",
                "16000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(dst),
            ],
            check=True,
            timeout=60,
        )
        return
    try:
        import soundfile as sf
    except ImportError:
        raise RuntimeError("MP3 转 PCM 需要 ffmpeg 或 soundfile >= 0.13")
    samples, rate = sf.read(str(src), dtype="int16")
    if samples.ndim != 1:
        raise ValueError(logical)
    if rate != 16000:
        import soxr

        samples = soxr.resample(samples, rate, 16000, quality="HQ")
        rate = 16000
    with wave.open(str(dst), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        w.writeframes(samples.astype("<i2").tobytes())
