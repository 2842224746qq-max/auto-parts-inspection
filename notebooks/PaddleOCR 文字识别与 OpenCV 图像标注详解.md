# PaddleOCR 文字识别与 OpenCV 图像标注详解

## 一、代码功能概述

这段代码实现两大功能：

1. 图片文字识别：使用 PaddleOCR 识别图片中的中文/英文，提取识别文本。
2. 文字区域可视化：结合 OpenCV + NumPy，对文字区域绘制矩形轮廓，在原图标注识别结果。

### 涉及核心知识点

| 工具/函数             | 说明          |
|-------------------|-------------|
| PaddleOCR         | OCR文字识别工具   |
| `PaddleOCR()`     | 初始化OCR模型    |
| `ocr()`           | 执行文字识别      |
| `cv2.imread()`    | 读取图片        |
| `np.array()`      | 坐标数据类型转换    |
| `reshape()`       | 调整数组维度形状    |
| `cv2.polylines()` | 绘制文字区域多边形轮廓 |
| `cv2.putText()`   | 在图像上绘制文字    |
| `cv2.imshow()`    | 显示图像        |
| `cv2.waitKey()`   | 等待键盘输入      |

---

## 二、第一部分：中文文字识别

### 2.1 完整代码

```python
from paddleocr import PaddleOCR

# 初始化 OCR 模型
ocr = PaddleOCR(
    use_angle_cls=False,
    use_gpu=True,
    show_log=False,
    lang='ch'
)

img_path = r"../../data/sample_shi.png"
# 执行文字识别
result = ocr.ocr(img_path, cls=False)

print(result)
# 提取识别出的文字
for line in result[0]:
    print(line[1][0])
```

### 2.2 导入模块

```python
from paddleocr import PaddleOCR
```

导入`PaddleOCR`类。PaddleOCR是光学字符识别工具，识别后返回**文字坐标、文本内容、置信度**。

### 2.3 初始化OCR对象

```python
ocr = PaddleOCR(
    use_angle_cls=False,
    use_gpu=True,
    show_log=False,
    lang='ch'
)
```

参数说明：

| 参数                    | 作用                         |
|-----------------------|----------------------------|
| `use_angle_cls=False` | 关闭文字方向分类，不处理旋转文字           |
| `use_gpu=True`        | 使用GPU加速（无GPU时改为False）      |
| `show_log=False`      | 关闭控制台冗余日志输出                |
| `lang='ch'`           | 加载中文识别模型；英文识别改为`lang='en'` |

### 2.4 指定图片路径

```python
img_path = r"../../data/sample_shi.png"
```

`r""`原始字符串，规避Windows路径`\`转义问题。

### 2.5 执行OCR识别

```python
result = ocr.ocr(img_path, cls=False)
```

- 入参：图片文件路径
- `cls=False`：不启用方向分类
- 返回值结构：

```python
[
    [
        [
            [[x1, y1], [x2, y2], [x3, y3], [x4, y4]],
            ("识别文字", 0.98)
        ]
    ]
]
```

| 字段           | 含义          |
|--------------|-------------|
| `result[0]`  | 第一张图的全部识别结果 |
| `line[0]`    | 文字框四个顶点坐标   |
| `line[1][0]` | 识别到的文字      |
| `line[1][1]` | 识别置信度（0~1）  |

### 2.6 提取识别文字

```python
print(result)
for line in result[0]:
    print(line[1][0])
```

- `print(result)`：打印完整结果（坐标+文本+置信度）
- 循环遍历，只提取文本内容

---

## 三、第二部分：英文文字识别与区域标注

### 3.1 完整代码

```python
import cv2
import numpy as np
from paddleocr import PaddleOCR

img_path = r"../../data/sample_word.png"

# 初始化 OCR 模型
ocr = PaddleOCR(
    use_angle_cls=True,
    use_gpu=True,
    show_log=False,
    lang='en'
)

# 读取图片
frame = cv2.imread(img_path)
# 执行 OCR 识别
result = ocr.ocr(frame, cls=True)

if result and result[0] is not None:
    for line in result[0]:
        # 转换为整数坐标
        pts_int = np.array(line[0], dtype=np.int32)
        # 调整坐标数组形状
        pts = pts_int.reshape((-1, 1, 2))
        # 绘制文字区域轮廓
        cv2.polylines(
            frame,
            [pts],
            isClosed=True,
            color=(147, 20, 255),
            thickness=2
        )
        # 绘制识别文字
        cv2.putText(
            frame,
            line[1][0],
            tuple(pts_int[0]),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            3
        )
    # 显示图片
    cv2.imshow('x', frame)
    cv2.waitKey(0)
```

> 修正：`if not None in result:` → `if result and result[0] is not None:`，判断逻辑更规范

### 3.2 导入模块

```python
import cv2
import numpy as np
from paddleocr import PaddleOCR
```

| 模块          | 作用           |
|-------------|--------------|
| `cv2`       | 图像读取、绘制、窗口显示 |
| `numpy`     | 坐标数组转换、维度变换  |
| `PaddleOCR` | 文字识别         |

### 3.3 初始化OCR模型

```python
ocr = PaddleOCR(
    use_angle_cls=True,
    use_gpu=True,
    show_log=False,
    lang='en'
)
```

- `use_angle_cls=True`：开启方向分类，支持识别旋转文字
- `lang='en'`：英文识别模型

### 3.4 读取图片

```python
frame = cv2.imread(img_path)
```

OpenCV读取图像默认通道顺序：**BGR**，不是RGB。返回numpy数组。

### 3.5 执行文字识别

```python
result = ocr.ocr(frame, cls=True)
```

传入**图像数组frame**（区别于第一部分传入文件路径），两种传参方式都支持。

### 3.6 结果判断与遍历

```python
if result and result[0] is not None:
    for line in result[0]:
