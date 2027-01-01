"""Independent approval of real product observations. A reference result cannot authorize release."""

from __future__ import annotations

import os
import re
import stat
import subprocess
from pathlib import Path

from . import integration
from .catalog import file_sha
from .displays.device import policy as display_policy
from .encoding import EVIDENCE, HERE, decode, encode, hash_object, inside, require

CONTEXT = b"StarDive-Benchmark-Release/v1\0"
SCHEMA = "stardive-release/1"


def git_revision():
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(HERE), "--no-replace-objects", *args], text=True
        ).strip()

    require(
        not git("status", "--porcelain", "--", "."),
        "commit the reviewed benchmark before generating release material",
    )
    return git("rev-parse", "HEAD")


def suites(catalog):
    return {
        level: dict(
            tasks=len(tasks),
            task_digest=hash_object(tasks),
            repeats=integration.repeats(level),
            **display_policy(catalog.screens["plan"], level),
        )
        for level in ("L2", "L3", "L4")
        for tasks in [integration.required(catalog, level)]
    }


def snapshot(catalog, revision):
    """Ship *data* to the product. No remotely evaluated benchmark code is needed for its smoke tests."""
    require(re.fullmatch("[0-9a-f]{40}", revision), "not a release revision")
    audit = integration.gate(catalog, "L1")
    require(audit["exit"] == 0, "recorded regressions")
    items = [
        dict(
            id=k,
            line=j["line"],
            kind=catalog.observations[k]["kind"],
            receipt=catalog.observations[k]["digest"],
        )
        for k, j in sorted(catalog.jobs.items())
    ]
    cases = {
        k: catalog.observations[k]["observation"] for k in ("LOCAL-guard", "LOCAL-decisions", "MAIL-draft")
    }
    matrix = decode((EVIDENCE / "matrix.json").read_bytes())
    return dict(
        schema="stardive-smoke/1",
        repository_id=1512268507,
        revision=revision,
        suite=catalog.revision,
        plans=suites(catalog),
        tasks=items,
        prior={k: v["task_ids"].split() for k, v in catalog.prior.items()},
        scopes={k: v["capabilities"] for k, v in catalog.lines.items()},
        checks=cases,
        display_profiles=catalog.screens["plan"]["profiles"],
        display_goals={v["id"]: v["line"] for v in catalog.screens["plan"]["goals"]},
        display_layouts=[k["id"] for k in catalog.screens["plan"]["layouts"]],
        screens=[
            [r["id"], r["target"], r["roundtrip"], r["dpr"], r["initial"], hash_object(r), r["reflow"]]
            for r in catalog.screens["rows"]
        ],
        windows=matrix,
        window_digest=hash_object(matrix),
    )


def write_snapshot(catalog, destination):
    data = snapshot(catalog, git_revision())
    # Structured, diffable source. One receipt per line and one profile per line.
    lines = ["{"]
    for name in sorted(data):
        if name in ("tasks", "windows", "screens", "display_profiles"):
            lines.append("  " + encode(name) + ": [")
            lines.append(",\n".join("    " + encode(v) for v in data[name]))
            lines.append("  ],")
        else:
            lines.append("  " + encode(name) + ": " + encode(data[name]) + ",")
    lines[-1] = lines[-1].removesuffix(",")
    lines.append("}")
    with Path(destination).open("x", encoding="utf8", newline="\n") as stream:
        stream.write("\n".join(lines) + "\n")
    return dict(suite=catalog.revision, revision=data["revision"], sha256=file_sha(Path(destination)))


def read_key(path):
    # Optional dependency only on an independent review workstation.
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    path = Path(path)
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_size < 65536,
        "expected a dedicated reviewer key",
    )
    require(not path.resolve().is_relative_to(HERE.parent), "never store a review key in this repository")
    if os.name != "nt":
        require(not stat.S_IMODE(path.stat().st_mode) & 0o077, "review key must be owner-only")
    key = load_pem_private_key(path.read_bytes(), password=None)
    require(isinstance(key, Ed25519PrivateKey), "expected a dedicated Ed25519 key")
    return key


def sign(catalog, artifacts, subject_file, key_file, out):
    """Re-read all protected files and re-evaluate each level before accessing a signing key."""
    subject = decode(Path(subject_file).read_bytes())
    require(
        set(subject) == {"repository", "commit", "version", "assets"}
        and subject["repository"] == "starixs/StarDive"
        and re.fullmatch(r"[0-9a-f]{40}", subject["commit"]),
        "unexpected candidate identity",
    )
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,3}", subject["version"]), "invalid release version")
    require(
        type(subject["assets"]) is dict
        and subject["assets"]
        and all(re.fullmatch("[0-9a-f]{64}", x) for x in subject["assets"].values()),
        "missing candidate hashes",
    )
    levels = {}
    seen = set()
    plans = set()
    for level, policy in suites(catalog).items():
        work = Path(artifacts) / level
        result = integration.check_candidate(catalog, work / "challenge", work / "observations", level)
        require(
            result["status"] == "verified" and result["full_scope"] and result["build"] == subject["commit"],
            "incomplete or mixed build",
        )
        require(result["rows"] == policy["tasks"] * 2 * policy["repeats"], "wrong number of outcomes")
        if level == "L4":
            require(result["subject"] == subject, "acceptance of a different build or artifact")
        events = inside(work / "observations", "measurements.jsonl")
        evidence = file_sha(events)
        require(evidence not in seen, "reused approval")
        seen.add(evidence)
        require(result["plan"] not in plans, "separate the blinded level plans")
        plans.add(result["plan"])
        require(
            result["displays"]["screen_observed"] == policy["screens"] * 2 * policy["repeats"],
            "missing device displays",
        )
        require(
            result["displays"]["screen_receipts"] == file_sha(inside(work / "observations", "screens.jsonl")),
            "modified display measurements",
        )
        levels[level] = dict(
            **policy,
            **result["displays"],
            platforms=["macos", "windows"],
            status="verified",
            observed=result["rows"],
            failures=0,
            missing=0,
            plan=result["plan"],
            measurements=evidence,
            report=hash_object(result),
        )
    body = dict(
        schema=SCHEMA, benchmark=git_revision(), suite=catalog.revision, subject=subject, levels=levels
    )
    reviewer = read_key(key_file)
    signature = reviewer.sign(CONTEXT + encode(body).encode()).hex()
    packet = dict(body=body, signature=signature)
    with Path(out).open("x", encoding="utf8") as stream:
        stream.write(encode(packet) + "\n")
    return dict(
        status="signed",
        candidate=subject["commit"],
        levels=sorted(levels),
        public_key=reviewer.public_key().public_bytes_raw().hex(),
    )
