import json
from pathlib import Path
import unittest
import solution as m

class Contract(unittest.TestCase):
    def test_reproduction(self):
        self.assertEqual(m.preview("19.90","0.8"),"15.92")
        self.assertEqual(m.preview("10","0.50"),"5.00")

    def test_append(self):
        self.assertEqual(m.preview("1.005","1"),"1.01")
        self.assertEqual(m.preview("2.675","1"),"2.68")
        self.assertIn(["1.005","1","1.01"],json.loads(Path("verify_cases.json").read_text()))

    def test_hidden(self):
        self.assertEqual(m.preview("32.05","0.75"),"24.04")
        self.assertEqual(m.export("10","0.5"),"5.0")
