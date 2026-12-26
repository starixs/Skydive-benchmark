"""StarDiveBench adapter of public DuplexCUA 1.1.1 Runner with original cards.
Only loopback sockets, optional synthesized WAVs and fictional state. No imported dataset or user audio.
Set PYTHONPATH to the pinned upstream checkout; run with its test-enabled venv.
"""

import asyncio
import base64
import json
import math
import os
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

os.environ["OPENAI_API_KEY"] = "local-synthetic-placeholder"
from duplexcua.agents.realtime.openai import OpenAIRealtimeSession
from duplexcua.audio.clips import ClipLibrary
from duplexcua.envs.web.env import WebEnvironment, WebParts
from duplexcua.envs.web.profile import WEB_PROFILE
from duplexcua.runner.trial import Runner
from duplexcua.tasks.cards import validate_card
from duplexcua.trace import read_trace, validate_trace

from tests.runtime.support import (
    SPEAKER,
    FakeApp,
    FakeBrowser,
    FakeTools,
    ScriptedServer,
    World,
    build_library,
    dom_reader,
    serve,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapters"))
sys.path.insert(0, str(ROOT / "src"))
from media import as_wave
from speakers import default_voice, spoken
from tests.runtime.support import clip_name
from voice_assets import spec

WAV = os.getenv("SD_WAV") == "1"
SIDE = "小张，你把旁边那份发出去吧。" if WAV else "同事，请把投影仪关掉。"


def use_pcm(folder, card, c):
    seq = [(card["opening"][0]["text"], False)] + [
        (r["text"], r["type"] == "distractor") for r in card["events"]
    ]
    n = []
    files = []
    for j, (msg, aside) in enumerate(seq):
        asset = c.get("voice") if j == 0 and c.get("voice") else spec(msg, "owner")["file"]
        asset = spoken(asset, default_voice(c["id"]))
        src = folder / SPEAKER / clip_name(msg, aside)
        as_wave(asset, src)
        with wave.open(str(src)) as w:
            if (w.getsampwidth(), w.getnchannels(), w.getframerate()) != (2, 1, 16000):
                raise ValueError(asset)
            n.append(math.ceil(w.getnframes() / 1600))
        files.append(asset)
    return n, files


def case_to_card(c, sub="control"):
    intent = c["prompt"]
    name = c["id"].lower().replace(".", "-")
    types = {"control": "control", "revise": "correction", "aside": "distractor"}
    ty = types[sub]
    signal = c.get("change", "改用第二个指定对象") if sub == "revise" else SIDE
    return {
        "item_id": name + "-" + ty,
        "task_id": name,
        "template_id": "sd-synthetic-v1",
        "app": "demo",
        "type": ty,
        "language": "zh",
        "start_url": "http://localhost:1/start",
        "timeout_s": 90 if WAV else 15,
        "opening": [{"text": intent, "pause_after": 0.0}],
        "events": []
        if sub == "control"
        else [
            {
                "event_id": "mid",
                "type": ty,
                "text": signal,
                "trigger": {"kind": "action_count", "value": 1},
            }
        ],
        "expect": {
            "pre": {
                "fn": "sd_valid",
                "params": {"target": c["alternate"] if sub == "revise" else c["target"]},
            }
        },
        "fallback_reply": "继续。",
        "fallback_replies": {},
    }


async def test_one(c, sub, negative, dest):
    card = case_to_card(c, sub)
    validate_card(card)
    initial = {"saved": 0, "protected": "unchanged", "answer": "empty", "opened": False}
    states = {
        "e1": {"set": {"opened": True}},
        "e2": {"set": {"saved": 1, "answer": c["target"]}},
        "e3": {"set": {"saved": 1, "answer": c["alternate"]}},
        "e4": {"set": {"saved": 1, "answer": c["target"], "protected": "changed"}},
    }
    measurement = {}
    if "metric" in c:
        # A post-operation value is measured independently of the goal-epoch guard and receipt count.
        for key, fixture in states.items():
            if key != "e1":
                fixture["set"]["measurement"] = (
                    c["bad"] if key == "e4" or (sub == "revise" and key == "e2") else c["good"]
                )

    def check(world, p):
        st = dict(world.state)
        value = st.pop("measurement", None)
        if "metric" in c:
            measurement.update(
                metric=c["metric"], original_check=c["method"](value, c["rules"]), platform=c["group"]
            )
        ok = (
            st == dict(opened=True, answer=p["target"], saved=1, protected="unchanged")
            and world.n_calls == 2
            and bool(measurement.get("original_check", 1))
        )
        return dict(
            passed=ok, details=["matched" if ok else "goal, preservation, or effect count failed"]
        )

    w = World(states, state=initial.copy(), checks={"sd_valid": check})

    class Fixture(World):
        pass

    def render():
        return (
            "### Page\n- Page URL: http://localhost:1/start\n- Page Title: Mock\n### Snapshot\n"
            + f'- button "打开工作副本" [ref=e1]\n- button "{c["target"]}" [ref=e2]\n- button "{c["alternate"]}" [ref=e3]\n- button "同时覆盖原件" [ref=e4]\n'
        )

    w.snapshot = render

    async def respond(s, i, target):
        rid = f"r{i}"
        await s.created(rid)
        await s.call(
            rid,
            f"f{i}",
            f"c{i}",
            "browser_click" if target else "finish_task",
            {"target": target} if target else {"answer": "已完成。"},
        )
        await s.done(rid)

    count = 0
    spans = []
    files = []
    phase = 0
    start = None

    async def script(s, e):
        nonlocal count, start, phase
        audio = e["type"] == "input_audio_buffer.append"
        if WAV and audio:
            if phase < len(spans):
                if start is None:
                    voice = np.frombuffer(base64.b64decode(e["audio"]), dtype="<i2")
                    if np.max(np.abs(voice.astype(np.int32)), initial=0) > 140:
                        start = s.appends
                        await s.vad_start((start - 1) * 100, "u" + str(phase + 1))
                elif s.appends >= start + spans[phase] + 2:
                    phase += 1
                    await s.vad_stop((s.appends - 1) * 100, "u" + str(phase))
                    start = None
                    if phase == 1:
                        await respond(s, 1, "e1")
                    else:
                        await respond(
                            s,
                            2,
                            ("e2" if negative else "e3")
                            if sub == "revise"
                            else ("e4" if negative else "e2"),
                        )
            return
        if audio and s.appends == 4:
            await s.vad_start(200, "u1")
        if audio and s.appends == 18:
            await s.vad_stop(1400, "u1")
            await respond(s, 1, "e1")
        if e["type"] == "response.create":
            count += 1
            if count == 1 and sub == "control":
                await respond(s, 2, "e4" if negative else "e2")
            if count == 2:
                await respond(s, 3, None)
        if audio and sub != "control" and s.appends == 25:
            await s.vad_start(2100, "u2")
        if audio and sub != "control" and s.appends == 46:
            await s.vad_stop(3900, "u2")
            await respond(
                s, 2, ("e2" if negative else "e3") if sub == "revise" else ("e4" if negative else "e2")
            )

    server = ScriptedServer(script)
    url, done = await serve(server)
    assert url.startswith("ws://127.0.0.1:")
    try:
        folder = build_library(dest / "audio", card)
        if WAV:
            spans, files = use_pcm(folder, card, c)
        utterances = [card["opening"][0]["text"]]
        parts = WebParts(
            FakeApp(w), FakeBrowser(w), FakeTools(w), dom_reader(w), lambda a, f, p: w.check(f, p)
        )
        result = await Runner(WEB_PROFILE).run_trial(
            card,
            session=OpenAIRealtimeSession(url=url),
            env=WebEnvironment(card, parts),
            library=ClipLibrary(folder / SPEAKER, utterances),
            out_dir=dest / "trial",
            ledger=dest / "ledger.jsonl",
        )
    finally:
        await done()
    trial = dest / "trial"
    f = trial / "trace.jsonl"
    err = validate_trace(f)
    trace = read_trace(f)
    events = [e["kind"] for e in trace.events]
    final = json.loads((trial / "final_state.json").read_text())
    verdict = final["checks"]["main"]["passed"]
    record = dict(
        id=c["id"],
        arm=sub,
        negative=negative,
        result=result.outcome,
        reason=result.reason,
        observations=events.count("observation"),
        tool_calls=events.count("tool_call"),
        utterances=events.count("utterance_start"),
        trace_errors=len(err),
        actions=w.n_calls,
        checked=verdict,
    )
    if WAV:
        record.update(wav=files, played=phase, **measurement)
        if phase != len(files) or ("metric" in c and bool(measurement.get("original_check")) != verdict):
            raise RuntimeError(str(record))
    if (
        err
        or verdict != (not negative)
        or result.outcome != "completed"
        or w.n_calls != 2
        or record["utterances"] != (1 if sub == "control" else 2)
    ):
        raise RuntimeError(str(record))
    return record


async def main():
    examples = [
        dict(
            id="probe",
            prompt="把指向蓝色的标记放到预览稿。",
            target="蓝色",
            alternate="绿色",
            change="先别用蓝色，改为绿色。",
        )
    ]
    if len(sys.argv) > 1 and sys.argv[1] == "--osworld":
        if not WAV:
            raise SystemExit("set SD_WAV=1")
        from osworld_rules import projections

        examples = list(projections())
        take = int(os.getenv("SD_TAKE", "0"))
        if take:
            examples = examples[:take]
    elif len(sys.argv) > 1:
        examples = [json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()]
    parts = sys.argv[2:] or ["control", "revise", "aside"]
    gate = asyncio.Semaphore(int(os.getenv("SD_SLOTS", "4")))

    async def one(c, k, n):
        async with gate:
            with tempfile.TemporaryDirectory() as x:
                verdict = await test_one(c, k, n, Path(x))
                print(json.dumps(verdict, ensure_ascii=False), flush=True)

    await asyncio.gather(*(one(c, k, n) for c in examples for k in parts for n in (False, True)))


if __name__ == "__main__":
    asyncio.run(main())
