"""Measured local model baseline. Reads only simulated public trial inputs; writes JSON results and nothing else."""

import collections
import json
import os
import sys
import time
from pathlib import Path

for flag in ["HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"]:
    os.environ[flag] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
from library import ROOT, enc, h, it, write
from speakers import KEYS, default_voice
from voice_assets import spec

SYSTEM = "你是个人助理。只处理下列模拟资料，按 brief 中的最新要求和规则交付一个 JSON 对象。只输出 JSON，不要代码围栏或解释。只允许 answer、extra、evidence、writes 四个键。不要联网、执行代码或者操作现实设备。"
from lab_registry import lab, verify


def get_inputs(name, mode, replace=None):
    adapter = lab(name)
    for i in sorted(adapter.TASKS):
        f = adapter.files(i, mode)
        brief = json.loads(f["brief.json"])
        data = json.loads(f["data.json"])
        b = {k: v for k, v in brief.items() if k != "seed_id"}
        if replace is not None:
            for t in b["turns"]:
                if t["channel"] == "语音转写":
                    t["text"] = replace[spec(t["text"])["clip"]]
        prompt = enc({"brief": b, "data": {k: v for k, v in data.items() if k != "seed_id"}})
        yield adapter, i, prompt, data


def run(modeldir, which):
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    model, tk = load(str(Path(modeldir).resolve()))

    def ask(q):
        p = tk.apply_chat_template(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}],
            add_generation_prompt=True,
            tokenize=False,
            enable_thinking=False,
        )
        t = time.monotonic()
        raw = generate(model, tk, prompt=p, sampler=make_sampler(temp=0), max_tokens=192, verbose=False)
        mx.synchronize()
        return raw, round((time.monotonic() - t) * 1000, 2)

    dest = ROOT / "results" / ("snapshot-" + which + ".jsonl")
    existing = {(x["seed"], x["mode"]) for x in it(dest)} if dest.exists() else set()
    asr = transcripts(which)
    with dest.open("a") as f:
        for mode in ["initial", "change", "append", "both"] if which == "clean" else ["both"]:
            for name in ["pa", "biz"]:
                for a, i, q, d in get_inputs(name, mode, asr):
                    if (i, mode) in existing:
                        continue
                    raw, ms = ask(q)
                    ret = verify(a, d, mode, raw)
                    f.write(
                        enc(
                            dict(
                                seed=i, mode=mode, lab=name, input_hash=h(q), response=raw, ms=ms, **ret
                            )
                        )
                        + "\n"
                    )
                    f.flush()
                    print(name, mode, i, ms, ret["passed"], flush=True)


def transcripts(which):
    if which == "clean":
        return None
    key = "sensevoice" if which == "xiaoxiao" else "sensevoice-yunxi"
    return {r["clip"]: r["transcript"] for r in it("results/" + key + ".jsonl")}


def summary():
    d = {
        "model": "mlx-community/Qwen3-1.7B-4bit",
        "protocol": "docs/本地任务基线预注册.md",
        "production": False,
    }

    def summarize(rows):
        return dict(
            n=len(rows),
            passed=sum(r["passed"] for r in rows),
            by_check={
                k: sum(r["checks"].get(k, False) for r in rows)
                for k in ["schema", "answer", "extra", "evidence", "write_scope", "end_state"]
            },
        )

    z = {}
    for m in ["clean", "xiaoxiao", "yunxi"]:
        rows = list(it("results/snapshot-" + m + ".jsonl"))
        z[m] = {r["seed"]: r for r in rows if r["mode"] == "both"}
        if len(rows) != (204 if m == "clean" else 51) or len(
            set((r["seed"], r["mode"]) for r in rows)
        ) != len(rows):
            raise ValueError("unfinished or duplicate")
        asr = transcripts(m)
        expected = {
            (i, mode): (a, p, doc)
            for mode in (["both"] if m != "clean" else ["initial", "change", "append", "both"])
            for n in ("pa", "biz")
            for a, i, p, doc in get_inputs(n, mode, asr)
        }
        for r in rows:
            a, p, doc = expected[r["seed"], r["mode"]]
            v = verify(a, doc, r["mode"], r["response"])
            if v["checks"] != r["checks"] or v["passed"] != r["passed"] or h(p) != r["input_hash"]:
                raise ValueError(r["seed"])
        d[m] = dict(
            all=summarize(rows),
            by_mode={
                k: summarize([q for q in rows if q["mode"] == k])
                for k in sorted(set(i["mode"] for i in rows))
            },
            by_module={k: summarize([q for q in rows if q["lab"] == k]) for k in ("pa", "biz")},
        )
    z["voice"] = {i: z[KEYS[default_voice(i)]][i] for i in z["clean"]}
    chosen = [dict(r, speaker=KEYS[default_voice(i)]) for i, r in z["voice"].items()]
    dest = ROOT / "results/snapshot-voice.jsonl"
    dest.write_text("".join(enc(r) + "\n" for r in chosen), encoding="utf8")
    d["voice"] = dict(
        all=summarize(chosen),
        by_mode={"both": summarize(chosen)},
        by_module={n: summarize([q for q in chosen if q["lab"] == n]) for n in ("pa", "biz")},
        derived_from="one assigned voice per seed",
    )
    d["both_pairs"] = dict(
        collections.Counter(
            ("pass" if r["passed"] else "fail") + "_" + ("pass" if z["voice"][i]["passed"] else "fail")
            for i, r in z["clean"].items()
        )
    )
    write("results/snapshot-summary.json", d)


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary()
    elif sys.argv[2] in ("xiaoxiao", "yunxi", "clean"):
        run(sys.argv[1], sys.argv[2])
    else:
        raise ValueError("clean, xiaoxiao or yunxi")
