"""Index paired Mandarin stimuli and their independent, off-line ASR readback."""

import collections
import csv
import statistics
import sys
from pathlib import Path as P

base = P(__file__).resolve().parents[2]
sys.path.insert(0, str(base / "src"))
from asr_audit import norm
from library import ROOT, enc, it, legacy_steps, read, write
from number_readback import only_representation
from voice_assets import spec


def build():
    pronunciation = read("catalog/pronunciation.json")
    levels = {(r["clip"], r["speaker"]): r for r in it("catalog/voice-levels.jsonl")}
    slots = {r["clip"]: r for r in it("catalog/utterances.jsonl")}
    opening = {r["id"]: spec(r["prompt"])["clip"] for r in it("cases/seeds.jsonl")}
    references = collections.defaultdict(set)
    uses = collections.defaultdict(collections.Counter)
    for row in it("cases/episodes.jsonl"):
        for a in row["steps"]:
            if not a.get("wav"):
                continue
            k = P(a["wav"]).stem
            references[k].add(row["id"].split(".")[0])
            uses[k]["Y" if "Yunxi" in a["wav"] else "X"] += 1
    for r in it("cases/legacy-interactions.jsonl"):
        for e in legacy_steps(r):
            if e.get("wav"):
                references[P(e["wav"]).stem].add(r["id"])
    for r in it("cases/listen.jsonl"):
        references[r["clip"]].add(r["id"])
    for r in it("cases/seeds.jsonl"):
        for col in ("prompt", "change", "append"):
            references[spec(r[col])["clip"]].add(r["id"])
    for part in ["dev", "test"]:
        for c in it("cases/" + part + ".jsonl"):
            r = spec(
                c["utterance"], "other" if any(w in c["context"] for w in ["旁人", "背景"]) else "owner"
            )
            if r["clip"] in slots:
                references[r["clip"]].add(c["id"])
    for r in it("cases/journeys.jsonl"):
        references[spec(r["instruction"])["clip"]].add(r["id"])
    a, b = (
        {o["clip"]: o for o in it("results/" + f + ".jsonl")} for f in ["sensevoice", "sensevoice-yunxi"]
    )
    output = []
    with (ROOT / "catalog/双音色校听表.csv").open("w", encoding="utf-8-sig", newline="") as file:
        w = csv.writer(file)
        w.writerow(
            "片段ID 文字 角色 配音修读 晓晓秒数 云希秒数 晓晓识别 云希识别 晓晓字错 云希字错 字符数 关联题量 部分关联题号 疑似数字书写差异 晓晓音频 云希音频".split()
        )
        for k, r in slots.items():
            m, n = a[k], b[k]
            pair = [levels[k, voice] for voice in ("xiaoxiao", "yunxi")]
            if [q["sha256"] for q in pair] != [m["mp3"], n["mp3"]]:
                raise ValueError("audio levels are out of date " + k)
            refs = sorted(references[k])
            speech = pronunciation.get(k, {}).get("spoken", "")
            if n["chars"] != m["chars"] or m["chars"] != len(norm(r["text"])):
                raise ValueError(k)
            clips = ["media/" + v + "/" + k + ".mp3" for v in ("portable", "portable-yunxi")]
            digit = [
                bool(t["edits"] and only_representation(r["text"], t["transcript"])) for t in (m, n)
            ]
            tag = " ".join(nm for nm, val in zip(("晓晓", "云希"), digit) if val)
            row = [
                k,
                r["text"],
                r["actor"],
                speech,
                m["seconds"],
                n["seconds"],
                m["transcript"],
                n["transcript"],
                m["edits"],
                n["edits"],
                m["chars"],
                len(refs),
                " ".join(refs[:5]),
                tag,
                *clips,
            ]
            w.writerow(row)
            output.append(
                dict(
                    k=k,
                    t=r["text"],
                    x=m["transcript"],
                    y=n["transcript"],
                    a=m["seconds"],
                    b=n["seconds"],
                    u=m["edits"],
                    v=n["edits"],
                    n=m["chars"],
                    p=speech,
                    why=pronunciation.get(k, {}).get("reason", ""),
                    level=[q["active_rms_dbfs"] for q in pair],
                    pad=[[q["leading_ms"], q["trailing_ms"]] for q in pair],
                    digit=digit,
                    refs=refs,
                    role=r["actor"],
                )
            )
    totals = {v: sum(z.get(v, 0) for z in uses.values()) for v in ("X", "Y")}
    n = len(output)
    duo = sum(q["u"] == q["v"] == 0 for q in output)
    sx = sum(not q["u"] and q["v"] > 0 for q in output)
    sy = sum(not q["v"] and q["u"] > 0 for q in output)
    stats = dict(
        slots=n,
        exact_both=duo,
        exact_only_x=sx,
        exact_only_y=sy,
        neither_exact=n - duo - sx - sy,
        routed_references=totals,
        normalized_transcripts_disagree=sum(norm(q["x"]) != norm(q["y"]) for q in output),
        second_delta_median=round(statistics.median(q["b"] - q["a"] for q in output), 4),
        numeric_candidates=sum(any(r["digit"]) for r in output),
        per_voice_numeric=[sum(r["digit"][i] for r in output) for i in range(2)],
        pronunciation_adjustments=sum(bool(r["p"]) for r in output),
        high_error=sum(max(r["u"], r["v"]) > 0.30 * r["n"] for r in output),
    )
    write("results/voice-pairs.json", stats)
    js = (
        enc(dict(stats=stats, rows=output, opening=opening))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    (ROOT / "assets/voices.js").write_text("window.PAIRS=" + js + ";\n", encoding="utf8")
    print(enc(stats))


if __name__ == "__main__":
    build()
