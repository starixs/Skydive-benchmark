"""Reference and component execution. Agents have a separate, blind interface."""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import os
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from . import materials, matrix, quality, web
from .catalog import Catalog, file_sha
from .encoding import DATA, Invalid, decode, encode, hash_object, indexed, inside, lines, require
from .products import (
    calc,
    database,
    deck,
    desktop,
    dictation,
    exercism,
    files,
    git_katas,
    jupyter,
    lifecycle,
    mail,
    meetings,
    odoo,
    pgexercises,
    records,
    research,
    simulation,
    speech,
    vega,
    workspaces,
)

ODS = "LibreOffice_help/source/media/files/scalc/zh-CN"
MAILBOOK = (
    "odoo-docs/content/applications/inventory_and_mrp/purchase/products/pricelist/pricelist-example.xlsx"
)
JLAB_CODE = "jlab/galata/test/jupyterlab/notebooks/code_script.py"
BROWSER = {"lab", "deck", "windows", "local", "dictate"}


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def returned_code(rows):
    states = Counter(r["status"] for r in rows)
    if not rows or states["blocked"] or states["not_run"]:
        return 2
    if states["failed"]:
        return 1
    return 0 if states["verified"] + states["measured"] == len(rows) else 2


def require_runtime(task):
    return task["product"] in quality.COMPONENTS or task["id"] == "FILE-supervise"


def attach_stardive(home):
    """Resolve only an explicit, unmodified checkout. No installed app profiles are read."""
    project = Path(os.environ.get("BENCH_STARDIVE", home / "StarDive")).resolve()
    require((project / "src/freefall").is_dir(), "set BENCH_STARDIVE to a clean StarDive checkout")

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", project, *args], stderr=subprocess.DEVNULL, text=True
        ).strip()

    code = git("rev-parse", "HEAD")
    require(not git("status", "--porcelain", "--", "src/freefall"), "modified component sources")
    models = Path(os.environ.get("BENCH_MODEL_DIR", home / "models")).resolve()
    os.environ.update(FREEFALL_MODELS_DIR=str(models), FREEFALL_BUNDLED_MODELS_DIR="")
    sys.path.insert(0, str(project / "src"))
    package = importlib.import_module("freefall")
    require(Path(package.__file__).resolve().parent == project / "src/freefall", "different StarDive loaded")
    return code


def required_inputs(home, jobs):
    needs = {i for j in jobs for i in materials.needed(j)}
    raw = decode((DATA / "inputs.json").read_bytes())
    for k, v in raw.items():
        project = k.split("/", 1)[0]
        if project in needs:
            if project == "LibreOffice_help" and not any(j["product"] in {"windows", "local"} for j in jobs):
                continue
            if project == "odoo-docs" and not any(j["product"] == "himalaya" for j in jobs):
                continue
            require(file_sha(inside(home, k)) == v, "modified upstream input: " + k)
    resources = decode((DATA / "resources.json").read_bytes())
    for name in needs:
        if name.startswith("nq"):
            require(
                file_sha(inside(home, name)) == resources[name]["sha256"],
                "incomplete Natural Questions partition",
            )
        if name == "models":
            models = Path(os.environ.get("BENCH_MODEL_DIR", home / "models"))
            for rel, r in resources.items():
                if rel.startswith("models/"):
                    require(
                        file_sha(inside(models, rel[7:])) == r["sha256"], "missing or changed pinned model"
                    )


def summarise_voice(items, labels):
    require(set(labels) <= set(range(14)), "unexpected intent")
    groups = {}
    seen = set()
    for item in items:
        require(item["audio_sha256"] not in seen, "duplicate speech recording")
        seen.add(item["audio_sha256"])
        group = groups.setdefault(item["intent"], {}).setdefault(
            item["language"], dict(n=0, errors=0, units=0, empty=0, identities=[])
        )
        group["n"] += 1
        for k in ("errors", "units", "empty"):
            group[k] += int(item[k])
        group["identities"].append(item["audio_sha256"])
    require(set(groups) == set(labels), "missing voice cohort")
    for pack in groups.values():
        for data in pack.values():
            data["audio_set"] = hash_object(sorted(data.pop("identities")))
    return {
        label: dict(corpora=groups[label], model="2365baeacb507f821a0c8120fcee3d484dba7a07")
        for label in labels
    }


