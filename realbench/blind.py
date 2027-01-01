"""One-way challenge export and independent, result-only grading.

Do not mount the evaluator's sources, scorebook, receipts or working directory
in an actor. Opaque random tickets are an isolation aid, not an anti-memorization claim.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from .catalog import file_sha
from .encoding import decode, encode, hash_bytes, hash_object, indexed, inside, lines, require, write_lines
from .products import calc, mail, pgexercises, vega, wiki
from .run import MAILBOOK, timestamp

TICKET = re.compile("[0-9a-f]{32}")
# This list is for artifact review. A file alone cannot prove the order of actions.
OUTPUT_TYPES = {"wiki": "answer", "calc": "spreadsheet", "vega": "chart", "pg": "query", "himalaya": "draft"}


def _mac(payload, key):
    return hmac.new(key, encode(payload).encode(), hashlib.sha256).hexdigest()


def prepare(catalog, jobs, destination):
    destination = Path(destination)
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    public = destination / "public"
    vault = destination / "private"
    public.mkdir()
    vault.mkdir(mode=0o700)
    secret = secrets.token_bytes(32)
    keyfile = vault / "observer.key"
    with keyfile.open("xb") as out:
        out.write(secret)
    keyfile.chmod(0o600)
    jobs = list(indexed(jobs).values())
    secrets.SystemRandom().shuffle(jobs)
    requests = []
    targets = {}
    for j in jobs:
        ticket = secrets.token_hex(16)
        require(ticket not in targets, "duplicate ticket")
        targets[ticket] = j["id"]
        requests.append(dict(ticket=ticket, request=j["request"]))
    write_lines(public / "requests.jsonl", requests)
    plan = dict(
        protocol="blind/2",
        issued=timestamp(),
        suite=catalog.revision,
        public_hash=hash_object(requests),
        targets=targets,
    )
    plan["seal"] = _mac(plan, secret)
    (vault / "plan.json").write_text(encode(plan) + "\n", encoding="utf8")
    audit_pack(catalog, destination)
    return {
        "count": len(jobs),
        "public": "public/requests.jsonl",
        "capability": "tasks_only",
        "agent_status": "not_run",
    }


def read_plan(catalog, vault):
    plan = decode(inside(vault, "plan.json").read_bytes())
    signed = plan.pop("seal")
    key = inside(vault, "observer.key").read_bytes()
    require(len(key) == 32 and hmac.compare_digest(signed, _mac(plan, key)), "changed private plan")
    require(plan["protocol"] == "blind/2" and plan["suite"] == catalog.revision, "different benchmark")
    jobs = plan["targets"]
    require(
        jobs
        and all(TICKET.fullmatch(ticket) for ticket in jobs)
        and len(set(jobs.values())) == len(jobs)
        and set(jobs.values()) <= set(catalog.jobs),
        "invalid tickets",
    )
    return plan


def audit_pack(catalog, destination):
    folder = Path(destination)
    public = folder / "public"
    plan = read_plan(catalog, folder / "private")
    require(
        not public.is_symlink() and {f.name for f in public.iterdir()} == {"requests.jsonl"},
        "unexpected public asset",
    )
    rows = lines(inside(public, "requests.jsonl"))
    tickets = indexed(rows, key="ticket")
    require(
        set(tickets) == set(plan["targets"]) and hash_object(rows) == plan["public_hash"],
        "public packet modified",
    )
    for ticket, row in tickets.items():
        j = catalog.jobs[plan["targets"][ticket]]
        require(
            set(row) == {"ticket", "request"} and row["request"] == j["request"],
            "label, future instruction or locator leakage",
        )
    return len(rows)


def metadata_audit(rows):
    """Diagnostic only. Separate repeated identifiers and measure held-out metadata lookup.

    Records for this diagnostic come from a curator, never from the actor's scores.
    Each row names split, data origin, an observable metadata value and the target label.
    """
    mapping = {}
    origins = {"train": set(), "test": set()}
    test = []
    seen = set()
    inverse = {}
    for r in rows:
        split = r["split"]
        group = r["origin"]
        feature = r["feature"]
        label = r["label"]
        require(
            split in origins and all(type(k) is str and k for k in (group, feature, label)),
            "missing diagnostic input",
        )
        require((group, feature, label, split) not in seen, "duplicate diagnostic")
        seen.add((group, feature, label, split))
        origins[split].add(group)
        if split == "train":
            mapping.setdefault(feature, Counter())[label] += 1
        else:
            test.append((feature, label))
        inverse.setdefault(label, set()).add(feature)
    require(mapping and test and not origins["test"] & origins["train"], "empty or overlapping hold-out")
    predictions = {k: counts.most_common(1)[0][0] for k, counts in mapping.items() if len(counts) == 1}
    matched = sum(predictions.get(k) == label for k, label in test)
    covered = sum(k in predictions for k, label in test)
    bijection = (
        len(inverse) > 1
        and len(predictions) == len(inverse) == len(mapping)
        and all(len(s) == 1 for s in inverse.values())
    )
    return dict(
        held_out=len(test),
        covered=covered,
        matched=matched,
        bijection=bijection,
        blocked=bijection or matched == len(test),
    )


def _strict_read(folder, name, limit=8_000_000):
    p = inside(folder, name)
    require(0 < p.stat().st_size <= limit, "empty or oversized result")
    return p


def _answer(submission, job, ref):
    require(
        set(submission) == {"answer", "source"}
        and type(submission["answer"]) is str
        and submission["answer"].strip(),
        "missing answer",
    )
    require(
        submission["source"] == job["source"]
        and hash_bytes(wiki.normalize(submission["answer"]).encode()) == ref["answer_digest"],
        "answer or page differs",
    )
    return hash_object(submission)


def _calc(path, job, ref, home):
    formula, value = calc.readback(path)
    require(
        calc.digest(formula.encode()) == ref["formula_hash"] and calc.matches(value, ref["expected"]),
        "missing or incorrect formula",
    )
    with zipfile.ZipFile(path) as z:
        require(
            not any(n.lower().startswith(("basic/", "scripts/", "object ")) for n in z.namelist()),
            "unexpected active object",
        )
    # Recalculate only the authenticated upstream expression, never open a submitted document in Office.
    trusted = calc.source_formula(home / "LibreOffice_help", job["recipe"])
    with tempfile.TemporaryDirectory(prefix="real-check-") as tmp:
        dest = Path(tmp) / "recalculation"
        calc.run_many({"result": trusted}, dest, binary=os.getenv("BENCH_OFFICE", "soffice"))
        expected, again = calc.readback(dest / "result.ods")
        require(expected == formula and calc.matches(value, again), "recalculation disagrees")
    return file_sha(path)


def _query(path, job, ref, home):
    if ref["mutates"]:
        raise NotImplementedError("write tasks require the native database observer")
    spec = inside(home / "AlisdairO_pgexercises", job["recipe"]["path"])
    require(file_sha(spec) == job["recipe"]["sha"], "changed query")
    ordered = pgexercises.case_fields(spec).get("SORTED") == "1"
    rows = decode(path.read_bytes())
    goal = ref["result"]
    require(
        type(rows) is list
        and len(rows) == goal["rows"]
        and all(type(r) is list and len(r) == goal["columns"] for r in rows),
        "row shape mismatch",
    )
    items = [encode(v) for v in rows]
    if not ordered:
        items.sort()
    require(
        pgexercises.checksum(json.dumps(items, ensure_ascii=False)) == goal["values"],
        "query order or result differs",
    )
    return file_sha(path)


def _outputs(folder, job, ref, home):
    product = job["product"]
    if product == "wiki":
        path = _strict_read(folder, "answer.json", 8000)
        return _answer(decode(path.read_bytes()), job, ref)
    if product == "calc":
        return _calc(_strict_read(folder, "result.ods"), job, ref, home)
    if product == "pg":
        return _query(_strict_read(folder, "rows.json", 24000000), job, ref, home)
    if product == "vega":
        spec = _strict_read(folder, "chart.json")
        vector = _strict_read(folder, "chart.svg", 35_000_000)
        require(hash_object(decode(spec.read_bytes())) == ref["spec_sha256"], "chart specification differs")
        content = vega.svg_observation(vector)
        require(content["axes"] == ref["svg"]["axes"], "altered axes")
        vega.verify_native_export(folder, job, dict(svg=content, spec_sha256=ref["spec_sha256"]), actor=True)
        return hash_object([file_sha(spec), file_sha(vector)])
    if product == "himalaya":
        artifact = _strict_read(folder, "draft.eml")
        attachment = inside(home, MAILBOOK)
        require(file_sha(attachment) == ref["attachment_sha256"], "unrecognized workbook")
        # Validate the message only. This deliberately makes no claim about transport or sent folders.
        mail.check_message(artifact.read_bytes(), attachment)
        return file_sha(artifact)
    raise NotImplementedError("live product observer required")


def grade(catalog, challenge, replies, home):
    """Score typed artifacts only. Never convert this report into an agent or release verdict."""
    challenge = Path(challenge)
    replies = Path(replies)
    home = Path(home)
    audit_pack(catalog, challenge)
    plan = read_plan(catalog, challenge / "private")
    require(replies.is_dir() and not replies.is_symlink(), "missing submission directory")
    expected = set(plan["targets"])
    found = {x.name for x in replies.iterdir()}
    require(not (found - expected), "unknown result ticket")
    outcomes = []
    for ticket, key in plan["targets"].items():
        folder = replies / ticket
        try:
            require(ticket in found and not folder.is_symlink() and folder.is_dir(), "no submission")
            job = catalog.jobs[key]
            wanted = {
                "wiki": {"answer.json"},
                "calc": {"result.ods"},
                "vega": {"chart.json", "chart.svg"},
                "pg": {"rows.json"},
                "himalaya": {"draft.eml"},
            }
            if job["product"] in wanted:
                require(
                    {x.name for x in folder.iterdir()} == wanted[job["product"]], "unexpected output type"
                )
            value = _outputs(folder, job, catalog.observations[key]["observation"], home)
            require(type(value) is str and len(value) == 64, "no semantic verification")
            outcome = dict(id=key, status="content_verified", evidence=value)
        except (FileNotFoundError, NotImplementedError, ImportError, subprocess.SubprocessError) as exc:
            outcome = dict(id=key, status="blocked", error=type(exc).__name__)
        except Exception as exc:
            outcome = dict(id=key, status="failed", error=type(exc).__name__)
        outcomes.append(outcome)
    stats = Counter(o["status"] for o in outcomes)
    return dict(
        scope="artifact_content_only",
        counts=dict(stats),
        planned=len(expected),
        verified=stats["content_verified"],
        agent="not_run",
        safe_to_release=False,
        exit=(2 if stats["blocked"] else 1 if stats["failed"] else 0),
        results=outcomes,
    )
