# 示例素材

这里只放**少量示例数据**，不放代码，也不放数据集。

仓库里保留的文件（会随代码一起分发）：

```
data/
├── samples/
│   ├── ocr_demo.csv          ← OCR 结果回放序列（离线回放的演示数据）
│   ├── img.png               ← OCR 样例图
│   ├── sample_shi.png        ← 中文识别样例（examples/paddleocr_basic 使用）
│   ├── sample_word.png       ← 英文识别样例
│   └── site_photos/
│       └── 1.jpg             ← 零件近景示例（含喷码，可用来试 OCR）
```

以下目录**不入库**，需要时本地生成：

| 目录 | 内容 | 如何产生 |
|---|---|---|
| `sample_frames/` | 零件帧图，喂给 `image_to_video.py` | 自行截帧或准备图片 |
| `outputs/` | 检测结果视频 / 截图 | 运行缺陷检测工具后自动生成 |

## 用示例数据试一下

```bash
# 离线回放：不跑 OCR，秒级出结果
uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv

# OCR 基础示例
cd examples/paddleocr_basic && uv run python 识别英文.py
```

## 为什么不带数据集

数据集与训练权重体积大（几 GB 到十几 GB），且属现场数据，不适合放进代码仓库。
准备方式见 README 的「数据与模型」一节。
