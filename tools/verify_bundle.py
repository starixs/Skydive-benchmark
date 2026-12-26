"""No network. Validate referential integrity, schemas, split isolation, observer expectations and optional media digests."""

import collections
import json
import os
import sys
from itertools import zip_longest
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "src"))
from asr_audit import edits, norm
from lab_registry import lab, supported
from library import (
    CYBO,
    MODES,
    ROOT,
    expected,
    h,
    it,
    native,
    public,
    read,
    safe_group,
    split,
    track,
    view,
)
from speakers import FOLDERS, KEYS, NAMES, default_voice, rendered
from voice_assets import inspect, spec


def need(condition, describe):
    if not condition:
        raise ValueError(str(describe))


def unique(records, key="id"):
    result = {}
    for r in records:
        k = r[key]
        if k in result:
            raise ValueError("duplicate " + k)
        result[k] = r
    return result


def frozen(p):
    for line in (ROOT / p).read_text().splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            need(h((ROOT / name).read_bytes()) == digest, "frozen file changed " + name)


def real_audio(rows, verify=False):
    checked = 0
    duration = 0
    for t in rows:
        f = ROOT / t["file"]
        need(f.is_file() and not f.is_symlink() and f.stat().st_size > 128, f)
        if verify:
            if f.suffix == ".wav":
                r = inspect(f)
                need(
                    r["sha256"] == t["sha256"]
                    and r["seconds"] == t["seconds"]
                    and r["peak"] == t["peak"],
                    f,
                )
            elif f.suffix == ".mp3":
                b = f.read_bytes()
                need(
                    h(b) == t["sha256"]
                    and (b[:3] == b"ID3" or b[0] == 255 and b[1] & 224 == 224)
                    and t["sample_rate"] == 24000
                    and t["peak"] > 60,
                    f,
                )
            else:
                raise ValueError("unexpected format")
        checked += 1
        duration += t["seconds"]
    return {"checked": checked, "hours": round(duration / 3600, 3)}


