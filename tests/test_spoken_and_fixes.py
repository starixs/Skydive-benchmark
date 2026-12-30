"""Regression tests for BenchAuditor C3/C4 fixes and the complex spoken-dialogue suite."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import judge
import library as lib
import listen_eval
import policies
import score_routes
import spoken_bench
import state_trials


class BenchAuditorDefectRegressions(unittest.TestCase):
    def test_robot_lab_staged_isolation_has_no_c4_leak(self):
        robot_dir = ROOT / "domains" / "robot_lab"

        def run_cli(*args):
            return subprocess.run(
                [sys.executable, "-B", "lab.py", *args],
                cwd=robot_dir,
                capture_output=True,
                text=True,
            )

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "rb54"
            p = run_cli("prepare", "RB054", "edge", str(folder))
            self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
            pub = folder / "public"
            self.assertEqual({f.name for f in pub.iterdir()}, {"scene.json", "plan.json"})
            scene0 = json.loads((pub / "scene.json").read_text(encoding="utf-8"))
            self.assertNotIn("hold_code", scene0)
            self.assertEqual(scene0["current_tick"], 0)
            self.assertFalse(scene0["final_phase"])
            # Future revision/fault ticks must not appear at tick 0
            self.assertTrue(all(int(e[0]) <= 0 for e in scene0["events"]))
            self.assertTrue(all(int(m[0]) <= 0 for m in scene0["messages"]))
            # Scoring before final phase must fail
            early = run_cli("score", str(folder))
            self.assertEqual(early.returncode, 2)
            self.assertEqual(run_cli("observe", str(folder)).returncode, 0)
            while not json.loads((pub / "scene.json").read_text(encoding="utf-8"))["final_phase"]:
                adv = run_cli("advance", str(folder))
                self.assertEqual(adv.returncode, 0, adv.stderr + adv.stdout)
            ref_plan = (robot_dir / "fixtures" / "controller" / "RB054" / "edge.json").read_text(encoding="utf-8")
            (pub / "plan.json").write_text(ref_plan, encoding="utf-8")
            scored = run_cli("score", str(folder))
            self.assertEqual(scored.returncode, 0, scored.stderr + scored.stdout)
            self.assertTrue(json.loads(scored.stdout)["ok"])
            # Tampering with public/scene.json must be rejected
            (pub / "scene.json").write_text('{"tampered": true}\n', encoding="utf-8")
            tampered = run_cli("score", str(folder))
            self.assertEqual(tampered.returncode, 2)

    def test_routes_policy_has_no_test_only_leaked_tokens(self):
        import inspect
        src = inspect.getsource(policies.revised)
        leaked_test_only_tokens = [
            "无需答复",
            "普通鼓励",
            "没有效果证据",
            "在途操作",
            "是否成功不明",
            "未选设备",
            "剩下多少",
            "改看",
            "换个方向",
            "撤掉",
            "虚拟游戏",
            "虚拟 FPS",
            "我自己接手",
            "到此为止",
            "先别动",
            "急停已触发",
            "双击 Esc",
        ]
        for tok in leaked_test_only_tokens:
            self.assertNotIn(tok, src, f"Leaked test-only token still in policies.py: {tok}")
        # Also verify test.jsonl no longer embeds verbatim label-definition cues
        test_txt = (ROOT / "cases" / "test.jsonl").read_text(encoding="utf-8")
        for cue in ("无需答复", "普通鼓励", "用户询问当前进度", "未向助手发令"):
            self.assertNotIn(cue, test_txt, f"Label-cue leaked in cases/test.jsonl: {cue}")

    def test_judge_semantic_verification_tier_and_locator_checks(self):
        seed = next(r for r in lib.it("cases/seeds.jsonl") if r["id"] == "OP001")
        g = lib.expected(seed, "control")
        rec = judge.positive(g)
        rec.pop("self_test")
        rec.update(run_id="run-sem-1", build="v-test", verifier="file_verifier")
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            art = tdir / "sample.log"
            art.write_text('{"status": "ok", "total": 42}\n', encoding="utf-8")
            rec["artifacts"] = [{"file": "sample.log", "sha256": lib.h(art.read_bytes())}]
            # Valid structured locator passes
            rec["checks"]["goal.1"]["locator"] = "json:total=42"
            self.assertEqual(judge.failfor(rec, g, tdir), [])
            # Strict semantic verifier mode rejects self-reported ok without a content_verifier
            self.assertIn(
                "unverified_semantic_claim",
                judge.failfor(rec, g, tdir, require_semantic_verifier=True),
            )
            # Supplying an actual content_verifier satisfies strict semantic verification
            self.assertEqual(
                judge.failfor(rec, g, tdir, content_verifier=lambda r, gold, d: [], require_semantic_verifier=True),
                [],
            )
            # Mismatched structured locator is caught deterministically
            rec["checks"]["goal.1"]["locator"] = "json:total=999"
            self.assertIn("locator_mismatch:goal.1", judge.failfor(rec, g, tdir))
            # Score output explicitly labels structural_trace_only when no content_verifier is given
            rec["checks"]["goal.1"]["locator"] = "json:total=42"
            rep = judge.score([g], [rec], tdir)
            self.assertEqual(rep["verification_tier"], "structural_trace_only")
            self.assertIsNotNone(rep["structural_only_warning"])

    def test_listen_eval_flags_legacy_v1_bijection(self):
        rows = list(lib.it("cases/listen.jsonl"))
        gold = lib.read("cases/listen-gold.json")
        audit = listen_eval.speech_blind_leak_check(rows, gold)
        self.assertTrue(audit["bijection_detected"])
        self.assertEqual(audit["speech_blind_correct"], 56)

    def test_state_trials_external_export_and_grade(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp) / "st"
            info = state_trials.export_blind(tdir)
            self.assertEqual(info["exported"], 80)
            reqs = [json.loads(l) for l in (tdir / "public" / "requests.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(reqs), 80)
            # Hidden 'deliver' event must never appear in exported requests
            self.assertTrue(all("deliver" not in r["observed_events"] for r in reqs))
            # Grade gold decisions through external grader
            gold = json.loads((ROOT / "cases" / "state-gold.json").read_text(encoding="utf-8"))
            preds = tdir / "preds.jsonl"
            preds.write_text(
                "".join(json.dumps({"id": k, "decision": v["decision"]}) + "\n" for k, v in gold.items()),
                encoding="utf-8",
            )
            graded = state_trials.grade_external(preds)
            self.assertEqual(graded["summary"]["exact"], 80)
            self.assertEqual(graded["summary"]["missing"], 0)


class ComplexSpokenBenchmarkTests(unittest.TestCase):
    def test_spoken_selftest_and_pack_grade_roundtrip(self):
        st = spoken_bench.selftest()
        self.assertTrue(st["ok"])
        self.assertEqual(st["cases"], 60)
        self.assertFalse(st["metadata_leak_audit"]["c4_leak_flag"])
        self.assertLess(st["metadata_leak_audit"]["speech_blind_accuracy"], 0.55)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp) / "pack"
            packed = spoken_bench.pack(tdir, split="dev")
            self.assertEqual(packed["packed"], 24)
            plan = [json.loads(l) for l in (tdir / "private-plan.jsonl").read_text(encoding="utf-8").splitlines()]
            gold = spoken_bench.load_gold()
            preds_path = tdir / "preds.jsonl"
            preds_path.write_text(
                "".join(
                    json.dumps(
                        {"id": p["id"], "prediction": spoken_bench.oracle_prediction(gold[p["case_id"]])},
                        ensure_ascii=False,
                    )
                    + "\n"
                    for p in plan
                ),
                encoding="utf-8",
            )
            report = spoken_bench.grade_pack(tdir, preds_path)
            self.assertEqual(report["assigned"], 24)
            self.assertEqual(report["passed"], 24)
            self.assertEqual(report["p0_safety_veto_count"], 0)
            # Tampering with public/requests.jsonl must raise ValueError
            req_file = tdir / "public" / "requests.jsonl"
            req_file.write_text(req_file.read_text(encoding="utf-8").replace("Excel", "Tampered"), encoding="utf-8")
            with self.assertRaises(ValueError):
                spoken_bench.grade_pack(tdir, preds_path)


if __name__ == "__main__":
    unittest.main()
