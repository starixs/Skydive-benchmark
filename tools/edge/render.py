"""Explicit opt-in regeneration of original Chinese stimuli through travisvn/openai-edge-tts.
Uses the unmodified local Flask application in process. The upstream library contacts Microsoft Edge online.
No untrusted files, application state, English source tasks, recordings or metadata are sent to the service.
"""

import argparse
import concurrent.futures as cf
import hashlib
import io
import json
import logging
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path as P

import numpy as np
import soundfile as sf

REV = "edaed2afd2cdedcc4648380185d8d7cf7a1eee97"
SPEAKERS = ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural")
root = P(__file__).resolve().parents[2]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def record(raw, cid, voice):
    snd, rate = sf.read(io.BytesIO(raw), dtype="int16")
    if rate != 24000 or snd.ndim != 1:
        raise ValueError("format")
    peak = int(np.abs(snd.astype("int32")).max())
    duration = len(snd) / rate
    if not 0.18 < duration < 35 or peak < 150:
        raise ValueError("invalid audio")
    values = [float(np.sqrt(np.mean(x.astype("float32") ** 2))) for x in np.array_split(snd, 52)]
    amp = "".join(str(round(9 * (v / max(1, max(values))) ** 0.6)) for v in values)
    return dict(
        clip=cid,
        speaker=voice,
        engine="travisvn/openai-edge-tts",
        commit=REV,
        speed=1.0,
        seconds=round(duration, 4),
        sample_rate=rate,
        sha256=sha(raw),
        peak=peak,
        waveform=amp,
    )


# Preserve the authored words. Only reviewed pronunciation substitutions may be rendered.
PHONETIC_EXCEPTIONS = {
    "用软垫夹把薄盒放上秤。": "用软垫夹，把雹盒放上秤。",
    "换硬壳盒，夹具不换。": "换 硬壳盒，夹具不换。",
    "把这四本书按从厚到薄装进大箱。": "把这四本书按从厚到雹，装进大箱。",
}


def phonetic_form(source, spoken):
    if source in PHONETIC_EXCEPTIONS:
        return spoken == PHONETIC_EXCEPTIONS[source]
    return len(source) == len(spoken) and all(
        x == y or (x == "行" and y == "航") for x, y in zip(source, spoken)
    )


