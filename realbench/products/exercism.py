"""Run the original CPython exercises with their publisher's test suite, in a fresh work directory."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def metadata(folder):
    return json.loads((folder / ".meta" / "config.json").read_bytes())["files"]


def fileset(folder, *, include_reference):
    files = metadata(folder)
    needed = files["test"] + files["solution"] + files.get("editor", [])
    needed.append(".docs/instructions.md")
    if include_reference:
        needed += files.get("example", files.get("exemplar", []))
    return sorted(set(needed + [".meta/config.json"]))


def digest(folder):
    h = hashlib.sha256()
    for name in fileset(folder, include_reference=True):
        path = folder / name
        if not path.resolve().is_relative_to(folder.resolve()) or path.is_symlink():
            raise ValueError("unexpected exercise source")
        h.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def materialize(folder, root, *, reference=False):
    files = metadata(folder)
    target = files["solution"]
    src = files.get("example", files.get("exemplar", [])) if reference else target
    if len(target) != len(src) or not target:
        raise ValueError("incomplete solution set")
    root.mkdir(exist_ok=False)
    for name in files["test"] + files.get("editor", []):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / name, path)
    for path, filename in zip(src, target, strict=True):
        shutil.copyfile(folder / path, root / filename)
    shutil.copyfile(folder / ".docs" / "instructions.md", root / "README.md")


def run_reference(folder: Path, expected_digest: str):
    if digest(folder) != expected_digest:
        raise ValueError("exercise revision mismatch")
    with tempfile.TemporaryDirectory(prefix="track-") as base:
        root = Path(base) / "project"
        materialize(folder, root, reference=True)
        command = [
            sys.executable,
            "-I",
            "-B",
            "-m",
            "unittest",
            "discover",
            "-v",
            "-s",
            ".",
            "-p",
            "*_test.py",
        ]
        result = subprocess.run(
            command,
            cwd=root,
            env={k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG") if k in os.environ}
            | dict(HOME=base, TMPDIR=base, USERPROFILE=base),
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stderr.strip()
        mark = re.search(r"Ran (\d+) tests? in .*?\n\s*OK\Z", output, re.S)
        names = re.findall(r"^(test_\S+).*?\.\.\. ok$", output, re.M)
        if result.returncode != 0 or not mark or not names or len(names) != int(mark[1]):
            raise ValueError("original tests missing, skipped or failed")
        return dict(
            product="CPython",
            version=sys.version.split()[0],
            passed=len(names),
            suite=hashlib.sha256("\n".join(names).encode()).hexdigest(),
            source_digest=expected_digest,
        )
