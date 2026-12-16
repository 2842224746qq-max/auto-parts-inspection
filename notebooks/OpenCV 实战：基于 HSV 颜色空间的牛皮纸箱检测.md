# **OpenCV 实战：基于 HSV 颜色空间的牛皮纸箱检测**

## **一、代码整体功能**

这段代码使用 Python、OpenCV 和 NumPy 实现基于摄像头的实时颜色检测。

程序通过摄像头获取实时画面，将图像从 BGR 颜色空间转换为 HSV 颜色空间，然后根据设定的 HSV 阈值筛选牛皮纸颜色。
最后，通过统计符合颜色条件的像素数量，计算其在整张图像中的占比。当颜色占比达到 20% 时，输出检测结果。

### **1.1 核心实现流程**

1. 导入 OpenCV 和 NumPy 库。
2. 打开电脑摄像头。
3. 实时读取摄像头画面。
4. 将 BGR 图像转换为 HSV 图像。
5. 设置牛皮纸颜色的 HSV 范围。
6. 使用 `cv2.inRange()` 生成二值掩码。
7. 统计掩码中的白色像素数量。
8. 计算符合颜色条件的像素占比。
9. 根据占比判断是否检测到牛皮纸箱。
10. 按下 ESC 键退出程序。

### **1.2 程序流程图**

```mermaid
flowchart TD
    A[开始] --> B[导入 OpenCV 和 NumPy]
    B --> C[打开摄像头]
    C --> D[读取摄像头画面]
    D --> E[BGR 转换为 HSV]
    E --> F[设置颜色阈值范围]
    F --> G[生成二值掩码]
    G --> H[统计白色像素数量]
    H --> I[计算颜色占比]
    I --> J{颜色占比是否 >= 20%？}
J -- 是 --> K[检测到牛皮纸箱]
J -- 否 --> L
K --> L
L[显示图像] --> M{是否按下 ESC？}
M -- 是 --> N[释放资源]
M -- 否 --> D
N --> O[结束]
```

## **二、完整代码**

```python
import cv2
import numpy as np

# 打开摄像头
cap = cv2.VideoCapture(0)
while True:
    try:
        # 读取摄像头画面
        ret, frame3 = cap.read()
        # 将 BGR 图像转换为 HSV 图像
        hsv_image = cv2.cvtColor(frame3, cv2.COLOR_BGR2HSV)
        # 定义牛皮纸颜色的 HSV 范围
        lower_brown = np.array([10, 30, 30])  # 最小颜色值
        upper_brown = np.array([30, 255, 255])  # 最大颜色值
        # 根据颜色范围进行筛选，生成二值掩码
        mask = cv2.inRange(hsv_image, lower_brown, upper_brown)
        # 显示颜色检测掩码
        cv2.imshow('mask', mask)
        # 统计掩码中白色像素的数量
        white_pixels = np.sum(mask == 255)
        # 计算图像的总像素数
        total_pixels = mask.shape[0] * mask.shape[1]
        # 计算符合颜色条件的像素占比
        color_percentage = (white_pixels / total_pixels) * 100
        # 判断颜色占比是否达到 20%
        if color_percentage >= 20:
            print("检测到牛皮纸箱")
    except:
        pass

# 释放摄像头资源及关闭窗口
cap.release()
cv2.destroyAllWindows()
```

## **三、逐行代码详解**

### **3.1 导入第三方库**

```python
import cv2
import numpy as np
```

这里导入了两个第三方库：OpenCV 和 NumPy。

**1. OpenCV**
OpenCV 是一个开源计算机视觉库，主要用于图像处理和计算机视觉任务。
在 Python 中通常使用 `cv2` 调用 OpenCV 的功能。

常见应用：

- 图像读取与保存。
- 视频读取与处理。
- 摄像头实时画面获取。
- 图像颜色空间转换。
- 边缘检测。
- 轮廓检测。
- 目标识别。

本程序中，OpenCV 主要负责摄像头读取、颜色空间转换、颜色筛选和图像显示。

**2. NumPy**
NumPy 是 Python 中常用的科学计算库，主要用于处理多维数组和矩阵运算。
在图像处理中，一张图片本质上可以看作一个多维数组。

