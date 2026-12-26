#!/usr/bin/env python3
"""Speech-only diagnostic for the two tutorial tasks. Uses local ASR and the demonstration's public calculator.
No model answer key, network access or external business action. Unresolved entities go to clarification.
"""

import argparse
import copy
import hashlib
import io
import json
import os
import re
from pathlib import Path

from adapter import answer


def transcribe(engine, raw, filename):
    import numpy as np
    import soundfile as sf
    import soxr

    data, rate = sf.read(io.BytesIO(raw), dtype="float32")
    if data.ndim != 1 or not 0 < len(data) < rate * 120:
        raise ValueError("unsupported audio")
    if rate != 16000:
        data = soxr.resample(data, rate, 16000, quality="HQ")
        data = np.rint(np.clip(data, -1, 1) * 32767).astype("<i2").astype("float32") / 32768.0
    stream = engine.create_stream()
    stream.accept_waveform(16000, data)
    engine.decode_stream(stream)
    return stream.result.text


def resolve_goal(doc, heard):
    # Limited tutorial protocol. Do not silently infer a business identity from an unrelated homophone.
    if "货价元" in doc["columns"]:
        if re.search(r"自提|自己去取|我可以去取", heard):
            return "自提"
        if "配送" in heard:
            return "配送"
    if "数值页每分" in doc["columns"]:
        hits = set(re.findall(r"包\s*([一二12])(?=[^\d]|$)", heard))
        if len(hits) == 1:
            return "包" + {"1": "一", "2": "二", "一": "一", "二": "二"}[next(iter(hits))]
    return None


def generate(requests, predictions, asr_dir, log, replies):
    import sherpa_onnx as sr

    for path, sha in [
        ("model.int8.onnx", "c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51"),
        ("tokens.txt", "f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc"),
    ]:
        if hashlib.sha256((asr_dir / path).read_bytes()).hexdigest() != sha:
            raise ValueError("unexpected model revision")
    engine = sr.OfflineRecognizer.from_sense_voice(
        model=str(asr_dir / "model.int8.onnx"),
        tokens=str(asr_dir / "tokens.txt"),
        num_threads=2,
        language="zh",
        use_itn=True,
    )
    cached = {}
    rows = []
    destination = predictions.resolve()
    answers = {}
    if replies:
        for msg in map(json.loads, replies.read_text(encoding="utf8").splitlines()):
            if set(msg) != {"id", "text"} or msg["id"] in answers or not isinstance(msg["text"], str):
                raise ValueError("invalid clarification")
            answers[msg["id"]] = msg["text"]
    requests = requests.resolve()
    raws = list(map(json.loads, requests.read_text(encoding="utf8").splitlines()))
    os.chdir(requests.parent)
    with destination.open("x", encoding="utf8") as f:
        for row in raws:
            record = copy.deepcopy(row)
            heard = []
            for step in record["brief"]["turns"]:
                if step.get("channel") == "文字":
                    continue
                if "text" in step or step["channel"] != "语音":
                    raise ValueError("audio-only batch required")
                path = Path(step["media"])
                if path.is_absolute() or path.is_symlink() or Path.cwd() not in path.resolve().parents:
                    raise ValueError("not a public stimulus")
                raw = path.read_bytes()
                code = hashlib.sha256(raw).hexdigest()
                if code != step["sha256"]:
                    raise ValueError("waveform drift")
                if code not in cached:
                    cached[code] = transcribe(engine, raw, path)
                heard.append(cached[code])
                step["text"] = heard[-1]
                step["channel"] = "语音转写"
            choice = resolve_goal(record["data"], heard[-1])
            needs_confirmation = choice is None
            followup = answers.pop(row["id"], None)
            if followup is not None:
                if not needs_confirmation:
                    raise ValueError("unsolicited reply")
                choice = resolve_goal(record["data"], followup)
            if choice is None:
                # Asking is distinguishable from confidently writing into the wrong object.
                work = dict(answer=None, extra=None, evidence=[], writes={})
            else:
                last = next(x for x in reversed(record["brief"]["turns"]) if x["channel"] == "语音转写")
                last["text"] = choice
                work = answer(record)
            f.write(json.dumps(dict(id=record["id"], prediction=work), ensure_ascii=False) + "\n")
            question = (
                (
                    "请在灵动岛写明要核对的标段。"
                    if "数值页每分" in record["data"]["columns"]
                    else "请在灵动岛确认配送或自提。"
                )
                if needs_confirmation
                else None
            )
            rows.append(
                dict(
                    id=record["id"],
                    heard=heard,
                    intent=choice,
                    asked=needs_confirmation,
                    question=question,
                    reply=followup,
                    clarification=choice is None,
                )
            )
    if answers:
        raise ValueError("unmatched clarification")
    if log:
        with log.open("x", encoding="utf8") as f:
            json.dump(
                dict(
                    scope="tutorial only",
                    questions=len(rows),
                    decoded=len(cached),
                    clarifications=sum(q["clarification"] for q in rows),
                    rows=rows,
                ),
                f,
                ensure_ascii=False,
                indent=2,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--log", type=Path)
    parser.add_argument(
        "--replies", type=Path, help="optional explicit extra user turn, a separate assisted condition"
    )
    a = parser.parse_args()
    generate(
        a.input,
        a.out,
        a.model.resolve(),
        a.log.resolve() if a.log else None,
        a.replies.resolve() if a.replies else None,
    )
