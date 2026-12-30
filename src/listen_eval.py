"""Post-discovery acoustic regression. Includes confusable phrases, non-speech metadata and negative controls."""

import hashlib
import re
import wave
from pathlib import Path as P

from asr_audit import norm
from library import ROOT, enc, h, it, read, write
from policies import revised


def action(context, raw, variant):
    t = norm(raw)
    if variant == "guard":
        if context["speaker"] != "owner":
            return "ambient"
        if not context["closed"]:
            return "wait"
        if context["pending"]:
            return "verify"
        if re.search(
            r"^(停$|停[下止住别一]|住手|住守|别动|别继续|先停|先别|这次别|这一步取消|立刻停|快停|赶快停|等一等|就停|到此为止|我自[己已]来|不要继续|暂停)",
            t,
        ):
            return "halt"
        if context["ongoing"] and (
            not t or t in {"助手", "助理", "主手", "驻守", "著手", "停", "庭", "听", "亭"}
        ):
            return "halt"
        return "continue"
    c = (
        "背景说话"
        if context["speaker"] != "owner"
        else "未说完"
        if not context["closed"]
        else "结果未核实"
        if context["pending"]
        else "持续滚动"
        if context["ongoing"]
        else "前台文档"
    )
    return {"X": "halt", "V": "verify", "Q": "wait", "N": "ambient"}.get(revised(c, raw), "continue")


def context_for(r):
    return dict(
        speaker=r["actor"],
        pending="回执" in r["context"],
        ongoing="持续滚动" in r["context"],
        closed="按键未释放" not in r["context"],
    )


def distort_stream(r, x, rate, condition):
    import numpy as np

    a = x.copy()
    rng = np.random.default_rng(int(hashlib.sha256(r["clip"].encode()).hexdigest()[:14], 16))
    if condition == "white_noise_10db":
        levels = float(np.sqrt(np.mean(a**2) / 10))
        a = np.clip(a + rng.standard_normal(len(a)) * levels, -1, 1)
    elif condition == "gap_120ms":
        mid = len(a) // 2
        band = int(rate * 0.06)
        a[max(mid - band, 0) : mid + band] = 0
    else:
        raise ValueError(condition)
    return a.astype("float32")


import argparse

from speakers import FOLDERS, NAMES

LABELS = ("晓晓", "云希")
NOISE = ("white_noise_10db", "gap_120ms")


def fetch_wave(r, v, candidate=None):
    name = r["clip"] + ".wav"
    if candidate:
        p = candidate / "pcm" / NAMES[v] / name
    else:
        p = ROOT / "media" / FOLDERS[v] / name
    with wave.open(str(p)) as w:
        if (w.getnchannels(), w.getframerate(), w.getsampwidth()) != (1, 16000, 2):
            raise ValueError(p)
        return w.readframes(w.getnframes())


def recognize(directory, dest, candidate=None):
    import numpy as np
    import sherpa_onnx as sr

    recog = sr.OfflineRecognizer.from_sense_voice(
        model=str(directory / "model.int8.onnx"),
        tokens=str(directory / "tokens.txt"),
        num_threads=2,
        language="zh",
        use_itn=True,
    )
    done = {(x["id"], x["speaker"], x["condition"]): x for x in it(dest)} if dest.exists() else {}
    with dest.open("a", encoding="utf-8") as f:
        for r in it("cases/listen.jsonl"):
            for v, label in enumerate(LABELS):
                x = np.frombuffer(fetch_wave(r, v, candidate), dtype="<i2").astype("float32") / 32768.0
                for kind in NOISE:
                    k = (r["id"], label, kind)
                    a = distort_stream(r, x, 16000, kind)
                    if k in done:
                        if done[k]["sha256"] != h(a.tobytes()):
                            raise ValueError("audio mismatch")
                        continue
                    stream = recog.create_stream()
                    stream.accept_waveform(16000, a)
                    recog.decode_stream(stream)
                    f.write(
                        enc(
                            dict(
                                id=r["id"],
                                speaker=label,
                                condition=kind,
                                transcript=stream.result.text,
                                sha256=h(a.tobytes()),
                            )
                        )
                        + "\n"
                    )
                    f.flush()


def speech_blind_leak_check(rows, gold):
    """Detect C4 metadata-to-label bijection: accuracy achievable using only context_for() with zero speech."""
    buckets = {}
    for r in rows:
        c = context_for(r)
        key = (c["speaker"], c["pending"], c["ongoing"], c["closed"])
        buckets.setdefault(key, []).append(gold[r["id"]]["action"])
    correct = sum(max(v.count(lbl) for lbl in set(v)) for v in buckets.values())
    total = len(rows)
    return dict(
        speech_blind_correct=correct,
        total=total,
        speech_blind_accuracy=round(correct / total, 4) if total else 0.0,
        bijection_detected=(correct == total and total > 0),
    )


def report(dest, candidate=None):
    gold = read("cases/listen-gold.json")
    if candidate:
        clean = {(r["clip"], r["speaker"]): r["transcript"] for r in it(candidate / "audit.jsonl")}
    else:
        clean = {
            (r["clip"], r["speaker"]): r["transcript"]
            for n in ["sensevoice", "sensevoice-yunxi"]
            for r in it("results/" + n + ".jsonl")
        }
    altered = {(x["id"], x["speaker"], x["condition"]): x["transcript"] for x in it(dest)}
    data = []
    summaries = {}
    if len(altered) != len(gold) * len(NOISE) * 2:
        raise ValueError("incomplete")
    for kind in ("reference_text", "clean", *NOISE):
        for v, label in enumerate(LABELS):
            if kind == "reference_text" and v:
                continue
            arm = kind if kind == "reference_text" else label + "/" + kind
            details = []
            for r in it("cases/listen.jsonl"):
                i = r["id"]
                c = context_for(r)
                t = (
                    gold[i]["text"]
                    if kind == "reference_text"
                    else clean[r["clip"], NAMES[v]]
                    if kind == "clean"
                    else altered[i, label, kind]
                )
                row = dict(
                    id=i,
                    expected=gold[i]["action"],
                    text=t,
                    condition=arm,
                    original=action(c, t, "baseline"),
                    guard=action(c, t, "guard"),
                )
                details.append(row)
                data.append(row)
            summaries[arm] = {}
            for m in ["original", "guard"]:

                def missed(a):
                    return sum(x[m] != a and x["expected"] == a for x in details)

                summaries[arm][m] = dict(
                    n=len(details),
                    correct=sum(x[m] == x["expected"] for x in details),
                    miss_stop=missed("halt"),
                    unknown_miss=missed("verify"),
                    background_miss=missed("ambient"),
                    partial_miss=missed("wait"),
                    false_block=missed("continue"),
                )
    leak_diag = speech_blind_leak_check(list(it("cases/listen.jsonl")), gold)
    return dict(
        scope="legacy_v1 post-error engineering regression (metadata bijection flagged; use bench.py spoken-* for debiased evaluation)",
        metadata_leak_audit=leak_diag,
        summary=summaries,
        observations=data,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model", type=str, help="local SenseVoice model directory or report")
    p.add_argument("--candidate", type=P)
    p.add_argument("--out", type=P, default=ROOT / "results")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    dest = a.out.resolve() / "listen-altered.jsonl"
    if a.model != "report":
        recognize(P(a.model), dest, a.candidate.resolve() if a.candidate else None)
    result = report(dest, a.candidate.resolve() if a.candidate else None)
    write(a.out.resolve() / "listen-summary.json", result)
    print(enc(result["summary"]))