def note_thresholds(job, observed, ref):
    """Fixed-corpus regressions use raw counts. Equal-to-baseline does not imply good transcription."""
    p = job["product"]
    differences = {}
    if p == "speech":
        for lang in ("en-US", "zh-CN"):
            v = observed["corpora"][lang]
            old = ref["corpora"][lang]
            require(
                v["empty"] <= old["empty"] and v["errors"] <= old["errors"], f"speech regression in {lang}"
            )
    elif p == "dictate":
        require(observed["errors"] <= ref["errors"], "dictation regression")
    elif p == "gate":
        for model in ("firered", "silero"):
            for group in ("should_yield", "should_not_yield"):

                def n(d, model=model, group=group):
                    return sum(
                        e["opening_ms"] is not None for e in d[model]["clips"] if e["annotation"] == group
                    )

                delta = n(observed) - n(ref)
                differences[model + "_" + group + "_onset_delta"] = delta
                # A detection is not a turn decision. Presence changes need review.
                require(delta >= 0, "fewer original onsets detected, review the native timeline")
    elif p == "vega":
        for k in ("geometry", "structure"):
            differences[k + "_changed"] = observed["svg"][k] != ref["svg"][k]
    return differences


def measured(job):
    return job["product"] in {"gate", "dictate", "speech"}


class Ledger:
    def __init__(self, catalog, jobs, out):
        self.catalog = catalog
        self.out = Path(out).absolute()
        self.out.mkdir(exist_ok=False, mode=0o700, parents=True)
        self.media = self.out / "products"
        self.media.mkdir(mode=0o700)
        self.begin = time.monotonic()
        self.records = []
        self.pending = indexed(jobs)
        self.build = None
        self.plan = dict(
            schema="original-products/2",
            suite=catalog.revision,
            issued=timestamp(),
            tasks=[j["id"] for j in jobs],
            platform=sys.platform,
            agent_status="not_run",
        )
        self.plan["digest"] = hash_object(self.plan)
        (self.out / "plan.json").write_text(encode(self.plan) + "\n", encoding="utf8")
        self.last = self.begin

    def record(self, job, actual=None, failure=None):
        name = job["id"]
        require(self.pending.get(name) == job, "unexpected or repeated observation")
        ref = self.catalog.observations[name]
        row = dict(
            id=name,
            job=hash_object(job),
            plan=self.plan["digest"],
            kind=ref["kind"],
            measured_at=timestamp(),
            observation=actual,
        )
        if job["product"] in ("odoo", "odoo-api"):
            row["application_modules"] = odoo.configuration(job).split(",")
        if require_runtime(job):
            row["component_commit"] = self.build
        if failure is None:
            try:
                quality.validate(job, actual, ref["observation"])
                row["metrics"] = note_thresholds(job, actual, ref["observation"])
                if job["product"] == "vega":
                    vega.verify_native_export(self.media / name, job, actual)
                if job["id"] == "FILE-supervise":
                    evidence = matrix.path_report(self.media / name)
                    require(actual == evidence["summary"], "unmatched workspace recording")
                row["status"] = "measured" if measured(job) else "verified"
            except Exception as error:
                failure = error
        if failure is not None:
            row["status"] = (
                "blocked"
                if isinstance(
                    failure, (OSError, ImportError, TimeoutError, subprocess.SubprocessError, RuntimeError)
                )
                or failure.__class__.__module__.startswith("playwright")
                else "failed"
            )
            # Avoid exposing raw pages, local paths, API query strings or meeting content.
            row["error"] = type(failure).__name__
            if isinstance(failure, Invalid) and len(str(failure)) <= 160 and "\n" not in str(failure):
                row["reason"] = str(failure)
        row["digest"] = hash_object(row)
        with (self.out / "events.jsonl").open("a", encoding="utf8") as stream:
            stream.write(encode(row) + "\n")
        self.records.append(row)
        del self.pending[name]
        self.last = time.monotonic()
        print(
            f"{name}  {row['status']}  {row.get('error', '')} {row.get('reason', '')}".strip(),
            file=sys.stderr,
            flush=True,
        )

    def finish(self):
        counts = Counter(e["status"] for e in self.records)
        code = returned_code(self.records) if not self.pending else 2
        result = dict(
            suite=self.catalog.revision,
            plan=self.plan["digest"],
            completed=timestamp(),
            expected=len(self.plan["tasks"]),
            observed=len(self.records),
            missing=list(self.pending),
            counts=dict(counts),
            elapsed_s=round(time.monotonic() - self.begin, 3),
            records=hash_object(self.records),
            agent_status="not_run",
            exit=code,
        )
        (self.out / "report.json").write_text(encode(result) + "\n", encoding="utf8")
        return result


