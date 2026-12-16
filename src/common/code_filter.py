# -*- coding: utf-8 -*-
"""零件编码的筛选与归一化规则。

零件表面喷涂的编码有两种形态，OCR 输出的整行文本里通常还夹着无关单词，
因此需要先用正则把"像编码"的片段挑出来，再把 OCR 容易混淆的字符统一成同一形态。

规则来源
--------
零件表面喷涂的编码有两种形态，OCR 输出的整行文本里通常还夹着无关单词，
因此需要先用正则把"像编码"的片段挑出来，再把 OCR 容易混淆的字符统一成同一形态。

两个函数的规则集中在本模块，供在线模式、离线回放与单元测试共用。

筛选规则（两条，命中任意一条即视为编码）
----------------------------------------
1. 字母 + 数字混合：长度 2~10，只允许字母、数字、连字符，
   且必须**同时**含字母和数字，例如 ``v0-4985``、``s4967xl``。
2. 纯数字：长度 4~7，例如 ``45825``。

归一化规则（OCR 易错字符 → 目标字符）
------------------------------------
``0/o → O``、``s/S → 5``、``I/L → 1``、``v → V``、``B → 8``、``p → P``

注意：这三组替换是现场长期调参的经验值，改动会直接影响误报率，
调整前请对照 ``docs/03-业务规则-混料校验.md`` 里的判定链路。
"""

from __future__ import annotations

import re
from typing import Iterable

# 字母数字混合编码：前瞻断言保证既含字母又含数字
PATTERN_ALPHANUMERIC = re.compile(r"^(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,10}$")
# 纯数字编码
PATTERN_PURE_DIGITS = re.compile(r"^\d{4,7}$")

# OCR 易错字符替换表（顺序敏感，与历史代码保持完全一致）
_CHAR_FIXES = (
    ("0", "O"),
    ("o", "O"),
    ("s", "5"),
    ("S", "5"),
    ("I", "1"),
    ("L", "1"),
    ("v", "V"),
    ("B", "8"),
    ("p", "P"),
)


def process_string(input_string: str) -> list[str]:
    """从 OCR 识别出的一行文本中提取可能为零件编码的片段。

    :param input_string: OCR 返回的整行文本，例如 ``"Aceite p04476"``
    :return: 命中的编码片段列表，可能为空

    >>> process_string("Aceite p04476")
    ['p04476']
    >>> process_string("shfsf v0-4985")
    ['v0-4985']
    >>> process_string("123 1234568956")
    []
    """
    if not input_string:
        return []

    hits: list[str] = []
    # 先按空白切分，逐段匹配，避免"整行像编码"造成的误判
    for part in input_string.split():
        if PATTERN_ALPHANUMERIC.match(part) or PATTERN_PURE_DIGITS.match(part):
            hits.append(part)
    return hits


def normalize_code(code: str) -> str:
    """把单个编码里的 OCR 易错字符替换成标准字符。

    :param code: 原始编码，例如 ``"S4967xL"``
    :return: 归一化后的编码，例如 ``"54967x1"``

    >>> normalize_code("S4967xL")
    '54967x1'
    >>> normalize_code("v0-4985")
    'VO-4985'
    """
    result = code
    for src, dst in _CHAR_FIXES:
        result = result.replace(src, dst)
    return result


def normalize_codes(codes: Iterable[str]) -> set[str]:
    """批量归一化，并去重。

    :param codes: 编码集合（可迭代对象即可）
    :return: 归一化后的集合

    >>> sorted(normalize_codes({"l234", "L234", "1234"}))
    ['1234', 'l234']
    """
    return {normalize_code(code) for code in codes}
