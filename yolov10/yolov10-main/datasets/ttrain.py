# -*- coding: utf-8 -*-
"""训练入口（4 分类：合格 / 外圈破损 / 固定板破损 / 两者都破损）。

数据准备：按 ``mydata.yaml`` 的目录结构放好图片与 YOLO 格式标注，并把其中的
``path`` 改成本机的数据集根目录（必须是绝对路径）。

用法::

    uv sync --extra vision
    uv run python yolov10/yolov10-main/datasets/ttrain.py --epochs 200 --batch 4
"""

import argparse
import os

try:
    from ultralytics import YOLO
except ImportError as exc:
    raise SystemExit("需要 ultralytics / torch：先执行 uv sync --extra vision") from exc

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="YOLOv10 训练（4 分类密封圈缺陷）")
    parser.add_argument("--model", default=os.path.join(HERE, "yolov10b.yaml"),
                        help="模型结构配置（也可传预训练 .pt）")
    parser.add_argument("--data", default=os.path.join(HERE, "mydata.yaml"),
                        help="数据集配置")
    parser.add_argument("--epochs", type=int, default=200, help="训练轮数")
    parser.add_argument("--batch", type=int, default=4, help="批大小")
    parser.add_argument("--lr0", type=float, default=0.001, help="初始学习率")
    parser.add_argument("--cos-lr", action="store_true", help="使用余弦学习率调度")
    parser.add_argument("--device", default=None, help="设备，如 0 或 cpu")
    args = parser.parse_args()

    model = YOLO(args.model)
    model.train(data=args.data, cos_lr=args.cos_lr, lr0=args.lr0,
                epochs=args.epochs, batch=args.batch, device=args.device)


if __name__ == "__main__":
    main()
