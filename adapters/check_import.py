"""Fake local dataset checks. No Hub connection or real upstream input."""

import hashlib
import json
import tempfile
from pathlib import Path as P

from import_duplex import inspect_data


def probe():
    from duplexcua.cli.fetch import fetch

    with tempfile.TemporaryDirectory() as path:
        src = P(path) / "synthetic"
        dst = P(path) / "out"
        name = "tasks/web/zh.jsonl"
        p = src / name
        p.parent.mkdir(parents=True)
        p.write_text(
            json.dumps(
                dict(
                    item_id="stardive-probe",
                    task_id="created-locally",
                    template_id="probe-only",
                    app="sandbox",
                    type="control",
                    language="zh",
                    opening=[dict(text="这是一条原创目录测试。")],
                    events=[],
                    expect={},
                )
            )
            + "\n"
        )
        (src / "SHA256SUMS").write_text(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + name + "\n")
        r = fetch(data=dst, source=src, log=lambda m: None)
        summary, rows = inspect_data(dst)
        if summary["items"] != 1 or not r["verified"]:
            raise ValueError("positive failed")
        (dst / name).write_text("changed")
        try:
            inspect_data(dst)
        except ValueError:
            return dict(
                fixture="local_synthetic",
                verified_import=True,
                detected_file_change=True,
                received_real_tasks=0,
            )
        raise ValueError("mutation missed")


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
