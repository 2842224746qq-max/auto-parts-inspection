# 技术笔记

六篇笔记对应 `src/` 里的实现，按由易到难排列。

| 笔记 | 内容 | 对应代码 |
|---|---|---|
| [Python 多线程 threading 详解](Python%20多线程%20threading%20详解.md) | Thread 创建 / join / 守护线程 | 摄像头重连线程、检测线程 |
| [Python 正则表达式实战](Python%20正则表达式实战：字符串切分、匹配与列表提取详解.md) | 前瞻断言、`compile` / `match`、列表提取 | `common/code_filter.py` |
| [Python 装饰器详解](Python%20装饰器详解：每调用%20N%20次执行一次指定函数.md) | 带参数装饰器、闭包计数器 | `engine.py::_CallGate` |
| [OpenCV 实战：HSV 牛皮纸箱检测](OpenCV%20实战：基于%20HSV%20颜色空间的牛皮纸箱检测.md) | BGR→HSV、`inRange`、像素占比 | `engine.py::kraft_paper_ratio` |
| [PaddleOCR 文字识别与 OpenCV 图像标注](PaddleOCR%20文字识别与%20OpenCV%20图像标注详解.md) | OCR 结果结构、绘制多边形与文字 | 混料校验 OCR 主流程 |
| [海康威视工业相机 HKCamera 类代码详解](海康威视工业相机%20HKCamera%20类代码详解.md) | MVS SDK、ctypes、Bayer→RGB、资源释放 | `common/hk_camera.py` |

内嵌代码与 mermaid 流程图，用支持 mermaid 的编辑器查看效果更好。
笔记可能滞后于当前实现，以 `src/` 与 `docs/` 为准。
