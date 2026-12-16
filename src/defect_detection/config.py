# -*- coding: utf-8 -*-
"""缺陷检测模块的默认参数。

三处默认值集中在这里，都支持命令行覆盖：

1. 模型文件名 ``yolov10n.pt``（COCO 预训练权重，只能验证界面流程）
2. 输出目录（默认在模块目录下的 ``results/``）
3. 置信度 / IoU 的界面初值 ``0.8`` / ``0.5``

关于模型权重
------------
本仓库**不包含**训练好的零件缺陷权重，可用来源：

- 按 ``yolov10/yolov10-main/datasets_new/ttrain.py`` 自行训练（3 分类）
- 向项目维护者索取

启动后用界面上的"选择模型文件"按钮或 ``--model`` 参数指定 ``.pt`` 即可，无需改代码。
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from typing import List

#: 本模块目录（用于把默认路径锚定在代码位置，而不是启动时的工作目录）
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))

#: 仓库根目录
REPO_ROOT = os.path.dirname(os.path.dirname(MODULE_DIR))


@dataclass
class Config:
    """缺陷检测程序的配置。"""

    #: 默认模型权重；界面上点"选择模型文件"可临时替换
    model_path: str = "yolov10n.pt"
    #: 结果输出目录（检测结果视频 / 截图）
    output_dir: str = os.path.join(MODULE_DIR, "results")
    #: 界面上置信度、IoU 的初始值
    default_conf: float = 0.8
    default_iou: float = 0.5
    #: 视频写入编码
    video_fourcc: str = "mp4v"
    #: 检测帧率上限（约 30fps），避免 CPU 空转
    frame_delay_seconds: float = 0.03


def build_config(argv: List[str] | None = None) -> Config:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="汽车零件缺陷检测（YOLOv10 + PyQt5）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--model", type=str, default="yolov10n.pt",
                        help="YOLO 权重路径（.pt）")
    parser.add_argument("--output", type=str, default=os.path.join(MODULE_DIR, "results"),
                        help="结果输出目录")
    parser.add_argument("--conf", type=float, default=0.8, help="置信度初值")
    parser.add_argument("--iou", type=float, default=0.5, help="IoU 阈值初值")
    args = parser.parse_args(argv)

    return Config(model_path=args.model, output_dir=args.output,
                  default_conf=args.conf, default_iou=args.iou)
