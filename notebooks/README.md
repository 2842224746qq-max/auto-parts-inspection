# 学习笔记

六篇笔记是这套系统的**技术底座**：每一项技术先单独做原型、写笔记，再走进生产代码。
笔记里的示例代码在 `src/` 里都能找到对应的"生产版"实现。

| 笔记 | 讲了什么 | 对应的生产代码 |
|---|---|---|
| [海康威视工业相机 HKCamera 类代码详解](海康威视工业相机%20HKCamera%20类代码详解.md) | MVS SDK、`ctypes` 结构体、Bayer→RGB、参数读写、资源释放 | `src/common/hk_camera.py` |
| [PaddleOCR 文字识别与 OpenCV 图像标注详解](PaddleOCR%20文字识别与%20OpenCV%20图像标注详解.md) | OCR 初始化、结果结构（四点坐标/文本/置信度）、绘制多边形与文字 | 混料校验的 OCR 主流程 |
| [Python 正则表达式实战：字符串切分、匹配与列表提取](Python%20正则表达式实战：字符串切分、匹配与列表提取详解.md) | 前瞻断言、`compile`/`match`、列表 `extend` | `src/common/code_filter.py` |
| [Python 装饰器详解：每调用 N 次执行一次指定函数](Python%20装饰器详解：每调用%20N%20次执行一次指定函数.md) | 带参数装饰器、闭包计数器 | `src/mixing_check/main.py::execute_after_n_calls` |
| [OpenCV 实战：基于 HSV 颜色空间的牛皮纸箱检测](OpenCV%20实战：基于%20HSV%20颜色空间的牛皮纸箱检测.md) | BGR→HSV、`inRange` 掩码、像素占比判定 | `src/mixing_check/main.py::_performOCR3`（牛皮纸门控） |
| [Python 多线程 threading 详解](Python%20多线程%20threading%20详解.md) | `Thread` 创建/启动、`join`、守护线程 | 相机定期重连线程、检测线程 |

## 阅读顺序建议

零基础按此顺序：**多线程 → 正则 → 装饰器 → OpenCV(HSV) → PaddleOCR → 海康相机**。
先易后难，且前面几篇是后面代码的前置知识。

## 说明

- 笔记是 markdown，内嵌完整代码与 mermaid 流程图，用支持 mermaid 的编辑器（VS Code / Typora / Obsidian）看效果最好
- 笔记写于代码成型过程中，**可能滞后于 `src/` 的当前实现**；以 `src/` 与 `docs/` 为准
