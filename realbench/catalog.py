"""The two-axis catalogue, immutable evidence ledger and admission gate."""

from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import matrix, quality
from .encoding import DATA, EVIDENCE, HERE, decode, hash_object, indexed, lines, require

MIN_REFERENCE = 1000
STAR_COMMIT = "39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed"
ORIGINS = {"真实用户委托", "公开真实工单", "原产品官方流程", "官方实操示例", "有出处的真实任务集"}
AUTHORITIES = {
    "github.com",
    "docs.github.com",
    "en.wikipedia.org",
    "huggingface.co",
    "www.postgresql.org",
    "docs.astral.sh",
    "ffmpeg.org",
    "project-osrm.org",
    "groups.inf.ed.ac.uk",
    "gymnasium.farama.org",
    "pypdf.readthedocs.io",
    "revealjs.com",
}
ROOTS = {
    "odoo": "odoo/odoo",
    "odoo-api": "odoo/odoo",
    "vega": "vega/",
    "calc": "LibreOffice/help",
    "python": "exercism/python",
    "pg": "AlisdairO/pgexercises",
    "windows": "filebrowser/filebrowser",
    "himalaya": "pimalaya/himalaya",
    "lab": "jupyterlab/jupyterlab",
    "deck": "hakimel/reveal.js",
    "pdf": "odoo/documentation",
    "git": "eficode-academy/git-katas",
    "github": "walidboulanouar/freefall",
    "local": "starixs/StarDive",
    "gate": "attenlabs/hotato",
}
WEB = {
    "osrm": "project-osrm.org",
    "uv": "docs.astral.sh",
    "wiki": "en.wikipedia.org",
    "speech": "huggingface.co",
    "dictate": "huggingface.co",
    "pg-plan": "www.postgresql.org",
    "audio": "ffmpeg.org",
    "pole": "gymnasium.farama.org",
}


def table(filename):
    with (DATA / filename).open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        rows = list(reader)
        require(
            reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)), "ambiguous columns"
        )
    require(
        rows
        and all(
            None not in row and all(isinstance(x, str) and x.strip() for x in row.values()) for row in rows
        ),
        "missing fields in " + filename,
    )
    return rows


def technical():
    data = indexed(table("capabilities.tsv"))
    require(set(data) == {f"T{i:02d}" for i in range(1, 27)}, "missing technical capability")
    for key, v in data.items():
        metrics = []
        for n in range(1, 5):
            label, formula, unit, signal = v.pop("metric_" + str(n)).split("|")
            require(label and formula and signal and unit, "incomplete metric")
            metrics.append(dict(id=f"{key}.{n}", label=label, formula=formula, direction=unit, signal=signal))
        v["metrics"] = metrics
    return data


def source(url):
    parsed = urlsplit(url)
    require(
        parsed.scheme == "https"
        and parsed.netloc in AUTHORITIES
        and not parsed.username
        and not parsed.password
        and parsed.path
        and "\\" not in url
        and ".." not in Path(parsed.path).parts
        and all(c.isprintable() for c in url),
        "unapproved or untraceable source",
    )
    return parsed


def check_source(job):
    key = job["product"]
    url = source(job["source"])
    r = job["recipe"]
    require(
        job["origin"] in ORIGINS and key in quality.PRODUCTS and type(r) is dict and r,
        "missing source or adapter",
    )
    if key in ROOTS:
        require(
            url.hostname == "github.com" and url.path.startswith("/" + ROOTS[key].rstrip("/") + "/"),
            "source is not on the registered project",
        )
    else:
        require(url.hostname == WEB[key], "wrong upstream")
    for extra in r.get("materials", []):
        source(extra)
    if key in quality.ACTIONS:
        require(r["action"] in quality.ACTIONS[key].split(), "unknown executable profile")
    if key in {"odoo", "odoo-api", "python", "pg", "calc"}:
        p = Path(r["path"])
        require(
            not p.is_absolute()
            and ".." not in p.parts
            and "\\" not in r["path"]
            and "/" + p.as_posix() in url.path,
            "upstream path mismatch",
        )
        require(quality.digest(r["paragraph_hash" if key == "calc" else "sha"]), "no pinned input")
    if key in {"odoo", "odoo-api"}:
        require(
            job["source_id"] == f"/{r['mod']}:{r['cls']}.{r['fn']}"
            and r["fn"].startswith("test_")
            and url.fragment.startswith("L"),
            "missing native selector",
        )
    if key == "wiki":
        require(
            r["question_id"] == job["source_id"]
            and r["revision"].isdecimal()
            and parse_qs(url.query).get("oldid") == [r["revision"]]
            and type(r["shard"]) is int
            and 0 <= r["shard"] <= 6,
            "unbound historical article",
        )
    if key == "vega":
        require(
            r["mode"] in {"vega", "vega-lite"}
            and re.fullmatch("[a-zA-Z0-9_-]+", r["name"])
            and quality.digest(r["sha"])
            and quality.digest(r["structure"]),
            "chart source missing",
        )
    if key == "speech":
        require(
            type(r["intent"]) is int and 0 <= r["intent"] <= 13 and r["local_model"] == "sensevoice:small",
            "unknown recording set",
        )


