# -*- coding: utf-8 -*-
"""公共组件单元测试（不依赖相机 / 串口 / GUI）。

覆盖 ``src/common/`` 里的四件事：

- 编码正则筛选（``process_string``）
- OCR 易错字符归一化（``normalize_code`` / ``normalize_codes``）
- OCR 结果数值处理（``box_area`` / ``most_common_element`` / ``appears_more_than_once``）
- 子串包含判断（``contained_in_any``）

运行::

    uv run python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))

from common.code_filter import normalize_code, normalize_codes, process_string  # noqa: E402
from common.ocr_utils import (  # noqa: E402
    appears_more_than_once,
    box_area,
    contained_in_any,
    most_common_element,
)


class TestProcessString(unittest.TestCase):
    """从 OCR 整行文本里挑出"像编码"的片段。"""

    def test_alphanumeric_code(self):
        self.assertEqual(process_string("Aceite p04476"), ["p04476"])

    def test_code_with_hyphen(self):
        self.assertEqual(process_string("shfsf v0-4985"), ["v0-4985"])

    def test_pure_digits_in_range(self):
        self.assertEqual(process_string("编号 45825"), ["45825"])

    def test_pure_digits_too_short(self):
        self.assertEqual(process_string("123"), [])

    def test_pure_digits_too_long(self):
        self.assertEqual(process_string("1234568956"), [])

    def test_letters_only_rejected(self):
        self.assertEqual(process_string("ABC"), [])

    def test_multiple_codes_in_one_line(self):
        self.assertEqual(process_string("P0-1234 45825"), ["P0-1234", "45825"])

    def test_empty_input(self):
        self.assertEqual(process_string(""), [])
        self.assertEqual(process_string("   "), [])


class TestNormalize(unittest.TestCase):
    """OCR 易错字符归一化。"""

    def test_zero_to_letter_o(self):
        self.assertEqual(normalize_code("P0-1234"), "PO-1234")

    def test_replace_chain_is_sequential(self):
        # 归一化是逐条替换，数字 0 也会变成字母 O：p04476 → P04476 → PO4476
        self.assertEqual(normalize_code("p04476"), "PO4476")

    def test_letter_s_to_digit_5(self):
        self.assertEqual(normalize_code("S4967XL"), "54967X1")

    def test_set_version_dedupes(self):
        self.assertEqual(normalize_codes({"S4967XL", "S4967X1"}), {"54967X1"})

    def test_digits_and_hyphen_untouched(self):
        self.assertEqual(normalize_code("1234-5678"), "1234-5678")


class TestBoxArea(unittest.TestCase):
    """文本框面积：用两组对边长度的平均值，兼容轻微倾斜。"""

    def test_axis_aligned(self):
        item = [[[0, 0], [10, 0], [10, 20], [0, 20]], ("1234", 0.99)]
        self.assertAlmostEqual(box_area(item), 200.0, places=6)

    def test_tilted_box(self):
        item = [[[0, 0], [10, 10], [20, 10], [10, 0]], ("A1", 0.9)]
        # 上/下边 10√2，左/右边 10 → 宽 10√2 × 高 10
        self.assertAlmostEqual(box_area(item), 10 * 2 ** 0.5 * 10, places=6)

    def test_bad_input_returns_zero(self):
        self.assertEqual(box_area([[[]], ("x", 0.9)]), 0.0)
        self.assertEqual(box_area(["not-a-box"]), 0.0)


class TestAggregation(unittest.TestCase):
    """投票与包含判断。"""

    def test_most_common(self):
        self.assertEqual(most_common_element(["A1", "A1", "B2"]), "A1")
        self.assertEqual(most_common_element(["A1", "B2", "B2", "B2"]), "B2")

    def test_most_common_empty(self):
        self.assertEqual(most_common_element([]), "")

    def test_appears_more_than_once(self):
        self.assertEqual(appears_more_than_once(["A1", "A1", "B2"]), {"A1"})
        self.assertEqual(appears_more_than_once(["A1", "B2"]), set())
        self.assertEqual(appears_more_than_once([]), set())

    def test_contained_in_any(self):
        pool = {"xx1234yy", "5678"}
        self.assertTrue(contained_in_any("1234", pool))
        self.assertTrue(contained_in_any("5678", pool))
        self.assertFalse(contained_in_any("9999", pool))

    def test_contained_in_any_empty_inputs(self):
        """空文本一律视为"不在其中"：调用方（镜头三）在此之前已判空。"""
        self.assertFalse(contained_in_any("", {"1234"}))
        self.assertFalse(contained_in_any(None, {"1234"}))
        self.assertFalse(contained_in_any("1234", set()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
