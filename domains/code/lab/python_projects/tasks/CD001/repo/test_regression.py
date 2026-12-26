import unittest
import solution as m

class Existing(unittest.TestCase):
    def test_existing(self):
        self.assertEqual(m.legacy("10","0.5"),"5.0")
        self.assertEqual(m.legacy("3.5","1"),"3.5")
