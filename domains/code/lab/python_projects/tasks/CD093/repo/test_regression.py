import unittest
import solution as m

class Existing(unittest.TestCase):
    def test_existing(self):
        self.assertEqual(m.signed_x((4, 1),(-2, 2)), -6)
        self.assertEqual(m.distance((1,1),(1,1)),0)
