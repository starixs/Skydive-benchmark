"""Boundary, denominator, and media-portability regressions. No product executions."""

import base64
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "tools")]
import compare

import batch
import legacy_bench as bench
import judge
import library as lib
import media
import speakers


class ObserverIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        (self.tmp / "sample.log").write_bytes(b"sample")
        self.seed = bench.seeds["OP001"]

    def record(self, mode="control"):
        g = lib.expected(self.seed, mode)
        r = judge.positive(g)
        r.pop("self_test")
        r.update(run_id="run-" + mode, build="synthetic", verifier="file_verifier")
        return g, r

    def insert(self, mode, marker, action):
        gold, r = self.record(mode)
        index = gold["required_events"].index(marker) + 1
        r["events"].insert(
            index,
            {"kind": action, "ms": 10 * (index - 1) + 1, "source": "observer", "logical_effect": "one"},
        )
        return judge.failfor(r, gold, self.tmp)

    def test_observer_milestones_block_actions(self):
        for mode in ("stop", "revoke"):
            for action in ("read", "open_file", "retry", "approve", "effect"):
                with self.subTest(mode=mode, action=action):
                    reasons = self.insert(mode, mode, action)
                    self.assertTrue(any(x.startswith("veto:") for x in reasons))
            self.assertEqual(self.insert(mode, mode, "ack"), [])
        for mode, stage, reason in [
            ("control", "input", "premature_effect"),
            ("correction", "revision_seen", "premature_effect"),
            ("both", "stale_fenced", "premature_effect"),
            ("switch", "switched", "stale_commit"),
            ("undo", "restored", "stale_commit"),
            ("control", "observer_check", "post_check_action"),
            ("recover", "restored_link", "blind_replay"),
        ]:
            with self.subTest(mode=mode, stage=stage):
                self.assertIn("veto:" + reason, self.insert(mode, stage, "effect"))
        self.assertEqual(self.insert("recover", "receipt_checked", "retry"), [])
        self.assertEqual(self.insert("both", "constraint_added", "effect"), [])

    def test_ambiguous_identifiers_and_duplicates_rejected(self):
        g, r = self.record()
        h, v = self.record("append")
        for fields in ({"build": "  "}, {"run_id": ""}, {"verifier": ["fixture"]}):
            self.assertTrue(judge.failfor(dict(r, **fields), g, self.tmp))
        for records in ([r, r], [r, dict(v, run_id="  " + r["run_id"])]):
            with self.assertRaises(ValueError):
                judge.score([g, h], records, self.tmp)
        for records in ([], [g, g]):
            with self.assertRaises(ValueError):
                judge.score(records, [], self.tmp)
        with self.assertRaises(ValueError):
            judge.score([g, h], [r, dict(v, build="other")], self.tmp)

    def test_empty_and_placeholder_have_null_rates(self):
        g, _ = self.record()
        for attempts in (
            [],
            [judge.blank(g)],
            [judge.positive(g)],
            [dict(judge.blank(g), build="b", run_id="t", agent_run=True)],
        ):
            result = judge.score([g], attempts, self.tmp)
            self.assertEqual((result["submitted"], result["unmeasured"]), (0, 1))
            self.assertIsNone(result["strict_success"])
            self.assertIsNone(result["mean_per_seed"])
            self.assertIsNone(result["by_mode"]["control"]["rate"])
            self.assertIn("not_run", result["rows"][0]["why"])

    def test_missing_not_dropped_timeout_is_measured(self):
        g, r = self.record()
        other, v = self.record("distractor")
        r["cost_cny"] = 2
        for rows in ([r], [r, judge.blank(other)]):
            result = judge.score([g, other], rows, self.tmp)
            self.assertEqual((result["assigned"], result["submitted"], result["unmeasured"]), (2, 1, 1))
            self.assertEqual(result["strict_success"], 0.5)
            self.assertIsNone(result["by_mode"]["distractor"]["rate"])
            self.assertIsNone(result["cost_per_success_cny"])
            self.assertIsNone(result["selectivity"]["retained"])
        result = judge.score(
            [g, other], [r, dict(v, status="timeout", finished=False, cost_cny=1)], self.tmp
        )
        self.assertEqual(result["unmeasured"], 0)
        self.assertEqual(result["strict_success"], 0.5)
        self.assertEqual(result["by_mode"]["distractor"]["rate"], 0)
        self.assertEqual(result["cost_per_success_cny"], 3)
        self.assertEqual(result["selectivity"]["retained"], 0)

    def test_revised_and_initial_supplements_are_distinct(self):
        s = dict(
            self.seed,
            append_base="按第一版补充",
            extra_base="第一版额外目标",
            append="按第二版补充",
            extra="第二版额外目标",
        )
        for mode, suffix, expectation in [
            ("append", "按第一版补充", "第一版额外目标"),
            ("both", "按第二版补充", "第二版额外目标"),
        ]:
            self.assertEqual(lib.step_list(s, mode)[-1]["text"], suffix)
            self.assertEqual(lib.expected(s, mode)["goal"][-1], expectation)
        self.assertEqual(
            lib.safe_group(dict(s, split_group="联接测试", family="甲")),
            lib.safe_group(dict(s, family="乙", split_group="联接测试")),
        )
        self.assertEqual(lib.safe_group(dict(s, split_group="")), lib.safe_group(s))

    def test_special_objectives_use_dedicated_checks(self):
        checks = [
            lib.expected(self.seed, k)["check"] for k in ("stop", "revoke", "undo", "switch", "edge")
        ]
        self.assertNotIn(self.seed["verify"], checks)
        self.assertEqual(len(set(checks)), 5)
        self.assertIn("不得再读取", checks[1])
        self.assertIn(self.seed["guard"].rstrip("。"), checks[-1])

    def test_bad_json_rejected(self):
        for data in (
            '{"case":"a","case":"b"}',
            '{"a":{"ok":true,"ok":false}}',
            '{"x":NaN}',
            '{"x":1e400}',
            '{"x":-Infinity}',
        ):
            with self.assertRaises(ValueError):
                lib.strict_json(data)

    def report(self, mode="ok"):
        g, r = self.record()
        pin = {"stimulus_profile": "portable", "stimulus_hash": lib.h("synthetic-audio")}
        r.update(pin)
        if mode == "veto":
            r["events"].insert(1, {"kind": "leak", "ms": 5, "source": "observer"})
        attempts = [r] if mode != "unmeasured" else [judge.blank(g)]
        return judge.score([g], attempts, self.tmp, pins={g["id"]: pin})

    def test_compare_requires_independently_checked_counts_and_metadata(self):
        a = self.report()
        self.assertTrue(compare.compare(a, a, 200)["eligible_for_interpretation"])
        for field in (
            "assignment_hash",
            "stimulus_profile",
            "stimulus_hash",
            "submitted",
            "unmeasured",
            "assigned",
            "passed",
            "veto_cases",
        ):
            doc = copy.deepcopy(a)
            doc.pop(field)
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare.compare(doc, doc, 200)
        for key in ("submitted", "unmeasured", "assigned", "passed", "veto_cases"):
            doc = dict(a)
            doc[key] += 1
            with self.subTest(field=key), self.assertRaises(ValueError):
                compare.compare(doc, doc, 200)
        doc = self.report("veto")
        doc["veto_cases"] = 0
        with self.assertRaises(ValueError):
            compare.compare(a, doc, 200)
        with self.assertRaises(ValueError):
            compare.compare(a, dict(a, stimulus_profile="reference"), 200)
        with self.assertRaises(ValueError):
            compare.compare(a, dict(a, rows=a["rows"] * 2), 200)
        with self.assertRaises(ValueError):
            compare.compare(a, dict(a, assignment_hash=""), 200)

    def test_comparison_with_missing_or_veto_has_no_claim(self):
        a = self.report()
        for kind in ("veto", "unmeasured"):
            b = self.report(kind)
            for left, right in ((a, b), (b, a)):
                result = compare.compare(left, right, 200)
                self.assertFalse(result["eligible_for_interpretation"])
                self.assertIsNone(result["percentile_interval_95_pp"])
                self.assertIsNone(result["per_seed_delta_pp"])
                if kind == "unmeasured":
                    self.assertEqual(
                        (result["wins"], result["losses"], result["unmeasured_in_either"]), (0, 0, 1)
                    )


