# 训练脚本与数据配置

本目录给出零件缺陷检测的训练**脚本与配置示例**，用于说明"模型是怎么练出来的"。
数据集与权重体积过大，不随仓库分发。

```
yolov10/
├── cuda.py                      环境自检（CUDA / 显卡是否可用）
└── yolov10-main/
    ├── datasets/                4 分类：合格 / 外圈破损 / 固定板破损 / 两者都破损
    │   ├── ttrain.py              训练入口
    │   ├── ppredict.py            推理演示（图片 / 目录 / 视频 / 摄像头）
    │   ├── mydata.yaml            数据集路径与类别定义
    │   └── yolov10b.yaml          模型结构配置
    └── datasets_new/            3 分类：合格 / 外圈破损 / 固定板破损（推荐）
        ├── ttrain.py
        ├── ppredict.py
        ├── mydata.yaml
        ├── yolov10n.yaml
        └── yolov10b.yaml
```

## 两套数据配置

| 目录 | 类别 | 训练 / 验证 / 测试 | 模型配置 | 说明 |
|---|---|---|---|---|
| `datasets/` | 4 类（含"两者都破损"） | 840 / 120 / 240 | `yolov10b.yaml`，200 轮 | 早期方案：类别更细，但"两者都破损"样本少 |
| `datasets_new/` | 3 类 | 630 / 90 / 180 | `yolov10n.yaml` | 当前方案：模型更轻、类别更聚焦 |

类别含义：合格 / 外密封圈破损 / 密封圈固定板破损 /（两者都破损）。

## 怎么跑

```bash
# 1) 装依赖
uv sync --extra vision

# 2) 准备数据：按 mydata.yaml 的目录结构放图片与标注
#    images/{train,val,test}/*.jpg + labels/{train,val,test}/*.txt（YOLO 格式）

# 3) 改 mydata.yaml 的 path 为实际数据集根目录（必须是绝对路径）

# 4) 训练（参数都有默认值，可按需覆盖）
uv run python yolov10/yolov10-main/datasets_new/ttrain.py --epochs 2 --batch 4

# 5) 推理（默认读同目录 runs/detect/train/weights/best.pt）
uv run python yolov10/yolov10-main/datasets_new/ppredict.py --image path/to/a.jpg
uv run python yolov10/yolov10-main/datasets_new/ppredict.py --video path/to/a.mp4
```

训练产物：`runs/detect/train/weights/best.pt`（已过滤，不进仓库）。
把该路径传给缺陷检测工具即可：

```bash
uv run python src/defect_detection/main.py \
    --model yolov10/yolov10-main/datasets_new/runs/detect/train/weights/best.pt
```

## 关于 ultralytics 版本

脚本用 `from ultralytics import YOLO`，配合本目录下的 `yolov10*.yaml` 结构配置。

> YOLOv10 由清华大学 THU-MIG 团队发布，并非 Ultralytics 官方系列。
> 若要用 THU-MIG 的原始实现，需要
> `uv add "git+https://github.com/THU-MIG/yolov10"`，但它与官方 ultralytics 存在冲突，
> 实践中反馈会出现显存异常，因此当前用官方 ultralytics + 本地 yaml 的方式。

## 与上层业务的关系

```
训练（本目录）                                  推理（业务代码）
──────────────────────────────────────────────────────────────────────
datasets_new/ttrain.py
   ↓ 产出
runs/detect/train/weights/best.pt ─────────→ src/defect_detection/main.py --model <该路径>
```

混料校验模块（`src/mixing_check/`）不使用本目录，它走 PaddleOCR 而非 YOLO。
