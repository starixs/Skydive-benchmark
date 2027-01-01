"""Play original, synchronized AMI headset recordings through StarDive's actual local audio gate."""

from __future__ import annotations

import wave
from pathlib import Path

from ..encoding import decode, hash_bytes, inside, require

MANIFEST = "2f4c52476b6c07870bbc1a841b460c90a1aa2f3cf7474aa248c06b5842aafa6f"


def clips(root):
    raw = inside(root, "manifest.json").read_bytes()
    require(hash_bytes(raw) == MANIFEST, "unexpected meeting corpus")
    chosen = [r for r in decode(raw)["clips"] if r["meeting"] == "EN2002b"]
    require(len(chosen) == len({r["id"] for r in chosen}) == 9, "missing the real staff meeting")
    return chosen


def exercise(root, mode):
    import numpy as np
    from freefall.audio.silero import SileroDetector
    from freefall.stardive.audio_gate import AudioGate

    root = Path(root)
    require(mode in {"firered", "silero"}, "unsupported detector")
    detector = SileroDetector(
        model_path=(root if mode == "firered" else root / "silero_vad.onnx"),
        require_firered=mode == "firered",
    )
    require(
        detector.available
        and detector.backend in ({"firered"} if mode == "firered" else {"sherpa_onnx", "onnxruntime"}),
        "unavailable local gate",
    )
    results = []
    for r in clips(root):
        path = inside(root, r["audio"])
        require(
            path.stat().st_size == r["bytes"] and hash_bytes(path.read_bytes()) == r["sha256"],
            "meeting clip changed",
        )
        with wave.open(str(path), "rb") as f:
            require(
                (f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getnframes())
                == (16000, 2, 2, 144000),
                "wrong AMI channels",
            )
            signals = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2)
        traces = []
        for channel in (0, 1):
            clock = [0.0]

            # Only the clock is replayed. No features, labels or probes drive the detector.
            def media_time(clock=clock):
                return clock[0]

            gate = AudioGate(detector=detector, clock=media_time, allow_fallback=mode == "silero")
            events = []
            for block in range(450):
                clock[0] = block * 0.02
                raw = signals[block * 320 : (block + 1) * 320, channel].tobytes()
                for event in gate.feed_packet(raw, client_ts=clock[0]):
                    require(event.kind in {"open", "audio", "close"}, "lost audio packet")
                    if event.kind != "audio":
                        events.append({"kind": event.kind, "at_ms": (block + 1) * 20})
            require(gate.sample_pos == 144000 and gate.detector.available, "incomplete meeting input")
            traces.append(events)
        onset = round(r["caller_onset_sec"] * 1000)
        openings = [
            e["at_ms"] for e in traces[0] if e["kind"] == "open" and onset - 100 <= e["at_ms"] <= onset + 1000
        ]
        results.append(
            dict(
                clip=r["id"],
                annotation=r["category"],
                onset_ms=onset,
                channels=traces,
                opening_ms=openings[0] - onset if openings else None,
            )
        )
    return dict(
        product="StarDive AudioGate", model=mode, backend=detector.backend, packets=9 * 2 * 450, clips=results
    )
