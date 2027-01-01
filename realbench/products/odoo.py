"""Run only pinned Odoo HTTP tours in a disposable local demo database."""

import ast
import hashlib
import os
import re
import shlex
import socket
import subprocess
from pathlib import Path

from ..encoding import DATA, require


def source_method(root, locator):
    path = root / locator["path"]
    if not path.resolve().is_relative_to(root.resolve()) or not path.as_posix().endswith(".py"):
        raise ValueError("invalid upstream path")
    source = path.read_text(encoding="utf-8")
    defs = [
        fn
        for cls in ast.parse(source).body
        if isinstance(cls, ast.ClassDef) and cls.name == locator["cls"]
        for fn in cls.body
        if isinstance(fn, ast.FunctionDef) and fn.name == locator["fn"]
    ]
    if len(defs) != 1:
        raise ValueError("unresolvable Odoo method")
    return hashlib.sha256(ast.get_source_segment(source, defs[0]).encode()).hexdigest()


def read_tour(text, item, code):
    """A zero process exit can include a skipped browser. Verify every numbered UI step."""
    name = item["cls"] + "." + item["fn"]
    prefix = f"{item['mod']}.tests.{Path(item['path']).stem}.{name}.browser: "
    lines = [x.split(prefix, 1)[-1].strip() for x in text.splitlines() if prefix in x]
    starts = re.findall(r"Starting " + re.escape(name) + r" \.\.\.", text)
    steps = []
    for line in lines:
        m = re.search(r"\[(\d+)/(\d+)\] Tour " + re.escape(item["tour"]) + r" → Step (.*)", line)
        if m:
            steps.append((int(m[1]), int(m[2]), m[3]))
    skipped = bool(re.search(r"(?:ERROR: |FAIL: |skipped )" + re.escape(name) + r"(?:\s|$)", text))
    complete = (
        bool(steps)
        and [s[0] for s in steps] == list(range(1, len(steps) + 1))
        and all(s[1] == len(steps) for s in steps)
    )
    success = (
        text.count("TOUR " + item["tour"] + " SUCCEEDED") == 1
        and sum(s == "tour succeeded" for s in lines) == 1
    )
    if (
        code != 0
        or skipped
        or not complete
        or not success
        or len(starts) != 1
        or not re.search(r"0 failed, 0 error\(s\) of [1-9]\d* tests", text)
    ):
        raise ValueError("missing, failed, duplicated or skipped Odoo UI steps")
    return dict(
        product="Odoo",
        tour=item["tour"],
        steps=len(steps),
        terminal="succeeded",
        first=steps[0][0],
        last=steps[-1][0],
        server_exit=code,
    )


def read_transaction(text, job, code, group_size):
    name = job["recipe"]["cls"] + "." + job["recipe"]["fn"]
    ran = text.count("Starting " + name + " ...") == 1
    bad = re.search(r"(?:ERROR: |FAIL: |skipped )" + re.escape(name) + r"(?:\s|$)", text)
    summary = re.findall(r"(\d+) failed, (\d+) error\(s\) of (\d+) tests\b", text)
    require(
        ran and code == 0 and not bad and summary == [("0", "0", str(group_size))],
        "missing, failed or skipped native Odoo transaction",
    )
    return dict(suite=job["source_id"], started=1, skips=0, errors=0, exit=0, module_count=group_size)


def browser_tool():
    if os.environ.get("BENCH_CHROME"):
        binary = Path(os.environ["BENCH_CHROME"]).resolve()
    else:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            build = next(
                p for p in Path(pw.chromium.executable_path).parents if p.name.startswith("chromium-")
            )
            folder = build.parent
            version = build.name.split("-", 1)[1]
        candidates = sorted(folder.glob(f"chromium_headless_shell-{version}/**/chrome-headless-shell"))
        if not candidates:
            candidates = sorted(folder.glob(f"chromium_headless_shell-{version}/**/headless_shell"))
        if len(candidates) != 1:
            raise FileNotFoundError("set BENCH_CHROME to the matching headless Chromium binary")
        binary = candidates[0]
    require(binary.is_file() and os.access(binary, os.X_OK), "missing headless browser")
    return binary


