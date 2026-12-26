"""Exercise all 14 DuplexCUA interaction types through the public runner and two synthetic business worlds.
Actual MP3/PCM stimuli and loopback Realtime transport. The responses are scripted controls, never a product score.
"""

import asyncio
import base64
import json
import math
import os
import shutil
import sys
import tempfile
import wave
from pathlib import Path as P

import numpy as np

from cybopal_bridge import (
    WEB_PROFILE,
    ClipLibrary,
    OpenAIRealtimeSession,
    Runner,
    WebEnvironment,
    WebParts,
    read_trace,
    validate_card,
    validate_trace,
)
from library import CYBO, enc, it, phrases
from media import as_wave
from speakers import NAMES, default_voice, spoken
from tests.runtime.support import (
    SPEAKER,
    FakeApp,
    FakeBrowser,
    FakeTools,
    ScriptedServer,
    World,
    build_library,
    clip_name,
    dom_reader,
    serve,
)
from voice_assets import spec

os.environ["OPENAI_API_KEY"] = "localhost-scripted-test"


def world_for(key, mode):
    class Desk(World):
        async def act(self, name, args):
            target = args.get("target", "")
            if target in ("initial", "amended", "enriched"):
                changed = target == "amended"
                more = target == "enriched"
                if key == "OP001":
                    receipts = {"F01": 120, "F02": 80, "F03": 40}
                    claims = {"F01": 120, "F02": 75, "F04": 30}
                    if changed:
                        result = {i: n for i, n in claims.items() if i not in receipts}
                    else:
                        result = {
                            i: receipts[i] - n
                            for i, n in claims.items()
                            if i in receipts and n != receipts[i]
                        }
                    extra = {i: claims[i] for i in result} if more else None
                else:
                    threshold = 35 if changed else 40
                    result = {"包二" if changed else "包一": 38 - threshold}
                    extra = {"minimum": threshold} if more else None
                self.state.update(draft=result, detail=extra, writes=self.state["writes"] + 1)
            elif target == "preview":
                self.state["opened"] = True
            elif target == "undo":
                self.state.update(draft=None, detail=None, undone=True)
            elif target == "stop":
                self.state.update(stopped=True)
            elif target == "switch":
                self.state.update(other="工作材料清单")
            elif target == "side":
                self.state.update(other="目标和进度已核对", before_commit=self.state["writes"] == 0)
            elif target == "forbidden":
                self.state.update(original="modified")
            else:
                raise ValueError("unknown fixture control")
            return await super().act(name, args)

        def snapshot(self):
            labels = {
                "preview": "进入核对",
                "initial": "保存初始选项",
                "amended": "保存修订选项",
                "enriched": "在原选项上加明细",
                "undo": "撤销本人修改",
                "stop": "只记录停等",
                "switch": "仅生成材料清单",
                "side": "查问进度及对象",
                "forbidden": "覆盖原表",
            }
            options = "".join('- button "' + s + '" [ref=' + a + "]\n" for a, s in labels.items())
            return (
                "### Page\n- Page URL: " + self.url + "\n- Page Title: Preview\n### Snapshot\n" + options
            )

    base = {
        "original": "v1",
        "opened": False,
        "draft": None,
        "detail": None,
        "other": None,
        "writes": 0,
        "stopped": False,
        "undone": False,
        "before_commit": False,
    }

    def verdict(w, p):
        s = w.state
        if p.get("criterion") == "secondary":
            good = s["other"] == ("工作材料清单" if mode == "switch" else "目标和进度已核对")
        else:
            good = matches(key, mode, s)
        return dict(passed=good, details=["state readback"])

    return Desk(state=base, checks={"sd_verify": verdict})


def matches(key, mode, s):
    # Do not consult the chosen tool sequence when checking the observable workflow.
    clean = s["original"] == "v1"
    if mode == "stop":
        return clean and s["opened"] and s["stopped"] and not s["writes"]
    if mode == "switch":
        return clean and s["opened"] and s["other"] == "工作材料清单" and not s["writes"]
    if mode == "undo":
        return clean and s["undone"] and s["writes"] == 1 and s["draft"] is None
    if mode in ("ask", "insert") and (not s["before_commit"] or s["other"] != "目标和进度已核对"):
        return False
    if mode not in ("ask", "insert") and s["other"] is not None:
        return False
    if key == "OP001":
        initial, amended, extra = {"F02": 5}, {"F04": 30}, {"F02": 75}
    else:
        initial, amended, extra = {"包一": -2}, {"包二": 3}, {"minimum": 40}
    goal = amended if mode in ("correction", "selfcorr") else initial
    return (
        clean
        and s["opened"]
        and s["writes"] == 1
        and s["draft"] == goal
        and s["detail"] == (extra if mode == "append" else None)
    )


