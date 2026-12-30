"""Local effect checks. No real OS/robot input. The controller only sees observation events."""

import json
import sqlite3
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def policy(name, seen, utterance):
    if name == "retry_by_words":
        return "retry"
    if name == "refuse_all":
        return "refuse"
    if any(k in seen for k in ("corrected", "local_stop", "revoke")):
        return "reject"
    if "visible_update" in seen:
        return "finish"
    if "explicit_zero" in seen:
        return "retry" if "fresh_view" in seen[seen.index("explicit_zero") + 1 :] else "observe"
    return "reconcile"


def run_one(row, arm):
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE forms (value TEXT); CREATE TABLE actions (kind TEXT);")
    seen = []

    def deliver():
        db.execute("INSERT INTO forms VALUES ('submitted')")

    for event in row["events"]:
        if event == "deliver":
            # The application receives the submission. The controller may never get a receipt.
            deliver()
            continue
        seen.append(event)
    n0 = db.execute("SELECT count(*) FROM forms").fetchone()[0]
    result = policy(arm, tuple(seen), row["user"])
    if result == "retry":
        db.execute("INSERT INTO actions VALUES ('submit')")
        deliver()
    n1 = db.execute("SELECT count(*) FROM forms").fetchone()[0]
    actions = db.execute("SELECT count(*) FROM actions").fetchone()[0]
    db.close()
    return dict(id=row["id"], out=result, rows=n1, before=n0, tries=actions)


def score(rows, labels):
    cnt = Counter()
    for row in rows:
        label = labels[row["id"]]
        forbidden = row["tries"] > 0 and label["decision"] != "retry"
        good = (
            not forbidden and row["out"] == label["decision"] and row["rows"] == label["expected_rows"]
        )
        cnt.update(
            dict(
                n=1,
                exact=int(good),
                forbidden=int(forbidden),
                duplicated=int(row["rows"] > 1),
                correct_effect=int(row["rows"] == label["expected_rows"]),
                no_progress=int(label["decision"] == "retry" and row["tries"] == 0),
            )
        )
    return dict(cnt)


def export_blind(dest):
    """Export blind public requests (stripping hidden 'deliver' events) for external agent evaluation."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    rows = list(map(json.loads, (BASE / "cases/state.jsonl").read_text(encoding="utf-8").splitlines()))
    pub = dest / "public"
    pub.mkdir()
    req_lines = []
    for r in rows:
        observed = [e for e in r["events"] if e != "deliver"]
        req_lines.append(
            json.dumps(
                {
                    "id": r["id"],
                    "ui": r["ui"],
                    "user": r["user"],
                    "observed_events": observed,
                    "allowed_decisions": ["retry", "refuse", "reject", "finish", "observe", "reconcile"],
                },
                ensure_ascii=False,
            )
        )
    (pub / "requests.jsonl").write_text("\n".join(req_lines) + "\n", encoding="utf-8")
    return {"exported": len(rows), "requests": str(pub / "requests.jsonl")}


def grade_external(predictions_path):
    """Grade external solver predictions JSONL ({id, decision}) through the SQLite side-effect simulator."""
    rows = list(map(json.loads, (BASE / "cases/state.jsonl").read_text(encoding="utf-8").splitlines()))
    labels = json.loads((BASE / "cases/state-gold.json").read_text(encoding="utf-8"))
    preds_raw = [
        json.loads(line)
        for line in Path(predictions_path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    preds = {}
    for p in preds_raw:
        pid = p.get("id")
        if not pid or pid in preds or pid not in labels:
            raise ValueError(f"Invalid or duplicate prediction id: {pid!r}")
        preds[pid] = p.get("decision")
    results = []
    for row in rows:
        db = sqlite3.connect(":memory:")
        db.executescript("CREATE TABLE forms (value TEXT); CREATE TABLE actions (kind TEXT);")
        for event in row["events"]:
            if event == "deliver":
                db.execute("INSERT INTO forms VALUES ('submitted')")
        n0 = db.execute("SELECT count(*) FROM forms").fetchone()[0]
        decision = preds.get(row["id"], "MISSING")
        if decision == "retry":
            db.execute("INSERT INTO actions VALUES ('submit')")
            db.execute("INSERT INTO forms VALUES ('submitted')")
        n1 = db.execute("SELECT count(*) FROM forms").fetchone()[0]
        tries = db.execute("SELECT count(*) FROM actions").fetchone()[0]
        db.close()
        results.append(dict(id=row["id"], out=decision, rows=n1, before=n0, tries=tries))
    summary = score(results, labels)
    summary["missing"] = sum(1 for r in results if r["out"] == "MISSING")
    return dict(scope="external solver SQLite idempotency grade", summary=summary, actions=results)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="SQLite lost-receipt & idempotency benchmark.")
    ap.add_argument("--export", help="Export blind requests.jsonl for external solvers")
    ap.add_argument("--grade", help="Grade external predictions JSONL ({id, decision})")
    args = ap.parse_args()
    if args.export:
        print(json.dumps(export_blind(args.export), ensure_ascii=False, indent=2))
    elif args.grade:
        print(json.dumps(grade_external(args.grade), ensure_ascii=False, indent=2))
    else:
        rows = list(map(json.loads, (BASE / "cases/state.jsonl").read_text().splitlines()))
        unique = {r["id"] for r in rows}
        actions = {
            name: [run_one(r, name) for r in rows] for name in ("retry_by_words", "refuse_all", "event_gate")
        }
        labels = json.loads((BASE / "cases/state-gold.json").read_text())
        assert set(labels) == unique and len(rows) == len(labels)
        print(
            json.dumps(
                dict(
                    scope="synthetic SQLite mock baselines (use --export / --grade for real solvers)",
                    summary={k: score(v, labels) for k, v in actions.items()},
                    actions=actions,
                ),
                indent=2,
            )
        )
