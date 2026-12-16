# 模块二：缺陷检测（defect_detection）

YOLOv10 推理 + PyQt5 可视化，支持图片 / 视频 / 摄像头三种输入。

```bash
python src/defect_detection/main.py --model yolov10/yolov10-main/datasets_new/runs/detect/train/weights/best.pt
```

| 文件 | 作用 |
|---|---|
| `main.py` | 主程序：`DetectionThread` 子线程推理，信号回主线程刷新界面 |
| `config.py` | 模型路径、输出目录、conf/iou 初值（支持命令行覆盖） |
| `ui_main.py` | 手写的 PyQt5 界面（可直接改） |
| `tools/image_to_video.py` | 测试素材生成：一批图片 → 横向滑动视频 |
| `results/` | 运行产物（检测视频 / 截图），已被 gitignore |

## 操作流程

1. 选模型（命令行 `--model`，或界面「选择模型文件」）
2. 选检测源：图片 / 视频 / 摄像头
3. 需要时点「保存结果」（视频场景会自动落 `result_*.mp4`）
4. 换任务前点「停止检测」释放资源

## 关于权重

仓库里没有随业务发布的正式权重。可直接用：

| 权重 | 类别 |
|---|---|
| `yolov10/yolov10-main/datasets_new/runs/detect/train/weights/best.pt` | 3 分类（合格/外圈破损/固定板破损） |
| `yolov10/yolov10-main/datasets/runs/detect/train2/weights/best.pt` | 4 分类（多"两者都破损"） |

不给 `--model` 时回退 `yolov10n.pt`（COCO 预训练），只能验证界面流程。

需要 torch + ultralytics：`pip install -r requirements-vision.txt`
