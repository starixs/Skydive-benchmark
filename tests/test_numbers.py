import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from number_readback import only_representation


class NumberTests(unittest.TestCase):
    def test_positive(self):
        for left, right in [
            ("宽一千九百二十，高一千零八十。", "宽1920，高1080。"),
            ("第十四行", "第14行"),
            ("二零二一年", "2021年"),
            ("编号零零七", "编号007"),
            ("一千二百五十点五", "1,250.5"),
            ("一百万", "1000000"),
            ("两百件", "200件"),
        ]:
            self.assertTrue(only_representation(left, right), left)

    def test_negative(self):
        for left, right in [
            ("十四", "40"),
            ("第14行", "第14列"),
            ("12.5", "125"),
            ("净额一百二", "净额102"),
            ("编号零零七", "编号7"),
            ("二零二一", "2020"),
            ("只付五十", "只付15"),
            ("A14", "B14"),
        ]:
            self.assertFalse(only_representation(left, right), left)


if __name__ == "__main__":
    unittest.main()
