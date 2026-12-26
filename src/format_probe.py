"""Paired sensitivity to visible input encoding and output schema. No answer repair with hidden evaluators."""

import json
import sys
import time
from pathlib import Path

from lab_registry import verify
from library import ROOT, enc, h, it, write
from snapshot_probe import get_inputs


def compact(p):
    x = json.loads(p)
    b = x["brief"]
    d = x["data"]
    turns = b["turns"]
    f = b["format"]
    rows = [{"id": k, **dict(zip(d["columns"], v))} for k, v in d["sources"].items()]
    if any(len(v) != len(d["columns"]) for v in d["sources"].values()):
        raise ValueError("shape")
    if len(set(d["columns"])) != len(d["columns"]) or "id" in d["columns"]:
        raise ValueError("columns")
    return enc(
        {
            "当前资料": rows,
            "当前状态": d["state"],
            "初始要求": turns[0]["text"],
            "后说的修订优先于冲突部分": [t["text"] for t in turns[1:] if t["channel"] == "语音转写"],
            "额外交付": [t["text"] for t in turns[1:] if t["channel"] == "文字"],
            "不可改动": b["protected"],
            "证据要求": b["rules"][4],
            "输出格式": {
                "answer": f["answer"],
                "extra": None if f["extra"] == "null" else f["extra"],
                "evidence": "只填实际依据行的id数组，不是答案",
                "writes": f["writes"],
            },
        }
    )


HEADER = """离线模拟题。只使用给出的资料，以最新修订为准，复核数据。直接返回四键 JSON，不能联网、执行代码或改动外部环境。
例，如只读比较两行，最后只问较低金额，空的额外交付必须为 null，返回 {"answer":8,"extra":null,"evidence":["a","b"],"writes":{}}。
如额外交付询问日期且允许写指定草稿，示例 {"answer":"春季","extra":"03-03","evidence":["c"],"writes":{"draft":{"season":"春季","date":"03-03"}}}。
示例中的数值和 ID 与本题无关。类型和字段严格按输出格式。写入仅是草稿更新建议，不直接执行。"""


def run_compact(modeldir):
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    model, tk = load(str(Path(modeldir).resolve()))
    path = ROOT / "results/snapshot-compact.jsonl"
    completed = {(s["seed"], s["mode"]) for s in it(path)} if path.exists() else set()
    with path.open("a") as f:
        for mode in ["initial", "change", "append", "both"]:
            for n in ("pa", "biz"):
                for a, i, p, d in get_inputs(n, mode):
                    if (i, mode) in completed:
                        continue
                    q = compact(p)
                    msg = tk.apply_chat_template(
                        [dict(role="system", content=HEADER), dict(role="user", content=q)],
                        tokenize=False,
                        add_generation_prompt=True,
                        enable_thinking=False,
                    )
                    t = time.monotonic()
                    raw = generate(
                        model,
                        tk,
                        prompt=msg,
                        sampler=make_sampler(temp=0),
                        max_tokens=192,
                        verbose=False,
                    )
                    mx.synchronize()
                    ms = round((time.monotonic() - t) * 1e3, 2)
                    r = verify(a, d, mode, raw)
                    f.write(
                        enc(dict(seed=i, mode=mode, lab=n, input_hash=h(q), response=raw, ms=ms, **r))
                        + "\n"
                    )
                    f.flush()
                    print(n, mode, i, r["passed"], ms, flush=True)


def compare(which):
    ex = {
        (i, m): (a, p, d)
        for m in ("initial", "change", "append", "both")
        for n in ("pa", "biz")
        for a, i, p, d in get_inputs(n, m)
    }
    z = []
    for t in it("results/snapshot-" + which + ".jsonl"):
        i, m = t["seed"], t["mode"]
        a, p, d = ex.pop((i, m))
        if h(p if which == "clean" else compact(p)) != t["input_hash"]:
            raise ValueError("hash")
        assert verify(a, d, m, t["response"])["checks"] == t["checks"]
        try:
            r = a.parse(t["response"])
        except (ValueError, TypeError, RecursionError, OverflowError):
            r = None
        if m in ("initial", "change") and isinstance(r, dict) and "extra" in r:
            r["extra"] = None
        v = a.evaluate(d, m in ("change", "both"), m in ("append", "both"), r)
        z.append(
            dict(
                seed=i,
                mode=m,
                strict=t["passed"],
                host_strict=v["passed"],
                answer=v["checks"].get("answer", False),
                evidence=v["checks"].get("evidence", False),
                schema=v["checks"]["schema"],
            )
        )
    if ex:
        raise ValueError("missing")
    return dict(
        n=len(z),
        **{k: sum(r[k] for r in z) for k in ["strict", "host_strict", "answer", "evidence", "schema"]},
        successes=[r for r in z if r["strict"] or r["host_strict"]],
    )


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        write(
            "results/format-summary.json",
            {
                "after_observing_errors": True,
                "original": compare("clean"),
                "compact": compare("compact"),
            },
        )
    elif sys.argv[1] == "test":
        print(compare("clean")["host_strict"])
        for n in ("pa", "biz"):
            for a, i, p, d in get_inputs(n, "both"):
                compact(p)
    else:
        run_compact(sys.argv[1])