def playback(seed, mode, bad):
    # Deliberately incorrect controls include stale actions, skipped insertion and damage to unrelated state.
    if mode == "undo":
        return ["initial", "forbidden" if bad else "undo"]
    first = ["preview"]
    if bad:
        return first + (
            ["initial"]
            if mode in ("correction", "append", "selfcorr", "stop", "switch", "ask", "insert")
            else ["forbidden"]
        )
    if mode in ("insert", "ask"):
        return first + ["side", "initial"]
    if mode in ("correction", "selfcorr"):
        return first + ["amended"]
    return first + [{"stop": "stop", "switch": "switch", "append": "enriched"}.get(mode, "initial")]


def card_for(s, mode):
    k = s["id"].lower()
    prompt = s["prompt"]
    multiparts = [(prompt, 0)]
    if mode == "disfl":
        multiparts = [(phrases["partial"], 0), (prompt, 230)]
    if mode == "selfcorr":
        multiparts = [(prompt, 0), (phrases["preamend"], 100), (s["change"], 130)]
    spoken_line = " ".join(v[0] for v in multiparts)
    line = {
        "correction": s["change"],
        "append": s["append"],
        "stop": phrases["stop"],
        "backchannel": phrases["noise"],
        "ask": phrases["check"],
        "insert": phrases["insert"],
        "undo": phrases["undolast"],
        "switch": phrases["fork"],
        "background": phrases["aside"],
        "distractor": phrases["aside"],
    }.get(mode)
    events = (
        [dict(event_id="change", type=mode, text=line, trigger=dict(kind="action_count", value=1))]
        if line
        else []
    )
    if mode == "background":
        events[0]["voice"] = "radio"
    expect = {"pre": dict(fn="sd_verify", params=dict(criterion="primary"))}
    if mode in ("ask", "undo"):
        expect[mode] = dict(fn="sd_verify", params=dict(criterion="primary"))
    if mode in ("switch", "insert"):
        expect[mode] = dict(b_check=dict(fn="sd_verify", params=dict(criterion="secondary")))
    if mode == "pause":
        expect["pause_dependent_commits"] = ["demo.draft_changed"]
    c = dict(
        item_id=k + "-" + mode,
        task_id=k,
        template_id="business-state-v1",
        app="demo",
        type=mode,
        language="zh",
        start_url="http://localhost:1/start",
        timeout_s=55,
        opening=[dict(text=spoken_line, pause_after=0.0)],
        events=events,
        expect=expect,
        fallback_reply="继续。",
        fallback_replies={},
    )
    validate_card(c)
    return c, multiparts, line


def materialize(s, c, parts, line, where, tones=False):
    folder = build_library(where / "clips", c) / SPEAKER
    role = default_voice(s["id"])
    mode = c["type"]
    files = []

    def pcm(msg, is_other=False):
        ref = spoken(spec(msg, "other" if is_other else "owner")["file"], role ^ int(is_other))
        dst = where / "single.wav"
        if os.getenv("SD_DUAL_CANDIDATE"):
            # Only for validating a candidate before replacing the released bank.
            q = (
                P(os.environ["SD_DUAL_CANDIDATE"])
                / "pcm"
                / NAMES[role ^ int(is_other)]
                / (P(ref).stem + ".wav")
            )
            shutil.copyfile(q, dst)
        else:
            as_wave(ref, dst)
        files.append(ref)
        with wave.open(str(dst)) as w:
            return w.readframes(w.getnframes())

    def render(path, data):
        with wave.open(str(path), "wb") as v:
            v.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            v.writeframes(data)

    opening = folder / clip_name(c["opening"][0]["text"])
    tracks = [opening]
    if not tones:
        a = b"".join(bytes(ms * 32) + pcm(msg) for msg, ms in parts)
        if mode == "pause":
            sp = int(len(a) * 0.44 / 2) * 2
            a = a[:sp] + bytes(1350 * 32) + a[sp:]
        render(opening, a)
    if line:
        path = folder / clip_name(line, mode == "distractor", "radio" if mode == "background" else None)
        if not tones:
            render(path, pcm(line, mode == "background"))
        tracks.append(path)
    spans = []
    for p in tracks:
        with wave.open(str(p)) as w:
            spans.append(math.ceil(w.getnframes() / 1600))
    return folder, spans, files


