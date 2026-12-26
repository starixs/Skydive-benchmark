"""Balanced role casting. One owner per goal. The environment channel uses the other speaker."""

import hashlib
import re
from functools import lru_cache
from pathlib import Path

NAMES = ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural")
KEYS = ("xiaoxiao", "yunxi")
FOLDERS = ("zh-CN", "zh-CN-Yunxi")
PACKED = ("portable", "portable-yunxi")


# Paired assignment within the same domain. These four adjacent pairs
# balance odd-sized partitions without moving a task across splits.
# RB015/RB016 also balance the extra live edit in RB015 and RB045.
REVERSED_PAIRS = {
    "CD051",
    "CD052",
    "CR007",
    "CR008",
    "GP017",
    "GP018",
    "OF027",
    "OF028",
    "RB015",
    "RB016",
}


@lru_cache(maxsize=1)
def public_cast():
    """Bind only authored Chinese overlays. English sources retain their original voice settings.

    The fixed source manifest is sorted by suite and stable ID. Alternate speakers
    continuously across suites, including odd-sized blocks. The nine OSWorld rows
    without a public prompt are assigned after that suite's prompt-bearing rows.
    An OSWorld UUID in the external runner resolves to the same recorded speaker.
    """
    from library import it

    rows = sorted(
        (r["suite"], "input_sha256" not in r, r["id"], r["native"])
        for r in it("catalog/upstream.jsonl")
        if "input_sha256" in r or r["suite"] == "os"
    )
    mapping = {}
    offset = 0
    for suite, private, code, native in rows:
        if private:
            continue
        mapping[code] = offset % 2
        offset += 1
    missing = [r for r in rows if r[1]]
    # Start with the minority speaker in the OSWorld prompt-bearing block.
    os_votes = [mapping[code] for suite, private, code, _ in rows if suite == "os" and not private]
    start = int(os_votes.count(1) < os_votes.count(0))
    for j, (_, _, code, _) in enumerate(missing):
        mapping[code] = (j + start) % 2
    for suite, _, code, native in rows:
        if suite == "os":
            mapping["os-" + native] = mapping[code]
    return mapping


def default_voice(code):
    """Deterministic alternating assignments by ID, reversing the starting voice across groups."""
    base = code.split(".")[0]
    m = re.fullmatch(r"([A-Z]+)(\d+)", base)
    if not m:
        if "-" in base and base[:1].islower():
            speaker = public_cast().get(base)
            if speaker is not None:
                return speaker
        return int(hashlib.sha256(base.encode()).hexdigest()[:4], 16) % 2
    family = m[1]
    i = int(m[2])
    flip = family in ("PA", "BZ") or family == "CR" and 41 <= i <= 48 or base in REVERSED_PAIRS
    return ((i - 1) + int(flip)) % 2


def rendered(logical):
    p = Path(logical)
    if len(p.parts) == 3 and p.parts[0] == "media" and p.parts[1] in FOLDERS:
        return "media/" + PACKED[FOLDERS.index(p.parts[1])] + "/" + p.stem + ".mp3"
    return logical


def spoken(logical, n):
    p = Path(logical)
    if len(p.parts) != 3 or p.parts[0] != "media" or p.parts[1] not in FOLDERS:
        return logical
    return "media/" + FOLDERS[n] + "/" + p.name


def choose_voice(code, selection="balanced"):
    return default_voice(code) if selection == "balanced" else KEYS.index(selection)


def assign(steps, code, selection="balanced"):
    who = choose_voice(code, selection)
    for a in steps:
        if "wav" not in a:
            continue
        background = a["channel"] == "environment.voice" and a.get("source") != "loopback"
        a["wav"] = spoken(a["wav"], int(background) ^ who)
    return steps
