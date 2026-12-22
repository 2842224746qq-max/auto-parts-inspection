# 示例素材

只放数据，不放代码。

随仓库分发：

```
data/samples/
├── ocr_demo.csv        离线回放用的 OCR 结果序列
├── img.png             OCR 样例图
├── sample_shi.png      中文识别样例（examples/paddleocr_basic 使用）
├── sample_word.png     英文识别样例
└── site_photos/1.jpg   零件近景示例（含喷码）
```

不入库，本地生成：

| 目录 | 内容 |
|---|---|
| `sample_frames/` | 零件帧图，`image_to_video.py` 的输入 |
| `outputs/` | 检测结果视频 / 截图 |

```bash
# 离线回放
uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv
# OCR 示例
cd examples/paddleocr_basic && uv run python 识别英文.py
```

数据集与权重体积大且属现场数据，不入库；准备方式见 README「数据与模型」。
