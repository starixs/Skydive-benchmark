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


if __name__ == "__main__":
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
                scope="synthetic SQLite, not production",
                summary={k: score(v, labels) for k, v in actions.items()},
                actions=actions,
            ),
            indent=2,
        )
    )
