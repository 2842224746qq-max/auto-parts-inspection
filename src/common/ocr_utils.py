# -*- coding: utf-8 -*-
"""OCR 结果后处理工具。

现场三路画面里的编码可能出现"漏识别一帧""错识别一帧"的情况，
单纯靠置信度过滤不够，所以业务层还叠加了三层过滤：

1. **面积过滤** —— 太小的文本框多半是背景噪点（见 :func:`box_area`）
2. **多次采样** —— 同一路画面连续 OCR 三次才采信一次（见 ``mixing_check/main.py`` 的装饰器）
3. **众数投票** —— 一段时间窗口内出现次数最多的编码作为"标准答案"（见 :func:`most_common_element`）

本模块只放与 GUI、相机无关的纯函数，方便单元测试。
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Iterable, Sequence


def box_area(item: Sequence) -> float:
    """计算 PaddleOCR 单个识别结果的文本框面积。

    PaddleOCR 的返回结构形如 ``[[[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ('文本', 置信度)]``，
    四点顺序为 左上 → 右上 → 右下 → 左下，画面可能轻微倾斜，因此用两组对边
    长度的平均值代替"宽 / 高"，而不是直接取水平、垂直差。

    :param item: 单个识别结果（需要有 ``item[0]`` 四个角点）
    :return: 面积（像素²）；坐标异常时返回 0

    >>> box_area([[[0, 0], [10, 0], [10, 20], [0, 20]], ("1234", 0.99)])
    200.0
    """
    try:
        left_top, right_top, right_bottom, left_bottom = item[0][0], item[0][1], item[0][2], item[0][3]

        width_top = math.hypot(left_top[0] - right_top[0], left_top[1] - right_top[1])
        width_bottom = math.hypot(left_bottom[0] - right_bottom[0], left_bottom[1] - right_bottom[1])
        height_left = math.hypot(left_top[0] - left_bottom[0], left_top[1] - left_bottom[1])
        height_right = math.hypot(right_top[0] - right_bottom[0], right_top[1] - right_bottom[1])

        width = (width_top + width_bottom) / 2
        height = (height_left + height_right) / 2
        return width * height
    except (IndexError, TypeError, ValueError):
        return 0.0


def most_common_element(items: Iterable[str]) -> str:
    """返回出现次数最多的元素（众数）。

    用于"一段时间窗口内出现最多的编码即当前标准答案"的投票逻辑。

    :param items: 可迭代对象；空或全空字符串时返回空串

    >>> most_common_element(["A1", "A1", "B2"])
    'A1'
    >>> most_common_element([])
    ''
    """
    items = list(items)
    if not items:
        return ""
    return Counter(items).most_common(1)[0][0]


def appears_more_than_once(items: Iterable[str]) -> set[str]:
    """返回出现次数大于 1 的元素集合。

    现场用它把"偶发单帧误识别"挡掉：只保留至少被识别到两次的编码。

    >>> sorted(appears_more_than_once(["A1", "A1", "B2"]))
    ['A1']
    """
    counter = Counter(items)
    return {value for value, count in counter.items() if count > 1}


def contained_in_any(text: str, pool: Iterable[str]) -> bool:
    """判断 ``text`` 是否包含在 ``pool`` 中任意一个元素里（子串匹配）。

    第三路画面的判定规则由此实现：只要检出的编码落在第一、二路"标准答案"之内就不报警。

    >>> contained_in_any("1234", {"xx1234yy", "5678"})
    True
    >>> contained_in_any("9999", {"1234", "5678"})
    False
    """
    if not text:
        return False
    return any(text in candidate for candidate in pool if candidate)
