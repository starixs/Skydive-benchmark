import base64
import struct
import sys
import unittest
from pathlib import Path as P

sys.path.insert(0, str(P(__file__).resolve().parents[1] / "tools"))
import duplex_stream as ds
from library import view


class StreamTests(unittest.TestCase):
    def test_integer_mix_exact(self):
        import random
        import struct

        rng = random.Random(406)
        for n in (0, 1, 2, 3):
            pieces = []
            for k in range(n):
                data = [-32768, 32767, -1, 0, 1, 32000, -32000] + [
                    rng.randint(-32768, 32767) for _ in range(600)
                ]
                pieces.append((k * 3, struct.pack("<" + "h" * len(data), *data), [1, 0.38, 0.24][k]))
            self.assertEqual(ds.mix(pieces), ds.mix_standard(pieces))

    def test_interruption_gating(self):
        groups = list(ds.phases(view("OP001.both")["steps"]))
        self.assertEqual([z[0]["at"] for z in groups], ["start", "first_preview", "revision_seen"])
        self.assertEqual(
            [z[0]["at"] for z in ds.phases(view("B07.3")["steps"])], ["start", "clarification_requested"]
        )

    def test_overlap(self):
        base = struct.pack("<h", 8000) * 16000
        frames = ds.phase_frames(view("OP001.background")["steps"], 20, lambda s: base)
        self.assertEqual(frames["sources"], 2)
        self.assertEqual(frames["duration_samples"], (120 + 250 + 1000) * 16)
        data = b"".join(
            base64.b64decode(r["payload"]) for r in frames["frames"] if r["kind"] == "audio.pcm16"
        )
        self.assertEqual(struct.unpack_from("<h", data, 0)[0], 0)
        self.assertEqual(struct.unpack_from("<h", data, 200 * 32)[0], 8000)
        self.assertEqual(struct.unpack_from("<h", data, 500 * 32)[0], 11040)
        self.assertEqual(struct.unpack_from("<h", data, 1200 * 32)[0], 3040)

    def test_gap_in_audio(self):
        groups = list(ds.phases(view("D06.3")["steps"]))
        self.assertEqual(len(groups), 1)
        test = ds.phase_frames(groups[0], 20, lambda s: struct.pack("<h", 5000) * 15000)
        r = next(e for e in test["frames"] if e["kind"] == "environment.event")
        self.assertEqual(r["sample"], 15000)
        self.assertEqual(test["duration_samples"], 30000 + 16 * (730 + 120))
        frames = list(ds.drive([test], "simulated"))
        self.assertEqual([e["sample"] for e in frames], sorted(e["sample"] for e in frames))

    def test_clicks_cannot_trigger_inputs(self):
        with self.assertRaises(ValueError):
            ds.phase_frames(
                [dict(at="overlap_opening", wav="x", channel="environment.voice")], 20, lambda s: b"00"
            )

    def test_dual_role_identity(self):
        for seed in ["BZ047", "OP001", "WK001", "PA109", "PA003", "CD002"]:
            row = view(seed + ".both")
            a = [r["wav"].split("/")[1] for r in row["steps"] if "wav" in r]
            self.assertEqual(len(a), 2)
            self.assertEqual(a[0], a[1])
            b = [r["wav"].split("/")[1] for r in view(seed + ".background")["steps"] if "wav" in r]
            self.assertNotEqual(b[0], b[1])
            self.assertEqual(b[0], a[0])


if __name__ == "__main__":
    unittest.main()
