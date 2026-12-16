# 海康威视工业相机 HKCamera 类代码详解

## 一、代码功能概述

这段代码基于海康威视 MVS SDK，将工业相机操作封装为 `HKCamera` 类，方便外部调用。
实现功能：

1. 枚举 GigE 网口相机，支持按索引或指定IP选择设备
2. 创建相机句柄、打开相机、设置GigE心跳超时
3. 启动图像采集，分配图像缓冲区
4. 读写相机参数（示例：曝光时间）
5. 原始Bayer图像转RGB（OpenCV）
6. 在画面上叠加运行参数信息
7. 安全释放相机硬件资源

> 核心知识点：Python面向对象封装、海康MVS SDK、ctypes、NumPy、OpenCV图像处理

## 二、导入模块与SDK路径配置

```python
import sys
import cv2
import numpy as np

# 添加MVS SDK Python接口目录到模块搜索路径
sys.path.append(r"D:\Lenovo\AppData\MVS\Development\Samples\Python\MvImport")
from MvCameraControl_class import *
```

| 模块                      | 作用                       |
|-------------------------|--------------------------|
| `sys`                   | 修改Python模块搜索路径，加载SDK接口文件 |
| `cv2`                   | 色彩转换、图像文字标注、图像可视化        |
| `numpy`                 | 二进制图像缓冲区转图像数组            |
| `MvCameraControl_class` | 海康SDK封装，提供相机结构体与接口       |

- `r""` 原始字符串：规避Windows路径`\`转义问题
- SDK内提供：`MvCamera`、`MV_CC_DEVICE_INFO`、`MV_GIGE_DEVICE`、`MV_FRAME_OUT_INFO_EX`、`MVCC_INTVALUE`等结构体与常量

## 三、HKCamera类与构造方法

```python
class HKCamera():
    def __init__(self, CameraIdx=0, log_path=None, CameraIp=""):
        self.name = "HKCamera"
        self.camera = None  # 相机句柄对象
        self.nDataSize = 0  # 图像缓冲区大小
        self.pData = None  # 图像数据缓冲区
        self.stFrameInfo = None  # 帧信息结构体（宽、高、像素格式等）
```

### 构造参数说明

| 参数              | 含义                |
|-----------------|-------------------|
| `CameraIdx=0`   | 相机索引，默认选中第0台设备    |
| `log_path=None` | SDK日志保存路径，不传则关闭日志 |
| `CameraIp=""`   | 指定相机IP，优先按IP匹配相机  |

- `self`：实例对象标识，在类的各个成员方法之间共享成员变量

## 四、设备枚举、IP匹配、相机打开逻辑

### 4.1 静态方法：枚举GigE相机

```python
@staticmethod
def enum_devices():
    """只枚举GigE网口相机"""
    cameraType = MV_GIGE_DEVICE
    deviceList = MV_CC_DEVICE_INFO_LIST()
    ret = MvCamera.MV_CC_EnumDevices(cameraType, deviceList)
    if ret != 0:
        raise Exception("enum devices fail! ret[0x%x]" % ret)
    return deviceList
```

- `@staticmethod`：静态方法，不依赖实例，可直接 `HKCamera.enum_devices()` 调用
- `MV_GIGE_DEVICE`：限定只扫描网口相机，不扫描USB相机
- 返回设备列表结构体，包含所有在线GigE相机信息

### 4.2 IP地址解析与设备选择

SDK底层将IP保存为**32位无符号整数**，通过位运算拆分出4段IP：

```python
nip1 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0xff000000) >> 24)
nip2 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x00ff0000) >> 16)
nip3 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x0000ff00) >> 8)
nip4 = (mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x000000ff)
Devip = "%d.%d.%d.%d" % (nip1, nip2, nip3, nip4)
```

- `& 0xff000000`：按位与，取出最高字节
- `>> 24`：右移24位，把高字节放到低8位
- `cast + POINTER + contents`：ctypes指针转换，取出C结构体内容

```python
mvcc_dev_info = cast(
    deviceList.pDeviceInfo[i],
    POINTER(MV_CC_DEVICE_INFO)
).contents
```

- `cast`：指针类型强制转换
- `POINTER`：声明指针类型
- `contents`：读取指针指向的结构体数据

匹配逻辑：

- 传入`CameraIp`：遍历设备列表，匹配IP，找到目标相机下标
- 未传入IP：直接使用`CameraIdx`索引
- 找不到目标相机：主动`raise`抛出异常，中断初始化

### 4.3 open_camera 打开相机

```python
def open_camera(self, deviceList, CameraIdx, log_path):
    camera = MvCamera()
    stDeviceList = cast(
        deviceList.pDeviceInfo[CameraIdx],
        POINTER(MV_CC_DEVICE_INFO)
    ).contents
    if log_path is not None:
        ret = camera.MV_CC_SetSDKLogPath(log_path)
        if ret != 0:
            raise Exception("set Log path fail! ret[0x%x]" % ret)
        ret = camera.MV_CC_CreateHandle(stDeviceList)
    else:
        ret = camera.MV_CC_CreateHandleWithoutLog(stDeviceList)
    if ret != 0:
        raise Exception("create handle fail! ret[0x%x]" % ret)
    ret = camera.MV_CC_OpenDevice(MV_ACCESS_Exclusive, 0)
    if ret != 0:
        raise Exception("open device fail! ret[0x%x]" % ret)
    return camera
