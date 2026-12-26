"""Decode and replay authored turns with virtual timing. No endpoint, account or device is used.

Every JSON frame is read back and checked against the raw mixed PCM of its
phase. This is a transport regression, not an end-to-end performance score.
"""

import argparse
import base64
import collections
import functools
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import duplex_stream as stream
from library import MODES, enc, it, legacy_steps
from speakers import KEYS, default_voice


@functools.lru_cache(maxsize=128)
def read_clip(key, pause, position):
    return stream.load_audio(dict(wav=key, pause_ms=pause, pause_fraction=position))


def load(step):
    return read_clip(step["wav"], step.get("pause_ms", 0), step.get("pause_fraction", 0))


def recordings():
    for s in it("cases/episodes.jsonl"):
        yield "generic", s["id"], s["steps"]
    for row in it("cases/legacy-interactions.jsonl"):
        yield "original", row["id"], legacy_steps(row)


def replay(trials=None):
    inventory = collections.Counter()
    modes = collections.Counter()
    owners = collections.Counter()
    total_frames = total_samples = total_phases = total_sources = typed = overlaps = 0
    digest = hashlib.sha256()
    for kind, ident, steps in recordings():
        if trials is not None and ident not in trials:
            continue
        chunks = [stream.phase_frames(seq, 20, load) for seq in stream.phases(steps)]
        inventory[kind] += 1
        label = "legacy" if kind == "original" else ident.split(".")[1]
        modes[label] += 1
        speaker = KEYS[default_voice(ident)]
        speech = sum("wav" in s for s in steps)
        text = [s["text"] for s in steps if s["channel"] == "island.text"]
        if not speech or not text or speech != sum(c["sources"] for c in chunks):
            raise ValueError(ident + " input count")
        owners[speaker] += 1
        total_sources += speech
        total_phases += len(chunks)
        overlaps += sum(s["at"] == "overlap_opening" for s in steps)
        sent = []
        last = -1
        for c in chunks:
            wave = hashlib.sha256()
            end = 0
            for event in c["frames"]:
                if event["kind"] == "audio.pcm16":
                    raw = base64.b64decode(event["payload"], validate=True)
                    if (
                        event["sample"] != end
                        or len(raw) != 2 * event["samples"]
                        or not 0 < event["samples"] <= 320
                    ):
                        raise ValueError(ident + " invalid chunk")
                    end += event["samples"]
                    wave.update(raw)
                    total_frames += 1
                if event["kind"] == "audio.end" and event["sample"] != end:
                    raise ValueError(ident + " closing time")
            if wave.hexdigest() != c["wave_sha256"] or (end == 0) != (c["sources"] == 0):
                raise ValueError(ident + " lost audio")
            digest.update(enc([ident, c["trigger"], c["wave_sha256"], c["duration_samples"]]).encode())
            total_samples += end
        for event in stream.drive(chunks, "simulated", 500):
            if event["sample"] < last or set(event) & {
                "speaker",
                "wav",
                "actor",
                "source",
                "goal",
                "answer",
                "trigger",
                "expected",
            }:
                raise ValueError(ident + " timeline or private label")
            if event["kind"] == "island.text":
                sent.append(event["text"])
            last = event["sample"]
        typed += len(sent)
        if sent != text:
            raise ValueError(ident + " typed turn drift")
    if trials is None:
        if set(modes) != set(MODES) | {"legacy"} or sum(inventory.values()) != 18160:
            raise ValueError("incomplete stream run")
    elif sum(inventory.values()) != len(trials):
        raise ValueError("unknown or repeated stimulus")
    return dict(
        scope="offline mixed PCM transport replay; virtual phase timing, no product or microphone",
        scenarios=inventory,
        by_interaction=modes,
        primary_voices=owners,
        total_phases=total_phases,
        source_utterances=total_sources,
        typed_messages=typed,
        overlapping_inputs=overlaps,
        pcm_frames=total_frames,
        pcm_samples=total_samples,
        max_frame_ms=20,
        sample_rate=16000,
        replay_sha256=digest.hexdigest(),
        errors=0,
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--ids", nargs="+")
    arg.add_argument("--out", type=Path)
    args = arg.parse_args()
    data = json.dumps(replay(args.ids), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as f:
            f.write(data)
    print(data, end="")
