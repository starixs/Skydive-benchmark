"""Offline StarDive speech-component evaluation against the original MINDS-14 recordings."""

import hashlib
import io
import time
import unicodedata
from pathlib import Path

PINS = {
    "en-US": "37004471dc896ce20771b3fdda0ee8fb33ec7a030fb4e2fd047c561ec0a1ee30",
    "zh-CN": "cea0246e1a54afe5a3ab9d9542baa53c7cb45fc8f4e28e7872ebafefb25ba99d",
}


def units(text, language):
    normalized = "".join(ch if ch.isalnum() else " " for ch in unicodedata.normalize("NFKC", text).casefold())
    return list("".join(normalized.split())) if language == "zh-CN" else normalized.split()


def error_count(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + int(x != y)))
        prev = row
    return prev[-1]


def samples(root: Path, wanted):
    import pyarrow.parquet as pq
    import soundfile as sf

    for language, pin in PINS.items():
        fi = root / f"minds-{language}.parquet"
        if hashlib.sha256(fi.read_bytes()).hexdigest() != pin:
            raise ValueError("unexpected audio corpus")
        for idx, item in enumerate(
            pq.read_table(fi, columns=["audio", "transcription", "intent_class"]).to_pylist()
        ):
            if item["intent_class"] not in wanted:
                continue
            audio = item["audio"]["bytes"]
            pcm, rate = sf.read(io.BytesIO(audio), dtype="int16")
            if pcm.ndim != 1 or rate != 8000 or not pcm.size:
                raise ValueError("missing original mono audio")
            truth = units(item["transcription"], language)
            if not truth:
                raise ValueError("reference transcript missing")
            yield (
                language,
                item["intent_class"],
                idx,
                truth,
                pcm.tobytes(),
                rate,
                hashlib.sha256(audio).hexdigest(),
            )


def evaluate(root: Path, wanted):
    from freefall.audio.local_speech import Model

    model = Model("sensevoice:small")
    try:
        for language, label, index, truth, pcm, rate, checksum in samples(root, wanted):
            start = time.monotonic()
            read = model.transcribe(pcm, rate, language_hint="zh" if language == "zh-CN" else "en")
            end = time.monotonic()
            out = units(read, language)
            # Keep counts and recording identity. Never publish transcript or raw audio.
            yield dict(
                language=language,
                intent=label,
                index=index,
                units=len(truth),
                hypothesis_units=len(out),
                empty=not out,
                errors=error_count(truth, out),
                duration_ms=1000 * len(pcm) / (2 * rate),
                latency_ms=round(1000 * (end - start), 2),
                audio_sha256=checksum,
            )
    finally:
        model.close()