def unique_item(bag, value, label):
    require(value not in bag, "repeated " + label)
    bag.add(value)


def validate_receipt(job, record):
    require(record["id"] == job["id"] and hash_object(job) == record["job"], "task identity mismatch")
    require(
        hash_object({k: v for k, v in record.items() if k != "digest"}) == record["digest"],
        "altered observation",
    )
    require(
        record["kind"] == ("component" if job["product"] in quality.COMPONENTS else "reference"),
        "actor substitution",
    )
    require(
        datetime.fromisoformat(record["measured_at"]).utcoffset() is not None, "measurement lacks timezone"
    )
    if record["kind"] == "component" or job["id"] == "FILE-supervise":
        require(record["component_commit"] == STAR_COMMIT, "component version mismatch")
    quality.validate(job, record["observation"])


def file_sha(path):
    with path.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def ledger_name(path, root):
    """The manifest identifies repository paths, regardless of the runner OS."""
    return path.relative_to(root).as_posix()


def fingerprint():
    registered = sorted(
        [p for root in (DATA, EVIDENCE, HERE / "captures") for p in root.rglob("*") if p.is_file()]
    )
    return {ledger_name(p, HERE): file_sha(p) for p in registered}


def verify_lock():
    expected = decode((HERE / "suite.lock").read_bytes())
    actual = fingerprint()
    require(expected == actual, "published corpus, trace or receipt changed")
    return hash_object(actual)