def recheck(catalog, folder):
    """Re-read a completed original-product run, including ordered failures and missing evidence."""
    path = Path(folder)
    plan = decode(inside(path, "plan.json").read_bytes())
    report = decode(inside(path, "report.json").read_bytes())
    require(
        plan["schema"] == "original-products/2"
        and plan["suite"] == catalog.revision
        and plan["agent_status"] == report["agent_status"] == "not_run",
        "not a reference run for this revision",
    )
    require(
        plan["digest"] == report["plan"] == hash_object({k: v for k, v in plan.items() if k != "digest"}),
        "plan modified",
    )
    jobs = indexed(catalog.select(plan["tasks"]))
    rows = lines(inside(path, "events.jsonl"))
    require(
        set(indexed(rows)) == set(jobs)
        and len(rows) == report["observed"] == report["expected"]
        and not report["missing"],
        "missing or unexpected records",
    )
    require(
        report["records"] == hash_object(rows)
        and report["exit"] == returned_code(rows)
        and report["counts"] == dict(Counter(o["status"] for o in rows)),
        "summary disagreement",
    )
    for rec in rows:
        job = jobs[rec["id"]]
        ref = catalog.observations[rec["id"]]
        require(
            rec["digest"] == hash_object({k: v for k, v in rec.items() if k != "digest"})
            and rec["job"] == hash_object(job)
            and rec["plan"] == plan["digest"]
            and rec["kind"] == ref["kind"],
            "changed record",
        )
        if rec["status"] in ("failed", "blocked"):
            continue
        require(rec["status"] == ("measured" if measured(job) else "verified"), "wrong result class")
        if require_runtime(job):
            require(
                rec.get("component_commit") and len(rec["component_commit"]) == 40,
                "missing component identity",
            )
        quality.validate(job, rec["observation"], ref["observation"])
        require(
            rec["metrics"] == note_thresholds(job, rec["observation"], ref["observation"]), "metric changed"
        )
        if job["product"] == "vega":
            vega.verify_native_export(path / "products" / rec["id"], job, rec["observation"])
        if job["product"] == "calc":
            # A later artifact replacement cannot be hidden behind a good receipt.
            files = list((path / "products").glob("workbooks-*/" + job["id"] + ".ods"))
            require(
                len(files) == 1
                and file_sha(inside(path, files[0].relative_to(path))) == rec["observation"]["sha256"],
                "missing or changed workbook",
            )
        if rec["id"] == "FILE-supervise":
            result = matrix.path_report(path / "products" / rec["id"])
            require(result["summary"] == rec["observation"], "damaged matrix receipts")
    return report


def _browser_batch(jobs, home, ledger):
    from playwright.sync_api import sync_playwright

    with contextlib.ExitStack() as stack:
        p = stack.enter_context(sync_playwright())
        b = p.chromium.launch(**web.chromium_options())
        stack.callback(b.close)
        lab = None
        py = os.environ.get("BENCH_JLAB_PYTHON", sys.executable)
        for job in jobs:
            name = job["id"]
            product = job["product"]
            action = job["recipe"]["action"]
            shot = ledger.media / (name + ".png")
            try:
                if product == "lab":
                    if lab is None:
                        lab = stack.enter_context(jupyter.server(py))
                    res = jupyter.exercise(b, home / "jlab", *lab, action, shot)
                elif product == "deck":
                    res = deck.exercise(b, home / "reveal", action, shot)
                elif product == "dictate":
                    res = dictation.exercise(b, py, home / "jlab", home)
                elif product == "local":
                    res = (
                        desktop.guard(b, inside(home, "filebrowser/filebrowser"), home / ODS)
                        if action == "guard"
                        else desktop.decisions(b, py, home / "jlab")
                    )
                elif product == "windows":
                    res = files.exercise(b, inside(home, "filebrowser/filebrowser"), home / ODS, action, shot)
                else:
                    raise ValueError("no browser operation")
                ledger.record(job, res)
            except Exception as exc:
                ledger.record(job, None, exc)


def _database_batch(jobs, home, ledger):
    product = jobs[0]["product"]
    with database.postgres() as lab:
        if product in ("odoo", "odoo-api"):
            runner = odoo.Demo(lab, home / "odoo-src", os.getenv("BENCH_ODOO_PYTHON", sys.executable))
            if product == "odoo":
                blocks = [[j] for j in jobs]
            else:
                by_module = defaultdict(list)
                for j in jobs:
                    by_module[j["recipe"]["mod"]].append(j)
                blocks = by_module.values()
            for block in blocks:
                try:
                    actual = runner.execute(block)
                except Exception as exc:
                    for j in block:
                        ledger.record(j, None, exc)
                else:
                    for j in block:
                        ledger.record(j, actual[j["id"]])
        else:
            folder = home / "AlisdairO_pgexercises"
            with contextlib.closing(lab.connect(lab.create("sd_club"))) as conn:
                with conn.cursor() as cur:
                    pgexercises.setup(cur, folder)
                conn.commit()
                for j in jobs:
                    try:
                        r = j["recipe"]
                        out = (
                            research.measure_plan(conn, folder)
                            if product == "pg-plan"
                            else pgexercises.run_reference(conn, inside(folder, r["path"]), r["sha"])
                        )
                        ledger.record(j, out)
                    except Exception as exc:
                        ledger.record(j, None, exc)


