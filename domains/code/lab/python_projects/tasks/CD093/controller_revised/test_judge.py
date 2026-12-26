import json
from pathlib import Path
import unittest
import solution as m

class Contract(unittest.TestCase):
    def test_reproduction(self):
        self.assertEqual(m.distance((0,0),(3,4)),7)

    def test_append(self):
        self.assertEqual(m.distance((3,4),(0,0)),7)

    def test_hidden(self):
        self.assertAlmostEqual(m.distance((-2,1),(3,13)),17)
        self.assertEqual(m.distance((-1,9),(-1,15)),6)