本程序使用 NumPy 创建 HSV 颜色范围：

```python
lower_brown = np.array([10, 30, 30])
upper_brown = np.array([30, 255, 255])
```

同时使用 NumPy 统计掩码中的白色像素数量。

### **3.2 打开摄像头**

```python
cap = cv2.VideoCapture(0)
```

使用 OpenCV 的 `VideoCapture()` 函数打开摄像头。

语法：

```python
cv2.VideoCapture(index)
```

参数说明：

| 参数      | 含义        |
|---------|-----------|
| `index` | 摄像头设备编号   |
| `0`     | 默认摄像头     |
| `1`     | 通常为第二个摄像头 |

例如：

```python
cap = cv2.VideoCapture(0)
```

表示打开电脑默认摄像头。

这里的 `cap` 是一个 VideoCapture 对象，用于管理摄像头视频流。
后续通过 `cap.read()` 不断获取摄像头画面。

### **3.3 创建无限循环**

```python
while True:
```

这里使用 Python 的 `while` 循环。
`while True` 表示只要条件为真，就会一直执行循环体中的代码。

由于摄像头获取的是连续视频流，因此需要不断读取新的画面。

例如：

```
第 1 次循环：获取第 1 帧画面
第 2 次循环：获取第 2 帧画面
第 3 次循环：获取第 3 帧画面
第 4 次循环：获取第 4 帧画面
...
```

每执行一次循环，就会读取一帧新的画面，并进行一次颜色识别。

### **3.4 使用 try-except 捕获异常**

```python
try:
    ret, frame3 = cap.read()
```

这里使用 Python 的异常处理机制。

基本语法：

```python
try:
# 可能出现异常的代码
except Exception as e:
# 出现异常后执行的代码
```

本程序使用：

```python
ret, frame3 = cap.read()
```

读取摄像头画面。

`cap.read()` 会返回两个值：

| 返回值      | 含义       |
|----------|----------|
| `ret`    | 是否成功读取图像 |
| `frame3` | 读取到的视频帧  |

其中：

- `ret = True`：读取成功。
- `ret = False`：读取失败。
- `frame3`：当前获取的视频帧，通常是 NumPy 数组。

例如：

```python
ret, frame = cap.read()
if ret:
    print("读取成功")
else:
    print("读取失败")
```

注意：原始代码没有判断 `ret` 是否为 `True`，如果摄像头读取失败，后续颜色空间转换可能出现异常。

### **3.5 BGR 转换为 HSV**

```python
hsv_image = cv2.cvtColor(frame3, cv2.COLOR_BGR2HSV)
```

这是整个程序中非常重要的一步。
它的作用是将摄像头获取的图像从 BGR 颜色空间转换为 HSV 颜色空间。

**1. 什么是 BGR？**
BGR 是 OpenCV 默认使用的颜色表示方式。
它由三个颜色通道组成：

| 字母 | 英文    | 中文 |
|----|-------|----|
| B  | Blue  | 蓝色 |
| G  | Green | 绿色 |
| R  | Red   | 红色 |

例如：

```python
pixel = [255, 0, 0]
```

在 OpenCV 的 BGR 颜色空间中，它表示蓝色。

**2. 什么是 HSV？**
HSV 是一种更符合人类感知颜色方式的颜色空间。
它由三个通道组成：

| 参数 | 英文名称       | 含义           |
|----|------------|--------------|
| H  | Hue        | 色相，表示颜色种类    |
| S  | Saturation | 饱和度，表示颜色鲜艳程度 |
| V  | Value      | 明度，表示颜色明暗程度  |

**3. 为什么要转换为 HSV？**
因为本程序的目标是识别牛皮纸颜色。
如果直接使用 BGR 颜色空间进行筛选，需要同时考虑蓝、绿、红三个通道的变化。
而 HSV 可以将颜色种类与明暗程度分开，更方便进行颜色范围筛选。

**4. OpenCV 中 HSV 的取值范围**

| 通道 | 取值范围  |
|----|-------|
| H  | 0～179 |
| S  | 0～255 |
| V  | 0～255 |

