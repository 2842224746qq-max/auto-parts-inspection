# 模块二：缺陷检测

YOLOv10 推理 + PyQt5 界面，支持图片 / 视频 / 摄像头。

```bash
uv sync --extra vision
uv run python src/defect_detection/main.py --model path/to/best.pt
```

| 文件 | 作用 |
|---|---|
| `main.py` | `DetectionThread` 子线程推理，信号回主线程 |
| `config.py` | 模型路径、输出目录、conf / iou 初值 |
| `ui_main.py` | 手写 PyQt5 界面 |
| `tools/image_to_video.py` | 图片 → 横向滑动视频（测试素材） |
| `results/` | 运行产物（已 gitignore） |

流程：选模型 → 选源 → 需要时「保存结果」→ 换任务前「停止检测」。

权重需自备（仓库不含）：

| 权重 | 类别 |
|---|---|
| `yolov10/.../datasets_new/runs/detect/train/weights/best.pt` | 3 分类：合格 / 外圈破损 / 固定板破损 |
| `yolov10/.../datasets/runs/detect/train/weights/best.pt` | 4 分类：多「两者都破损」 |

不给 `--model` 时回退 `yolov10n.pt`（COCO 预训练，仅验证界面）。