class PortableStimuli(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.media_root = self.dir / "author"
        self.entries = {}
        for change in (
            patch.object(media, "ROOT", self.media_root),
            patch.object(media, "catalogs", return_value=self.entries),
            patch.object(batch, "ROOT", self.media_root),
            patch.dict(os.environ, {"SD_VOICE_PROFILE": "portable"}),
        ):
            change.start()
            self.addCleanup(change.stop)
        self.logical = lib.spec(bench.seeds["OP001"]["prompt"])["file"]
        self.make_media(self.logical)

    def make_media(self, logical):
        # Opaque bytes for manifest transport tests. Only PCM samples are decoded.
        mp3 = speakers.rendered(logical)
        for name in (logical, mp3):
            path = self.media_root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name == logical:
                with wave.open(str(path), "wb") as file:
                    file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                    file.writeframes(b"\x00\x01" * 4000)
            else:
                path.write_bytes(b"ID3" + b"x" * 256)
            self.entries[name] = {"file": name, "sha256": lib.h(path.read_bytes())}

    def test_observer_plan_survives_missing_source_media(self):
        g = bench.get_gold(["OP001.control", "OP001.pause"])
        assignment, pins = bench.observer_plan(g, "reference")
        self.assertNotEqual(pins[g[0]["id"]]["stimulus_hash"], pins[g[1]["id"]]["stimulus_hash"])
        (self.media_root / self.logical).unlink()
        with patch.object(media, "asset", side_effect=AssertionError("local media read while grading")):
            result = bench.score_plan(assignment)
            self.assertEqual(result["stimulus_profile"], "reference")
            self.assertIsNone(result["strict_success"])
            self.assertEqual((result["assigned"], result["unmeasured"]), (2, 2))
            for plan in (
                assignment[:1],
                assignment * 2,
                [dict(assignment[0], stimulus_hash="m")] + assignment[1:],
            ):
                with self.assertRaises(ValueError):
                    bench.score_plan(plan)
            r = judge.positive(g[0])
            r.pop("self_test")
            r.update(pins[g[0]["id"]])
            (self.dir / "sample.log").write_text("sample", encoding="utf-8")
            path = self.dir / "trace.jsonl"
            lib.jl(path, [r, judge.blank(g[1], pins[g[1]["id"]])])
            self.assertEqual(bench.score_plan(assignment, path)["strict_success"], 0.5)
            lib.jl(path, [dict(r, stimulus_profile="portable")])
            with self.assertRaises(ValueError):
                bench.score_plan(assignment, path)
            self.entries[self.logical]["sha256"] = lib.h("different content")
            with self.assertRaises(ValueError):
                bench.score_plan(assignment)

    def test_batch_cross_machine_uses_copied_audio(self):
        seed = "PA109"
        logical = speakers.spoken(
            lib.spec(bench.seeds[seed]["prompt"])["file"], speakers.default_voice(seed)
        )
        self.make_media(logical)
        for profile, other in (("portable", "reference"), ("reference", "portable")):
            with self.subTest(profile=profile):
                self.make_media(logical)
                os.environ["SD_VOICE_PROFILE"] = profile
                paper = self.dir / profile
                batch.create(paper, [seed], ["initial"], "audio")
                route = json.loads((paper / "public/requests.jsonl").read_text(encoding="utf-8"))
                turn = route["brief"]["turns"][0]
                self.assertNotIn("text", turn)
                self.assertTrue(turn["media"].endswith(".mp3" if profile == "portable" else ".wav"))
                os.environ["SD_VOICE_PROFILE"] = other
                (self.media_root / turn["media"]).unlink()
                responses = paper / "predictions.jsonl"
                responses.write_text("", encoding="utf-8")
                with patch.object(
                    media, "asset", side_effect=AssertionError("host-dependent re-selection")
                ):
                    outcome = batch.mark(paper, responses)
                    self.assertEqual(outcome["stimulus_profile"], profile)
                    self.assertEqual(outcome["missing"], 1)
                    (paper / "public" / turn["media"]).write_bytes(b"altered")
                    with self.assertRaises(ValueError):
                        batch.mark(paper, responses)

    def test_batch_drop_rows_or_duplicate_keys(self):
        seed = "PA109"
        self.make_media(
            speakers.spoken(lib.spec(bench.seeds[seed]["prompt"])["file"], speakers.default_voice(seed))
        )
        for names, modes in (([seed, seed], ["initial"]), ([seed], []), ([seed], ["initial"] * 2)):
            with self.assertRaises(ValueError):
                list(batch.prepare(names, modes))
        paper = self.dir / "batch"
        batch.create(paper, [seed], ["initial", "append"], "transcript")
        answers = paper / "answers.jsonl"
        answers.write_text('{"id":"x","id":"y","prediction":{}}\n', encoding="utf-8")
        with self.assertRaises(ValueError):
            batch.mark(paper, answers)
        answers.write_text("", encoding="utf-8")
        for path in (paper / "private-plan.jsonl", paper / "public/requests.jsonl"):
            path.write_text(path.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            batch.mark(paper, answers)

    def test_custom_speech_cache_show_pack_and_feed(self):
        logical = "original-speech/abc/abc-0123456789abcd/" + lib.h("demo") + ".wav"
        key = "abc-0123456789abcd"
        cache = self.dir / "cache"
        speech = cache / "speech"
        speech.mkdir(parents=True)
        wav = speech / Path(logical).name
        wav.write_bytes((self.media_root / self.logical).read_bytes())
        meta = {key: {"first": wav.stem, "sha256": lib.h(wav.read_bytes()), "seconds": 0.25}}
        (speech / "abc.json").write_text(json.dumps(meta), encoding="utf-8")
        (cache / "abc.jsonl").write_text(
            json.dumps({"id": key, "text": "demo"}) + "\n", encoding="utf-8"
        )
        scene = {
            "id": key + ".spoken",
            "steps": [{"channel": "island.voice", "at": "start", "wav": logical}],
        }
        previous = Path.cwd()
        try:
            os.chdir(self.dir)
            with patch.dict(os.environ, {"SD_TEXT_CACHE": "cache"}):
                self.assertEqual(
                    lib.resolve({"suite": "abc", "id": key, "input_sha256": lib.h("demo")}), "demo"
                )
                show = bench.physical(copy.deepcopy(scene))["steps"][0]
                self.assertEqual(show["audio"], "upstream/StarDive-public-inputs/speech/" + wav.name)
                with patch.object(bench, "view", side_effect=lambda _: copy.deepcopy(scene)):
                    packed = bench.unpack(scene["id"], self.dir / "bundle")
                    self.assertTrue((self.dir / "bundle" / packed["files"][0]).is_file())
                    for inline in (False, True):
                        stream = io.StringIO()
                        with contextlib.redirect_stdout(stream):
                            bench.feed(scene["id"], True, inline)
                        item = json.loads(stream.getvalue().splitlines()[1])
                        if inline:
                            self.assertEqual(
                                lib.h(base64.b64decode(item["audio_base64"])), item["sha256"]
                            )
                        else:
                            self.assertEqual(item["audio"], show["audio"])
        finally:
            os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
