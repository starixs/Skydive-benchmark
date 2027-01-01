"""Fetch the vendor's pinned originals and code for a local, dedicated display runner."""

from __future__ import annotations

import argparse
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from ..catalog import file_sha
from ..encoding import DATA, decode, inside, require
from ..materials import download, platform_name, unpack


def items():
    resources = decode((DATA / "resources.json").read_bytes())
    original = decode((DATA / "screen-materials.json").read_bytes())
    original.update({k: v for k, v in resources.items() if k.startswith("reveal/")})
    return original


def verify(root):
    root = Path(root)
    for name, info in items().items():
        require(file_sha(inside(root, name)) == info["sha256"], "unexpected original: " + name)
    for group in ("files", "notes", "images", "odoo-docs"):
        require(
            {p.name for p in (root / group).iterdir()}
            == {k.split("/")[-1] for k in items() if k.startswith(group + "/")},
            "foreign display resources",
        )
    binary = inside(root, "filebrowser")
    identity = inside(root, "binary.sha256").read_text().split()
    info = decode((DATA / "resources.json").read_bytes())["filebrowser/filebrowser@" + identity[0]]
    require(
        identity[0] in ("linux-amd64", "linux-arm64") and identity[1:] == [info["sha256"], file_sha(binary)],
        "missing File Browser",
    )
    return identity[0]


def export_product(root, repo, revision):
    """Use just the committed library. Never copy personal profiles, local edits, venvs or caches."""
    with TemporaryDirectory(dir=root) as tmp:
        raw = Path(tmp) / "code.tar"
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "--no-replace-objects",
                "archive",
                "--format=tar",
                "--output=" + str(raw),
                revision,
                "src/freefall",
            ],
            check=True,
        )
        with tarfile.open(raw, mode="r:") as archive:
            for item in archive:
                if not item.isfile():
                    continue
                f = root / item.name
                require(
                    f.resolve().is_relative_to(root / "src/freefall") and ".." not in f.parts,
                    "bad source path",
                )
                f.parent.mkdir(parents=True, exist_ok=True)
                with f.open("xb") as dest:
                    dest.write(archive.extractfile(item).read())
    (root / "stardive.sha").write_text(revision + "\n", encoding="ascii")


def prepare(root, repo, platform):
    root = Path(root).resolve()
    require(platform in ("linux-arm64", "linux-amd64"), "choose a Linux display runner")
    root.mkdir(parents=True, exist_ok=False, mode=0o700)
    plan = decode((DATA / "displays.json").read_bytes())
    export_product(root, repo, plan["revision"])
    for k, info in items().items():
        dest = root / k
        require(dest.resolve().is_relative_to(root), "invalid dependency path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        download(info, dest)
    info = decode((DATA / "resources.json").read_bytes())["filebrowser/filebrowser@" + platform]
    with TemporaryDirectory(dir=root) as tmp:
        raw = Path(tmp) / "vendor.tar.gz"
        download(info, raw)
        unpack(raw, root / "filebrowser", info)
    (root / "binary.sha256").write_text(
        platform + " " + info["sha256"] + " " + file_sha(root / "filebrowser") + "\n", encoding="ascii"
    )
    return dict(platform=verify(root), resources=len(items()), renderer=plan["revision"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--stardive", required=True, type=Path)
    p.add_argument("--platform", choices=["linux-amd64", "linux-arm64"], default=platform_name())
    opts = p.parse_args()
    print(prepare(opts.out, opts.stardive, opts.platform))


if __name__ == "__main__":
    main()
