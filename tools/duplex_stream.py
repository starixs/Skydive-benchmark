"""Stream mixed PCM16 frames plus text using an external trigger driver. Never opens a microphone or speaker."""

import argparse
import base64
import shutil
import subprocess
import sys
import time
import wave
from array import array
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from library import enc, h
from media import asset

from legacy_bench import selected

SR = 16000


def pcm_bytes(path):
    if path.suffix == ".wav":
        with wave.open(str(path)) as f:
            if (f.getsampwidth(), f.getnchannels(), f.getframerate()) != (2, 1, SR):
                raise ValueError("WAV format must be 16 kHz mono PCM")
            return f.readframes(f.getnframes())
    try:
        import numpy as np
        import soundfile as sf
        import soxr
    except ImportError:
        if not shutil.which("ffmpeg"):
            raise ValueError(
                "MP3 解码需 ffmpeg 或 requirements/pcm.txt。也可选择已重建的 reference 音频。"
            )
        return subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(path),
                "-ar",
                str(SR),
                "-ac",
                "1",
                "-f",
                "s16le",
                "pipe:1",
            ],
            check=True,
            stdout=subprocess.PIPE,
            timeout=60,
        ).stdout
    value, rate = sf.read(str(path), dtype="float32")
    if value.ndim != 1:
        raise ValueError("not mono")
    if rate != SR:
        value = soxr.resample(value, rate, SR, quality="HQ")
    return np.rint(np.clip(value, -1, 1) * 32767).astype("<i2").tobytes()


def load_audio(step):
    data = pcm_bytes(asset(step["wav"])[0])
    if step.get("pause_ms"):
        k = round(len(data) / 2 * step["pause_fraction"]) * 2
        data = data[:k] + bytes(32 * step["pause_ms"]) + data[k:]
    return data


def phases(steps):
    """Only conditions determined by the script share a phase. Milestones from the observed app form new phases."""
    pending = []
    for step in steps:
        if (
            step["at"]
            not in [
                "after_text",
                "after_voice",
                "in_turn",
                "overlap_opening",
                "transport_gap",
                "after_observation",
            ]
            and pending
        ):
            yield pending
            pending = []
        pending.append(step)
    if pending:
        yield pending


