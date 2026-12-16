# 基础示例

纯 API 用法示例，单独跑一遍就能理解用法：

```
examples/
├── paddleocr_basic/
│   ├── 识别汉字.py    ← 中文识别（lang='ch'）
│   └── 识别英文.py    ← 英文识别 + 在图上画框标注（lang='en'）
└── threading_basic/
    └── 多线程.py      ← Thread 创建 / 启动 / join
```

运行（图片路径是相对当前目录写的，请在对应子目录下执行）：

```bash
cd examples/paddleocr_basic
uv run python 识别汉字.py
```

| 示例 | 读取的素材 |
|---|---|
| `识别汉字.py` | `data/samples/sample_shi.png` |
| `识别英文.py` | `data/samples/sample_word.png` |
| `多线程.py` | 无 |

## 配套笔记

| 示例 | 笔记 |
|---|---|
| `识别汉字.py` / `识别英文.py` | [PaddleOCR 文字识别与 OpenCV 图像标注详解](../notebooks/PaddleOCR%20文字识别与%20OpenCV%20图像标注详解.md) |
| `多线程.py` | [Python 多线程 threading 详解](../notebooks/Python%20多线程%20threading%20详解.md) |

更接近生产的例子（三路相机取流、HSV 颜色门控、装饰器节流）在 `src/` 里，
对应笔记在 `notebooks/`。
