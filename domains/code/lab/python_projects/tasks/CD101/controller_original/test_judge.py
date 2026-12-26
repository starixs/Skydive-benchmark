import json
from pathlib import Path
import unittest
import solution as m

class Contract(unittest.TestCase):
    def test_reproduction(self):
        self.assertEqual(m.find([2,4,4,4,7],4),1)

    def test_append(self):
        self.assertEqual(m.find([],4),-1)
        self.assertEqual(m.find([2,3,9],4),-1)
        self.assertEqual(m.find([5,7],1),-1)

    def test_hidden(self):
        self.assertEqual(m.find([-8,-8,2,2,9],-8),0)
        self.assertEqual(m.find([1,2,9,9],9),2)
