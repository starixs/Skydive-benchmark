"""Replay the *distributed MP3 files* locally. Never contacts the speech service.

This diagnostic compares a fresh decode and optional transcription with the
recorded hashes. Thresholds describe waveforms, not perceived voice quality.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from check_audio import decode, inference, verify_model
from library import h, it
from speakers import KEYS, NAMES, PACKED


def levels(pcm):
    frame = 320
    frames = np.pad(pcm.astype("float64"), (0, -len(pcm) % frame)).reshape((-1, frame))
    rms = np.sqrt(np.mean(frames**2, axis=1))
    gate = max(10 ** (-50 / 20), float(rms.max()) * 10 ** (-30 / 20))
    active = np.flatnonzero(rms >= gate)
    if not len(active):
        raise ValueError("no active speech frames")
    level = 20 * np.log10(max(np.sqrt(np.mean(rms[active] ** 2)), 1e-10))
    return {
        "active_rms_dbfs": float(level),
        "leading_ms": int(active[0]) * 20,
        "trailing_ms": int(len(frames) - 1 - active[-1]) * 20,
        "near_full_scale_samples": int((np.abs(pcm) > 0.999).sum()),
    }


def distribution(a):
    return dict(
        zip(
            ("min", "p05", "median", "p95", "max"),
            np.percentile(a, [0, 5, 50, 95, 100]).round(2).tolist(),
        )
    )


def audit(model=None, selected=None, measures=None):
    recognizer = verify_model(model) if model is not None else None
    texts = {r["clip"]: r["text"] for r in it("catalog/utterances.jsonl")}
    if selected and not set(selected) <= texts.keys():
        raise ValueError("unknown utterance identifier")
    keys = sorted(set(selected or texts))
    summary = {
        "scope": "Offline local replay. Frame RMS and ASR readback are engineering diagnostics only.",
        "paired_clips": len(keys),
        "mp3_count": len(keys) * 2,
        "recognition_replayed": recognizer is not None,
        "frame_ms": 20,
        "min_dbfs": -50,
        "below_loudest_frame_db": 30,
        "voices": {},
    }
    for idx, name in enumerate(KEYS):
        records = {
            r["clip"]: r for r in it("catalog/" + ("portable-audio", "portable-yunxi")[idx] + ".jsonl")
        }
        heard = {
            r["clip"]: r for r in it("results/" + ("sensevoice", "sensevoice-yunxi")[idx] + ".jsonl")
        }
        values = []
        recheck = []
        differences = []
        for k in keys:
            r = records[k]
            a = heard[k]
            if (
                r["speaker"] != NAMES[idx]
                or a["speaker"] != NAMES[idx]
                or r["file"] != "media/" + PACKED[idx] + "/" + k + ".mp3"
            ):
                raise ValueError("voice mismatch " + k)
            f = ROOT / r["file"]
            if f.is_symlink() or ROOT not in f.resolve().parents:
                raise ValueError("nonlocal recording")
            data = f.read_bytes()
            if not (h(data) == r["sha256"] == a["mp3"] and h(texts[k]) == r["text_hash"]):
                raise ValueError("MP3 or text mismatch " + k)
            raw, peak, signal = decode(data)
            if (
                h(raw) != a["sha256"]
                or peak != a["peak"]
                or abs(len(signal) / 16000 - a["seconds"]) > 0.001
            ):
                raise ValueError(
                    "PCM mismatch " + k + "; use requirements/pcm.txt and check decoder version"
                )
            row = levels(signal)
            if measures is not None:
                measures.append(
                    dict(
                        clip=k,
                        speaker=name,
                        sha256=a["mp3"],
                        active_rms_dbfs=round(row["active_rms_dbfs"], 2),
                        leading_ms=row["leading_ms"],
                        trailing_ms=row["trailing_ms"],
                        near_full_scale_samples=row["near_full_scale_samples"],
                    )
                )
            values.append(row)
            flags = []
            if row["leading_ms"] > 500:
                flags.append("leading")
            if row["trailing_ms"] > 1200:
                flags.append("trailing")
            if row["near_full_scale_samples"]:
                flags.append("peaks")
            if flags:
                recheck.append({"clip": k, "review": flags})
            if recognizer is not None:
                x = inference(recognizer, signal, texts[k])
                if x["transcript"] != a["transcript"]:
                    differences.append({"clip": k, "transcript": x["transcript"], "edits": x["edits"]})
        summary["voices"][name] = {
            "checked": len(values),
            "activity_detected": len(values),
            "reference_sha256_matches": len(values),
            **{
                k: distribution([r[k] for r in values])
                for k in ("active_rms_dbfs", "leading_ms", "trailing_ms")
            },
            "near_full_scale_samples": sum(v["near_full_scale_samples"] for v in values),
            "review": recheck,
            "asr_changes": differences if recognizer is not None else None,
        }
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, help="Optional local SenseVoice model directory.")
    p.add_argument("--clips", nargs="+", help="Restrict the audit to these stable clip IDs.")
    p.add_argument("--out", type=Path, help="Create a fresh JSON report. Defaults to stdout.")
    p.add_argument(
        "--per-clip",
        type=Path,
        help="Write a fresh JSONL sidecar with measured levels and endpoint padding.",
    )
    args = p.parse_args()
    measures = [] if args.per_clip else None
    summary = audit(args.model, args.clips, measures)
    if args.per_clip:
        args.per_clip.parent.mkdir(parents=True, exist_ok=True)
        with args.per_clip.open("x", encoding="utf8") as output:
            for row in measures:
                output.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    data = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as report:
            report.write(data)
    else:
        print(data, end="")
    return int(any(v["asr_changes"] for v in summary["voices"].values()))


if __name__ == "__main__":
    sys.exit(main())
