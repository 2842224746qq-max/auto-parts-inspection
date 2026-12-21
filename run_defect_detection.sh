#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# 缺陷检测启动脚本（只需模型文件，不需要相机）
# 默认权重指向 datasets_new 的训练产物，找不到时回退 yolov10n.pt
# ---------------------------------------------------------------------------
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
    echo "首次运行，正在安装依赖（含 torch，约 2GB）..."
    uv sync --extra vision
fi

MODEL="yolov10/yolov10-main/datasets_new/runs/detect/train/weights/best.pt"
if [ ! -f "$MODEL" ]; then
    echo "[提示] 未找到默认权重，将使用 yolov10n.pt（COCO 预训练，仅能验证界面）"
    MODEL="yolov10n.pt"
fi

exec uv run python src/defect_detection/main.py --model "$MODEL" "$@"
