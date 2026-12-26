import unittest
import solution as m

class Existing(unittest.TestCase):
    def test_existing(self):
        a = [1, 3, 7]
        self.assertEqual(m.find(a,3),1)
        self.assertEqual(a,[1,3,7])
        self.assertEqual(m.find([4],4),0)