```

打开流程：

1. 创建`MvCamera()`相机控制对象
2. 创建句柄：`CreateHandle`（带日志） / `CreateHandleWithoutLog`（无日志）
3. `MV_CC_OpenDevice(MV_ACCESS_Exclusive,0)`：独占模式打开相机，防止多程序抢占

## 五、GigE心跳与资源释放

### 5.1 设置GigE心跳超时

```python
def _set_gige_heartbeat(self, ms: int):
    """设置GigE心跳超时，异常后快速释放连接"""
    if self.camera is None:
        return
    ret = self.camera.MV_CC_SetIntValue("GevHeartbeatTimeout", ms)
    if ret != 0:
        print(f"[warn]设置心跳超时失败 ret=0x{ret:x}")
```

- 心跳用于网络保活；断连超时后SDK自动回收连接
- 错误码用十六进制输出，和MVS手册错误码对照排查

### 5.2 close_camera 释放资源（重点）

```python
def close_camera(self):
    """业务代码必须显式调用，不要依赖__del__析构"""
    if self.camera is None:
        return
    try:
        self.camera.MV_CC_StopGrabbing()
    except Exception:
        pass
    try:
        self.camera.MV_CC_CloseDevice()
    except Exception:
        pass
    try:
        self.camera.MV_CC_DestroyHandle()
    except Exception:
        pass
    self.camera = None
    print("[HKCamera] 相机资源已释放")
```

✅ 固定释放顺序（不可逆）

1. `MV_CC_StopGrabbing()`：停止采集
2. `MV_CC_CloseDevice()`：关闭设备
3. `MV_CC_DestroyHandle()`：销毁句柄

> 加`try-except`：某一步报错不阻断后续资源回收

### 5.3 析构兜底

```python
def __del__(self):
    # 析构不可靠，仅兜底
    self.close_camera()
```

⚠️ 注意：Python垃圾回收时机不确定，**禁止只靠`__del__`释放相机**
推荐写法：

```python
camera = HKCamera(CameraIp="192.168.1.100")
try:
    camera.start_camera()
    # 采集业务逻辑
finally:
    camera.close_camera()
```

## 六、start_camera 启动采集，分配缓冲区

```python
def start_camera(self):
    stParam = MVCC_INTVALUE()
    memset(byref(stParam), 0, sizeof(MVCC_INTVALUE))
    ret = self.camera.MV_CC_GetIntValue("PayloadSize", stParam)
    if ret != 0:
        raise Exception("get payload size fail! ret[0x%x]" % ret)
    self.nDataSize = stParam.nCurValue
    self.pData = (c_ubyte * self.nDataSize)()
    self.stFrameInfo = MV_FRAME_OUT_INFO_EX()
    memset(byref(self.stFrameInfo), 0, sizeof(self.stFrameInfo))
    ret = self.camera.MV_CC_StartGrabbing()
    if ret != 0:
        raise Exception(f"StartGrabbing fail ret=0x{ret:x}")
```

| ctypes接口   | 作用          |
|------------|-------------|
| `byref()`  | 取对象引用，传给C接口 |
| `sizeof()` | 获取结构体字节大小   |
| `memset()` | 内存清零初始化     |

流程：

1. 读取`PayloadSize`：单帧原始图像字节大小
2. `(c_ubyte * self.nDataSize)()`：开辟一块C风格连续内存缓冲区，存放Bayer原始数据
3. 初始化帧信息结构体（宽、高、像素格式、帧号）
4. `StartGrabbing()`：开启采集流

> 启动采集 ≠ 拿到图像，还需要调用取图接口

## 七、通用参数读写接口 + 曝光封装

### get_Value 读取参数

支持5种参数类型：`int_value` / `float_value` / `enum_value` / `bool_value` / `string_value`

```python
def get_Value(self, param_type, node_name):
    if param_type == "float_value":
        stFloatValue = MVCC_FLOATVALUE()
        memset(byref(stFloatValue), 0, sizeof(MVCC_FLOATVALUE))
        ret = self.camera.MV_CC_GetFloatValue(node_name, stFloatValue)
        if ret != 0:
            raise Exception("获取 float 型数据失败")
        return stFloatValue.fCurValue
    # int/enum/bool/string分支省略...
