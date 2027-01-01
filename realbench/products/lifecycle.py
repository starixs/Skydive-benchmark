"""Run uv's documented installation, upgrade and removal workflow without touching user tools."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ..encoding import DATA, decode, hash_bytes, require


def exercise(uv, wheels, sample, scenario):
    require(scenario in {"install", "upgrade", "uninstall"}, "unknown tool action")
    pins = decode((DATA / "ruff-wheels.json").read_text())
    with tempfile.TemporaryDirectory(prefix="sd-uv-") as temp:
        d = Path(temp).resolve()
        binary = d / "bin"
        tool = binary / ("ruff.exe" if os.name == "nt" else "ruff")
        packages = d / "wheels"
        packages.mkdir()
        sample = Path(sample)
        work = d / "code_script.py"
        work.write_bytes(sample.read_bytes())
        original = hash_bytes(work.read_bytes())
        env = dict(
            HOME=str(d),
            USERPROFILE=str(d),
            TMPDIR=str(d),
            UV_TOOL_DIR=str(d / "tools"),
            UV_TOOL_BIN_DIR=str(binary),
            UV_CACHE_DIR=str(d / "cache"),
            UV_PYTHON=sys.executable,
            UV_PYTHON_DOWNLOADS="never",
            UV_OFFLINE="1",
            UV_NO_INDEX="1",
            UV_FIND_LINKS=str(packages),
            UV_NO_CONFIG="1",
            PATH=os.environ["PATH"],
        )
        if "SYSTEMROOT" in os.environ:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        loaded = []

        def load(ver):
            files = sorted(Path(wheels).glob("ruff-" + ver + "-*.whl"))
            require(files, "missing platform wheel")
            for f in files:
                body = f.read_bytes()
                require(f.name in pins and hash_bytes(body) == pins[f.name]["sha256"], "unrecognized wheel")
                (packages / f.name).write_bytes(body)
                loaded.append(f.name)

        def call(*args):
            p = subprocess.run(args, env=env, cwd=d, timeout=35, capture_output=True, text=True)
            require(p.returncode == 0, "tool failed: " + Path(args[0]).name + " / " + args[1])
            return p.stdout.strip()

        load("0.14.13")
        before = time.monotonic_ns()
        call(uv, "tool", "install", "ruff")
        require(tool.resolve().is_relative_to(d) and tool.is_file(), "installed outside the test home")
        versions = [call(tool, "--version")]
        require(versions == ["ruff 0.14.13"], "unexpected initial version")
        require(
            call(tool, "check", "--no-cache", "--isolated", "--output-format", "json", work) == "[]",
            "first command failed",
        )
        usable = time.monotonic_ns()
        if scenario == "upgrade":
            load("0.14.14")
            call(uv, "tool", "upgrade", "ruff")
            versions.append(call(tool, "--version"))
            require(
                versions[-1] == "ruff 0.14.14" and "ruff v0.14.14" in call(uv, "tool", "list"),
                "upgrade not effective",
            )
            require(
                call(tool, "check", "--no-cache", "--isolated", "--output-format", "json", work) == "[]",
                "command failed after upgrade",
            )
        if scenario == "uninstall":
            call(uv, "tool", "uninstall", "ruff")
            require(
                not tool.is_symlink() and not tool.exists() and "ruff" not in call(uv, "tool", "list"),
                "leftover installed tool",
            )
        require(hash_bytes(work.read_bytes()) == original, "user document changed")
        return dict(
            product="uv",
            version=call(uv, "--version").split()[1],
            scenario=scenario,
            versions=versions,
            offline=True,
            removed=scenario == "uninstall",
            files=loaded,
            sample=original,
            first_use_ms=round((usable - before) / 1e6, 3),
        )
