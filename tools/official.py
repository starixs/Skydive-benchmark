"""Opt-in adapter for pinned, public benchmark code. It never fetches the gated CyboPal dataset."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path as P

ROOT = P(__file__).resolve().parents[1]
UP = P(os.getenv("SD_UPSTREAM", ROOT.parent / "upstream")).expanduser().resolve()
PINS = {
    "duplex": ("cybopal/full-duplex-cua-bench", "383905fba2af53d6c7e7eafc1a9ca9c95035e417"),
    "osworld": ("xlang-ai/OSWorld", "61d031b59b60e8fa350181fbcb522d116552a789"),
}


def repo(name):
    return UP / PINS[name][0].split("/")[-1]


def checkout(name, install):
    loc = repo(name)
    slug, version = PINS[name]
    if not loc.exists():
        if not install:
            raise ValueError("尚未取回对应源码。可先运行 tools/official.py setup")
        UP.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=UP) as td:
            work = P(td) / "source"
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--no-checkout",
                    "--filter=blob:none",
                    "https://github.com/" + slug + ".git",
                    str(work),
                ],
                check=True,
            )
            if name == "osworld":
                subprocess.run(
                    ["git", "sparse-checkout", "set", "evaluation_examples", "desktop_env/evaluators"],
                    cwd=work,
                    check=True,
                )
            subprocess.run(["git", "checkout", "--detach", version], cwd=work, check=True)
            work.rename(loc)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=loc, text=True).strip()
    if revision != version:
        raise ValueError(f"{name} 版本不匹配，请另选 SD_UPSTREAM 目录。")
    for command in [
        ["git", "diff", "--quiet", "HEAD", "--"],
        ["git", "diff", "--cached", "--quiet", "--"],
    ]:
        if subprocess.run(command, cwd=loc).returncode:
            raise ValueError(name + " 有本地变更，不覆盖或自动执行。")
    return loc


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "mode",
        choices=["status", "setup", "shape", "mock-import", "all-types", "legacy", "osworld", "pytest"],
    )
    cli.add_argument("--out", type=P)
    cli.add_argument("--slots", type=int, default=4, choices=range(1, 11))
    a = cli.parse_args()
    if a.mode == "status":
        print(
            json.dumps(
                {
                    name: dict(
                        directory=repo(name).name,
                        revision=pin[1],
                        present=(repo(name) / ".git").exists(),
                    )
                    for name, pin in PINS.items()
                },
                indent=2,
            )
        )
        return
    source = checkout("duplex", a.mode == "setup")
    if a.mode in ("setup", "osworld"):
        checkout("osworld", a.mode == "setup")
    if a.mode == "setup":
        subprocess.run(
            ["uv", "sync", "--locked", "--extra", "test", "--python", "3.12"], cwd=source, check=True
        )
        return
    py = source / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.is_file():
        raise ValueError("请运行 setup 或在原目录完成 uv sync")
    env = {
        k: v
        for k, v in os.environ.items()
        if not any(w in k.upper() for w in ["TOKEN", "SECRET", "PASSWORD", "API_KEY", "PRIVATE_KEY"])
    }
    env.update(
        PYTHONPATH=str(source),
        SD_WAV="1",
        SD_SLOTS=str(a.slots),
        OSWORLD_ROOT=str(repo("osworld")),
        PYTHONDONTWRITEBYTECODE="1",
    )
    for k in ("SD_DUAL_CANDIDATE", "SD_TAKE", "DUPLEXCUA_DATA", "SD_VOICE_PROFILE"):
        env.pop(k, None)
    commands = {
        "shape": ["adapters/import_duplex.py", "--shape-test"],
        "mock-import": ["adapters/check_import.py"],
        "legacy": ["src/cybopal_bridge.py", "fixtures/legacy-runner.jsonl"],
        "all-types": ["src/duplex_arms.py"],
        "osworld": ["src/cybopal_bridge.py", "--osworld"],
        "pytest": ["-m", "pytest", "-q"],
    }
    if a.mode == "osworld" and not (ROOT / "media/en-US").is_dir():
        raise ValueError("先本地生成 OSWorld 英文输入。见 docs/公开基准与原题.md")
    command = [str(py), "-B", *commands[a.mode]]
    cwd = source if a.mode == "pytest" else ROOT
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x", encoding="utf8") as f:
            subprocess.run(command, cwd=cwd, env=env, stdout=f, check=True)
    else:
        subprocess.run(command, cwd=cwd, env=env, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
