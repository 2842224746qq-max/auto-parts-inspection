"""公共组件包。

本包收集两个业务模块（混料校验 / 缺陷检测）共用的能力：

- :mod:`common.code_filter`  —— OCR 文本 → 零件编码 的筛选与归一化规则
- :mod:`common.ocr_utils`    —— OCR 结果后处理（文本框面积、众数、包含判断）
- :mod:`common.alarm`        —— 串口三色报警器（闪光 / 声音）控制
- :mod:`common.hk_camera`    —— 海康威视 GigE 工业相机封装（MVS SDK）
"""

__all__ = [
    "code_filter",
    "ocr_utils",
    "alarm",
    "hk_camera",
]