class Catalog:
    def __init__(self, *, sealed=True):
        self.revision = verify_lock() if sealed else hash_object(fingerprint())
        self.caps = technical()
        self.products = decode((DATA / "products.json").read_bytes())
        self.lines = indexed(lines(DATA / "lines.jsonl"))
        self.jobs = indexed(lines(DATA / "tasks.jsonl"))
        self.observations = indexed(lines(EVIDENCE / "observations.jsonl"))
        self.prior = indexed(table("traceability.tsv"), "prior_id")
        self.rejected = lines(EVIDENCE / "excluded.jsonl")
        self.matrix = matrix.inspect(decode((EVIDENCE / "matrix.json").read_bytes()))
        self.validate()
        from .displays.audit import inspect_all

        self.screens = inspect_all(self.lines)

    def validate(self):
        require(set(self.jobs) == set(self.observations), "a task or its readback is missing")
        require(
            set(self.products) == quality.PRODUCTS == {v["product"] for v in self.jobs.values()},
            "missing product registration",
        )
        for v in self.products.values():
            source(v["source"])
        capabilities = set()
        lineset = set()
        for key, item in self.lines.items():
            require(
                re.fullmatch("[A-Z]+[0-9]+", key)
                and all(
                    type(item[f]) is str and item[f].strip()
                    for f in ("family", "role", "industry", "scope", "scenario", "outcome")
                ),
                "missing scenario hierarchy",
            )
            require(
                item["scope"] in ("通用", "行业")
                and ((item["scope"] == "通用") == (item["industry"] == "跨行业")),
                "ambiguous industry scope",
            )
            unique_item(
                lineset,
                tuple(item[k] for k in ("family", "role", "industry", "scenario")),
                "role/industry/scenario",
            )
            ids = item["capabilities"]
            require(
                ids and len(ids) == len(set(ids)) and set(ids) <= set(self.caps), "unknown or absent ability"
            )
            capabilities.update(ids)
        require(capabilities == set(self.caps), "technical capability without tasks")
        sources = set()
        requests = set()
        semantic = set()
        titles = set()
        for key, j in self.jobs.items():
            try:
                require(
                    re.fullmatch("[A-Za-z0-9-]{2,128}", key) and j["line"] in self.lines,
                    "invalid identity or orphan task",
                )
                for k in ("title", "metric", "request", "source_id"):
                    require(type(j[k]) is str and j[k].strip() and len(j[k]) < 1100, "missing " + k)
                check_source(j)
                p = j["product"]
                r = j["recipe"]
                source_product = "odoo" if p == "odoo-api" else p
                unique_item(sources, (source_product, j["source_id"]), "source task")
                unique_item(
                    requests,
                    " ".join(unicodedata.normalize("NFC", j["request"]).split()).casefold(),
                    "request",
                )
                unique_item(titles, j["title"], "title")
                if p in quality.ACTIONS:
                    identity = r["action"]
                elif p == "speech":
                    identity = r["intent"]
                else:
                    identity = r[
                        {
                            "odoo": "tour",
                            "odoo-api": "sha",
                            "calc": "function",
                            "python": "slug",
                            "pg": "path",
                            "vega": "structure",
                            "wiki": "revision",
                        }[p]
                    ]
                unique_item(semantic, (p, identity), "procedure, function or chart structure")
                validate_receipt(j, self.observations[key])
            except (KeyError, ValueError, TypeError, IndexError) as exc:
                raise ValueError(f"{key} · {exc}") from exc
        require({j["line"] for j in self.jobs.values()} == set(self.lines), "empty scenario line")
        require(
            sum(v["kind"] == "reference" for v in self.observations.values()) >= MIN_REFERENCE,
            "fewer than 1,000 distinct original-product tasks",
        )
        require(
            self.matrix["summary"] == self.observations["FILE-supervise"]["observation"],
            "profile witness differs",
        )
        require(
            all(m["profiles"] == m["instant_profiles"] for m in self.matrix["details"]),
            "missing actual instant planner",
        )
        require(set(self.prior) == {f"U{i:02d}" for i in range(1, 91)}, "legacy coverage hole")
        for k, row in self.prior.items():
            linked = row["task_ids"].split()
            require(
                linked and len(linked) == len(set(linked)) and set(linked) <= set(self.jobs),
                k + " has no real exercise",
            )
        for row in self.rejected:
            require(
                row["reason"] and (row["product"], row["source_id"]) not in sources,
                "excluded task re-entered",
            )
        groups = [
            self.observations[k]["observation"]["corpora"]
            for k, v in self.jobs.items()
            if v["product"] == "speech"
        ]
        for lang, n in (("zh-CN", 502), ("en-US", 563)):
            require(
                len(groups) == len(set(o[lang]["audio_set"] for o in groups)) == 14
                and sum(o[lang]["n"] for o in groups) == n,
                "missing recording set",
            )
        require(
            self.observations["ASR-00"]["observation"]["corpora"]["zh-CN"]["audio_set"]
            == self.observations["LIVE-dictation"]["observation"]["source_set"],
            "dictation lost its input cohort",
        )

    def select(
        self, ids=(), *, line=None, product=None, tech=None, prior=None, role=None, industry=None, kind=None
    ):
        ids = list(ids)
        require(len(ids) == len(set(ids)) and set(ids) <= set(self.jobs), "unknown or repeated task ID")
        scope = set(self.prior[prior]["task_ids"].split()) if prior else None
        selected = []
        for name in ids or self.jobs:
            job = self.jobs[name]
            lane = self.lines[job["line"]]
            if line and job["line"] != line:
                continue
            if product and job["product"] != product:
                continue
            if tech and tech not in lane["capabilities"]:
                continue
            if scope is not None and name not in scope:
                continue
            if role and role != lane["role"]:
                continue
            if industry and industry != lane["industry"]:
                continue
            if kind and self.observations[name]["kind"] != kind:
                continue
            selected.append(job)
        require(selected and (not ids or len(selected) == len(ids)), "empty or partially filtered plan")
        return selected

    def summary(self):
        rows = list(self.jobs.values())
        return dict(
            revision=self.revision,
            technical=len(self.caps),
            metrics=sum(len(v["metrics"]) for v in self.caps.values()),
            families=len({lane["family"] for lane in self.lines.values()}),
            roles=len({lane["role"] for lane in self.lines.values()}),
            industries=len({lane["industry"] for lane in self.lines.values() if lane["scope"] == "行业"}),
            scenarios=len(self.lines),
            prior_lines=len(self.prior),
            eligible=sum(e["kind"] == "reference" for e in self.observations.values()),
            component_measurements=sum(e["kind"] == "component" for e in self.observations.values()),
            products=dict(Counter(r["product"] for r in rows)),
            excluded=len(self.rejected),
            agent="not_run",
            matrix=self.matrix["summary"],
            screens=self.screens["summary"],
        )
