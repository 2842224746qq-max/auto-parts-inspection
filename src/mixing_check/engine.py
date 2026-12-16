# -*- coding: utf-8 -*-
"""混料判定引擎（不依赖 GUI / 相机 / 串口 / 磁盘）。

为什么要单独抽出来
------------------
原先判定逻辑长在 ``MixingCheckWindow`` 的方法里（``_performOCR1`` / ``w2set1`` …），
造成两个后果：

1. **无法验证**：不接相机就跑不了，规则对不对只能上产线才知道
2. **无法复用**：想用视频离线回放，就得把规则再抄一份 —— 那两份实现迟早会分叉

现在规则只在这里实现一次，三处共用：

- ``src/mixing_check/main.py``   在线模式（相机 + 界面 + 报警）
- ``src/mixing_check/replay.py`` 离线回放模式（视频 / 图片 / OCR 结果）
- ``tests/test_engine.py``       单元测试

规则实现说明
------------
三层抗误识别全部在引擎内，每一项都能对应到业务规则（见 ``docs/03-业务规则-混料校验.md``）：

===========================  ==========================================
规则环节                     代码位置
===========================  ==========================================
喷码过滤（置信度/面积/坐标）  :func:`filter_codes`
镜头三的门控                  :func:`filter_codes_channel_3`
每 3 次 OCR 判定一次          :class:`_CallGate`
镜头一/二：众数定答案          :class:`_CodeVoter.evaluate`
镜头三：交叉验证              :class:`_AnswerPoolChecker.evaluate`
答案集合 ``{daan1, daan2}``   :attr:`MixingCheckEngine.answers`
===========================  ==========================================

三层过滤：采样节流 → 二次出现过滤 → 众数投票。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Set, Tuple

import cv2
import numpy as np

from common.code_filter import normalize_code, normalize_codes, process_string
from common.ocr_utils import appears_more_than_once, box_area, contained_in_any, most_common_element

from config import ChannelConfig, Config

logger = logging.getLogger("mixing_check.engine")

#: 判定结果状态
STATUS_OK = "ok"          # 与标准答案一致（或落在答案集合内）
STATUS_ALARM = "alarm"    # 混料 / 异常，需要报警
STATUS_SKIP = "skip"      # 条件不足（答案未形成、本帧无有效编码等），不做判定

#: OCR 结果解析容错：PaddleOCR 未识别到内容时返回 ``[None]`` 或 ``None``
OCRItem = Sequence


@dataclass(frozen=True)
class Verdict:
    """一次判定的结果。"""

    channel: int            #: 1 / 2 / 3
    frame: int              #: 判定发生时的全局帧序号
    status: str             #: ok / alarm / skip
    text: str               #: 用于界面显示与截图标注的文本
    codes: Tuple[str, ...]  #: 归一化后的候选编码（镜头三为单个元素）
    answer: str             #: 该路当前"标准答案"（镜头三为空）
    reason: str             #: 判定理由，写进回放报告便于排查

    @property
    def is_alarm(self) -> bool:
        return self.status == STATUS_ALARM


# ---------------------------------------------------------------------------
# OCR 结果过滤（原 _performOCR1/2/3 里的 if 条件）
# ---------------------------------------------------------------------------
def iter_ocr_items(ocr_result) -> List[OCRItem]:
    """把 PaddleOCR 的返回值统一成"识别结果列表"。

    PaddleOCR 的返回形态有三种：``None``、``[None]``、``[[item, item, ...]]``，
    这里集中处理，调用方不必再写判断。
    """
    if not ocr_result:
        return []
    if None in ocr_result:
        return []
    return list(ocr_result[0]) if ocr_result[0] else []


def filter_codes(item: OCRItem, cfg: ChannelConfig) -> List[str]:
    """镜头一/二的过滤：置信度 + 面积 + 坐标区间 + 正则。

    四个条件都是 ``and`` 关系，顺序不影响结果。
    """
    confidence = item[1][1]
    if confidence <= cfg.conf_threshold:
        return []
    codes = process_string(item[1][0])
    if not codes:
        return []
    left_top_x = item[0][0][0]
    if not (cfg.x_min < left_top_x < cfg.x_max):
        return []
    if box_area(item) <= cfg.min_area:
        return []
    return codes


def filter_codes_channel_3(item: OCRItem, cfg: ChannelConfig) -> List[str]:
    """镜头三的过滤：只看置信度与正则（不做面积/坐标限制）。"""
    if item[1][1] <= cfg.conf_threshold:
        return []
    return process_string(item[1][0])


def kraft_paper_ratio(frame_bgr, cfg: Config) -> float:
    """算画面中牛皮纸颜色像素的占比（百分比）。

    镜头三的门控：不足 ``cfg.kraft_paper_ratio`` 就当没有料，不做 OCR。
    抽成函数是为了让在线模式与离线回放用同一段实现。
    """
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(cfg.kraft_hsv_lower), np.array(cfg.kraft_hsv_upper))
    white_pixels = int(np.sum(mask == 255))
    total_pixels = mask.shape[0] * mask.shape[1]
    if total_pixels <= 0:
        return 0.0
    return white_pixels / total_pixels * 100


class _CallGate:
    """每调用 ``n`` 次放行一次，实现"每 3 次 OCR 判定一次"。

    每个通道一个实例（各自计数），对应三路不同的采样频率。
    """

    def __init__(self, n: int) -> None:
        self.n = max(1, n)
        self.calls = 0

    def open(self) -> bool:
        """计数 +1；到第 n 的整数倍时返回 True（该轮应做判定）。"""
        self.calls += 1
        return self.calls % self.n == 0


# ---------------------------------------------------------------------------
# 镜头一 / 镜头二：投票定标准答案
# ---------------------------------------------------------------------------
class _CodeVoter:
    """一路"投票型"判定器（镜头一、镜头二各一个实例）。"""

    def __init__(self, cfg: ChannelConfig, evaluate_every_n_calls: int = 3) -> None:
        self.cfg = cfg
        self.gate = _CallGate(evaluate_every_n_calls)
        self._buffer: List[str] = []        # 本轮汇总的原始编码（原 list_zong1）
        self._history: List[str] = []       # 投票历史（原 list1）
        self.answer: str = ""               # 标准答案（原 daan1 / daan2）
        #: 本次 ``evaluate`` 是否跨过了采样节流（即“本轮该判定”）。
        #: 引擎靠它决定要不要刷新答案集合——因为原 ``w2set2`` 即使本轮无候选编码
        #: 也会无条件重建 ``set_12hun``。
        self.gate_opened = False

    # -- 输入 -----------------------------------------------------------
    def feed(self, ocr_result) -> None:
        """喂入一次 OCR 结果：过滤后把编码累加进本轮缓冲。"""
        for item in iter_ocr_items(ocr_result):
            try:
                self._buffer.extend(filter_codes(item, self.cfg))
            except Exception:  # 单个文本框异常不应打断整帧
                logger.exception("%s OCR 结果解析异常", self.cfg.name)

    def feed_codes(self, codes: Iterable[str]) -> None:
        """直接喂编码（用于纯规则回放 / 单测，跳过 OCR）。"""
        self._buffer.extend(codes)

    # -- 判定 -----------------------------------------------------------
    def evaluate(self, frame: int, channel: int) -> Optional[Verdict]:
        """若本轮该判定，则返回 :class:`Verdict`；否则返回 ``None``。"""
        self.gate_opened = self.gate.open()
        if not self.gate_opened:
            return None

        try:
            if not self._buffer:
                # 本轮没有任何候选编码：不判定
                return None

            # 第 2 层过滤：至少被识别到 2 次
            twice_seen = appears_more_than_once(self._buffer)
            # 归一化 OCR 易错字符
            codes = normalize_codes(twice_seen)

            # 第 3 层过滤：累计投票，众数即标准答案
            self._history.extend(sorted(codes))
            self.answer = most_common_element(self._history)
            if frame % self.cfg.vote_reset_every_n_frames == 0:
                # 投票窗口到期：清空历史（答案保留，作为"当前标准"）
                self._history.clear()

            text = ",".join(sorted(codes))

            if (not self.answer) or (not codes):
                return Verdict(channel, frame, STATUS_SKIP, text, tuple(sorted(codes)),
                               self.answer, "标准答案尚未形成")
            if len(codes) == 1 and next(iter(codes)) == self.answer:
                return Verdict(channel, frame, STATUS_OK, text, tuple(sorted(codes)),
                               self.answer, "与标准答案一致")
            reason = ("本帧出现多个编码" if len(codes) > 1 else "编码与标准答案不一致")
            return Verdict(channel, frame, STATUS_ALARM, text, tuple(sorted(codes)),
                           self.answer, reason)
        finally:
            self._buffer.clear()

    # -- 人工干预 -------------------------------------------------------
    def reset(self) -> None:
        """复位：清空投票历史（保留当前答案，直到下一轮重新投票）。"""
        self._history.clear()
        self._buffer.clear()


# ---------------------------------------------------------------------------
# 镜头三：是否落在镜头一/二的答案之内
# ---------------------------------------------------------------------------
class _AnswerPoolChecker:
    """镜头三"交叉验证"判定器。"""

    def __init__(self, cfg: ChannelConfig, evaluate_every_n_calls: int = 3) -> None:
        self.cfg = cfg
        self.gate = _CallGate(evaluate_every_n_calls)
        self._buffer: List[Tuple[str, float]] = []   # (文本, 面积)

    def feed(self, ocr_result) -> None:
        """喂入一次 OCR 结果：把命中的文本与面积累加进本轮缓冲。"""
        for item in iter_ocr_items(ocr_result):
            try:
                texts = filter_codes_channel_3(item, self.cfg)
                if texts:
                    # 存 (文本, 面积) 而不是整个 item，方便后续取面积最大者
                    self._buffer.append((item[1][0], box_area(item)))
            except Exception:
                logger.exception("%s OCR 结果解析异常", self.cfg.name)

    def feed_texts(self, texts: Iterable[str]) -> None:
        """直接喂文本（纯规则回放 / 单测）。面积按文本长度近似，仅影响"取最大"的次序。"""
        for text in texts:
            self._buffer.append((text, float(len(text))))

    def evaluate(self, frame: int, answers: Set[str], channel: int = 3) -> Optional[Verdict]:
        """若本轮该判定，则返回 :class:`Verdict`；否则返回 ``None``。

        :param answers: 镜头一/二的"标准答案"集合
        """
        if not self.gate.open():
            return None

        try:
            if not self._buffer:
                return None

            # 第 2 层过滤：同一文本至少出现 2 次
            seen = appears_more_than_once(text for text, _area in self._buffer)

            # 同一轮里取面积最大的那个（成像最完整、最可信）
            biggest_text, biggest_area = "", -1.0
            for text, area in self._buffer:
                if text in seen and area > biggest_area:
                    biggest_text, biggest_area = text, area
            if not biggest_text:
                return Verdict(channel, frame, STATUS_SKIP, "", (), "", "没有通过二次出现过滤的编码")

            text = normalize_code(biggest_text)

            if (not text) or (not answers) or answers == {""}:
                return Verdict(channel, frame, STATUS_SKIP, text, (text,), "",
                               "镜头一/二尚未形成标准答案")
            if contained_in_any(text, answers):
                return Verdict(channel, frame, STATUS_OK, text, (text,), "",
                               "落在镜头一/二的答案之内")
            return Verdict(channel, frame, STATUS_ALARM, text, (text,), "",
                           "既不属于镜头一也不属于镜头二")
        finally:
            self._buffer.clear()

    def reset(self) -> None:
        self._buffer.clear()


# ---------------------------------------------------------------------------
# 引擎门面
# ---------------------------------------------------------------------------
class MixingCheckEngine:
    """三路混料判定引擎。

    典型用法（在线 / 离线一致）::

        engine = MixingCheckEngine(cfg)
        verdict = engine.push_channel_1(ocr_result, frame_counter)
        if verdict and verdict.is_alarm:
            ...
            frame_counter = 0          # 报警后帧号归零，窗口重新计时

    引擎只做纯计算：不读相机、不写文件、不弹窗、不串口报警。
    """

    def __init__(self, cfg: Config, evaluate_every_n_calls: int = 3) -> None:
        self.cfg = cfg
        self.voter1 = _CodeVoter(cfg.channel_1, evaluate_every_n_calls)
        self.voter2 = _CodeVoter(cfg.channel_2, evaluate_every_n_calls)
        self.checker3 = _AnswerPoolChecker(cfg.channel_3, evaluate_every_n_calls)
        self.answers: Set[str] = set()

    # -- 标准答案 -------------------------------------------------------
    @property
    def daan1(self) -> str:
        return self.voter1.answer

    @property
    def daan2(self) -> str:
        return self.voter2.answer

    def _refresh_answers(self) -> None:
        """镜头一/二任一判定轮次后刷新答案集合（原 ``w2set2`` 结尾的那行）。"""
        self.answers = {self.voter1.answer, self.voter2.answer}

    # -- 三路入口 -------------------------------------------------------
    def push_channel_1(self, ocr_result, frame: int) -> Optional[Verdict]:
        """镜头一：喂入 OCR 结果，必要时返回判定。"""
        self.voter1.feed(ocr_result)
        return self.voter1.evaluate(frame, channel=1)

    def push_channel_2(self, ocr_result, frame: int) -> Optional[Verdict]:
        """镜头二：同镜头一；另外整帧无文字时清空答案（原 ``elif None in result2``）。

        注意：答案集合 ``answers`` 只在镜头二的判定轮次刷新——这是为了让
        "镜头一/二各给出一个答案"在时间上对齐；镜头三读取的始终是最近一次对齐后的集合。
        """
        items = iter_ocr_items(ocr_result)
        if not items and ocr_result and None in ocr_result:
            # OCR 明确返回“没识别到”：清空镜头二答案，避免用过期答案误判
            self.voter2.answer = ""
        self.voter2.feed(ocr_result)
        verdict = self.voter2.evaluate(frame, channel=2)
        if self.voter2.gate_opened:
            self._refresh_answers()
        return verdict

    def push_channel_3(self, ocr_result, frame: int) -> Optional[Verdict]:
        """镜头三：与镜头一/二的答案集合交叉验证。"""
        self.checker3.feed(ocr_result)
        verdict = self.checker3.evaluate(frame, self.answers, channel=3)
        if verdict is not None and verdict.is_alarm:
            # 报警后清空答案集合，避免连续用同一批答案反复报警
            self.answers.clear()
        return verdict

    # -- 纯规则入口（回放 / 单测用，跳过 OCR 与过滤）---------------------
    def push_channel_1_codes(self, codes: Iterable[str], frame: int) -> Optional[Verdict]:
        self.voter1.feed_codes(codes)
        return self.voter1.evaluate(frame, channel=1)

    def push_channel_2_codes(self, codes: Iterable[str], frame: int) -> Optional[Verdict]:
        self.voter2.feed_codes(codes)
        verdict = self.voter2.evaluate(frame, channel=2)
        if self.voter2.gate_opened:
            self._refresh_answers()
        return verdict

    def push_channel_3_texts(self, texts: Iterable[str], frame: int) -> Optional[Verdict]:
        self.checker3.feed_texts(texts)
        verdict = self.checker3.evaluate(frame, self.answers, channel=3)
        if verdict is not None and verdict.is_alarm:
            self.answers.clear()
        return verdict

    # -- 人工干预 -------------------------------------------------------
    def reset_channel_1(self) -> None:
        self.voter1.reset()

    def reset_channel_2(self) -> None:
        self.voter2.reset()

    def reset_channel_3(self) -> None:
        self.checker3.reset()