注意：OpenCV 中的 H 通道范围是 0～179，而不是常见的 0～360 度。

### **3.6 定义牛皮纸颜色范围**

```python
lower_brown = np.array([10, 30, 30])
upper_brown = np.array([30, 255, 255])
```

这里使用 NumPy 创建两个数组，用于定义牛皮纸颜色的 HSV 筛选范围。

**1. lower_brown**

```python
lower_brown = np.array([10, 30, 30])
```

表示颜色筛选的下限。
三个数值分别代表：

```
H = 10
S = 30
V = 30
```

**2. upper_brown**

```python
upper_brown = np.array([30, 255, 255])
```

表示颜色筛选的上限。
三个数值分别代表：

```
H = 30
S = 255
V = 255
```

**3. 两个数组共同确定颜色范围**
因此，本程序筛选的 HSV 范围为：

$$
10 \leq H \leq 30 \
30 \leq S \leq 255 \
30 \leq V \leq 255
$$


也就是说，只有三个通道同时满足对应范围的像素，才会被认定为符合颜色条件。

注意：这里的范围只是初始经验值，并不代表所有牛皮纸都符合这个范围。实际项目中需要根据摄像头画面调整阈值。

### **3.7 使用 cv2.inRange() 进行颜色检测**

```python
mask = cv2.inRange(hsv_image, lower_brown, upper_brown)
```

这是整个颜色识别程序的核心操作之一。
`cv2.inRange()` 的作用是根据指定的颜色范围生成二值掩码。

语法：

```python
cv2.inRange(src, lowerb, upperb)
```

参数说明：

| 参数       | 含义   |
|----------|------|
| `src`    | 输入图像 |
| `lowerb` | 颜色下限 |
| `upperb` | 颜色上限 |

返回值是一个二值图像，也称为 Mask（掩码）。

**1. 什么是掩码？**
掩码是一种用于筛选图像区域的二值图像。
在 OpenCV 中，`inRange()` 会对图像中的每个像素进行判断：

- 满足颜色范围：像素值设置为 255。
- 不满足颜色范围：像素值设置为 0。

因此，最终生成的图像只有黑色和白色。

**2. 掩码的工作原理**
假设图像中存在三个像素：

```python
pixel1 = [20, 100, 150]
pixel2 = [50, 100, 150]
pixel3 = [15, 200, 200]
```

设置的颜色范围为：

```python
lower_brown = np.array([10, 30, 30])
upper_brown = np.array([30, 255, 255])
```

那么：

| 像素       | 是否符合范围 | 掩码结果    |
|----------|--------|---------|
| `pixel1` | 符合     | 255（白色） |
| `pixel2` | 不符合    | 0（黑色）   |
| `pixel3` | 符合     | 255（白色） |

最终掩码：

```python
mask = np.array([
    [255, 0, 255]
])
```

这样就完成了对指定颜色的筛选。

### **3.8 显示掩码图像**

```python
cv2.imshow('mask', mask)
```

这里使用 OpenCV 的 `imshow()` 函数显示图像。

语法：

```python
cv2.imshow(window_name, image)
```

参数说明：

- `window_name`：窗口名称。
- `image`：需要显示的图像。

本程序：

```python
cv2.imshow('mask', mask)
```

表示创建一个名为 `mask` 的窗口，并显示刚刚生成的二值掩码。

运行程序后：

- 白色区域：符合牛皮纸颜色范围。
- 黑色区域：不符合牛皮纸颜色范围。

### **3.9 统计白色像素数量**

```python
white_pixels = np.sum(mask == 255)
```

这行代码的作用是统计掩码中白色像素的数量。
这里涉及两个重要知识点：

1. NumPy 布尔数组。
2. NumPy 的 `sum()` 函数。

**1. mask == 255**

```python
mask == 255
```

它会逐个判断掩码中的像素是否等于 255。

例如：

```python
mask = np.array([
    [255, 0, 255],
    [0, 255, 0]
])
```

执行：

```python
mask == 255
```

得到：

```python
array([
    [True, False, True],
    [False, True, False]
])
```

这里得到的是一个布尔数组。

其中：

- `True`：符合条件。
- `False`：不符合条件。

