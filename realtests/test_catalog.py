"""Admission and grade failures are controls, never additional benchmark tasks."""

import copy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from realbench import integration, metrics, quality, render
from realbench.catalog import MIN_REFERENCE, Catalog, validate_receipt
from realbench.encoding import Invalid, check_locator, decode, hash_object, inside, locate
from realbench.products import calc, odoo, speech
from realbench.run import note_thresholds, returned_code


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Catalog()

    def test_units_never_add_component_results_to_reference_tasks(self):
        s = self.c.summary()
        self.assertEqual(s["eligible"], 1270)
        self.assertGreaterEqual(s["eligible"], MIN_REFERENCE)
        self.assertEqual(s["component_measurements"], 18)
        self.assertEqual(s["technical"], 26)
        self.assertEqual(s["metrics"], 104)
        self.assertEqual(s["scenarios"], 171)
        self.assertEqual(s["prior_lines"], 90)
        self.assertEqual(s["agent"], "not_run")
        self.assertEqual({j["line"] for j in self.c.jobs.values()}, self.c.lines.keys())

    def test_grading_runtime_does_not_import_archived_policies(self):
        self.assertTrue({"legacy_bench", "policies", "judge", "batch", "library"}.isdisjoint(sys.modules))

    def test_missing_reference_or_empty_technical_axis_is_rejected(self):
        for attribute, case in (
            ("jobs", "MAIL-draft"),
            ("observations", "FILE-supervise"),
            ("caps", "T17"),
            ("prior", "U37"),
            ("lines", "JL02"),
        ):
            c = copy.deepcopy(self.c)
            del getattr(c, attribute)[case]
            with self.assertRaises((ValueError, KeyError)):
                c.validate()

    def test_no_condition_is_counted_as_a_new_task(self):
        self.assertEqual(len(self.c.select(["FILE-supervise"])), 1)
        self.assertEqual(len(self.c.select(prior="U37")), 2)
        self.assertTrue(all(j["product"] == "odoo-api" for j in self.c.select(role="招聘专员")))
        for kwargs in (
            dict(ids=["OD-555"]),
            dict(ids=["OD-017"] * 2),
            dict(product=""),
            dict(ids=["MAIL-draft"], product="python"),
        ):
            if kwargs.get("product") == "":
                continue
            with self.assertRaises(Invalid):
                self.c.select(**kwargs)

    def test_identity_tampering_detected(self):
        j = self.c.jobs["MAIL-draft"]
        original = self.c.observations["MAIL-draft"]
        for field, val in (("request", ""), ("metric", "unverified"), ("source", "https://invalid.example/")):
            with self.assertRaises(ValueError):
                validate_receipt(dict(j, **{field: val}), original)
        altered = dict(original, kind="agent")
        altered["digest"] = hash_object({k: v for k, v in altered.items() if k != "digest"})
        with self.assertRaises(ValueError):
            validate_receipt(j, altered)

    def test_evidence_must_match_an_original_outcome(self):
        for key, wrong in (
            ("MAIL-draft", {"sent": 1}),
            ("MAIL-draft", {"reopened": False}),
            ("LOCAL-guard", {"readonly_dispatches": 1}),
            ("EX-clock", {"passed": 0}),
            ("OD-000", {"server_exit": 1}),
            ("ERP-007", {"skips": 1}),
            ("ERP-007", {"errors": 1}),
            ("NQ-838264920", {"visible": False}),
            ("NQ-838264920", {"agreement": 1}),
            ("CALC-ROUND", {"computed": 999}),
            ("CALC-ROUND", {"computed": True}),
            ("PG-aggregates-count", {"result": {}}),
            ("PDF-invoice", {"tax": "-1.00"}),
            ("PDF-invoice", {"ods_reopened": False}),
            ("ROUTE-berlin", {"waypoints": []}),
            ("LIVE-dictation", {"cross_client": False}),
            ("FILE-supervise", {"profiles": 31}),
            ("FILE-archive", {"files": 6}),
            ("UV-upgrade", {"removed": True}),
            ("GIT-basic-stashing", {"tree": "missing"}),
            ("CTRL-pole", {"episodes": []}),
            ("SLIDE-present", {"sequence": ["done"]}),
            ("MEDIA-lossless", {"checks": []}),
            ("REPO-compare", {"files": [23, 15]}),
            ("SQL-plan", {"read_only": False}),
            ("LOCAL-decisions", {"observations": []}),
            ("VG-bar-chart", {"stages": []}),
        ):
            with self.subTest(key=key, field=next(iter(wrong))):
                ref = self.c.observations[key]["observation"]
                with self.assertRaises((ValueError, KeyError)):
                    quality.validate(self.c.jobs[key], dict(ref, **wrong), ref)
        with self.assertRaises(Invalid):
            quality.validate(self.c.jobs["OD-000"], {"ok": True})

    def test_bad_recognition_results_are_visible(self):
        for key in ("ASR-01", "ASR-02"):
            ref = self.c.observations[key]["observation"]
            altered = copy.deepcopy(ref)
            altered["corpora"]["zh-CN"]["errors"] += 1
            with self.assertRaises(Invalid):
                note_thresholds(self.c.jobs[key], altered, ref)
        self.assertGreater(speech.error_count(["x"], ["a", "b", "c"]), 1)
        self.assertEqual(speech.units("ＡＢ ３。", "zh-CN"), ["a", "b", "3"])

    def test_technical_scores_use_the_correct_denominators(self):
        rows = metrics.reference_metrics(self.c)
        rates = {v["metric"]: v for v in rows if v["actor"] == "component"}
        self.assertEqual((rates["T01.1"]["numerator"], rates["T01.1"]["denominator"]), (2069, 11931))
        self.assertEqual((rates["T01.2"]["numerator"], rates["T01.2"]["denominator"]), (2897, 8431))
        self.assertEqual(len(metrics.by_line(self.c)), 642)
        self.assertEqual(len({r["metric"] for r in rows}), 32)
        self.assertNotIn("stardive", {r["actor"] for r in rows})
        specs = metrics.specifications(self.c)
        self.assertTrue(metrics.summarize(specs["T14.2"], [0, 1])["violated"])
        self.assertEqual(metrics.summarize(specs["T03.4"], [1, 6, 4])["maximum"], 6)
        for key, raw in (
            ("T01.1", [[1, 0]]),
            ("T03.1", [[2, 1]]),
            ("T18.1", [False]),
            ("T22.1", [float("nan")]),
        ):
            with self.assertRaises(Invalid):
                metrics.summarize(specs[key], raw)

    def test_rules_and_archives_cannot_release_a_build(self):
        for level in ("L0", "L1"):
            s = integration.gate(self.c, level)
            self.assertEqual((s["exit"], s["agent"]), (0, "not_run"))
        for level in ("L2", "L3", "L4"):
            s = integration.gate(self.c, level)
            self.assertEqual((s["exit"], s["status"], s["release"]), (2, "not_run", False))
        self.assertEqual(returned_code([]), 2)
        self.assertEqual(returned_code([dict(status="verified"), dict(status="failed")]), 1)
        self.assertEqual(returned_code([dict(status="blocked")]), 2)
        self.assertEqual(returned_code([dict(status="unverified")]), 2)

    def test_every_release_level_is_a_preregistered_cross_section(self):
        for level in ("L2", "L3", "L4"):
            plan = integration.required(self.c, level)
            self.assertEqual({self.c.jobs[k]["line"] for k in plan}, self.c.lines.keys())
            self.assertTrue(all(set(r["task_ids"].split()) & set(plan) for r in self.c.prior.values()))
            self.assertEqual(plan, sorted(set(plan)))
            self.assertEqual(len(plan), 177 if level == "L4" else len(self.c.jobs))

    def test_method_registry_and_replay_are_independently_reread(self):
        guides = render.methods(self.c)
        self.assertEqual(len(guides["methods"]), 137)
        self.assertEqual(len(guides["focus"]), 17)
        self.assertEqual(render.check_player(render.ROOT / "replay.html")["frames"], 32)

    def test_official_tour_with_a_successful_process_can_still_be_invalid(self):
        r = self.c.jobs["OD-017"]["recipe"]
        for message in ("", "0 failed, 0 error(s) of 1 tests", "TOUR " + r["tour"] + " SUCCEEDED"):
            with self.assertRaises(ValueError):
                odoo.read_tour(message, r, 0)
        j = self.c.jobs["ERP-013"]
        name = j["recipe"]["cls"] + "." + j["recipe"]["fn"]
        a = "Starting " + name + " ...\n0 failed, 0 error(s) of 1 tests"
        for text in (a + a, a + "\nskipped " + name, a.replace("0 failed", "1 failed"), ""):
            with self.assertRaises(Invalid):
                odoo.read_transaction(text, j, 0, 1)

    def test_formula_types_and_untrusted_references(self):
        self.assertFalse(calc.matches(True, 1))
        self.assertFalse(calc.matches(1, "1"))
        self.assertTrue(calc.matches(1.25, 1.25))
        for f in ("=NOW()", "=TODAY()", "=RAND()", '=HYPERLINK("https://example.org")', "not-a-formula"):
            with self.assertRaises(ValueError):
                calc.check_input(f)

    def test_originals_with_duplicate_labels_cannot_reenter(self):
        c = copy.deepcopy(self.c)
        c.jobs["OD-000"]["source_id"] = c.jobs["OD-001"]["source_id"]
        with self.assertRaises(ValueError):
            c.validate()

    def test_strict_json_and_semantic_locator(self):
        for raw in ('{"t":3,"t":3}', "NaN", "Infinity", "1e500", '{"n":{"v":1,"v":2}}'):
            with self.assertRaises(ValueError):
                decode(raw)
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "doc.json"
            p.write_text('{"items":[42],"ready":false,"sent":0}')
            self.assertTrue(check_locator(p, "json:items.0", 42))
            self.assertTrue(check_locator(p, "json:ready", False))
            self.assertTrue(check_locator(p, "json:sent", 0))
            for locator in (
                "unknown:thing",
                "line:0",
                "line:2",
                "contains:",
                "json:items.-1",
                "json:",
                "json:items.1",
                "contains:nope",
            ):
                with self.assertRaises(ValueError):
                    locate(p, locator)
            for exp in ("", None, True, False, 0, []):
                with self.assertRaises(ValueError):
                    check_locator(p, "json:items.0", exp)
            with self.assertRaises(ValueError):
                inside(tmp, "../doc.json")
            symlink = Path(tmp) / "link"
            if sys.platform != "win32":
                symlink.symlink_to(p)
                with self.assertRaises(ValueError):
                    inside(tmp, "link")
