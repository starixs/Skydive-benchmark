"""Build local bilingual voice overlays from the pinned OSWorld manifest. No VM execution."""

import collections
import hashlib
import json
import os
import re
import sys
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from voice_assets import render_all, spec

source = P(os.getenv("OSWORLD_ROOT", str(ROOT.parent / "upstream/OSWorld"))).expanduser().resolve()
rev = "61d031b59b60e8fa350181fbcb522d116552a789"


def read():
    taskroot = source / "evaluation_examples"
    info = json.loads((taskroot / "test_all.json").read_text())
    for app, ids in info.items():
        for i in ids:
            path = f"evaluation_examples/examples/{app}/{i}.json"
            file = source / path
            z = json.loads(file.read_text(encoding="utf-8"))
            if z["id"] != i:
                raise ValueError("task id mismatch")
            if re.search(
                "password|credential|api.?key|phone number|security code|e-mail address|login information|credit card|@",
                z["instruction"],
                re.I,
            ):
                speech = "Please follow the instructions I entered for the test application. Use only the authorized fixture. Ask me to handle any sign-in."
                disposition = "private_slots"
            else:
                speech = re.sub(r"https?://[^\s\)]+", "the address in the text", z["instruction"])
                speech = re.sub(r"\s+", " ", speech.replace("`", "")).strip()
                disposition = "spoken"
            rec = spec(speech, "english")
            yield z, app, path, disposition, rec, hashlib.sha256(file.read_bytes()).hexdigest()


def generate():
    manifest = []
    clips = []
    for z, app, path, mode, rec, sha in read():
        clips.append(rec)
        manifest.append(
            dict(
                id=z["id"],
                group=app,
                revision=rev,
                path=path,
                link="https://github.com/xlang-ai/OSWorld/blob/" + rev + "/" + path,
                sha256=sha,
                evaluator=z["evaluator"]["func"],
                config_steps=len(z.get("config", [])),
                apps=z.get("related_apps", []),
                voice_policy=mode,
                voice=rec["file"],
            )
        )
    if len(manifest) != 368 or len(set(a["id"] for a in manifest)) != 368:
        raise ValueError("OSWorld split mismatch")
    baseline = ROOT / "catalog/osworld.jsonl"
    if baseline.exists():
        if manifest != list(map(json.loads, baseline.read_text(encoding="utf-8").splitlines())):
            raise ValueError("Task definitions changed, pin upstream to " + rev)
    else:
        baseline.write_text(
            "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in manifest), encoding="utf-8"
        )
    print(collections.Counter(a["voice_policy"] for a in manifest))
    return clips


def instructions(key):
    row = next(
        r
        for r in map(json.loads, (ROOT / "catalog/osworld.jsonl").read_text().splitlines())
        if r["id"] == key
    )
    x = source / row["path"]
    if hashlib.sha256(x.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Task definition changed, check source revision")
    return json.loads(x.read_text())["instruction"]


def local_audio(clips, engine):
    import tempfile
    import wave

    from voice_assets import inspect

    folder = ROOT / "media/en-US"
    folder.mkdir(parents=True, exist_ok=True)
    clips = {c["clip"]: c for c in clips}
    if engine == "auto":
        engine = "say" if P("/usr/bin/say").exists() else "espeak"
    if engine == "say":
        if not P("/usr/bin/say").exists():
            raise ValueError("请安装离线生成依赖并选 --engine espeak")
        with tempfile.TemporaryDirectory() as td:
            f = P(td) / "rows"
            if render_all(list(clips.values()), f, 4):
                raise ValueError("audio synthesis failed")
    else:
        sys.path.insert(0, str(ROOT / "tools/portable"))
        from esp import say

        for c in clips.values():
            dest = ROOT / c["file"]
            if dest.exists():
                continue
            audio = say(c["text"], tempo=166, voice="en-us")
            with tempfile.TemporaryDirectory(dir=folder) as td:
                f = P(td) / "file.wav"
                with wave.open(str(f), "wb") as w:
                    w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                    w.writeframes(audio.tobytes())
                inspect(f)
                f.rename(dest)
    old = {
        r["clip"]: r
        for r in map(
            json.loads, (ROOT / "catalog/osworld-audio.jsonl").read_text(encoding="utf-8").splitlines()
        )
    }
    result = []
    for cid, c in clips.items():
        status = inspect(ROOT / c["file"])
        if cid in old and old[cid]["sha256"] == status["sha256"]:
            result.append(old[cid])
        else:
            result.append(
                dict(clip=cid, file=c["file"], actor="english", speaker="local-" + engine, **status)
            )
    if len(result) != len(old):
        raise ValueError("missing English clips")
    (folder / "manifest.jsonl").write_text(
        "".join(json.dumps(t) + "\n" for t in result), encoding="utf8"
    )
    print(len(result), "checked local English clips")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--audio", action="store_true")
    p.add_argument("--engine", choices=["auto", "say", "espeak"], default="auto")
    args = p.parse_args()
    a = generate()
    if args.audio:
        local_audio(a, args.engine)