**2. np.sum()**
NumPy 在计算时，会将：

```
True 视为 1
False 视为 0
```

因此：

```python
np.sum(mask == 255)
```

等价于统计所有满足条件的像素数量。

例如：

```python
mask = np.array([
    [255, 0, 255],
    [0, 255, 0]
])
white_pixels = np.sum(mask == 255)
print(white_pixels)
```

输出：

```
3
```

### **3.10 计算图像总像素数量**

```python
total_pixels = mask.shape[0] * mask.shape[1]
```

这行代码用于计算整张图像包含多少个像素。

首先了解：

```python
mask.shape
```

`shape` 是 NumPy 数组的一个属性，用于获取数组各个维度的大小。

例如：

```python
print(mask.shape)
```

输出：

```
(480, 640)
```

说明：

- `mask.shape[0]`：图像高度，为 480。
- `mask.shape[1]`：图像宽度，为 640。

因此：

```python
total_pixels = mask.shape[0] * mask.shape[1]
```

就等于：
$$ 总像素数 = 图像高度 \times 图像宽度 $$

例如：
$$ 480 \times 640 = 307200 $$
也就是说，这张图像总共有 307200 个像素。

### **3.11 计算牛皮纸颜色占比**

```python
color_percentage = (white_pixels / total_pixels) * 100
```

这行代码用于计算符合牛皮纸颜色范围的像素占整张图像的百分比。

计算公式：
$$ 颜色占比 = \frac{白色像素数量}{总像素数量} \times 100\% $$

例如：

```python
white_pixels = 61440
total_pixels = 307200
color_percentage = (white_pixels / total_pixels) * 100
print(color_percentage)
```

输出：

```
20.0
```

表示图像中有 20% 的像素符合设置的 HSV 颜色范围。

注意：这里计算的是符合颜色阈值的像素占比，并不是真正意义上的牛皮纸箱面积占比。

### **3.12 判断是否检测到牛皮纸箱**

```python
if color_percentage >= 20:
    print("检测到牛皮纸箱")
```

这里使用 Python 的条件判断语句。

判断条件：

```python
color_percentage >= 20
```

表示颜色占比是否大于或等于 20%。

如果满足条件，就执行：

```python
print("检测到牛皮纸箱")
```

否则，不执行任何操作，继续下一轮循环。

| 颜色占比  | 判断结果 |
|-------|------|
| 5%    | 不检测  |
| 10%   | 不检测  |
| 19.9% | 不检测  |
| 20%   | 检测到  |
| 35%   | 检测到  |
| 60%   | 检测到  |

这里的 20 是人为设置的阈值，可以根据实际场景调整。

### **3.13 显示原始图像**

```python
cv2.imshow('Filtered Image1', frame3)
```

这里再次使用 `imshow()` 显示摄像头获取的原始画面。
窗口名称为 `Filtered Image1`。

需要注意：虽然窗口名称中包含 `Filtered`，但实际上显示的是原始图像 `frame3`，并没有经过颜色过滤。

如果希望显示真正的颜色筛选结果，可以使用：

```python
filtered_image = cv2.bitwise_and(
    frame3,
    frame3,
    mask=mask
)
cv2.imshow('Filtered Image', filtered_image)
```

这样只有符合颜色范围的区域会保留原始颜色，其余区域会变黑。

### **3.14 监听键盘输入**

```python
if cv2.waitKey(1) == 27:
    break
```

这里使用 `waitKey()` 监听键盘输入，实现程序退出功能。

语法：

```python
cv2.waitKey(delay)
```

参数说明：

- `delay`：等待键盘输入的时间，单位为毫秒。

本程序：

```python
cv2.waitKey(1)
```

表示等待约 1 毫秒，并获取键盘输入。

其中：

```
27
```

是 ESC 键对应的键码。

因此：

```python
if cv2.waitKey(1) == 27:
    break
```

表示如果用户按下 ESC 键，就执行 `break`，结束当前的 `while` 循环。

### **3.15 释放摄像头资源**

```python
cap.release()
cv2.destroyAllWindows()
```

这两行代码用于清理程序运行过程中占用的资源。