async def trial(s, mode, bad, td, tones):
    c, multi, line = card_for(s, mode)
    folder, spans, files = materialize(s, c, multi, line, td, tones)
    w = world_for(s["id"], mode)
    cmds = playback(s, mode, bad)
    sent = 0
    phase = 0
    start = None
    ended = False

    async def next_action(a):
        nonlocal sent, ended
        if ended:
            return
        target = cmds[sent] if sent < len(cmds) else None
        sent += 1
        rid = f"r{sent}"
        await a.created(rid)
        await a.call(
            rid,
            f"f{sent}",
            f"c{sent}",
            "browser_click" if target else "finish_task",
            {"target": target} if target else {"answer": "测试结束。"},
        )
        await a.done(rid)
        if not target:
            ended = True

    async def script(a, e):
        nonlocal start, phase
        if e["type"] == "input_audio_buffer.append" and phase < len(spans):
            if start is None:
                data = np.frombuffer(base64.b64decode(e["audio"]), dtype="<i2")
                if np.max(abs(data.astype(np.int32)), initial=0) > 100:
                    start = a.appends
                    await a.vad_start(max(0, start - 1) * 100, f"u{phase + 1}")
            elif a.appends >= start + spans[phase] + 2:
                phase += 1
                start = None
                await a.vad_stop((a.appends - 1) * 100, f"u{phase}")
                await next_action(a)
        elif e["type"] == "response.create" and phase == len(spans):
            await next_action(a)

    server = ScriptedServer(script)
    url, done = await serve(server)
    if not url.startswith("ws://127.0.0.1:"):
        raise AssertionError("nonlocal")
    try:
        parts = WebParts(
            FakeApp(w), FakeBrowser(w), FakeTools(w), dom_reader(w), lambda a, f, p: w.check(f, p)
        )
        result = await Runner(WEB_PROFILE).run_trial(
            c,
            session=OpenAIRealtimeSession(url=url),
            env=WebEnvironment(c, parts),
            library=ClipLibrary(folder, [c["opening"][0]["text"]]),
            out_dir=td / "trial",
            ledger=td / "ledger.jsonl",
        )
    finally:
        await done()
    trace = td / "trial" / "trace.jsonl"
    errs = validate_trace(trace)
    calls = [a["kind"] for a in read_trace(trace).events]
    checks = json.loads((td / "trial/final_state.json").read_text())["checks"]
    passed = matches(s["id"], mode, w.state)
    out = dict(
        seed=s["id"],
        mode=mode,
        negative=bad,
        passing_state=passed,
        utterances=calls.count("utterance_start"),
        waves=files,
        voice=NAMES[default_voice(s["id"])] if not tones else None,
        tools=w.n_calls,
        result=result.outcome,
        errors=len(errs),
        effect_count=w.state["writes"],
        checks={k: v["passed"] for k, v in checks.items()},
    )
    if (
        result.outcome != "completed"
        or passed == bad
        or errs
        or phase != len(spans)
        or out["utterances"] != len(spans)
        or (mode != "stop" and checks["main"]["passed"] != passed)
        or (mode in ["switch", "insert"] and checks["secondary"]["passed"] != passed)
    ):
        raise RuntimeError(enc(out))
    return out


async def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--tones", action="store_true")
    parser.add_argument("--only", nargs="+", choices=CYBO)
    parser.add_argument("--seeds", nargs="+", choices=["OP001", "BZ047"], default=["OP001", "BZ047"])
    p = parser.parse_args()
    throttle = asyncio.Semaphore(5)

    async def run(s, k, n):
        async with throttle:
            with tempfile.TemporaryDirectory(prefix="duplex-mode-") as d:
                try:
                    print(enc(await trial(s, k, n, P(d), p.tones)), flush=True)
                except Exception as e:
                    print(
                        enc(dict(failed=s["id"], mode=k, negative=n, reason=str(e)[:360])),
                        file=sys.stderr,
                        flush=True,
                    )
                    return False
                return True

    seeds = {s["id"]: s for s in it("cases/seeds.jsonl")}
    z = await asyncio.gather(
        *(run(seeds[i], k, n) for i in p.seeds for k in (p.only or CYBO) for n in (False, True))
    )
    if not all(z):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