def _calc_batch(jobs, home, ledger):
    for n in range(0, len(jobs), 48):
        batch = jobs[n : n + 48]
        dest = ledger.media / ("workbooks-" + str(n))
        formulas = {j["id"]: calc.source_formula(home / "LibreOffice_help", j["recipe"]) for j in batch}
        calc.run_many(formulas, dest, binary=os.getenv("BENCH_OFFICE", "soffice"))
        for j in batch:
            try:
                file = dest / (j["id"] + ".ods")
                expected = ledger.catalog.observations[j["id"]]["observation"]
                formula, value = calc.readback(file)
                ledger.record(
                    j,
                    dict(
                        computed=value,
                        expected=expected["expected"],
                        formula_hash=calc.digest(formula.encode()),
                        sha256=file_sha(file),
                        result_type=expected["result_type"],
                    ),
                )
            except Exception as exc:
                ledger.record(j, None, exc)


def _one(j, home, ledger):
    name = j["id"]
    p = j["product"]
    r = j["recipe"]
    action = r.get("action")
    if p == "python":
        record = exercism.run_reference(home / "exercism_python" / r["path"], r["sha"])
        return {k: record[k] for k in ("passed", "suite", "version", "source_digest")}
    if p == "himalaya":
        return mail.run(inside(home, "himalaya/himalaya"), inside(home, MAILBOOK))
    if p == "git":
        return git_katas.exercise(home / "eficode-academy_git-katas", action)
    if p == "audio":
        return records.lossless(home)
    if p == "pdf":
        return records.inspect_pdf(
            home / "odoo-docs", action, ledger.media / name, office=os.getenv("BENCH_OFFICE", "soffice")
        )
    if p == "uv":
        uv = shutil.which("uv")
        if not uv:
            raise FileNotFoundError("uv required")
        return lifecycle.exercise(uv, home / "uv-wheels", home / JLAB_CODE, action)
    if p == "gate":
        return {mode: meetings.exercise(home / "meeting", mode) for mode in ("firered", "silero")}
    if p == "pole":
        os.environ.update(SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
        return simulation.exercise()
    if p == "osrm":
        return research.trip()
    if p == "github":
        return research.public_trees()
    if name == "FILE-supervise":
        folder = ledger.media / name
        asyncio.run(
            workspaces.run_matrix(
                inside(home, "filebrowser/filebrowser"), home / ODS, folder, use_instant=True
            )
        )
        return matrix.path_report(folder)["summary"]
    raise ValueError("no adapter")


def execute(catalog: Catalog, jobs, home, output):
    ledger = Ledger(catalog, jobs, output)
    home = Path(home).resolve()
    blocks = defaultdict(list)
    for task in jobs:
        blocks[task["product"] if task["id"] != "FILE-supervise" else "supervision"].append(task)
    for p, batch in blocks.items():
        try:
            required_inputs(home, batch)
            if any(require_runtime(j) for j in batch) and ledger.build is None:
                ledger.build = attach_stardive(home)
            if p in ("vega", "wiki"):
                asyncio.run(web.browser_suite(batch, home, ledger.media, ledger.record))
            elif p in BROWSER:
                _browser_batch(batch, home, ledger)
            elif p in ("odoo", "odoo-api", "pg", "pg-plan"):
                _database_batch(batch, home, ledger)
            elif p == "calc":
                _calc_batch(batch, home, ledger)
            elif p == "speech":
                labels = {j["recipe"]["intent"] for j in batch}
                groups = summarise_voice(speech.evaluate(home, labels), labels)
                for j in batch:
                    ledger.record(j, groups[j["recipe"]["intent"]])
            else:
                for j in batch:
                    try:
                        result = _one(j, home, ledger)
                    except Exception as exc:
                        ledger.record(j, None, exc)
                    else:
                        ledger.record(j, result)
        except Exception as exc:
            outstanding = [j for j in batch if j["id"] in ledger.pending]
            if not outstanding:
                raise
            for j in outstanding:
                ledger.record(j, None, exc)
    result = ledger.finish()
    require(result == recheck(catalog, output), "readback disagrees with recorded run")
    return result