**1. cap.release()**
作用：释放摄像头资源。
如果程序使用摄像头获取视频流，在结束时应该释放摄像头，否则可能导致摄像头资源一直被占用。

**2. cv2.destroyAllWindows()**
作用：关闭所有由 OpenCV 创建的显示窗口。

资源释放是实际项目开发中非常重要的一个环节。

## **四、核心知识点总结**

### **4.1 Python 知识点**

| 知识点   | 代码           | 作用       |
|-------|--------------|----------|
| 导入模块  | `import cv2` | 导入第三方库   |
| 无限循环  | `while True` | 持续处理视频帧  |
| 异常处理  | `try-except` | 捕获程序异常   |
| 条件判断  | `if`         | 根据条件执行代码 |
| 循环控制  | `break`      | 跳出循环     |
| 布尔值   | `True`       | 表示真      |
| 比较运算符 | `>=`         | 判断大小关系   |

### **4.2 NumPy 知识点**

| 知识点  | 代码            | 作用          |
|------|---------------|-------------|
| 数组创建 | `np.array()`  | 创建 NumPy 数组 |
| 数组属性 | `mask.shape`  | 获取图像尺寸      |
| 条件筛选 | `mask == 255` | 判断像素是否符合条件  |
| 数组求和 | `np.sum()`    | 统计白色像素数量    |

### **4.3 OpenCV 知识点**

| 函数                        | 作用             |
|---------------------------|----------------|
| `cv2.VideoCapture()`      | 打开摄像头或视频文件     |
| `cap.read()`              | 读取视频帧          |
| `cv2.cvtColor()`          | 转换颜色空间         |
| `cv2.COLOR_BGR2HSV`       | BGR 转 HSV      |
| `cv2.inRange()`           | 根据颜色范围生成掩码     |
| `cv2.imshow()`            | 显示图像           |
| `cv2.waitKey()`           | 监听键盘输入         |
| `cap.release()`           | 释放摄像头资源        |
| `cv2.destroyAllWindows()` | 关闭所有 OpenCV 窗口 |

## **五、原始代码存在的问题及优化建议**

原始代码能够实现基本的颜色检测，但如果应用于真实项目，还存在一些问题。

### **5.1 没有判断摄像头是否成功打开**

原始代码：

```python
cap = cv2.VideoCapture(0)
```

没有判断摄像头是否成功打开。

建议：

```python
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("摄像头打开失败")
    exit()
```

`isOpened()` 用于检查视频捕获对象是否成功初始化。

### **5.2 没有判断图像是否读取成功**

原始代码：

```python
ret, frame3 = cap.read()
```

建议：

```python
ret, frame3 = cap.read()
if not ret:
    print("摄像头读取失败")
    break
```

避免在读取失败时继续执行颜色空间转换。

### **5.3 except: pass 会隐藏异常**

原始代码：

```python
except:
pass
```

这段代码会忽略所有异常，导致程序出现问题时难以定位原因。

建议：

```python
except Exception as e:
print(f"程序发生异常：{e}")
break
```

这样能够输出具体的错误信息。

### **5.4 重复打印检测结果**

原始代码：

```python
if color_percentage >= 20:
    print("检测到牛皮纸箱")
```

因为程序持续循环，所以只要满足条件，就会不断输出检测结果。

可以通过增加状态变量改善：

```python
detected = False
if color_percentage >= 20:
    if not detected:
        print("检测到牛皮纸箱")
    detected = True
else:
    detected = False
```

这样只有从未检测状态变为检测到状态时，才会打印一次。

### **5.5 颜色检测容易受到环境影响**

原始代码：

```python
lower_brown = np.array([10, 30, 30])
upper_brown = np.array([30, 255, 255])
```

虽然可以筛选一定范围内的颜色，但实际检测效果会受到以下因素影响：

- 光照强度。
- 摄像头白平衡。
- 牛皮纸颜色差异。
- 背景颜色。
- 物体与摄像头之间的距离。

因此，实际使用时应该根据摄像头采集的图像调整 HSV 范围。

## **六、优化后的完整代码**

下面是在原始代码基础上进行改进的版本。

主要改进：

