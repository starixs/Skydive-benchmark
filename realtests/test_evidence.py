"""Negative and protocol controls. None is a product task or an agent result."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from realbench import attestation, blind, integration, matrix, run
from realbench.catalog import Catalog
from realbench.encoding import EVIDENCE, Invalid, decode, encode, lines, write_lines
from realbench.products import mail
from realbench.products.workspaces import due_control


class WindowProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Catalog()
        cls.traces = decode((EVIDENCE / "matrix.json").read_bytes())

    def test_32_profiles_have_120_lanes_and_672_observed_changes(self):
        result = matrix.inspect(self.traces)
        self.assertEqual(result["summary"]["profiles"], 32)
        self.assertEqual(result["summary"]["changes"], 672)
        self.assertEqual(result["summary"]["lanes"], 120)
        self.assertTrue(all(s["min_overlap_ms"] > 0 for s in result["details"]))
        self.assertEqual(result["agent_status"], "not_run")
        self.assertEqual(result["frame_files_checked"], 0)
        with self.assertRaises(Invalid):
            matrix.inspect(self.traces, actor="stardive")

    def test_no_duplicate_or_missing_profile(self):
        for rows in ([], self.traces[1:], self.traces + [self.traces[0]]):
            with self.assertRaises(Invalid):
                matrix.inspect(rows)

    def test_corrupt_action_cannot_inherit_pass_marker(self):
        for prop, value in (
            ("revision", 3),
            ("lane", 25),
            ("sent", -1),
            ("observed", 0),
            ("state", "wrong"),
            ("frame", ""),
        ):
            row = copy.deepcopy(self.traces[0])
            row["lanes"][0]["events"][0][prop] = value
            with self.subTest(field=prop), self.assertRaises(ValueError):
                matrix.inspect([row], complete=False)

    def test_a_stop_forbids_an_extra_dispatch(self):
        stop = next(v for v in self.traces if v["label"] == "shared-4-stop")
        d = copy.deepcopy(stop)
        lane = d["lanes"][d["selected"] - 1]
        lane["events"].append(lane["events"][0].copy())
        with self.assertRaises(ValueError):
            matrix.inspect([d], complete=False)

    def test_a_hold_requires_an_actual_visible_operator_change(self):
        take = next(v for v in self.traces if v["label"] == "isolated-8-take")
        for key, wrong in [
            ("visible", False),
            ("count", 6),
            ("workspace", "other"),
            ("frame", take["lanes"][4]["events"][2]["frame"]),
        ]:
            data = copy.deepcopy(take)
            data["lanes"][4]["events"][3][key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                matrix.inspect([data], complete=False)

    def test_parallel_does_not_mean_sequential(self):
        doc = copy.deepcopy(next(a for a in self.traces if a["label"] == "isolated-2-baseline"))
        lane = doc["lanes"][1]
        for e in lane["events"]:
            for k in ("at", "observed", "sent"):
                e[k] += 10**11
        doc["end"] += 10**11
        doc["elapsed_ms"] += 100000
        with self.assertRaises(Invalid):
            matrix.inspect([doc], complete=False)

    def test_future_event_released_only_on_two_actual_effects(self):
        seq = next(r for r in self.traces if r["label"] == "isolated-1-revise")["lanes"][0]["events"]
        self.assertIsNone(due_control([], 1, 1, "revise"))
        self.assertIsNone(due_control(seq[:1], 1, 1, "revise"))
        self.assertIsNone(due_control(seq[:2], 1, 2, "revise"))
        self.assertEqual(due_control(seq[:2], 1, 1, "revise"), "revise")
        self.assertIsNone(due_control(seq[:3], 1, 1, "revise"))
        with self.assertRaises(ValueError):
            due_control(seq[:1] * 2, 1, 1, "revise")


class BlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Catalog()

    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.p = self.root / "challenge"
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()
        self.selected = self.c.select(["MAIL-draft", "NQ-838264920", "OD-017", "FILE-supervise"])
        blind.prepare(self.c, self.selected, self.p)
        self.plan = blind.read_plan(self.c, self.p / "private")

    def test_no_hidden_fields_or_prior_labels(self):
        a = lines(self.p / "public/requests.jsonl")
        self.assertEqual(blind.audit_pack(self.c, self.p), len(self.selected))
        self.assertTrue(all(set(r) == {"ticket", "request"} for r in a))
        other = self.root / "second"
        blind.prepare(self.c, self.selected, other)
        b = lines(other / "public/requests.jsonl")
        self.assertFalse({r["ticket"] for r in a} & {r["ticket"] for r in b})
        a[0]["future"] = "control"
        write_lines(self.p / "public/requests.jsonl", a)
        with self.assertRaises(Invalid):
            blind.audit_pack(self.c, self.p)

    def test_hidden_information_cannot_be_smuggled_as_a_file(self):
        (self.p / "public/scores").write_text("[]")
        with self.assertRaises(Invalid):
            blind.audit_pack(self.c, self.p)

    def test_private_plan_cannot_be_edited(self):
        p = self.p / "private/plan.json"
        changed = decode(p.read_bytes())
        changed["targets"].popitem()
        p.write_text(encode(changed))
        with self.assertRaises(Invalid):
            blind.audit_pack(self.c, self.p)

    def test_no_content_is_no_credit(self):
        score = blind.grade(self.c, self.p, self.inbox, self.root)
        self.assertNotEqual(score["exit"], 0)
        self.assertEqual(score["verified"], 0)
        self.assertIs(score["safe_to_release"], False)
        for ticket in self.plan["targets"]:
            folder = self.inbox / ticket
            folder.mkdir()
            (folder / "report.json").write_text('{"passed":true}')
        score = blind.grade(self.c, self.p, self.inbox, self.root)
        self.assertEqual(score["verified"], 0)
        self.assertNotEqual(score["exit"], 0)
        self.assertEqual(score["agent"], "not_run")

    def test_unregistered_ticket_is_rejected(self):
        (self.inbox / "unknown").mkdir()
        with self.assertRaises(Invalid):
            blind.grade(self.c, self.p, self.inbox, self.root)

    def test_readable_document_is_not_automatically_correct(self):
        ticket = next(k for k, v in self.plan["targets"].items() if v == "NQ-838264920")
        folder = self.inbox / ticket
        folder.mkdir()
        p = folder / "answer.json"
        p.write_text(encode(dict(answer="not a location", source=self.c.jobs["NQ-838264920"]["source"])))
        a = blind.grade(self.c, self.p, self.inbox, self.root)
        self.assertEqual(a["verified"], 0)
        self.assertFalse(a["safe_to_release"])
        j = self.c.jobs["NQ-838264920"]
        ref = self.c.observations[j["id"]]["observation"]
        with self.assertRaises(Invalid):
            blind._answer({"answer": "", "source": j["source"]}, j, ref)
        with self.assertRaises(Invalid):
            blind._answer(dict(answer="X", source="https://en.wikipedia.org"), j, ref)

    def test_a_held_out_metadata_lookup_detects_leaking_group_ids(self):
        rows = [
            dict(origin=f"{split}-{n}", split=split, feature=str(n), label=str(n))
            for n in range(4)
            for split in ("train", "test")
        ]
        report = blind.metadata_audit(rows)
        self.assertEqual((report["matched"], report["held_out"]), (4, 4))
        self.assertTrue(report["blocked"])
        for r in rows:
            if r["split"] == "test":
                r["feature"] = "unseen"
        changes = blind.metadata_audit(rows)
        self.assertEqual(changes["covered"], 0)
        rows[1]["origin"] = rows[0]["origin"]
        with self.assertRaises(Invalid):
            blind.metadata_audit(rows)

    def test_draft_approval_never_comes_from_an_empty_mailbox_claim(self):
        with self.assertRaises(ValueError):
            mail.verify_draft(b"", self.root / "missing", 1, 1)

    def test_reference_reports_are_bound_to_the_frozen_plan(self):
        out = self.root / "out"
        j = self.selected[0]
        ledger = run.Ledger(self.c, [j], out)
        ledger.record(j, dict(self.c.observations[j["id"]]["observation"], sent=1))
        report = ledger.finish()
        self.assertEqual(report["exit"], 1)
        self.assertEqual(run.recheck(self.c, out), report)
        altered = dict(report, exit=0)
        (out / "report.json").write_text(encode(altered))
        with self.assertRaises(Invalid):
            run.recheck(self.c, out)
        with self.assertRaises(FileExistsError):
            run.Ledger(self.c, [j], out)

    def test_missing_module_and_bad_decision_cannot_turn_green(self):
        out = self.root / "out"
        ledger = run.Ledger(self.c, self.selected, out)
        ledger.record(self.selected[0], None, FileNotFoundError("module"))
        self.assertEqual(ledger.finish()["exit"], 2)
        with self.assertRaises(Invalid):
            run.recheck(self.c, out)


class TimelineTests(unittest.TestCase):
    """Protocol examples are not signed and are not included as benchmark observations."""

    def events(self):
        rows = [
            dict(kind="begin", readonly=False),
            dict(kind="dispatch", operation="op", origin="fast", writes=True),
            dict(kind="effect", source="os", operation="op", state_sha256="a" * 64),
            dict(kind="visible", operation="op", frame_sha256="b" * 64),
            dict(kind="readback", source="application", state_sha256="c" * 64),
            dict(kind="finish", reason="completed"),
        ]
        return [
            dict(r, t_ns=i, index=i, window="A", ticket="example", revision=1) for i, r in enumerate(rows)
        ]

    def test_require_readback_and_real_observer(self):
        seq = self.events()
        self.assertEqual(integration.verify_timeline(seq, "example"), "c" * 64)
        for idx, patches in [
            (0, dict(readonly=True)),
            (1, dict(revision=0)),
            (2, dict(source="self")),
            (3, dict(frame_sha256=None)),
            (2, dict(window="B")),
            (4, dict(kind="finish")),
            (5, dict(reason="unknown")),
        ]:
            rows = copy.deepcopy(seq)
            rows[idx].update(patches)
            with self.subTest(patches=patches), self.assertRaises(Invalid):
                integration.verify_timeline(rows, "example")

    def test_no_receipts_no_certificate(self):
        c = Catalog()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            a = root / "subject.json"
            a.write_text(
                encode(
                    dict(
                        repository="starixs/StarDive",
                        commit="a" * 40,
                        version="1.2.3",
                        assets={"StarDive-macOS.dmg": "b" * 64},
                    )
                )
            )
            with patch.object(attestation, "read_key") as key:
                with self.assertRaises(ValueError):
                    attestation.sign(c, root, a, root / "absent", root / "attestation")
                key.assert_not_called()
                self.assertFalse((root / "attestation").exists())

    def test_untrusted_actor_cannot_substitute_for_a_device(self):
        c = Catalog()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            blind.prepare(c, c.select(["OD-017"]), root / "challenge")
            p = root / "observations"
            p.mkdir()
            write_lines(
                p / "measurements.jsonl",
                [{"seal": "x", "actor": "reference", "platform": k} for k in integration.PLATFORMS],
            )
            with self.assertRaises(Invalid):
                integration.check_candidate(c, root / "challenge", p, "L2")
