"""Input resolution for unmodified public releases. No personal account or credential handling."""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from .catalog import file_sha
from .encoding import DATA, decode, inside, require

NAMES = {
    "odoo": ("odoo-src",),
    "odoo-api": ("odoo-src",),
    "calc": ("LibreOffice_help",),
    "vega": ("vega-src",),
    "pg": ("AlisdairO_pgexercises",),
    "pg-plan": ("AlisdairO_pgexercises",),
    "python": ("exercism_python",),
    "lab": ("jlab",),
    "windows": ("filebrowser", "LibreOffice_help"),
    "git": ("eficode-academy_git-katas",),
    "himalaya": ("himalaya", "odoo-docs"),
    "deck": ("reveal",),
    "uv": ("uv-wheels", "jlab"),
    "pdf": ("odoo-docs",),
    "gate": ("meeting",),
    "audio": ("minds",),
    "speech": ("minds", "models"),
    "dictate": ("minds", "models", "jlab"),
    "pole": (),
    "github": (),
    "osrm": (),
}
SITES = {
    "codeload.github.com",
    "raw.githubusercontent.com",
    "huggingface.co",
    "github.com",
    "files.pythonhosted.org",
}


def platform_name():
    cpu = {"aarch64": "arm64", "amd64": "amd64", "x86_64": "amd64", "arm64": "arm64"}.get(
        platform.machine().lower(), "unknown"
    )
    return sys.platform + "-" + cpu


def needed(job):
    if job["product"] == "wiki":
        return (f"nq{job['recipe']['shard']}.parquet",)
    if job["product"] == "local":
        return ("jlab",) if job["recipe"]["action"] == "decisions" else ("filebrowser", "LibreOffice_help")
    return NAMES[job["product"]]


def plan(jobs):
    wanted = {key for job in jobs for key in needed(job)}
    material = decode((DATA / "resources.json").read_bytes())
    entries = {}
    for name, info in material.items():
        key = name.split("/")[0]
        if key.startswith("minds-"):
            key = "minds"
        if key not in wanted or info.get("platform", platform_name()) != platform_name():
            continue
        entries[name.split("@")[0]] = dict(info, family=key)
    if "uv-wheels" in wanted:
        from packaging.tags import sys_tags
        from packaging.utils import parse_wheel_filename

        wheels = decode((DATA / "ruff-wheels.json").read_bytes())
        supported = list(sys_tags())
        for v in ("0.14.13", "0.14.14"):
            choices = [
                (supported.index(t), name)
                for name in wheels
                if name.startswith("ruff-" + v + "-")
                for t in parse_wheel_filename(name)[-1]
                if t in supported
            ]
            require(choices, "no matching wheel")
            name = min(choices)[1]
            entries["uv-wheels/" + name] = dict(wheels[name], family="uv-wheels")
    missing = wanted - {d["family"] for d in entries.values()}
    require(not missing, "unavailable original package on this platform: " + ", ".join(sorted(missing)))
    return entries


def download(info, dest):
    parsed = urlparse(info["url"])
    require(parsed.scheme == "https" and parsed.netloc in SITES, "unknown material host")
    h = hashlib.sha256()
    req = urllib.request.Request(
        info["url"],
        headers={"User-Agent": "StarDiveBenchmark/2.0 (https://github.com/starixs/Skydive-benchmark)"},
    )
    with urllib.request.urlopen(req, timeout=100) as r, dest.open("xb") as stream:
        require(r.status == 200 and urlparse(r.url).scheme == "https", "material unavailable")
        while block := r.read(1024 * 1024):
            require(stream.tell() + len(block) <= info.get("size", 100000000), "unexpected input size")
            h.update(block)
            stream.write(block)
    require(h.hexdigest() == info["sha256"], "download failed its public digest")