1. 增加摄像头打开状态判断。
2. 增加摄像头读取失败判断。
3. 移除没有必要的空异常处理。
4. 增加检测状态控制，避免重复打印。
5. 显示实时颜色占比。
6. 使用 `finally` 确保摄像头资源得到释放。

```python
import cv2
import numpy as np

# ==================== 1. 打开摄像头 ====================
cap = cv2.VideoCapture(0)
# 判断摄像头是否成功打开
if not cap.isOpened():
    print("摄像头打开失败")
    exit()
# 记录当前检测状态
detected = False
try:
    # ==================== 2. 实时读取摄像头画面 ====================
    while True:
        ret, frame = cap.read()
        # 判断图像是否读取成功
        if not ret:
            print("摄像头读取失败")
            break
        # ==================== 3. BGR 转 HSV ====================
        hsv_image = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2HSV
        )
        # ==================== 4. 定义牛皮纸颜色范围 ====================
        lower_brown = np.array([10, 30, 30])
        upper_brown = np.array([30, 255, 255])
        mask = cv2.inRange(hsv_image, lower_brown, upper_brown)
        # 计算占比
        white_pixels = np.sum(mask == 255)
        total_pixels = mask.shape[0] * mask.shape[1]
        color_percentage = (white_pixels / total_pixels) * 100

        # 状态控制，只在切换时打印
        if color_percentage >= 20:
            if not detected:
                print("检测到牛皮纸箱")
            detected = True
        else:
            detected = False

        # 画面上绘制文字，显示占比
        cv2.putText(frame, f"Percent: {color_percentage:.2f}%", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.imshow('mask', mask)
        cv2.imshow('frame', frame)

        if cv2.waitKey(1) == 27:
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
```

## **七、进一步学习：这段代码属于什么技术？**

从计算机视觉的角度来看，这段代码属于：
**基于 HSV 颜色空间的图像分割与简单目标识别。**

它没有使用深度学习模型，而是通过人为设定颜色阈值，实现简单的目标筛选。

整体技术流程：

```mermaid
flowchart TD
    A[摄像头采集图像] --> B[图像预处理]
    B --> C[BGR 转换为 HSV]
    C --> D[颜色阈值筛选]
    D --> E[二值图像分割]
    E --> F[像素数量统计]
    F --> G[阈值判断]
    G --> H[输出结果]
```

这类技术常见于：

- 工业流水线颜色检测。
- 产品颜色分类。
- 简单物体定位。
- 颜色标记识别。
- 交通信号灯颜色识别。
- 特定颜色物体的区域提取。

### **7.1 后续可以学习的 OpenCV 知识**

| 学习方向 | 主要知识             | 学习目的       |
|------|------------------|------------|
| 图像基础 | 图像读取、显示、保存       | 掌握基本图像操作   |
| 颜色空间 | RGB、BGR、HSV、灰度图  | 理解不同颜色表示方式 |
| 图像分割 | `inRange()`、Mask | 提取指定颜色区域   |
| 图像处理 | 腐蚀、膨胀、开运算、闭运算    | 去除噪声       |
| 轮廓检测 | `findContours()` | 获取物体边界     |
| 几何特征 | 面积、周长、外接矩形       | 分析物体形状     |
| 目标检测 | YOLO             | 识别不同类别的物体  |

## **八、总结**

这段代码的核心思想可以概括为：

1. 使用 OpenCV 获取摄像头实时画面。
2. 将 BGR 图像转换为 HSV 图像。
3. 使用 `cv2.inRange()` 根据颜色阈值生成二值掩码。
4. 使用 NumPy 统计掩码中的白色像素数量。
5. 计算符合颜色条件的像素占整张图像的比例。
6. 根据 20% 的阈值判断是否检测到牛皮纸箱。

其中，最值得掌握的三个核心操作是：
**1. 颜色空间转换**

```python
hsv_image = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
```

**2. 颜色范围筛选**

```python
mask = cv2.inRange(hsv_image, lower_brown, upper_brown)
```

**3. 白色像素统计**

```python
white_pixels = np.sum(mask == 255)
```

掌握这三个核心知识点，就可以进一步尝试独立编写简单的颜色识别程序。