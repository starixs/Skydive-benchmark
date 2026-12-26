"""Run self-authored controls in disposable copies. Never connects a real account or accepts candidate code."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[1]


def all_labs():
    return {
        "pa": ("pa/lab", ["-B", "selftest.py"], "validation.json"),
        "biz": ("biz/lab", ["-B", "selftest.py"], "validation.json"),
        "code": ("code/lab", ["-I", "-B", "selfcheck.py"], "results.json"),
        "python": ("code/lab/python_projects", ["-I", "-B", "trusted_demo.py"], "results.json"),
        "ops": ("ops/lab", ["-I", "-B", "selfcheck.py"], "results.json"),
        "work": ("work/lab", ["-B", "verify.py", "--self-test", "--report", "run.json"], "run.json"),
        "office": ("office/lab", ["-B", "verify.py", "--self-test", "--report", "run.json"], "run.json"),
        "creative": (
            "creative_lab",
            ["-B", "verify.py", "--self-test", "--report", "run.json"],
            "run.json",
        ),
        "legacy": ("legacy_lab", ["-B", "selftest.py"], "validation.json"),
        "robot": ("robot_lab", ["-I", "-B", "selfcheck.py"], "results.json"),
        "robot_more": ("robot_more", ["-I", "-B", "selftest.py"], "validation.json"),
        "ops_more": ("ops_more", ["-I", "-B", "selfcheck.py"], "validation.json"),
        "code_more2": ("code_more2", ["-I", "-B", "selfcheck.py"], "validation.json"),
        "code_more": ("code_more", ["-I", "-B", "selfcheck.py"], "validation.json"),
        "biz_more": ("biz_more", ["-B", "selftest.py"], "validation.json"),
        "pa_more": ("pa_more", ["-B", "selftest.py"], "validation.json"),
        "office_more2": (
            "office_more2",
            ["-B", "lab.py", "selftest", "--report", "run.json"],
            "run.json",
        ),
        "office_more": ("office_more", ["-B", "lab.py", "selftest", "--report", "run.json"], "run.json"),
        "interaction": ("interaction_lab", ["-B", "selftest.py"], "validation.json"),
    }


def check(key, definition):
    path, cmd, summary = definition
    with tempfile.TemporaryDirectory(prefix="skydive-lab-") as workspace:
        lab = P(workspace) / "lab"
        shutil.copytree(
            ROOT / "domains" / path,
            lab,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
        )
        if (lab / summary).exists():
            (lab / summary).rename(lab / ("previous-" + summary))
        exe = os.getenv("SD_" + key.upper() + "_PYTHON", sys.executable)
        env = os.environ.copy()
        # Lab files are copied to a disposable directory, outside the checkout.
        # Keep locally installed Node modules available there as well.
        if key in ("creative", "office_more2"):
            env["NODE_PATH"] = os.pathsep.join(
                q for q in (str(ROOT / "node_modules"), env.get("NODE_PATH")) if q
            )
        p = subprocess.run(
            [exe] + cmd,
            cwd=lab,
            env=env,
            capture_output=True,
            encoding="utf8",
            errors="replace",
            timeout=480,
        )
        if p.returncode or not (lab / summary).exists():
            raise RuntimeError((p.stderr or p.stdout)[-650:].replace(workspace, "<temporary>"))
        s = json.loads((lab / summary).read_text(encoding="utf-8"))
        t = s.get("summary", s)
        if t.get("ok", True) is not True or t.get("errors", 0) or t.get("product_runs", 0):
            raise ValueError("self-test failure")
        stats = {k: v for k, v in t.items() if isinstance(v, (int, bool, float))}
        if key in ("code", "ops", "python", "robot"):
            total = stats.get("probe_count", stats.get("probes", stats.get("selfcheck_rows")))
            if total is not None and stats.get("matched", stats.get("matches")) != total:
                raise ValueError("control mismatch")
        return dict(module=path, summary=stats, ok=True)


def main():
    m = argparse.ArgumentParser()
    m.add_argument(
        "--all",
        action="store_true",
        help="include optional office and browser/file testing dependencies",
    )
    m.add_argument("--report", type=P)
    m.add_argument("names", nargs="*")
    q = m.parse_args()
    labs = all_labs()
    chosen = q.names or [k for k in labs if q.all or k not in ["office", "creative", "office_more2"]]
    if any(k not in labs for k in chosen):
        m.error("unknown lab")
    result = {}
    for key in chosen:
        try:
            result[key] = check(key, labs[key])
            print("ok", key, flush=True)
        except Exception as e:
            print("failed", key, str(e), file=sys.stderr, flush=True)
            result[key] = dict(ok=False)
    report = dict(
        scope="disposable copies replayed; local controls only",
        passed=sum(s["ok"] for s in result.values()),
        n=len(result),
        details=result,
    )
    if q.report:
        q.report.parent.mkdir(parents=True, exist_ok=True)
        with q.report.open("x", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    return int(report["n"] != report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
