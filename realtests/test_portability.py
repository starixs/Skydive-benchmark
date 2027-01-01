"""Offline release contract and path tests. They never authorize a real candidate."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath
from tempfile import TemporaryDirectory
from unittest.mock import patch

from realbench import attestation, integration, materials
from realbench.catalog import Catalog, ledger_name
from realbench.encoding import HERE, decode, hash_object
from realbench.products import odoo


class Portability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Catalog()

    def test_lock_keys_match_across_checkout_platforms(self):
        unix = PurePosixPath("/work/realbench")
        win = PureWindowsPath("D:/work/realbench")
        for parent in (unix, win):
            self.assertEqual(ledger_name(parent / "data" / "tasks.jsonl", parent), "data/tasks.jsonl")
            with self.assertRaises(ValueError):
                ledger_name(parent.parent / "other", parent)

    def test_isolation_is_explicit(self):
        job = self.c.jobs["OD-272"]
        with patch.dict(os.environ, {"BENCH_ODOO_SITE": ""}):
            self.assertEqual(odoo.configuration(job), "website")
            self.assertIn("point_of_sale", odoo.configuration(self.c.jobs["OD-017"]))
        with patch.dict(os.environ, {"BENCH_ODOO_SITE": "expanded"}):
            self.assertIn("website_sale", odoo.configuration(job))
        self.assertEqual(odoo.configuration(self.c.jobs["ERP-013"]), "base_automation,hr_holidays")

    def test_material_without_explicit_fetch_uses_local_index(self):
        a = materials.plan(self.c.select(["GIT-basic-staging", "EX-clock"]))
        self.assertEqual(set(a), {"eficode-academy_git-katas", "exercism_python"})
        self.assertTrue(all(len(v["sha256"]) == 64 and len(v["commit"]) == 40 for v in a.values()))
        self.assertNotIn("StarDive", materials.plan(self.c.select(["LIVE-turns"])))

    def test_sparse_challenge_never_recognized_as_the_release_plan(self):
        self.assertGreater(len(integration.required(self.c, "L4")), 170)
        self.assertEqual(integration.repeats("L3"), 3)
        record = attestation.snapshot(self.c, "a" * 40)
        self.assertEqual(len(record["tasks"]), len(self.c.jobs))
        self.assertEqual(len(record["windows"]), 32)
        self.assertEqual(record["window_digest"], hash_object(record["windows"]))
        self.assertEqual(set(record["plans"]), {"L2", "L3", "L4"})
        self.assertEqual(len(record["prior"]), 90)
        self.assertEqual(
            record["plans"]["L4"]["task_digest"], hash_object(integration.required(self.c, "L4"))
        )

    def test_derived_files_do_not_serve_answers(self):
        from tools.serve import resource

        for name in (
            "/legacy-index.html",
            "/realbench/captures/unknown.js",
            "/realbench/reference/screens/fhd125.jsonl",
            "/cases/seeds.jsonl",
            "/upstream/public",
            "/realbench/reference/observations.jsonl",
            "/private/observer.key",
            "/replay.html/../README.md",
        ):
            self.assertIsNone(resource(name))
        self.assertEqual(resource("/"), HERE.parent / "index.html")
        self.assertEqual(resource("/replay.html"), HERE.parent / "replay.html")
        self.assertEqual(resource("/screens.html"), HERE.parent / "screens.html")
        for p in self.c.screens["plan"]["profiles"]:
            f = p["id"] + ".js"
            self.assertEqual(resource("/realbench/captures/" + f), HERE / "captures" / f)

    def test_uncounted_identical_charts_do_not_reappear(self):
        registered = {j["id"] for j in self.c.jobs.values() if j["product"] == "vega"}
        rules = decode((HERE / "oracles/vega.json").read_bytes())
        self.assertEqual(set(rules), registered)
        self.assertEqual(sum(v["policy"] != "fixed" for v in rules.values()), 13)
        self.assertNotIn("VL-layer-point-errorbar-stdev", registered)
        self.assertNotIn("VL-line-monotone", registered)

    def test_cli_incomplete_runs_exit_nonzero_and_keep_all_records(self):
        with TemporaryDirectory() as tmp:
            args = [
                sys.executable,
                "-B",
                "bench.py",
                "run",
                "EX-clock",
                "EX-two-fer",
                "--home",
                tmp,
                "--out",
                str(Path(tmp) / "trial"),
            ]
            result = subprocess.run(args, cwd=HERE.parent, capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            s = json.loads(result.stdout)
            self.assertEqual(s["expected"], s["observed"])
            self.assertEqual(s["exit"], result.returncode)
            self.assertEqual(s["agent_status"], "not_run")
            recheck = subprocess.run(
                [sys.executable, "-B", "bench.py", "verify-run", str(Path(tmp) / "trial")],
                cwd=HERE.parent,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, recheck.returncode)
