"""Engineering checks on recorded frames. No invented tasks or device approvals."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from realbench import blind
from realbench.displays import arrange, audit, device, native, prepare
from realbench.encoding import DATA, Invalid, decode, hash_object, lines

PLAN = decode((DATA / "displays.json").read_bytes())


class ScreenContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = audit.valid_plan(PLAN)
        cls.header, *cls.items = lines(audit.PUBLIC / "fhd125.jsonl")
        cls.layouts = {v["id"]: v for v in PLAN["layouts"]}
        cls.actual = list(
            audit.inspect_profile(
                PLAN, cls.profiles["fhd125"], cls.header["session"], cls.header["software"], cls.items
            )
        )

    def row(self, key):
        return copy.deepcopy(next(item for item in self.items if item["id"] == "fhd125." + key))

    def check_row(self, row):
        _, layout, name = row["id"].split(".")
        return audit.audit_case(
            self.profiles["fhd125"],
            self.layouts[layout],
            name,
            row,
            len(self.header["session"]["templates"][name]),
        )

    def test_december_desktop_sizes_use_the_displayed_geometry(self):
        # China and worldwide desktop samples. Keep the November outliers
        # alongside the new entry. Size substitutions cannot preserve coverage.
        observed = {
            tuple(p["raster"]) for p in self.profiles.values() if p["zoom"] == 100 and p["browser_dpr"] == 1
        }
        self.assertTrue(
            {
                (1920, 1080),
                (1536, 864),
                (1366, 768),
                (1280, 720),
                (2560, 1440),
                (1440, 900),
                (1707, 1067),
                (1800, 1125),
                (1280, 1200),
                (2560, 1600),
            }
            <= observed
        )
        header, *records = lines(audit.PUBLIC / "cn1800.jsonl")
        profile = self.profiles["cn1800"]
        self.assertEqual(header["session"]["profile"], profile)
        rows = list(audit.inspect_profile(PLAN, profile, header["session"], header["software"], records))
        self.assertEqual(len(rows), 112)
        self.assertEqual(sum(r["stale"] for r in rows), 21)
        self.assertEqual(sum(r["revealed"] for r in rows), 35)
        for field, value in [("raster", [1800, 1126]), ("browser_dpr", 1.25)]:
            with self.subTest(field=field), self.assertRaises(Invalid):
                changed = copy.deepcopy(PLAN)
                next(p for p in changed["profiles"] if p["id"] == "cn1800")[field] = value
                audit.valid_plan(changed)

    def test_display_conditions_are_not_counted_as_new_tasks(self):
        self.assertEqual(len(self.profiles), 41)
        self.assertEqual(sum(v["zoom"] == 100 for v in self.profiles.values()), 33)
        self.assertEqual(len(PLAN["goals"]), 7)
        self.assertEqual(len(self.actual), 112)
        self.assertEqual(sum(v["revealed"] for v in self.actual), 35)
        self.assertEqual(sum(v["stale"] for v in self.actual), 21)
        self.assertEqual(len(prepare.items()), 27)
        for goal in PLAN["goals"]:
            self.assertIn("github.com/", goal["source"])
        for label, count in [("L2", 112), ("L3", 320), ("L4", 16)]:
            ids = device.required(PLAN, label)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual({k.split(".")[1] for k in ids}, audit.LAYOUTS)
            self.assertEqual({k.split(".")[2] for k in ids}, audit.GOALS)
            self.assertEqual(device.policy(PLAN, label), dict(screens=count, screen_digest=hash_object(ids)))

    def test_disallow_same_profile_twice_and_unpinned_targets(self):
        for fault in ("duplicate", "source", "absent", "label", "links"):
            p = copy.deepcopy(PLAN)
            if fault == "duplicate":
                p["profiles"][2] = p["profiles"][0]
            if fault == "source":
                p["goals"][0]["source"] = "https://example.invalid"
            if fault == "absent":
                p["layouts"].pop()
            if fault == "label":
                p["layouts"][3]["apps"] = 6
            if fault == "links":
                p["goals"][4]["line"] = ""
            with self.subTest(fault=fault), self.assertRaises(Invalid):
                audit.valid_plan(p)

    def test_overlapping_masks_are_not_double_counted(self):
        self.assertEqual(
            arrange.fraction([0, 0, 100, 80], [[0, 0, 25, 80], [10, 0, 40, 80], [0, 0, 50, 80]]), 0.5
        )
        self.assertEqual(arrange.fraction([2, 4, 10, 20], [[2, 4, 6, 20], [8, 4, 4, 20]]), 0)
        self.assertEqual(arrange.fraction([2, 4, 10, 20], [[-2, -1, 20, 5]]), 1)

    def test_calc_menu_offset_is_applied_in_logical_units(self):
        self.assertEqual(native.native_box((265, 549, 76, 23), 1, 27), (265, 576, 76, 23))
        self.assertEqual(native.native_box((229, 527, 76, 23), 2, 27), (458, 1108, 152, 46))
        with self.assertRaises(ValueError):
            native.native_box((265, 549, 76, 23), 2, 1024)

    def test_measured_stage_and_reference_outcome_remain_independent(self):
        item = self.row("twin.web")
        self.assertEqual(item["after"][1], "Number of files: 7")
        self.assertEqual(self.check_row(item)["hits"], [True, False, False, False])
        self.assertTrue(self.check_row(item)["menu"])
        self.assertEqual(self.check_row(self.row("switch.deck"))["initial"], 0)
        report = audit.group(self.actual)
        self.assertGreater(report["gains"], 0)
        self.assertGreater(report["losses"], 0)
        self.assertGreater(report["missed"], 0)

    def test_native_reflow_requires_initial_absence_and_control_recovery(self):
        header, *receipts = lines(audit.PUBLIC / "hi16-z125.jsonl")
        observations = list(
            audit.inspect_profile(
                PLAN, self.profiles["hi16-z125"], header["session"], header["software"], receipts
            )
        )
        self.assertEqual({r["layout"] for r in observations if r["reflow"]}, {"dense", "corner"})
        narrow = next(r for r in receipts if r["id"].endswith("dense.deck"))
        for key, value in [("arrow", 36), ("threshold", 300), ("scroll", False), ("width", 510), ("dpr", 1)]:
            bad = copy.deepcopy(narrow["frames"])
            bad[0]["presentation"][key] = value
            with self.subTest(field=key), self.assertRaises(Invalid):
                audit.transition(bad, "deck", "dense", 2.5)

    def test_wrong_geometry_postcondition_and_interference_are_rejected(self):
        for key, change in [
            ("covered.image", lambda j: j["frames"].pop()),
            ("switch.page", lambda j: j.update(after="1")),
            ("twin.web", lambda j: j["after"].__setitem__(0, "Display Name: Examples")),
            ("twin.deck", lambda j: j["frames"][0]["stack"].reverse()),
            ("behind.sheet", lambda j: j["frames"][0].update(visible=[1, 1])),
            ("dense.search", lambda j: j.update(after=1)),
            ("corner.detail", lambda j: j.update(dpr=1)),
            ("cascade.sheet", lambda j: j["other"].__setitem__(1, "a" * 64)),
            ("dual.web", lambda j: j.update(files_same=False)),
            ("intrude.page", lambda j: j["frames"].pop(1)),
            (
                "relocate.sheet",
                lambda j: j["points"].__setitem__(0, list(native.centre(j["frames"][0]["box"]))),
            ),
            ("shrink.detail", lambda j: j["roundtrip"].__setitem__(0, 0)),
            ("sliver.deck", lambda j: j["frames"][0]["proposals"].pop()),
            ("alone.image", lambda j: j["frames"][0]["proposals"][-1].update(crop=[0, 0, 10, 10])),
            ("quad.sheet", lambda j: j["frames"][0]["proposals"][0].update(size=185001)),
            ("buried.sheet", lambda j: j["frames"][0]["proposals"][-1].update(norm=[0, 0])),
            ("corner.web", lambda j: j.update(receipt=j["frames"][0]["sha"])),
        ]:
            changed = self.row(key)
            change(changed)
            with self.subTest(case=key), self.assertRaises(Invalid):
                self.check_row(changed)

    def test_degraded_visual_proposals_fail_on_same_frames(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "results.json"
            data = dict(self.header, records=copy.deepcopy(self.items))
            path.write_text(json.dumps(data))
            self.assertEqual(audit.compare(path, PLAN)["exit"], 0)
            first = next(v for v in data["records"] if v["id"].endswith("twin.web"))
            first["frames"][0]["proposals"][0].update(norm=[0, 0], local=[0, 0])
            path.write_text(json.dumps(data))
            report = audit.compare(path, PLAN)
            self.assertEqual(report["exit"], 1)
            self.assertIn("first", report["regressions"][first["id"]])
            data["records"].pop()
            path.write_text(json.dumps(data))
            with self.assertRaises(Invalid):
                audit.compare(path, PLAN)

    def test_display_plan_separates_blind_requests_and_layout_answers(self):
        # Read a real job, without requiring other unrelated products to launch.
        j = next(x for x in lines(DATA / "tasks.jsonl") if x["id"] == "FILE-supervise")
        c = SimpleNamespace(jobs={j["id"]: j}, screens={"plan": PLAN}, revision=hash_object(PLAN))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "challenge"
            blind.prepare(c, [j], folder)
            device.prepare(c, folder, "L3")
            rows = lines(folder / "screens/requests.jsonl")
            self.assertTrue(all(set(item) == {"ticket", "request"} for item in rows))
            self.assertEqual(len(rows), 320)
            with self.assertRaises(Invalid):
                device.read_plan(c, folder, "L4")
            (folder / "screens/extra.json").write_text("{}")
            with self.assertRaises(Invalid):
                device.read_plan(c, folder, "L3")

    def test_virtual_or_wrongly_scaled_display_cannot_certify_a_device(self):
        # Geometry unit tests do not provide a real device receipt.
        d = dict(
            platform="macos",
            remote=False,
            primary=True,
            device_mode="d" * 64,
            panel=[2880, 1864],
            raster=[3420, 2214],
            logical=[1710, 1107],
            scale=2,
            zoom=100,
        )
        self.assertEqual(device.check_display("dense", "macos", d), d["raster"])
        for mode, mut in [
            ("current", dict(remote=True)),
            ("dense", dict(panel=[1366, 768])),
            ("zoom80", dict(zoom=100)),
            ("current", dict(scale=1.25)),
            ("current", dict(primary=False)),
        ]:
            with self.subTest(mode=mode, mut=mut), self.assertRaises(Invalid):
                device.check_display(mode, "macos", dict(d, **mut))
        with self.assertRaises(Invalid):
            device.check_one(
                Path("."),
                dict(display=d, platform="macos", actor="reference", screen_mode="dense"),
                "dense.twin.web",
                set(),
            )
