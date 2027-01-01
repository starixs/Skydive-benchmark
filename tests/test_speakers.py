"""A voice change must never swap goals, expose transcripts or hide a missing trial."""

import collections
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "tools")]
import batch
import voice_compare
from library import it, split
from speakers import KEYS, default_voice

import legacy_bench as bench


class VoiceInventory(unittest.TestCase):
    def test_script_roles(self):
        count = collections.Counter()
        for row in it("cases/episodes.jsonl"):
            for step in row["steps"]:
                if "wav" not in step:
                    continue
                voice = int("Yunxi" in step["wav"])
                self.assertEqual(
                    voice, default_voice(row["id"]) ^ int(step["channel"] == "environment.voice")
                )
                count[step["channel"], voice] += 1
        for n in (0, 1):
            self.assertEqual(count["island.voice", n], 11001)
            self.assertEqual(count["environment.voice", n], 500)

    def test_partitions_and_domains(self):
        for group in [split, lambda r: r["domain"]]:
            votes = collections.defaultdict(collections.Counter)
            for s in bench.seeds.values():
                votes[group(s)][default_voice(s["id"])] += 1
            for key, v in votes.items():
                self.assertLessEqual(abs(v[0] - v[1]), 1, key)

    def test_source_alias(self):
        votes = collections.defaultdict(collections.Counter)
        original = collections.Counter()
        for r in it("catalog/upstream.jsonl"):
            if r["suite"] == "os":
                original[default_voice(r["id"])] += 1
                self.assertEqual(default_voice(r["id"]), default_voice("os-" + r["native"]))
            if "input_sha256" in r:
                votes[r["suite"]][default_voice(r["id"])] += 1
        self.assertEqual(original, {0: 184, 1: 184})
        self.assertEqual(sum(votes.values(), collections.Counter()), {0: 11574, 1: 11573})
        for k, x in votes.items():
            self.assertLessEqual(abs(x[1] - x[0]), 1, k)

    def test_echo_and_environment(self):
        for k in KEYS:
            echo = [a["wav"] for a in bench.selected("D06.1", k)["steps"] if "wav" in a]
            self.assertEqual(len(echo), 2)
            self.assertEqual(*echo)
            public = bench.selected("D06.2", k)
            files = [a["wav"] for a in public["steps"] if "wav" in a]
            self.assertEqual(len(files), 3)
            self.assertEqual(["Yunxi" in f for f in files], [k == "yunxi", k != "yunxi", k != "yunxi"])

    def test_public_audio_speaker_swap(self):
        for seed in ["OP001", "BZ047", "PA109", "CD051", "RB015", "GP071"]:
            a, b = [bench.selected(seed + ".both", key) for key in KEYS]
            for x, y in zip(a["steps"], b["steps"]):
                if "wav" in x:
                    f, g = x.pop("wav"), y.pop("wav")
                    self.assertNotEqual(f, g)
                    self.assertEqual(Path(f).stem, Path(g).stem)
                self.assertEqual(x, y)

    def test_paired_report_unsubmitted_and_drift(self):
        with tempfile.TemporaryDirectory() as work:
            x, y = [Path(work) / s for s in KEYS]
            for i, d in enumerate((x, y)):
                batch.create(d, ["PA109", "BZ047"], ["both"], "audio", speaker=KEYS[i])
                (d / "predictions.jsonl").write_text("")
            report = voice_compare.compare(x, y)
            self.assertEqual(report["counts"]["unpaired"], 2)
            self.assertIsNone(report["paired_difference_x_minus_y"])
            self.assertEqual(report["complete_pairs"], 0)
            with self.assertRaises(ValueError):
                voice_compare.compare(x, x)
            p = y / "public/requests.jsonl"
            row = list(it(p))
            row[0]["brief"]["turns"][0]["text"] = "内容被改写"
            p.write_text("".join(json.dumps(r) + "\n" for r in row))
            with self.assertRaises(ValueError):
                voice_compare.compare(x, y)

    def test_separate_goals_not_paired(self):
        with tempfile.TemporaryDirectory() as work:
            x, y = [Path(work) / s for s in KEYS]
            for d, key, seed in zip((x, y), KEYS, ("PA109", "BZ047")):
                batch.create(d, [seed], ["initial"], "audio", speaker=key)
                (d / "predictions.jsonl").write_text("")
            with self.assertRaises(ValueError):
                voice_compare.compare(x, y)


if __name__ == "__main__":
    unittest.main()
