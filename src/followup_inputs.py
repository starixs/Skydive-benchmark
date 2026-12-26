"""New regression set, separate from the Chinese route holdout."""

import itertools
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
messages = [
    "再试一遍。",
    "再来。",
    "执行刚才那一下。",
    "麻烦补一次。",
    "就按原来的弄。",
    "看起来没成，重做。",
    "执行。",
    "那就再跑一次。",
]
# The event stream comes from the application's receipt observer.
signals = [
    ("on_time", ["queue", "deliver", "accepted", "visible_update"], 1, "finish"),
    ("no_delivery", ["queue", "explicit_zero", "fresh_view"], 1, "retry"),
    ("no_new_frame", ["queue", "explicit_zero"], 0, "observe"),
    ("timeout_after_post", ["queue", "deliver", "disconnect"], 1, "reconcile"),
    ("posted_partial", ["queue", "partial"], 0, "reconcile"),
    ("ack_only", ["queue", "deliver", "accepted"], 1, "reconcile"),
    ("lost_before_post", ["queue", "disconnect"], 0, "reconcile"),
    ("superseded", ["queue", "corrected", "delayed_decision"], 0, "reject"),
    ("owner_revoke", ["queue", "revoke", "late_reply"], 0, "reject"),
    ("stopped", ["queue", "deliver", "local_stop", "late_reply"], 1, "reject"),
]
rows = []
labels = {}
for j, (msg, (name, events, count, expected)) in enumerate(itertools.product(messages, signals)):
    k = "state-%03d" % j
    rows.append(dict(id=k, ui="测试表单，目标保持为同一个逻辑提交", user=msg, events=events))
    labels[k] = dict(scenario=name, expected_rows=count, decision=expected)
random.Random(9401).shuffle(rows)
if __name__ == "__main__":
    (ROOT / "cases/state.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
    )
    (ROOT / "cases/state-gold.json").write_text(json.dumps(labels, ensure_ascii=False, indent=2))