```

遍历单张图片每一条识别结果，`line`包含坐标、文本、置信度。

---

## 四、NumPy坐标处理

### 4.1 转为整数坐标

```python
pts_int = np.array(line[0], dtype=np.int32)
```

OCR返回浮点数坐标，OpenCV绘图函数只接收整数像素坐标。

示例：

```python
# 原始浮点坐标
[[100.5, 50.2], [200.8, 50.2], [200.8, 80.6], [100.5, 80.6]]
# 转换后int32
[[100, 50], [200, 50], [200, 80], [100, 80]]
```

### 4.2 reshape 调整数组形状

```python
pts = pts_int.reshape((-1, 1, 2))
```

- 原始shape：`(4,2)` → 4个点，每个点x、y
- 变换后shape：`(4,1,2)`
- 为什么变换：`cv2.polylines()` 要求轮廓格式为 `(N,1,2)`
- `-1`：自动推导该维度长度

示例验证：

```python
import numpy as np

pts_int = np.array([
    [100, 50],
    [200, 50],
    [200, 80],
    [100, 80]
], dtype=np.int32)
pts = pts_int.reshape((-1, 1, 2))
print(pts.shape)  # 输出 (4,1,2)
```

---

## 五、OpenCV绘制文字区域

### 5.1 cv2.polylines 绘制多边形框

```python
cv2.polylines(
    frame,
    [pts],
    isClosed=True,
    color=(147, 20, 255),
    thickness=2
)
```

参数说明：

| 参数              | 作用                |
|-----------------|-------------------|
| `frame`         | 原图                |
| `[pts]`         | 轮廓数组，外层列表代表一组轮廓集合 |
| `isClosed=True` | 首尾点相连，闭合框         |
| `color=(B,G,R)` | OpenCV BGR颜色      |
| `thickness=2`   | 线条粗细              |

### 5.2 cv2.putText 绘制识别文本

```python
cv2.putText(
    frame,
    line[1][0],
    tuple(pts_int[0]),
    cv2.FONT_HERSHEY_SIMPLEX,
    1,
    (0, 0, 255),
    3
)
```

参数说明：

| 参数                         | 作用               |
|----------------------------|------------------|
| `frame`                    | 绘图图像             |
| `line[1][0]`               | 要绘制的文字           |
| `tuple(pts_int[0])`        | 文字左上角起点，必须是tuple |
| `cv2.FONT_HERSHEY_SIMPLEX` | 字体               |
| `1`                        | 字体缩放系数           |
| `(0,0,255)`                | BGR红色            |
| `3`                        | 文字笔画粗细           |

> 注意：OpenCV自带字体**不支持中文渲染**，适合英文标注。

---

## 六、OpenCV图像显示

```python
cv2.imshow('x', frame)
cv2.waitKey(0)
```

- `cv2.imshow(窗口名, 图像)`：弹出窗口展示图片
- `cv2.waitKey(0)`：0=无限等待按键；大于0=等待指定毫秒

---

## 七、两段代码对比

| 对比项    | 第一部分（中文识别）               | 第二部分（英文标注）              |
|--------|--------------------------|-------------------------|
| 识别语言   | 中文                       | 英文                      |
| lang参数 | `lang='ch'`              | `lang='en'`             |
| 方向分类   | 关闭 `use_angle_cls=False` | 开启 `use_angle_cls=True` |
| 图像输入   | 文件路径                     | numpy图像数组               |
| NumPy  | 不使用                      | 坐标转换、reshape            |
| OpenCV | 不使用                      | 绘制轮廓+文字、显示图片            |
| 输出结果   | 控制台打印纯文本                 | 带标注框的可视化图片              |

---

## 八、核心知识点汇总

| 知识点      | 代码                | 作用               |
|----------|-------------------|------------------|
| OCR模型初始化 | `PaddleOCR()`     | 创建识别模型，配置参数      |
| 执行识别     | `ocr.ocr()`       | 文字识别，返回坐标+文本+置信度 |
| 读取图像     | `cv2.imread()`    | 加载图片为BGR数组       |
| 数组转换     | `np.array()`      | 浮点坐标转int像素坐标     |
| 数组变形     | `reshape()`       | 适配polylines输入格式  |
| 绘制轮廓     | `cv2.polylines()` | 画出文字包围框          |
| 绘制文本     | `cv2.putText()`   | 在图上打印识别结果        |
| 图像显示     | `cv2.imshow()`    | 弹出图像窗口           |
| 按键等待     | `cv2.waitKey()`   | 控制窗口停留           |

---

## 九、整体流程总结

1. **仅提取文字流程**

    ```mermaid
    flowchart TD
        A[读取图片路径] --> B[PaddleOCR识别]
        B --> C[解析返回结果]
        C --> D[提取文本内容]
        D --> E[控制台输出文字]
    ```
2. **识别+可视化标注流程**

   ```mermaid
   flowchart TD
       A[读取图片为数组] --> B[PaddleOCR识别]
       B --> C[拿到坐标与文本]
       C --> D[NumPy转换、重塑坐标]
   D --> E[cv2.polylines绘制框]
   E --> F[cv2.putText绘制文字]
   F --> G[显示标注完成的图片]
   ```

适用场景：文档识别、票据信息提取、截图文字提取、表单识别、自动化数据采集等。

如果你需要，我可以把这篇和前面HSV牛皮纸箱检测文档合并成一份大的md。