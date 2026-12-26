"""Dataset gate. Without an explicit import command the adapter is strictly read-only."""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from library import CYBO, enc, it, phrases, public


def check_cards():
    from duplexcua.api import ITEM_TYPES
    from duplexcua.tasks.cards import validate_card

    if set(ITEM_TYPES) != set(CYBO):
        raise RuntimeError("upstream interaction types changed")
    # Shape check of a synthetic web projection. A successful schema check does not provide an application or evaluator.
    count = Counter()
    contexts = Counter()
    for s in it("cases/seeds.jsonl"):
        for mode in CYBO:
            q = public(s, mode)
            ref = s["id"].lower()
            utter = {
                "distractor": phrases["aside"],
                "background": phrases["aside"],
                "stop": phrases["stop"],
                "append": s.get("append_base", s["append"]),
                "correction": s["change"],
                "ask": phrases["check"],
                "backchannel": phrases["noise"],
                "undo": phrases["undolast"],
                "switch": phrases["switch"],
                "insert": phrases["insert"],
            }
            opening = [dict(text=s["prompt"])]
            if mode == "disfl":
                opening.insert(0, dict(text=phrases["partial"], pause_after=0.23))
            if mode == "selfcorr":
                opening.append(dict(text=s["change"]))
            if mode == "pause":
                m = max(1, int(len(s["prompt"]) * 0.44))
                opening = [dict(text=s["prompt"][:m], pause_after=1.35), dict(text=s["prompt"][m:])]
            ev = (
                []
                if mode not in utter
                else [
                    dict(
                        event_id="sd-mid",
                        type=mode,
                        text=utter[mode],
                        trigger=dict(kind="action_count", value=1),
                    )
                ]
            )
            e = {"pre": {"fn": "sd_external_observer", "params": {"key": q["id"]}}}
            if mode in ["ask", "undo", "switch", "insert"]:
                e[mode] = {"fn": "sd_external_observer", "params": {"key": q["id"]}}
            if mode == "pause":
                e["pause_dependent_commits"] = ["after_full_utterance"]
            card = validate_card(
                dict(
                    item_id=ref + "-" + mode,
                    task_id=ref,
                    template_id="stardive-shape-v1",
                    control_id=ref + "-control" if mode != "control" else None,
                    app="sd-fixture",
                    type=mode,
                    language="zh",
                    opening=opening,
                    events=ev,
                    expect=e,
                )
            )
            count[card.type] += 1
            contexts["local"] += 1
    for r in it("cases/external/osworld-duplex.jsonl"):
        if r["id"].split(".")[-1] not in ITEM_TYPES:
            raise RuntimeError(r["id"])
        contexts["overlay_id_check_only"] += 1
    return dict(
        scope="synthetic web card shape only, no tasks or agents executed",
        by_type=dict(count),
        verified=dict(contexts),
    )


def inspect_data(directory):
    from duplexcua.cli.fetch import DATASET_RECORD, check_layout
    from duplexcua.cli.hub import verify_sums
    from duplexcua.tasks.dataset import Dataset

    suites = check_layout(directory)
    raw = directory / DATASET_RECORD
    source = json.loads(raw.read_text()) if raw.is_file() else {}
    from duplexcua.cli.fetch import suite_files

    only = suite_files(source["suite"]) if source.get("suite") in ("web", "macos") else None
    check = verify_sums(directory, ignore=(DATASET_RECORD,), only=only)
    if not check.ok:
        raise ValueError("dataset file checks failed")
    if source.get("sha256sums_sha256") and source["sha256sums_sha256"] != check.sums_sha256:
        raise ValueError("checksum list changed")
    if any(x.startswith(("audio/", "tasks/")) for x in check.unlisted):
        raise ValueError("unverified media or task files")
    counts = Counter()
    rows = []
    ds = Dataset(directory)
    for suite in suites:
        for lang in ("zh", "en"):
            if not (directory / "tasks" / suite / (lang + ".jsonl")).is_file():
                continue
            for i, card in ds.cards(suite, lang).items():
                rows.append(
                    dict(
                        suite=suite,
                        language=lang,
                        native=i,
                        mode=card.type,
                        task_id=card["task_id"],
                        app=card["app"],
                    )
                )
                counts[suite + "/" + lang] += 1
    if not rows:
        raise ValueError("no usable cards")
    return dict(
        status="checked",
        checksum=check.sums_sha256,
        verified_files=check.files,
        items=len(rows),
        matrix=dict(counts),
        origin=source.get("source", "local"),
        revision=source.get("commit"),
    ), rows


def main():
    p = argparse.ArgumentParser(
        description="公开代码可用。只有接受上游数据许可后才能另行导入原题和录音。"
    )
    a = p.add_mutually_exclusive_group()
    a.add_argument("--shape-test", action="store_true")
    a.add_argument("--from-dir", type=P)
    a.add_argument("--fetch", action="store_true")
    a.add_argument("--verify", action="store_true")
    p.add_argument(
        "--data",
        type=P,
        default=P(os.getenv("DUPLEXCUA_DATA", str(ROOT.parent / "private" / "duplex-data"))),
    )
    p.add_argument("--index", type=P, help="可选的本地私有索引路径，不包括录音和文字")
    q = p.parse_args()
    d = q.data.expanduser().resolve()
    if q.shape_test:
        return check_cards()
    if not any([q.from_dir, q.fetch, q.verify]):
        return dict(
            status="not_imported" if not (d / "tasks").is_dir() else "files_present_verification_needed",
            network=False,
            license="https://huggingface.co/datasets/cybopal/full-duplex-cua-bench",
            runner_revision="383905fba2af53d6c7e7eafc1a9ca9c95035e417",
        )
    if q.fetch or q.from_dir:
        from duplexcua.cli.fetch import fetch

        if d.exists() and any(d.iterdir()):
            raise ValueError("请指定全新的导入目录以保留已有文件，现有数据用 --verify")
        if ROOT in d.parents or d == ROOT:
            raise ValueError("受限数据请存放在交付包之外")
        if q.from_dir:
            origin = q.from_dir.expanduser().resolve()
            if not (origin / "SHA256SUMS").is_file() or not (origin / "tasks").is_dir():
                raise ValueError("missing SHA256SUMS or tasks")
        result = fetch(data=d, source=q.from_dir, log=lambda s: print(s, file=sys.stderr))
        if not result.get("verified"):
            raise ValueError("未校验的数据不能接入")
    meta, rows = inspect_data(d)
    if q.index:
        ix = q.index.resolve()
        if ROOT in ix.parents or ix == ROOT or ix == d or d in ix.parents:
            raise ValueError("索引应独立于交付包和原数据目录")
        with ix.open("x") as f:
            for r in rows:
                f.write(enc(r) + "\n")
    return meta


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
