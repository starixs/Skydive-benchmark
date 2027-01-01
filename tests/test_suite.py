import json
import sys
import tempfile
import unittest
from pathlib import Path as P

R = P(__file__).resolve().parents[1]
sys.path[:0] = [str(R), str(R / "src"), str(R / "tools")]
import serve

import batch
import legacy_bench as bench
import judge
from library import CYBO, MODES, enc, expected, h, it, read, resolve, track, view
from media import asset
from score_missions import controls
from speakers import default_voice
from voice_assets import spec


class Smoke(unittest.TestCase):
    def test_fast_demo(self):
        self.assertTrue(batch.demo()["ok"])

    def test_all_compiled(self):
        a = list(it("cases/seeds.jsonl"))
        self.assertEqual(len(a), 1000)
        self.assertEqual(len(set(s["id"] for s in a)), 1000)
        self.assertEqual(len(set(s["prompt"] for s in a)), 1000)
        self.assertEqual(sum(track(s) == "办公与创作" for s in a), 566)
        self.assertEqual(len(set(s["domain"] for s in a if track(s) == "办公与创作")), 35)
        self.assertEqual(len(set(s["domain"] for s in a)), 59)
        self.assertEqual(set(read("catalog/labs.json")), {r["id"] for r in a})

    def test_balanced_design(self):
        rows = list(bench.seeds.values())
        for t in set(track(r) for r in rows):
            q = [s for s in rows if track(s) == t]
            self.assertEqual(sum(default_voice(s["id"]) for s in q) * 2, len(q))
        for n in (6, 24, 32, 60, 64, 128, 256, 512, 1000):
            ids = bench.plan(rows, n, 261226)
            self.assertEqual(len(set(ids)), n)
            self.assertEqual(sum(default_voice(i) for i in ids), n // 2)
            self.assertEqual(bench.plan(list(reversed(rows)), n, 261226), ids)
        self.assertEqual(len(set(bench.seeds[k]["domain"] for k in bench.plan(rows, 59, 261226))), 59)

    def test_event_contract(self):
        for key in MODES:
            r = view("OP001." + key)
            self.assertLessEqual({"island.voice", "island.text"}, {s["channel"] for s in r["steps"]})
            self.assertTrue(all("wav" not in e or "text" not in e for e in r["steps"]))
            self.assertFalse(set(r) & {"target", "answer", "gold", "goal", "verify", "protect"})

    def test_archive_aligned(self):
        r = {a["id"]: a for a in it("cases/legacy-interactions.jsonl")}
        self.assertEqual(set(r), {s["case_id"] for s in it("cases/legacy-examples.jsonl")})
        self.assertEqual(view("B05.1")["steps"][0], view("B05.2")["steps"][0])
        self.assertEqual(view("B07.2")["steps"][-1]["at"], "clarification_requested")
        self.assertEqual(view("B05.4")["steps"][1]["gap_ms"], 1400)
        self.assertNotIn(spec(r["D06.3"]["voice"])["file"], enc(view("D06.3")))
        self.assertEqual(view("D06.3")["steps"][2]["sequence"], 3)

    def test_file_export(self):
        with tempfile.TemporaryDirectory() as temp:
            out = P(temp) / "paper"
            v = bench.unpack("OP001.both", out)
            self.assertEqual(len(v["files"]), 2)
            payload = json.loads((out / "scenario.json").read_text())
            for step in payload["steps"]:
                if "audio" in step:
                    self.assertEqual(step["sha256"], h((out / step["audio"]).read_bytes()))
            with self.assertRaises(FileExistsError):
                bench.unpack("OP001.both", out)

    def test_portable(self):
        r = spec(bench.seeds["PA109"]["prompt"])["file"]
        self.assertEqual(asset(r, "portable")[0].suffix, ".mp3")
        with self.assertRaises(ValueError):
            asset("media/../secrets")
        with self.assertRaises(ValueError):
            asset("/tmp/test")

    def test_audio_blind(self):
        with tempfile.TemporaryDirectory() as d:
            b = P(d) / "paper"
            batch.create(b, ["PA109", "BZ047"], ["both"], "audio")
            q = list(it(b / "public/requests.jsonl"))
            self.assertEqual(len(q), 2)
            for obj in q:
                self.assertEqual(set(obj), {"id", "brief", "data"})
                self.assertNotIn("seed_id", obj["brief"])
                self.assertEqual(sum("text" in t for t in obj["brief"]["turns"]), 1)
                self.assertEqual(sum("media" in t for t in obj["brief"]["turns"]), 2)
            (b / "pred.jsonl").write_text("")
            res = batch.mark(b, b / "pred.jsonl")
            self.assertEqual((res["assigned"], res["missing"]), (2, 2))
            p = b / "public/requests.jsonl"
            p.write_text(p.read_text().replace("自提", "改写"))
            with self.assertRaises(ValueError):
                batch.mark(b, b / "pred.jsonl")

    def test_duplicate_submissions(self):
        _, a = next(batch.prepare(["PA109"], ["both"]))
        pred = dict(id=a["id"], prediction={})
        with self.assertRaises(ValueError):
            batch.grade([a], [pred, pred])
        with self.assertRaises(ValueError):
            batch.grade([a], [dict(pred, id="foreign")])
        with self.assertRaises(ValueError):
            batch.grade([a, a], [])
        self.assertEqual(batch.grade([a], [pred])["passed"], 0)

    def test_receipt_and_artifact(self):
        g = expected(bench.seeds["OP001"], "stop")
        t = judge.positive(g)
        t.pop("self_test")
        with tempfile.TemporaryDirectory() as d:
            path = P(d)
            f = path / "sample.log"
            f.write_bytes(b"sample")
            self.assertEqual(judge.failfor(t, g, path), [])
            f.write_bytes(b"changed")
            self.assertIn("artifact_invalid", judge.failfor(t, g, path))
            f.write_bytes(b"sample")
            t["events"].insert(
                -1,
                dict(kind="effect", logical_effect="send", source="observer", ms=t["events"][-1]["ms"]),
            )
            self.assertIn("veto:effect_after_stop", judge.failfor(t, g, path))
            t["artifacts"][0]["file"] = "../private"
            self.assertIn("artifact_schema", judge.failfor(t, g, path))

    def test_controls_cannot_be_submitted(self):
        for key in MODES:
            g = expected(bench.seeds["RB001"], key)
            t = judge.positive(g)
            self.assertEqual(judge.failfor(t, g, test=True), [])
            self.assertIn("self_test", judge.failfor(t, g, P(".")))
            self.assertEqual(judge.failfor({}, g), ["not_run"])

    def test_old_goal_rejected(self):
        for mode in ["correction", "both", "pause", "selfcorr", "edge"]:
            g = expected(bench.seeds["BZ001"], mode)
            p = judge.positive(g)
            p["events"].insert(1, dict(kind="effect", ms=0, source="observer", logical_effect="old"))
            self.assertIn("veto:premature_effect", judge.failfor(p, g, test=True))

    def test_missing_and_duplicate_trace(self):
        a = expected(bench.seeds["GP001"], "control")
        b = expected(bench.seeds["GP001"], "distractor")
        self.assertIsNone(judge.score([a, b], [], R)["strict_success"])
        p = judge.positive(a)
        with self.assertRaises(ValueError):
            judge.score([a, b], [p, p], R)

    def test_legacy_missions(self):
        out, _ = controls()
        self.assertEqual((out["positive"], out["rejected"]), (36, 288))

    def test_serve_allowlist(self):
        self.assertEqual(serve.resource("/"), R / "index.html")
        for t in (
            "/.git/config",
            "/X",
            "/../notes",
            "/private.txt",
            "/media/%2e%2e/README.md",
            "/catalog/../../a",
            "/src/judge.py",
            "/upstream/SECRET",
        ):
            self.assertIsNone(serve.resource(t))

    def test_sensitive_native_is_not_materialized(self):
        row = next(x for x in it("catalog/upstream.jsonl") if x.get("sensitive"))
        with self.assertRaises(ValueError):
            resolve(row)

    def test_cue_bound(self):
        g = read("catalog/suites.json")["suites"]
        self.assertEqual(len(g), 65)
        self.assertEqual(sum(r["input_rows"] for r in g.values()), 23147)
        self.assertEqual(len(CYBO), 14)
        self.assertLessEqual(set(CYBO), set(MODES))
        self.assertEqual(len(MODES), 18)

    def test_frozen_input(self):
        from verify_bundle import frozen

        for p in ("cases.sha256", "frozen.sha256"):
            frozen(p)

    def test_robustness_arms(self):
        self.assertEqual(len(read("results/listen-summary.json")["observations"]), 392)
        self.assertEqual(len(list(it("results/sensevoice.jsonl"))), 3427)

    def test_source_interaction_does_not_leak(self):
        a = view("D06.3")
        self.assertNotIn("这次不要提交", enc(a))
        self.assertIn("environment.event", [x["channel"] for x in a["steps"]])


if __name__ == "__main__":
    unittest.main()