def mix(pieces):
    """Mix signed integer PCM. Both paths truncate gain before summing, then round to even."""
    if not pieces:
        return b"", 0
    try:
        import numpy as np
    except ImportError:
        return mix_standard(pieces)
    size = max(start + len(raw) // 2 for start, raw, gain in pieces)
    if not size:
        return b"", 0
    target = np.zeros(size, dtype=np.int32)
    for start, raw, gain in pieces:
        values = np.frombuffer(raw, dtype="<i2")
        if gain == 1:
            target[start : start + len(values)] += values
        else:
            target[start : start + len(values)] += np.trunc(values.astype(np.float64) * gain).astype(
                np.int32
            )
    peak = max(int(target.max()), -int(target.min()))
    if peak > 32000:
        target = np.rint(target.astype(np.float64) * (32000 / peak))
    return target.astype("<i2").tobytes(), peak


def mix_standard(pieces):
    length = max([0] + [k + len(pcm) // 2 for k, pcm, _ in pieces])
    if not length:
        return b"", 0
    out = array("i", [0]) * length
    for start, raw, gain in pieces:
        data = array("h")
        data.frombytes(raw)
        if sys.byteorder != "little":
            data.byteswap()
        for i, a in enumerate(data):
            out[start + i] += int(a * gain)
    peak = max(max(out), -min(out))
    gain = min(1.0, 32000 / max(1, peak))
    result = array("h", (round(a * gain) for a in out))
    if sys.byteorder != "little":
        result.byteswap()
    return result.tobytes(), peak


def phase_frames(steps, frame_ms=20, reader=load_audio):
    gap = int(SR * 0.12)
    time_now = 0
    start = None
    voices = []
    messages = []
    for step in steps:
        when = step["at"]
        if when == "overlap_opening":
            if start is None:
                raise ValueError("no opening for overlap")
            offset = start + step.get("offset_ms", 0) * 16
        elif when in ("after_voice", "after_text", "after_observation"):
            offset = time_now + gap
        elif when == "in_turn":
            offset = time_now + 16 * step.get("gap_ms", 0)
        else:
            offset = time_now
        if "wav" in step:
            raw = reader(step)
            if raw == b"" or len(raw) % 2:
                raise ValueError("empty or incomplete PCM")
            if start is None:
                start = offset
            # Hide talker identities from the candidate. Background sound is merged into a mono stream.
            gain = (
                0.24
                if step.get("source") == "loopback"
                else 0.38
                if step["channel"] == "environment.voice"
                else 1.0
            )
            voices.append((offset, raw, gain))
            time_now = max(time_now, offset + len(raw) // 2)
        else:
            x = dict(kind=step["channel"], sample=offset)
            if "text" in step:
                x["text"] = step["text"]
            else:
                x["observation"] = step["observation"]
            messages.append(x)
            time_now = max(time_now, offset)
    data, peak = mix(voices)
    if data:
        # Split audio at non-frame message times too, so metadata can never arrive in the past.
        cut = {e["sample"] for e in messages if 0 < e["sample"] < len(data) // 2}
        width = frame_ms * 16
        spans = sorted({0, len(data) // 2} | cut | set(range(0, len(data) // 2, width)))
        for i, j in zip(spans, spans[1:]):
            messages.append(
                dict(
                    kind="audio.pcm16",
                    sample=i,
                    samples=j - i,
                    payload=base64.b64encode(data[i * 2 : j * 2]).decode("ascii"),
                )
            )
        messages.append(dict(kind="audio.end", sample=len(data) // 2))
    messages.sort(key=lambda r: (r["sample"], r["kind"] == "audio.pcm16"))
    return dict(
        trigger=steps[0]["at"],
        duration_samples=time_now,
        frames=messages,
        wave_sha256=h(data),
        sources=len(voices),
    )


def release(case, speaker, frame_ms):
    card = selected(case, speaker)
    return card, [phase_frames(chunk, frame_ms) for chunk in phases(card["steps"])]


def drive(phases_in, mode="device", wait_ms=500):
    """Controller messages go to stderr; only the input stream is written to stdout."""
    tick = time.monotonic()
    base = 0
    for index, phase in enumerate(phases_in):
        if index:
            if mode == "simulated":
                base += wait_ms * 16
            else:
                print(enc(dict(wait_for=phase["trigger"])), file=sys.stderr, flush=True)
                if sys.stdin.readline().strip() != phase["trigger"]:
                    raise ValueError("缺少所需驱动事件，停止后续发布")
                base = max(base, round((time.monotonic() - tick) * SR))
        for ev in phase["frames"]:
            sample = base + ev["sample"]
            if mode == "device":
                delay = tick + sample / SR - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            yield dict(ev, sample=sample, at_ms=round(sample / 16, 4))
        if mode == "device":
            duration = tick + (base + phase["duration_samples"]) / SR - time.monotonic()
            if duration > 0:
                time.sleep(duration)
        base += phase["duration_samples"]


def run():
    cli = argparse.ArgumentParser(
        description="Emit a sequence of real PCM frames and typed turns to an offline test adapter."
    )
    cli.add_argument("case")
    cli.add_argument("--frame-ms", type=int, choices=(10, 20, 40, 100), default=20)
    cli.add_argument("--speaker", choices=["balanced", "xiaoxiao", "yunxi"], default="balanced")
    cli.add_argument("--mode", choices=["device", "simulated"], default="device")
    cli.add_argument("--wait-ms", type=int, default=500, help="synthetic app delay, simulated mode only")
    args = cli.parse_args()
    if not 0 <= args.wait_ms <= 60000:
        cli.error("wait interval")
    card, steps = release(args.case, args.speaker, args.frame_ms)
    print(
        enc(
            dict(
                kind="input.start",
                sample_rate=SR,
                channels=1,
                format="pcm_s16le",
                setup=card.get("initial", ""),
                simulated_timing=args.mode == "simulated",
            )
        ),
        flush=True,
    )
    for ev in drive(steps, args.mode, args.wait_ms):
        print(enc(ev), flush=True)
    print(enc(dict(kind="input.end")), flush=True)


if __name__ == "__main__":
    run()