def configuration(job):
    # The upstream edit_menus tour operates on a stock Website navigation bar.
    # Additional modules install entries there and introduce nested overflow menus.
    if job["product"] == "odoo-api":
        module = job["recipe"]["mod"]
        return ("base_automation," if module == "hr_holidays" else "") + module
    if job["recipe"]["tour"] == "edit_menus" and os.getenv("BENCH_ODOO_SITE") != "expanded":
        return "website"
    return (DATA / "odoo-modules.txt").read_text().strip()


class Demo:
    """Only connects to the private cluster created for the current invocation."""

    def __init__(self, cluster, source, python):
        self.lab = cluster
        self.root = Path(source).resolve()
        self.python = str(Path(python).absolute())
        self.sites = {}
        self.modules = 0
        self.env = {k: os.environ[k] for k in ("PATH", "LANG", "SYSTEMROOT") if k in os.environ}
        self.env.update(
            HOME=str(cluster.home),
            USERPROFILE=str(cluster.home),
            TMPDIR=str(cluster.home),
            NO_PROXY="127.0.0.1,localhost",
            PYTHONDONTWRITEBYTECODE="1",
        )

    def checked_tag(self, job):
        item = job["recipe"]
        require(
            all(re.fullmatch(r"[A-Za-z0-9_]+", item[k]) for k in ("mod", "cls", "fn"))
            and item["fn"].startswith("test_"),
            "invalid selector",
        )
        require(source_method(self.root, item) == item["sha"], "changed Odoo source")
        selector = f"/{item['mod']}:{item['cls']}.{item['fn']}"
        require(selector == job["source_id"], "selector changed")
        return selector

    def invoke(self, db, extras, seconds):
        require(db in self.lab.databases and db.startswith("sd_examples"), "not an isolated Odoo database")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        args = [
            self.python,
            "odoo-bin",
            "-d",
            db,
            "--db-filter=^" + db + "$",
            "--db_host=" + str(self.lab.sock),
            "--db_user=sdop",
            "--data-dir=" + str(self.lab.home / "erp"),
            "--http-interface=127.0.0.1",
            f"--http-port={port}",
            "--max-cron-threads=0",
            "--no-database-list",
            "--smtp=127.0.0.1",
            "--smtp-port=1",
            "--stop-after-init",
            "--screenshots=" + str(self.lab.home / "shots"),
            *extras,
        ]
        p = subprocess.run(
            args,
            env=self.env,
            cwd=self.root,
            timeout=seconds,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        return p.stdout.decode(errors="replace"), p.returncode

    def setup_browser(self, modules):
        wrapper = self.lab.home / "chromium"
        wrapper.write_text(
            "#!/bin/sh\nexec "
            + shlex.quote(str(browser_tool()))
            + ' "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1" --disable-background-networking "$@"\n'
        )
        wrapper.chmod(0o700)
        self.env["ODOO_BROWSER_BIN"] = str(wrapper)
        db = self.lab.create("sd_examples_web_" + str(len(self.sites)))
        require(re.fullmatch("[a-z0-9_,]+", modules), "invalid module manifest")
        text, code = self.invoke(db, ["--no-http", "-i", modules], 1200)
        require(
            code == 0 and "Modules loaded." in text and "CRITICAL " not in text,
            "demo initialization failed. Verify Odoo dependencies.",
        )
        self.sites[modules] = db

    def execute(self, jobs):
        group = {j["product"] for j in jobs}
        require(len(group) == 1 and len({j["id"] for j in jobs}) == len(jobs), "mixed or repeated Odoo jobs")
        tags = ",".join(self.checked_tag(j) for j in jobs)
        if group == {"odoo"}:
            profiles = {configuration(j) for j in jobs}
            require(len(profiles) == 1, "cannot mix application profiles")
            modules = profiles.pop()
            if modules not in self.sites:
                self.setup_browser(modules)
            text, code = self.invoke(self.sites[modules], ["--test-tags", tags], 140 + 180 * len(jobs))
            return {j["id"]: read_tour(text, j["recipe"], code) for j in jobs}
        require(
            group == {"odoo-api"} and len({j["recipe"]["mod"] for j in jobs}) == 1,
            "native transactions require a fresh module context",
        )
        self.modules += 1
        db = self.lab.create("sd_examples_ops_" + str(self.modules))
        install = configuration(jobs[0])
        text, code = self.invoke(db, ["--test-tags", tags, "-i", install], 900)
        return {j["id"]: read_transaction(text, j, code, len(jobs)) for j in jobs}