```

### set_Value 设置参数

```python
def set_Value(self, param_type, node_name, node_value):
    if param_type == "float_value":
        ret = self.camera.MV_CC_SetFloatValue(node_name, float(node_value))
        if ret != 0:
            raise Exception("设置 float 型数据节点失败")
    # 其他类型分支省略...
```

### 曝光时间快捷封装（单位：微秒 μs）

```python
def set_exposure_time(self, exp_time):
    self.set_Value(
        param_type="float_value",
        node_name="ExposureTime",
        node_value=exp_time
    )


def get_exposure_time(self):
    return self.get_Value(
        param_type="float_value",
        node_name="ExposureTime"
    )
```

调用示例：

```python
camera.set_exposure_time(10000)
exp = camera.get_exposure_time()
```

## 八、get_image：取图 + Bayer转RGB（核心）

```python
def get_image(self, width=None):
    ret = self.camera.MV_CC_GetOneFrameTimeout(
        self.pData,
        self.nDataSize,
        self.stFrameInfo,
        5000
    )
    if ret == 0:
        bayer_data = np.frombuffer(
            self.pData,
            dtype=np.uint8
        ).reshape(
            self.stFrameInfo.nHeight,
            self.stFrameInfo.nWidth
        )
        image = cv2.cvtColor(
            bayer_data,
            cv2.COLOR_BAYER_GB2RGB
        )
        return image
    else:
        return None
```

流程拆解：

1. `MV_CC_GetOneFrameTimeout`：超时取一帧（5000ms超时）
2. `np.frombuffer`：把C缓冲区二进制数据转为uint8一维numpy数组
3. `.reshape(H,W)`：一维数组重构为二维单通道Bayer原图
4. `cv2.COLOR_BAYER_GB2RGB`：Bayer去马赛克，转为RGB彩色图

> ⚠️ 重要提醒：Bayer模式必须和相机像素格式匹配（GB/RG等），选错颜色会错乱；部分相机直接输出BGR8，不需要Bayer转换

## 九、show_runtime_info：画面叠加参数文字

```python
def show_runtime_info(self, image):
    exp_time = self.get_exposure_time()
    cv2.putText(
        image,
        ("exposure time = %1.1fms" % (exp_time * 0.001)),
        (20, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1
    )
```

- 曝光单位转换：μs → ms（÷1000）
- `cv2.putText`：在图像上绘制文本；OpenCV颜色顺序BGR

## 十、整体工作流程图

```mermaid
flowchart TD
    A[导入SDK，添加路径] --> B[实例HKCamera，传入IP/索引]
B --> C[enum_devices枚举GigE相机]
C --> D[匹配目标相机]
D --> E[open_camera创建句柄、独占打开]
E --> F[设置GigE心跳]
F --> G[start_camera：获取PayloadSize，分配缓冲区]
G --> H[StartGrabbing启动采集流]
H --> I[get_image取帧、Bayer转RGB]
I --> J[可选：叠加参数文字show_runtime_info]
J --> K{继续采集?}
K -- 是 --> I
K -- 否 --> L[close_camera停止采集、关设备、销毁句柄]
```

## 十一、核心知识点汇总

| 知识点      | 关键代码                                     | 作用                |
|----------|------------------------------------------|-------------------|
| 面向对象封装   | `class HKCamera`                         | 统一管理相机状态、资源       |
| 静态方法     | `@staticmethod`                          | 无实例依赖，枚举设备        |
| ctypes交互 | `cast / POINTER / memset / byref`        | Python调用C/C++ SDK |
| 位运算解析IP  | `& >>`                                   | 32位整数IP拆分为四段      |
| 内存缓冲区    | `c_ubyte * size`                         | 接收相机原始二进制帧        |
| 二进制转数组   | `np.frombuffer`                          | 原始数据转numpy图像      |
| Bayer插值  | `cv2.cvtColor COLOR_BAYER_GB2RGB`        | 单通道Bayer转彩色       |
| SDK参数读写  | `Get/SetIntValue、Get/SetFloatValue`      | 曝光、增益等参数控制        |
| 资源回收     | `StopGrabbing→CloseDevice→DestroyHandle` | 安全释放工业相机硬件        |

## 十二、注意事项

1. SDK版本：`MvCameraControl_class`必须和本机MVS版本匹配
2. 网络：GigE相机需要电脑网卡和相机在同一网段
3. 像素格式：当前代码默认BayerGB；如果相机输出BGR8，要删除Bayer转换逻辑
4. 资源：**必须显式调用close_camera，不要依赖析构**
5. 参数范围：曝光、增益不能超出相机规格区间
6. 冗余：`get_image`的`width`参数当前未使用

如果你需要，我可以把这份文档配套一份**完整可直接运行的主程序（while循环实时取图+cv2.imshow）**。