def check(media=False, upstream=False):
    out = {}
    frozen("cases.sha256")
    frozen("frozen.sha256")
    data = read("catalog/summary.json")
    src = unique(it("catalog/sources.jsonl"))
    raw = unique(it("sources/registry.jsonl"))
    need(set(src) == set(raw) and len(src) == data["source_cards"], "source membership")
    original = unique(it("cases/seeds.jsonl"))
    splits = unique(it("catalog/splits.jsonl"))
    buckets = {}
    need(len(original) == data["seeds"] and set(original) == set(splits), "seeds")
    for k, s in original.items():
        need(
            set(s["source"]) <= src.keys() and all(k in src[x]["seeds"] for x in s["source"]),
            "source " + k,
        )
        need(split(s) == splits[k]["partition"] and safe_group(s) == splits[k]["family_hash"], k)
        need(buckets.setdefault(safe_group(s), split(s)) == split(s), "split leakage")
    need(
        data["splits"] == dict(collections.Counter(split(s) for s in original.values())), "split counts"
    )
    need(len(set(s["prompt"].strip() for s in original.values())) == len(original), "duplicate opening")
    en = unique(it("catalog/osworld-audio.jsonl"), "clip")
    zh = unique(it("catalog/utterances.jsonl"), "clip")
    assignment = read("catalog/voice-assignments.json")
    need(set(assignment) == set(original), "speaker inventory")
    primary = collections.Counter(assignment.values())
    need(all(assignment[k] == KEYS[default_voice(k)] for k in original), "speaker binding")
    for name in data["tracks"]:
        counts = collections.Counter(assignment[k] for k, s in original.items() if track(s) == name)
        need(abs(counts["xiaoxiao"] - counts["yunxi"]) <= 1, name)
    spoken_forms = read("catalog/pronunciation.json")
    need(set(spoken_forms) <= set(zh), "pronunciation inventory")
    need(
        all(zh[k]["text"] == v["original"] and v["spoken"].strip() for k, v in spoken_forms.items()),
        "pronunciation text",
    )
    for group in ("domain", "partition"):
        cast_by_group = collections.defaultdict(collections.Counter)
        for k, s in original.items():
            label = s["domain"] if group == "domain" else split(s)
            cast_by_group[label][assignment[k]] += 1
        for label, counts in cast_by_group.items():
            need(abs(counts["xiaoxiao"] - counts["yunxi"]) <= 1, group + " " + label)
        if group == "partition":
            out["voices_by_split"] = dict(cast_by_group)
    digest_owner = {}
    pcm_owner = {}
    media_roles = {}
    mp3 = {}
    raw = []
    asr_edits = 0
    asr_chars = 0
    for j, tag in enumerate(KEYS):
        raws = unique(it("catalog/" + ["zh-audio", "zh-yunxi"][j] + ".jsonl"), "clip")
        files = unique(it("catalog/" + ["portable-audio", "portable-yunxi"][j] + ".jsonl"), "clip")
        rec = unique(it("results/" + ["sensevoice", "sensevoice-yunxi"][j] + ".jsonl"), "clip")
        need(set(raws) == set(zh) == set(files) == set(rec), "voice set " + tag)
        for k, t in zh.items():
            r = raws[k]
            f = files[k]
            v = rec[k]
            need(spec(t["text"], t["actor"])["clip"] == k, k)
            need(
                all(t[q] == r[q] for q in ["text", "actor"])
                and r["speaker"] == f["speaker"] == v["speaker"] == NAMES[j],
                k,
            )
            need(
                f["engine"] == "travisvn/openai-edge-tts"
                and f["commit"] == "edaed2afd2cdedcc4648380185d8d7cf7a1eee97"
                and f["speed"] == 1.0,
                "engine",
            )
            need(
                h(t["text"]) == f["text_hash"]
                and h(spoken_forms.get(k, {}).get("spoken", t["text"])) == f["tts_hash"]
                and f["seconds"] == r["seconds"] == v["seconds"]
                and f["sha256"] == r["mp3_sha256"] == v["mp3"]
                and r["sha256"] == v["sha256"],
                "content " + k,
            )
            need(
                r["file"] == "media/" + FOLDERS[j] + "/" + k + ".wav"
                and rendered(r["file"]) == f["file"],
                k,
            )
            need(
                digest_owner.setdefault(f["sha256"], j) == j
                and pcm_owner.setdefault(r["sha256"], j) == j,
                "identical audio under both speakers " + k,
            )
            need(len(f["waveform"]) == 52 and f["waveform"].isdigit() and f["seconds"] > 0, k)
            need(
                v["chars"] == len(norm(t["text"]))
                and v["edits"] == edits(norm(t["text"]), norm(v["transcript"])),
                "incorrect ASR reference " + k,
            )
            media_roles[r["file"]] = j
            mp3[f["file"]] = f
            raw.append(r)
            asr_edits += v["edits"]
            asr_chars += v["chars"]
    need(len(mp3) == len(raw) == 2 * len(zh), "two audio groups")
    individual = list(it("catalog/voice-levels.jsonl"))
    digests = {(f["clip"], KEYS[NAMES.index(f["speaker"])]): f["sha256"] for f in mp3.values()}
    need(
        len(individual) == len(mp3)
        and {(r["clip"], r["speaker"]): r["sha256"] for r in individual} == digests,
        "level measurements",
    )
    release = read("results/portable-check.json")
    need(
        release["mp3_files"] == len(mp3)
        and release["primary_count"] == primary
        and release["paired_clips"] == len(zh)
        and release["unique_audio_hashes"] == len(digest_owner)
        and release["pronunciation_slots"] == len(spoken_forms),
        "voice package summary",
    )
    inventory = {f.relative_to(ROOT).as_posix() for f in (ROOT / "media").rglob("*.mp3")}
    need(inventory == set(mp3), "undeclared or missing voice files")
    out["paired_clips"] = len(zh)
    out["phonetic_adjustments"] = len(spoken_forms)
    speakers = collections.Counter()
    backgrounds = collections.Counter()
    seen = set()
    kind = collections.Counter()
    cases = 0
    for r, g in zip_longest(it("cases/episodes.jsonl"), it("cases/episodes-gold.jsonl")):
        need(r and g and r["id"] == g["id"] and r["id"] not in seen, "episode ids")
        i, m = r["id"].split(".")
        s = original[i]
        seen.add(r["id"])
        kind[m] += 1
        cases += 1
        need(r == public(s, m) and g == expected(s, m), "stale script " + r["id"])
        need(
            not {"goal", "expected", "gold", "target", "guard", "verify", "alternate", "extra"}
            & r.keys(),
            "leak",
        )
        channels = set()
        for a in r["steps"]:
            channels.add(a["channel"])
            if "wav" in a:
                need(a["wav"] in media_roles and "text" not in a, r["id"])
                who = media_roles[a["wav"]]
                is_bg = a["channel"] == "environment.voice"
                need(who == (default_voice(i) ^ int(is_bg)), r["id"] + " wrong speaker")
                (backgrounds if is_bg else speakers)[KEYS[who]] += 1
        need({"island.text", "island.voice"} <= channels, "not mixed " + r["id"])
    need(
        cases == len(original) * len(MODES) == data["episodes"]
        and set(kind) == set(MODES)
        and set(kind.values()) == {len(original)},
        "arm inventory",
    )
    for key, counts in [("primary", primary), ("owner", speakers), ("background", backgrounds)]:
        need(counts["xiaoxiao"] == counts["yunxi"] > 0, key + " not evenly assigned")
    out.update(
        seeds=len(original),
        families=data["families"],
        partitions=len(buckets),
        voices=dict(primary),
        owner_turns=dict(speakers),
        background_turns=dict(backgrounds),
        scripts=cases,
        tracks=data["tracks"],
        modes=len(kind),
    )
    legacy = unique(it("cases/legacy-interactions.jsonl"))
    example = unique(it("cases/legacy-examples.jsonl"), "case_id")
    ids = {f"{d}{i:02d}.{j}" for d in "ABCD" for i in range(1, 11) for j in range(1, 5)}
    need(ids == set(legacy) == set(example), "original scenarios")
    for k, t in legacy.items():
        q = view(k)
        need(q["initial"] == t["setup"] and q["steps"][-1]["text"] == t["text"], k)
        need(all("wav" not in a or a["wav"] in media_roles for a in q["steps"]), k)
    need(
        view("B05.1")["steps"][0]["wav"]
        == view("B05.2")["steps"][0]["wav"]
        == view("B05.3")["steps"][0]["wav"],
        "homophone",
    )
    need(
        not any(s.get("wav") == spec(legacy["D06.3"]["voice"])["file"] for s in view("D06.3")["steps"]),
        "missing audio fragment leaked",
    )
    need(
        all(view("B07." + str(n))["steps"][-1]["at"] == "clarification_requested" for n in (2, 3, 4)),
        "staging",
    )
    need(unique(it("domains/legacy_lab/interactions.jsonl")) == legacy, "lab drift")
    for key, c in legacy.items():
        for step in view(key)["steps"]:
            if "wav" not in step:
                continue
            other = step["channel"] == "environment.voice" and step.get("source") != "loopback"
            need(media_roles[step["wav"]] == (default_voice(key) ^ other), "legacy speaker " + key)
    out["legacy"] = len(legacy)
    labs = read("catalog/labs.json")
    need(
        all(
            k in original
            and (ROOT / v["entry"].split("#")[0]).is_file()
            and (ROOT / v["readme"]).is_file()
            for k, v in labs.items()
        ),
        "lab links",
    )
    need(set(labs) == set(original), "missing individual evaluator")
    out["with_lab"] = len(labs)
    out["office_with_lab"] = sum(track(original[i]) == "办公与创作" for i in labs)
    need(set(read("domains/robot_lab/bindings.json")) <= set(labs), "robot binding")
    for n in ["pa", "biz"]:
        for r in read("domains/" + n + "/lab/tasks.json"):
            x = original[r["seed_id"]]
            need(all(r[k] == x[k] for k in ["prompt", "change", "append"]), x["id"])
    for fld in ["domains/office/lab", "domains/work/lab", "domains/creative_lab"]:
        for r in it(fld + "/selected.jsonl"):
            need(r == original[r["id"]], "task drift " + r["id"])
    for f in (ROOT / "domains").glob("*/bindings.json"):
        for i, record in read(f).items():
            need(i in labs and labs[i]["root"] == "domains/" + f.parent.name, "missing lab " + i)
            if "prompt" in record:
                need(record == original[i], "lab seed drift " + i)
    for name in supported():
        module = lab(name)
        for i, r in module.TASKS.items():
            need(
                i in original and all(r[k] == original[i][k] for k in ["prompt", "change", "append"]), i
            )
    split_rows = unique(it("catalog/spoken-splits.jsonl"))
    need(
        len(split_rows) == 15357 and len({r["first_sha256"] for r in split_rows.values()}) == 13104,
        "voice split coverage",
    )
    out["speech_first"] = len(split_rows)
    for file, n in [("runner", 240), ("legacy-wav", 240), ("osworld-wav", 180)]:
        r = list(it("results/duplex/" + file + ".jsonl"))
        if file != "runner":
            for x in r:
                for wav in x["wav"]:
                    if wav.startswith("media/en-US/"):
                        need(file == "osworld-wav" and P(wav).stem in en, "native English")
                    else:
                        need(
                            media_roles.get(wav) == default_voice(x["id"]),
                            "runner speaker drift " + x["id"],
                        )
        need(len(r) == n and len(set((x["id"], x["arm"], x["negative"]) for x in r)) == n, file)
        need(
            all(
                x["checked"] != x["negative"]
                and not x["trace_errors"]
                and x["result"] == "completed"
                and (file == "runner" or x["played"] == len(x["wav"]))
                for x in r
            ),
            file,
        )
    matrix = list(it("results/duplex/all-types.jsonl"))
    keys = {(v["seed"], v["mode"], v["negative"]) for v in matrix}
    need(
        len(matrix) == 56
        and keys == {(i, m, t) for i in ["OP001", "BZ047"] for m in CYBO for t in (True, False)},
        "all types",
    )
    need(
        all(
            v["passing_state"] != v["negative"]
            and v["errors"] == 0
            and v["result"] == "completed"
            and v["voice"] == NAMES[default_voice(v["seed"])]
            and all(f in media_roles for f in v["waves"])
            for v in matrix
        ),
        "duplex signals",
    )
    info = read("catalog/suites.json")
    sets = info["suites"]
    need(
        h((ROOT / "catalog/upstream.jsonl").read_bytes()) == info["stats"]["manifest"], "catalog digest"
    )
    nd = collections.Counter()
    nu = collections.Counter()
    typ = collections.Counter()
    native_ids = set()
    ids = set()
    qset = set()
    orig = unique(it("catalog/osworld.jsonl"))
    osrows = {}
    public_counts = collections.defaultdict(collections.Counter)
    typed = iter(it("cases/external/linked-turns.jsonl"))
    for r in it("catalog/upstream.jsonl"):
        k = r["suite"]
        name = (k, r["native"])
        need(k in sets and name not in native_ids and r["id"] not in ids, "catalog key")
        ids.add(r["id"])
        native_ids.add(name)
        nd[k] += 1
        typ[r["unit"]] += 1
        if k == "os":
            n = r["native"]
            osrows[r["id"]] = r
            need(n in orig and orig[n]["path"] == r["path"] and P(r["voice"]).stem in en, n)
        if r.get("input_sha256"):
            public_counts[k][KEYS[default_voice(r["id"])]] += 1
            qset.add(r["input_sha256"])
            nu[k] += 1
            q = next(typed, None)
            need(q and q == native(r) and P(q["steps"][-1]["wav"]).stem in zh, r["id"])
    need(next(typed, None) is None and set(nd) == set(sets), "paired input count")
    need(
        typ == info["stats"]["units"] and len(qset) == info["stats"]["distinct_input_strings"],
        "catalog stats",
    )
    for k, s in sets.items():
        need(nd[k] == s["rows"] and nu[k] == s["input_rows"] and s["ref"] in src, k)
        if upstream and s["input_rows"]:
            p = P(
                os.environ.get("SD_TEXT_CACHE", ROOT.parent / "upstream" / "StarDive-public-inputs")
            ) / (k + ".jsonl")
            need(p.is_file() and h(p.read_bytes()) == s["cache_hash"], "upstream cache " + k)
    totals = collections.Counter()
    for suite, counts in public_counts.items():
        need(abs(counts["xiaoxiao"] - counts["yunxi"]) <= 1, "source mix " + suite)
        totals.update(counts)
    need(abs(totals["xiaoxiao"] - totals["yunxi"]) <= 1, "source mix")
    out["public_overlay_voices"] = dict(totals)
    os_counts = collections.Counter(KEYS[default_voice(k)] for k in osrows)
    need(
        os_counts["yunxi"] == os_counts["xiaoxiao"]
        and all(default_voice(k) == default_voice("os-" + v["native"]) for k, v in osrows.items()),
        "OSWorld voice mapping",
    )
    out["osworld_overlay_voices"] = dict(os_counts)
    arms = set()
    for q, g in zip_longest(
        it("cases/external/osworld-duplex.jsonl"), it("cases/external/osworld-duplex-checks.jsonl")
    ):
        key, m = q["id"].split(".")
        need(g and g["id"] == q["id"] and q["id"] not in arms and q == native(osrows[key], m), q["id"])
        arms.add(q["id"])
    need(len(arms) == len(orig) * len(CYBO) and len(orig) == 368, "OSWorld")
    out.update(
        source_cards=len(src),
        suites=len(nd),
        source_rows=sum(nd.values()),
        with_prompts=sum(nu.values()),
        distinct_prompts=len(qset),
        osworld_variants=len(arms),
        all_public_prompt_hashes_checked=upstream,
    )
    need(set(split_rows) <= ids, "speech references")
    v = read("results/voice-summary.json")
    need(
        asr_edits == v["edits"] and asr_chars == v["char_count"] and len(raw) == v["clips"],
        "ASR results",
    )
    pairs = read("results/voice-pairs.json")
    need(
        pairs["slots"] == len(zh)
        and pairs["routed_references"]
        == {
            "X": speakers["xiaoxiao"] + backgrounds["xiaoxiao"],
            "Y": speakers["yunxi"] + backgrounds["yunxi"],
        },
        "release role counts",
    )
    need(pairs["pronunciation_adjustments"] == len(spoken_forms), "pronunciation summary")
    levels = read("results/voice-levels.json")
    need(
        levels["mp3_count"] == len(mp3)
        and all(
            levels["voices"][k]["activity_detected"]
            == levels["voices"][k]["reference_sha256_matches"]
            == len(zh)
            for k in KEYS
        ),
        "replay checks",
    )
    snapshots = read("results/snapshot-controls.json")
    need(
        not snapshots["stale_accepted"]
        and snapshots["paired"] == 984
        and all(
            x["reference_accepted"] == 984 and x["stale_rejected"] == 492
            for x in snapshots["controls"].values()
        ),
        "snapshot checks",
    )
    need(
        read("results/lab-replay.json")["passed"] == 19
        and read("results/lab-matrix.json")["bound"] == len(original),
        "lab controls",
    )
    stream = read("results/stream-checks.json")
    need(
        stream["errors"] == 0
        and stream["scenarios"] == dict(generic=cases, original=len(legacy))
        and set(stream["by_interaction"]) == set(MODES) | {"legacy"},
        "stream coverage",
    )
    out["transport_frames"] = stream["pcm_frames"]
    out["snapshot_pairs"] = snapshots["paired"]
    out["portable"] = real_audio(mp3.values(), media)
    ready = [(ROOT / "media" / n).is_dir() for n in FOLDERS]
    if any(ready):
        need(all(ready), "incomplete PCM export")
        out["reference"] = real_audio(raw, media)
    if (ROOT / "media/en-US").is_dir():
        local = ROOT / "media/en-US/manifest.jsonl"
        out["osworld_reference"] = real_audio(it(local) if local.is_file() else en.values(), media)
    out["verified_audio_hashes"] = media
    for p in [
        "index.html",
        "assets/bank.js",
        "assets/peaks.js",
        "README.md",
        "docs/出题.html",
        "docs/双声校听.html",
        "assets/voices.js",
        "results/voice-pairs.json",
        "catalog/双音色校听表.csv",
        "catalog/执行与验收矩阵.csv",
        "docs/入门.html",
        "docs/实验结果.md",
        "docs/新增任务.md",
    ]:
        need((ROOT / p).is_file(), p)
    out["verified"] = True
    return out


if __name__ == "__main__":
    print(
        json.dumps(check("--media" in sys.argv, "--upstream" in sys.argv), ensure_ascii=False, indent=2)
    )