def unpack(archive, target, info):
    """Only regular archive members, inside an empty temporary directory."""
    with tarfile.open(archive, mode="r:gz") as bundle:
        if info["kind"] == "program":
            matches = [m for m in bundle if m.isfile() and PurePosixPath(m.name).name == target.name]
            require(len(matches) == 1, "ambiguous binary archive")
            with bundle.extractfile(matches[0]) as reader, target.open("xb") as out:
                shutil.copyfileobj(reader, out)
            target.chmod(0o700)
            return
        target.mkdir()
        n = 0
        for item in bundle:
            if not item.isfile():
                continue
            rel = PurePosixPath(item.name)
            require(
                not rel.is_absolute()
                and len(rel.parts) > 1
                and ".." not in rel.parts
                and "\\" not in item.name,
                "invalid upstream entry",
            )
            require(rel.parts[0].endswith("-" + info["commit"]), "different revision")
            path = target.joinpath(*rel.parts[1:])
            path.parent.mkdir(parents=True, exist_ok=True)
            with bundle.extractfile(item) as reader, path.open("xb") as output:
                shutil.copyfileobj(reader, output)
            if item.mode & 0o111:
                path.chmod(0o700)
            n += 1
        require(n > 0, "no source files")
        (target / ".realbench-archive").write_text(info["sha256"] + "\n", encoding="ascii")


def provision(folder, jobs, *, vega_build=False):
    folder = Path(folder).resolve()
    entries = plan(jobs)
    folder.mkdir(exist_ok=True, parents=True, mode=0o700)
    for name, record in entries.items():
        dest = folder / name
        require(
            dest.resolve().is_relative_to(folder) and not dest.is_symlink(), "invalid material destination"
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        kind = record.get("kind", "raw")
        if dest.exists():
            if kind == "source":
                stamp = inside(dest, ".realbench-archive")
                require(stamp.read_text().strip() == record["sha256"], "source archive changed")
            elif kind == "program":
                marker = inside(dest.parent, ".realbench-program")
                require(marker.read_text().split() == [record["sha256"], file_sha(dest)], "unverified binary")
            else:
                require(file_sha(dest) == record["sha256"], "changed local material")
            continue
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            artifact = Path(tmp) / "content"
            download(record, artifact)
            if kind in ("source", "program"):
                final = Path(tmp) / dest.name
                unpack(artifact, final, record)
            else:
                final = artifact
            require(not dest.exists() and not dest.is_symlink(), "refuse to overwrite inputs")
            final.rename(dest)
            if kind == "program":
                with (dest.parent / ".realbench-program").open("x") as mark:
                    mark.write(record["sha256"] + " " + file_sha(dest) + "\n")
        print("verified", name, flush=True, file=sys.stderr)
    if vega_build:
        require("vega-src" in entries, "select a Vega example before building the original editor")
        root = folder / "vega-src"
        require(
            not (root / "dist").exists() and not (root / "dist").is_symlink(),
            "the original editor is already built. Omit --build-editor to reuse it",
        )
        revision = entries["vega-src"]["commit"]
        # Upstream vite.config.ts calls git rev-parse HEAD. Build its true detached
        # checkout, never the surrounding benchmark repository or a fabricated tag.
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp) / "editor"
            env = {
                k: os.environ[k] for k in ("PATH", "LANG", "SYSTEMROOT", "SSL_CERT_FILE") if k in os.environ
            }
            env.update(HOME=tmp, USERPROFILE=tmp, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1")

            def git(*args):
                return subprocess.run(
                    ["git", "-c", "http.version=HTTP/1.1", *args],
                    cwd=tmp,
                    env=env,
                    timeout=180,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "--quiet", str(work))
            git(
                "-C",
                str(work),
                "fetch",
                "--quiet",
                "--depth=1",
                "https://github.com/vega/editor.git",
                revision,
            )
            git("-C", str(work), "checkout", "--quiet", "--detach", "FETCH_HEAD")
            require(git("-C", str(work), "rev-parse", "HEAD") == revision, "not the pinned editor")
            for source in ("package.json", "package-lock.json", "scripts/vendor.sh", "vite.config.ts"):
                require(
                    file_sha(inside(root, source)) == file_sha(inside(work, source)),
                    "inconsistent Vega distribution",
                )
            for cmd in (
                ["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                ["npm", "run", "vendor"],
                ["npm", "run", "build:only"],
            ):
                subprocess.run(cmd, cwd=work, env=env, timeout=720, check=True, stdout=sys.stderr)
            require((work / "dist" / "index.html").is_file(), "editor distribution incomplete")
            (work / "dist").rename(root / "dist")
    return len(entries)
