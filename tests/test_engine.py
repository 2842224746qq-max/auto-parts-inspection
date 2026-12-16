# -*- coding: utf-8 -*-
"""判定引擎单元测试 —— 这里才是"规则对不对"的验证。

在线模式要相机、要串口，没法在工位上跑；判定引擎是纯计算，可以完整覆盖：
采样节流、二次出现过滤、众数投票、报警条件、镜头三交叉验证、复位。

运行::

    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

import cv2
import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, os.path.join(_ROOT, "src", "mixing_check"))

from config import Config                                            # noqa: E402
import engine as eng                                                 # noqa: E402


def ocr_item(text, conf=0.99, x=500.0, w=100.0, h=50.0):
    """构造一个 PaddleOCR 结果项：[[四点], (文本, 置信度)]。面积 = w*h = 5000。"""
    points = [[x, 0.0], [x + w, 0.0], [x + w, h], [x, h]]
    return [points, (text, conf)]


def ocr_result(*items):
    """包装成 PaddleOCR 的返回结构 ``[[item, ...]]``。"""
    return [list(items)] if items else [None]


def feed(engine, channel: int, codes, frames):
    """把同一批编码连喂 N 次，返回最后一次的判定（其余返回 None）。"""
    verdict = None
    for frame in frames:
        payload = ocr_result(*[ocr_item(code) for code in codes]) if codes else ocr_result()
        if channel == 1:
            verdict = engine.push_channel_1(payload, frame)
        elif channel == 2:
            verdict = engine.push_channel_2(payload, frame)
        else:
            verdict = engine.push_channel_3(payload, frame)
    return verdict


class TestSamplingGate(unittest.TestCase):
    """采样节流：每 3 次调用才判定一次（原 @execute_after_n_calls(3, ...)）。"""

    def setUp(self):
        self.cfg = Config()
        self.engine = eng.MixingCheckEngine(self.cfg)

    def test_only_third_call_evaluates(self):
        v1 = feed(self.engine, 1, ["P0-1234"], [1])
        v2 = feed(self.engine, 1, ["P0-1234"], [2])
        v3 = feed(self.engine, 1, ["P0-1234"], [3])
        self.assertIsNone(v1)
        self.assertIsNone(v2)
        self.assertIsNotNone(v3)
        self.assertEqual(v3.status, eng.STATUS_OK)

    def test_channels_have_independent_counters(self):
        feed(self.engine, 1, ["P0-1234"], [1])
        feed(self.engine, 1, ["P0-1234"], [2])
        # 镜头二才喂第 1 次，不应该因为镜头一喂了 2 次而提前判定
        self.assertIsNone(feed(self.engine, 2, ["5678"], [3]))


class TestSecondAppearanceFilter(unittest.TestCase):
    """三层过滤的第 2 层：同一编码至少出现 2 次才采信。"""

    def setUp(self):
        self.cfg = Config()
        self.engine = eng.MixingCheckEngine(self.cfg)

    def test_single_occurrence_is_dropped(self):
        """三次 OCR 各识别出一个不同编码 → 全被丢掉 → 判定为 skip（答案未形成）。"""
        self.engine.push_channel_1(ocr_result(ocr_item("A1234")), 1)
        self.engine.push_channel_1(ocr_result(ocr_item("B2345")), 2)
        verdict = self.engine.push_channel_1(ocr_result(ocr_item("C3456")), 3)
        self.assertIsNotNone(verdict)
        self.assertEqual(verdict.status, eng.STATUS_SKIP)
        self.assertEqual(verdict.codes, ())

    def test_two_occurrences_survive(self):
        self.engine.push_channel_1(ocr_result(ocr_item("A1234")), 1)
        self.engine.push_channel_1(ocr_result(ocr_item("B2345"), ocr_item("A1234")), 2)
        verdict = self.engine.push_channel_1(ocr_result(), 3)
        self.assertEqual(verdict.codes, ("A1234",))


class TestFilterConditions(unittest.TestCase):
    """镜头一/二的四个过滤条件：置信度、正则、坐标、面积。"""

    def setUp(self):
        self.cfg = Config()

    def codes(self, item, channel=1):
        cfg = self.cfg.channel_1 if channel == 1 else self.cfg.channel_2
        return eng.filter_codes(item, cfg)

    def test_normal_item_passes(self):
        self.assertEqual(self.codes(ocr_item("P0-1234")), ["P0-1234"])

    def test_low_confidence_rejected(self):
        self.assertEqual(self.codes(ocr_item("P0-1234", conf=0.90)), [])   # 阈值 0.92

    def test_non_code_text_rejected(self):
        self.assertEqual(self.codes(ocr_item("Aceite")), [])

    def test_out_of_x_range_rejected(self):
        self.assertEqual(self.codes(ocr_item("P0-1234", x=100)), [])       # 区间 320~1060

    def test_small_area_rejected(self):
        self.assertEqual(self.codes(ocr_item("P0-1234", w=20, h=20)), [])  # 面积 400 < 1000

    def test_channel2_uses_its_own_thresholds(self):
        """镜头二阈值更低（0.84）、面积下限更大（1600）。"""
        self.assertEqual(self.codes(ocr_item("P0-1234", conf=0.86), channel=2), ["P0-1234"])
        self.assertEqual(self.codes(ocr_item("P0-1234", w=30, h=30), channel=2), [])  # 900 < 1600


class TestVerdictRules(unittest.TestCase):
    """镜头一/二的判定分支。"""

    def setUp(self):
        self.cfg = Config()
        self.engine = eng.MixingCheckEngine(self.cfg)

    def _establish_answer(self, code="P0-1234", frames=(1, 2, 3)):
        verdict = None
        for frame in frames:
            verdict = self.engine.push_channel_1(ocr_result(ocr_item(code)), frame)
        return verdict

    def test_consistent_code_is_ok(self):
        verdict = self._establish_answer()
        self.assertEqual(verdict.status, eng.STATUS_OK)
        self.assertEqual(verdict.answer, "PO-1234")     # 0→O 归一化后

    def test_different_code_alarms(self):
        self._establish_answer()
        verdict = None
        for frame in (4, 5, 6):
            verdict = self.engine.push_channel_1(ocr_result(ocr_item("5678")), frame)
        self.assertEqual(verdict.status, eng.STATUS_ALARM)
        self.assertIn("不一致", verdict.reason)

    def test_two_codes_in_one_frame_alarm(self):
        """一个视野里出现两个不同编码 = 混料（判定条件是 len(codes) != 1）。"""
        verdict = None
        for frame in (1, 2, 3):
            # 每帧都同时出现两个编码 → 两者都满足"≥2 次"
            verdict = self.engine.push_channel_1(
                ocr_result(ocr_item("P0-1234"), ocr_item("5678")), frame)
        self.assertEqual(verdict.status, eng.STATUS_ALARM)
        self.assertIn("多个编码", verdict.reason)

    def test_answer_not_formed_skips(self):
        verdict = self.engine.push_channel_1(ocr_result(), 1)
        verdict = self.engine.push_channel_1(ocr_result(), 2)
        verdict = self.engine.push_channel_1(ocr_result(), 3)
        self.assertIsNone(verdict)      # 无候选编码时不产生判定


class TestChannel3(unittest.TestCase):
    """镜头三：落在镜头一/二的标准答案之内 → 正常。"""

    def setUp(self):
        self.cfg = Config()
        self.engine = eng.MixingCheckEngine(self.cfg)
        # 建立一、二路答案：P0-1234 / 5678
        for frame in (1, 2, 3):
            self.engine.push_channel_1(ocr_result(ocr_item("P0-1234")), frame)
        for frame in (1, 2, 3):
            self.engine.push_channel_2(ocr_result(ocr_item("5678")), frame)
        self.assertEqual(self.engine.answers, {"PO-1234", "5678"})

    def test_inside_answer_is_ok(self):
        verdict = None
        for frame in (4, 5, 6):
            verdict = self.engine.push_channel_3(ocr_result(ocr_item("PO-1234", conf=0.99)), frame)
        self.assertEqual(verdict.status, eng.STATUS_OK)
        self.assertIn("之内", verdict.reason)

    def test_outside_answer_alarms_and_clears(self):
        verdict = None
        for frame in (4, 5, 6):
            verdict = self.engine.push_channel_3(ocr_result(ocr_item("9999", conf=0.99)), frame)
        self.assertEqual(verdict.status, eng.STATUS_ALARM)
        # 报警后答案集合被清空（原 set_12hun.clear()），避免连续误报
        self.assertEqual(self.engine.answers, set())

    def test_no_answer_skips(self):
        engine = eng.MixingCheckEngine(self.cfg)     # 全新引擎，答案为空
        verdict = None
        for frame in (1, 2, 3):
            verdict = engine.push_channel_3(ocr_result(ocr_item("9999", conf=0.99)), frame)
        self.assertEqual(verdict.status, eng.STATUS_SKIP)

    def test_channel3_confidence_threshold(self):
        """镜头三阈值 0.93：0.90 的识别不采信 → 不产生判定。"""
        engine = eng.MixingCheckEngine(self.cfg)
        for frame in (1, 2, 3):
            verdict = engine.push_channel_3(ocr_result(ocr_item("9999", conf=0.90)), frame)
        self.assertIsNone(verdict)


class TestReset(unittest.TestCase):
    """复位按钮：清空投票历史，避免换料后持续误报。"""

    def test_reset_clears_history(self):
        cfg = Config()
        engine = eng.MixingCheckEngine(cfg)
        for frame in (1, 2, 3):
            engine.push_channel_1(ocr_result(ocr_item("P0-1234")), frame)
        self.assertEqual(engine.daan1, "PO-1234")

        engine.reset_channel_1()
        # 复位后新编码不会立刻被判成混料（历史为空，需要重新投票）
        verdict = None
        for frame in (4, 5, 6):
            verdict = engine.push_channel_1(ocr_result(ocr_item("5678")), frame)
        self.assertEqual(verdict.status, eng.STATUS_OK)
        self.assertEqual(verdict.answer, "5678")


class TestKraftPaperGate(unittest.TestCase):
    """镜头三的牛皮纸门控：占比不足 20% 就跳过。"""

    def test_kraft_color_detected(self):
        cfg = Config()
        hsv = np.zeros((20, 20, 3), dtype=np.uint8)
        hsv[:, :] = (20, 120, 150)                       # 落在 (10,30,30)~(30,255,255)
        bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        self.assertGreater(eng.kraft_paper_ratio(bgr, cfg), 20.0)

    def test_blank_frame_skipped(self):
        cfg = Config()
        white = np.full((20, 20, 3), 255, dtype=np.uint8)   # 纯白：饱和度 0，不命中
        self.assertLess(eng.kraft_paper_ratio(white, cfg), 20.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
