"""Offline preview bundles. Original RGB captures feed the probe. The viewer copies are never scored."""

from __future__ import annotations

import argparse
import base64
import subprocess
from pathlib import Path

from ..encoding import HERE, decode, encode, hash_bytes, inside, lines, require
from .audit import PUBLIC

HEAD = "window.addScreenCaptures("
TAIL = ");\n"
LOCATION = HERE / "captures"


def expected(records):
    for row in records:
        for stage in row["frames"]:
            if stage["kind"] in ("before", "reveal"):
                yield row["id"] + "-" + stage["kind"], stage["sha"]


def render(profile, source, dest=LOCATION):
    header, *records = lines(inside(PUBLIC, profile + ".jsonl"))
    width, height = header["session"]["profile"]["raster"]
    size = ["544", "0"] if width >= height else ["0", "544"]
    payload = {}
    for key, sha in expected(records):
        png = inside(Path(source), key + ".png")
        require(hash_bytes(png.read_bytes()) == sha, "capture differs from journal")
        preview = subprocess.check_output(
            ["cwebp", "-quiet", "-q", "64", "-resize", *size, str(png), "-o", "-"], timeout=25
        )
        payload[key] = [sha, base64.b64encode(preview).decode("ascii")]
    dest.mkdir(exist_ok=True)
    with (dest / (profile + ".js")).open("x", encoding="ascii", newline="\n") as f:
        f.write(HEAD + encode(payload) + TAIL)
    return len(payload)


def check(plan, directory=LOCATION):
    names = {u["id"] + ".js" for u in plan["profiles"]}
    require({file.name for file in directory.iterdir()} == names, "missing viewer profile")
    sums = {
        k.removeprefix("captures/"): v
        for k, v in decode((HERE / "suite.lock").read_bytes()).items()
        if k.startswith("captures/")
    }
    require(names == sums.keys(), "missing frame digest")
    count = 0
    for p in plan["profiles"]:
        name = p["id"]
        raw = inside(directory, name + ".js").read_text(encoding="ascii")
        require(hash_bytes(raw.encode("ascii")) == sums[name + ".js"], "viewer bytes changed")
        require(raw.startswith(HEAD) and raw.endswith(TAIL), "invalid viewer envelope")
        payload = decode(raw[len(HEAD) : -len(TAIL)])
        require(raw == HEAD + encode(payload) + TAIL, "noncanonical viewer data")
        source = dict(expected(lines(inside(PUBLIC, name + ".jsonl"))[1:]))
        require(payload.keys() == source.keys(), "incomplete screenshot index")
        for key, (sha, entry) in payload.items():
            require(sha == source[key], "unrelated viewer frame")
            image = base64.b64decode(entry, validate=True)
            require(
                image[:4] == b"RIFF"
                and image[8:12] == b"WEBP"
                and int.from_bytes(image[4:8], "little") == len(image) - 8
                and 300 < len(image) < 150000,
                "corrupt WebP preview",
            )
            count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile")
    parser.add_argument("directory", type=Path)
    a = parser.parse_args()
    print(render(a.profile, a.directory))
