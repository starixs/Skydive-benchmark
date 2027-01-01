"""Strict, deterministic exchange format shared by the public queue and private verifier."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EVIDENCE = HERE / "reference"


class Invalid(ValueError):
    """A measurement cannot be credited to the requested task."""


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def hash_object(value):
    return hash_bytes(encode(value).encode())


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, "duplicate field")
        result[name] = value
    return result


def _float(value):
    v = float(value)
    require(math.isfinite(v), "nonfinite")
    return v


def decode(raw):
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_float, parse_float=_float)


def lines(path):
    rows = []
    with Path(path).open(encoding="utf-8") as f:
        for pos, raw in enumerate(f, 1):
            if not raw.strip():
                continue
            try:
                v = decode(raw)
            except (TypeError, ValueError, OverflowError) as exc:
                raise Invalid(f"{Path(path).name} row {pos}") from exc
            require(type(v) is dict, "expected object")
            rows.append(v)
    require(rows, "empty input")
    return rows


def write_lines(path, rows):
    Path(path).write_text("".join(encode(v) + "\n" for v in rows), encoding="utf-8")


def indexed(rows, key="id"):
    result = {}
    for r in rows:
        v = r.get(key)
        require(isinstance(v, str) and v and v not in result, "missing or repeated " + key)
        result[v] = r
    require(result, "empty index")
    return result


def inside(root, relative):
    path = Path(relative)
    require(not path.is_absolute() and ".." not in path.parts and path.parts, "expected a relative artifact")
    full = Path(root)
    for part in path.parts:
        full = full / part
        require(not full.is_symlink(), "links are not evidence")
    require(full.resolve().is_relative_to(Path(root).resolve()) and full.is_file(), "missing artifact")
    return full


def locate(path, locator):
    """Read the indexed content, never trust an observer's `ok` field alone."""
    require(type(locator) is str and 0 < len(locator) <= 2048, "invalid locator")
    kind, sep, value = locator.partition(":")
    require(sep and value and not value.isspace(), "malformed locator")
    require(path.stat().st_size <= 32_000_000, "oversized evidence")
    text = path.read_text(encoding="utf-8")
    if kind == "line":
        n = int(value)
        parts = text.splitlines()
        require(0 < n <= len(parts) and parts[n - 1].strip(), "empty or absent line")
        return parts[n - 1]
    if kind == "contains":
        require(value in text, "phrase missing")
        return value
    if kind == "json":
        obj = decode(text)
        for part in value.split("."):
            require(part, "empty path")
            if type(obj) is dict:
                require(part in obj, "missing key")
                obj = obj[part]
            else:
                require(
                    type(obj) is list and part.isdecimal() and len(part) <= 9 and int(part) < len(obj),
                    "invalid index",
                )
                obj = obj[int(part)]
        require(obj is not None, "null value")
        return obj
    raise Invalid("unsupported locator type")


def check_locator(path, locator, expected):
    """Use a verifier-owned expected value. Empty predicates and implicit truthiness are invalid."""
    require(
        expected is not None
        and (type(expected) is not str or expected.strip())
        and (type(expected) not in (list, dict) or expected),
        "empty expectation",
    )
    require(encode(locate(path, locator)) == encode(expected), "located value differs")
    return True