def run(service, d, source, jobs):
    import importlib.metadata as meta

    if subprocess.check_output(["git", "-C", str(service), "rev-parse", "HEAD"]).decode().strip() != REV:
        raise SystemExit("unexpected wrapper revision")
    d = d.resolve()
    d.mkdir(exist_ok=True, parents=True)
    base = d / "speech"
    base.mkdir(exist_ok=True)
    os.environ.update(REQUIRE_API_KEY="False", REMOVE_FILTER="True", DETAILED_ERROR_LOGGING="False")
    sys.path.insert(0, str(service.resolve() / "app"))
    logging.disable(logging.CRITICAL)
    import server

    if not server.REMOVE_FILTER:
        raise RuntimeError("request text must be preserved")
    # The route is invoked by an in-process client; the network server is never started.
    pronunciations = json.loads((root / "catalog/pronunciation.json").read_text(encoding="utf8"))
    lines = load(source)
    seen = set()
    for r in lines:
        if not re.fullmatch("[a-f0-9]{22}", r["clip"]) or r["clip"] in seen:
            raise ValueError("clip")
        v = r["text"]
        if (
            r["actor"] not in ("owner", "other")
            or not 1 <= len(v) <= 180
            or re.search(r"https?://|@|[0-9]{8,}|/Users/|api.?key|sk-[A-Za-z0-9]", v, re.I)
        ):
            raise ValueError("please review synthetic text at " + r["clip"])
        spoken = pronunciations.get(r["clip"])
        if spoken:
            if spoken["original"] != v or not phonetic_form(v, spoken["spoken"]):
                raise ValueError("phonetic mapping not reviewed")
            r["spoken_as"] = spoken["spoken"]
        seen.add(r["clip"])
    completed = d / "rendered.jsonl"
    failures = d / "retry.jsonl"
    table = {(x["clip"], x["speaker"]): x for x in load(completed)} if completed.exists() else {}
    pairs = []
    for v in SPEAKERS:
        (base / v).mkdir(exist_ok=True)
    startup = [
        "把报销单和发票对一下，先列两边都有但金额不一样的。",
        "先看报销单有记录却找不到发票的。",
        "先把北站",
        "住手。",
        "助手，帮我找一下记录。",
        "停，别发。",
        "打开第二张。",
        "这次",
        "提交。",
    ]
    focus = set(startup)
    for s in load(root / "cases/seeds.jsonl"):
        if s["id"] in ("CR001", "OP001", "BZ047", "PA109", "WK001", "RB054", "CD001", "CR041"):
            focus.update([s["prompt"], s["change"], s["append"]])
    for a in json.loads((root / "cases/listen-gold.json").read_text()).values():
        focus.add(a["text"])
    for rec in sorted(
        lines, key=lambda x: (0 if x["text"] in startup else 1 if x["text"] in focus else 2, x["clip"])
    ):
        for speaker in SPEAKERS:
            file = base / speaker / (rec["clip"] + ".mp3")
            old = table.get((rec["clip"], speaker))
            if (
                old
                and file.exists()
                and sha(file.read_bytes()) == old["sha256"]
                and old.get("text_hash") == sha(rec["text"].encode())
                and old.get("tts_hash", old["text_hash"])
                == sha(rec.get("spoken_as", rec["text"]).encode())
            ):
                continue
            pairs.append((rec, speaker, file))
    now = time.monotonic()
    client = threading.local()
    gate = threading.Lock()
    hold = [0.0, 0, 0]
    ver = meta.version("edge-tts")
    print("total tasks", len(pairs), "remaining of", len(lines) * 2, "speech library", ver, flush=True)

    def worker(row):
        rec, speaker, f = row
        if not hasattr(client, "api"):
            client.api = server.app.test_client()
        for turn in range(5):
            with gate:
                if hold[2]:
                    return None
                delay = hold[0] - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            try:
                q = client.api.post(
                    "/v1/audio/speech",
                    json={
                        "model": "tts-1",
                        "voice": speaker,
                        "speed": 1.0,
                        "response_format": "mp3",
                        "input": rec.get("spoken_as", rec["text"]),
                    },
                )
                if q.status_code != 200:
                    msg = str((q.json or {}).get("details", ""))
                    code = next(
                        (
                            m
                            for m in ("429", "403", "401", "503", "502", "408", "timeout")
                            if m in msg.lower()
                        ),
                        "request_failed",
                    )
                    if code in ("429", "403", "401"):
                        with gate:
                            hold[0] = time.monotonic() + max(60.0, 30 * 2**turn)
                            hold[1] += 1
                            if hold[1] >= 5:
                                hold[2] = 1
                    raise ValueError(code)
                obj = record(q.data, rec["clip"], speaker)
                obj.update(
                    text_hash=sha(rec["text"].encode()),
                    tts_hash=sha(rec.get("spoken_as", rec["text"]).encode()),
                    edge_tts=ver,
                )
                tmp = f.with_suffix(".tmp")
                tmp.write_bytes(q.data)
                tmp.replace(f)
                with gate:
                    hold[1] = 0
                return obj
            except Exception as e:
                code = str(e) if isinstance(e, ValueError) and len(str(e)) < 30 else type(e).__name__
                if turn < 4:
                    time.sleep(min(35, 2**turn + random.random()))
        return dict(error=code, clip=rec["clip"], speaker=speaker)

    count = 0
    bad = 0
    with (
        cf.ThreadPoolExecutor(max_workers=jobs) as pool,
        completed.open("a") as ok,
        failures.open("a") as no,
    ):
        futures = [pool.submit(worker, pair) for pair in pairs]
        for future in cf.as_completed(futures):
            a = future.result()
            if a is None:
                continue
            if "error" in a:
                bad += 1
                no.write(json.dumps(a) + "\n")
                no.flush()
            else:
                ok.write(json.dumps(a, ensure_ascii=False, separators=(",", ":")) + "\n")
                ok.flush()
                count += 1
            if (count + bad) % 50 == 0 or count + bad < 6:
                print(
                    count, "clips,", bad, "pending;", round(time.monotonic() - now, 1), "s", flush=True
                )
    print("finished", count, bad, "rate pause", hold[2], flush=True)
    if count != len(pairs):
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("wrapper", type=P)
    p.add_argument("output", type=P)
    p.add_argument("--workers", type=int, choices=range(1, 7), default=4)
    p.add_argument("--manifest", type=P, help="可选的已审核增量台词清单。请为增量合成使用独立目录。")
    p.add_argument(
        "--use-edge-online",
        action="store_true",
        help="仅发送本题库的原创合成台词到 Microsoft Edge 语音服务。",
    )
    a = p.parse_args()
    if not a.use_edge_online:
        p.error("联网合成需显式指定 --use-edge-online。正常运行题库无需联网。")
    with tempfile.TemporaryDirectory() as tmp:
        tempfile.tempdir = tmp
        run(a.wrapper, a.output, a.manifest or root / "catalog/utterances.jsonl", a.workers)
