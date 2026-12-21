# -*- coding: utf-8 -*-
"""海康威视 GigE 工业相机封装（基于 MVS SDK）。

依赖
----
必须先安装海康官方 **MVS**，它自带 Python 版 SDK 示例，
本模块从 ``MvImport`` 目录导入 ``MvCameraControl_class``。

SDK 路径解析顺序：

1. 环境变量 ``MVS_SDK_PATH``
2. 各平台的常规安装路径（Windows 安装目录 / Linux ``/opt/MVS``），
   候选列表见 :func:`common.platform_env.mvs_sdk_candidates`
3. 都找不到则报错，并按平台给出安装提示（见 :func:`common.platform_env.mvs_install_hint`）

Linux 额外处理：先按绝对路径 ``ctypes.CDLL`` 预加载 ``libMvCameraControl.so``。
因为进程内修改 ``LD_LIBRARY_PATH`` 对后续 ``dlopen`` 无效，预加载比让用户
去改环境变量更可靠；若用户的 ``LD_LIBRARY_PATH`` 已经生效，预加载也不会出错。

行为说明
--------
- 只枚举 GigE 设备（不枚举 USB/1394/CameraLink），减少广播等待
- 按 IP 选相机：老版本 SDK 没有 ``OpenDeviceByIP``，只能枚举后逐个比对 IP
- 相机为 BayerGB8 格式，取流后需用 OpenCV 做 Bayer→RGB 转换
- 析构不可靠，业务代码必须显式调用 :meth:`HKCamera.close_camera`

平台：Windows / Linux 均支持（均为海康官方 MVS）。无相机时本模块无法导入成功
（导入即依赖 SDK 目录），这是刻意的：早报错好过运行中崩。
"""

import ctypes
import os
import sys

import cv2
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC_ROOT = os.path.dirname(_HERE)
if _SRC_ROOT not in sys.path:
    sys.path.insert(0, _SRC_ROOT)

from common.platform_env import (  # noqa: E402
    IS_LINUX,
    mvs_install_hint,
    mvs_lib_candidates,
    resolve_mvs_sdk_path,
)

# ---- MVS SDK 路径解析（环境变量优先，其次各平台常规安装路径）----
_MVS_SDK_PATH = resolve_mvs_sdk_path()

if _MVS_SDK_PATH is None:
    raise ImportError("未找到海康 MVS SDK 的 Python 接口目录（MvImport）。\n" + mvs_install_hint())

if _MVS_SDK_PATH not in sys.path:
    sys.path.append(_MVS_SDK_PATH)

# ---- Linux：预加载本地库 ----
if IS_LINUX:
    for _lib_dir in mvs_lib_candidates():
        _so_path = os.path.join(_lib_dir, "libMvCameraControl.so")
        if os.path.isfile(_so_path):
            try:
                ctypes.CDLL(_so_path, mode=ctypes.RTLD_GLOBAL)
            except OSError:
                # 用户可能已用 LD_LIBRARY_PATH 配好，交给下面的 import 去试
                pass
            break

from MvCameraControl_class import *  # noqa: E402,F403  (SDK 内部结构体较多，按原样通配导入)


class HKCamera():
    def __init__(self, CameraIdx=0, log_path=None, CameraIp=""):
        self.name = "HKCamera"
        self.camera = None  # 相机句柄
        self.nDataSize = 0
        self.pData = None
        self.stFrameInfo = None

        # 老SDK没有OpenDeviceByIP，只能走枚举，但是只枚举GigE设备
        print("[HKCamera] 开始枚举GigE设备...")
        deviceList = self.enum_devices()
        TargetCamera = None

        if CameraIp and CameraIp.strip() != "":
            for i in range(0, deviceList.nDeviceNum):
                mvcc_dev_info = cast(deviceList.pDeviceInfo[i], POINTER(MV_CC_DEVICE_INFO)).contents
                nip1 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0xff000000) >> 24)
                nip2 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x00ff0000) >> 16)
                nip3 = ((mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x0000ff00) >> 8)
                nip4 = (mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x000000ff)
                Devip = "%d.%d.%d.%d" % (nip1, nip2, nip3, nip4)
                if Devip == CameraIp:
                    TargetCamera = i
                    break
        else:
            TargetCamera = CameraIdx

        if TargetCamera is None:
            raise Exception(
                f"未找到IP={CameraIp}的GigE相机。\n"
                "请逐项确认：①相机已上电 ②相机与网卡在同一网段（子网掩码一致）"
                "③用 MVS 客户端能枚举到该相机 ④防火墙未拦广播（Linux 下检查 ufw/firewalld）"
            )

        self.camera = self.open_camera(deviceList=deviceList, CameraIdx=TargetCamera, log_path=log_path)
        self._set_gige_heartbeat(3000)
        print(f"[HKCamera] 相机 {CameraIp} 打开成功")

    def _set_gige_heartbeat(self, ms: int):
        """设置GigE心跳超时，异常后快速释放连接"""
        if self.camera is None:
            return
        ret = self.camera.MV_CC_SetIntValue("GevHeartbeatTimeout", ms)
        if ret != 0:
            print(f"[warn]设置心跳超时失败 ret=0x{ret:x}")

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

    def __del__(self):
        # 析构不可靠，仅兜底，业务代码必须用 try‑finally + close_camera()
        self.close_camera()

    @staticmethod
    def enum_devices():
        """【关键优化】只枚举GigE，去掉USB/1394/CameraLink，减少广播等待"""
        cameraType = MV_GIGE_DEVICE
        deviceList = MV_CC_DEVICE_INFO_LIST()
        ret = MvCamera.MV_CC_EnumDevices(cameraType, deviceList)
        if ret != 0:
            raise Exception("enum devices fail! ret[0x%x]" % ret)
        return deviceList

    def open_camera(self, deviceList, CameraIdx, log_path):
        camera = MvCamera()
        stDeviceList = cast(deviceList.pDeviceInfo[CameraIdx], POINTER(MV_CC_DEVICE_INFO)).contents
        if log_path is not None:
            ret = camera.MV_CC_SetSDKLogPath(log_path)
            if ret != 0:
                raise Exception("set Log path  fail! ret[0x%x]" % ret)
            ret = camera.MV_CC_CreateHandle(stDeviceList)
        else:
            ret = camera.MV_CC_CreateHandleWithoutLog(stDeviceList)
        if ret != 0:
            raise Exception("create handle fail! ret[0x%x]" % ret)

        ret = camera.MV_CC_OpenDevice(MV_ACCESS_Exclusive, 0)
        if ret != 0:
            raise Exception("open device fail! ret[0x%x]" % ret)
        return camera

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

    def get_Value(self, param_type, node_name):
        if param_type == "int_value":
            stParam = MVCC_INTVALUE_EX()
            memset(byref(stParam), 0, sizeof(MVCC_INTVALUE_EX))
            ret = self.camera.MV_CC_GetIntValueEx(node_name, stParam)
            if ret != 0:
                raise Exception("获取 int 型数据 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
            return stParam.nCurValue
        elif param_type == "float_value":
            stFloatValue = MVCC_FLOATVALUE()
            memset(byref(stFloatValue), 0, sizeof(MVCC_FLOATVALUE))
            ret = self.camera.MV_CC_GetFloatValue(node_name, stFloatValue)
            if ret != 0:
                raise Exception("获取 float 型数据 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
            return stFloatValue.fCurValue
        elif param_type == "enum_value":
            stEnumValue = MVCC_ENUMVALUE()
            memset(byref(stEnumValue), 0, sizeof(MVCC_ENUMVALUE))
            ret = self.camera.MV_CC_GetEnumValue(node_name, stEnumValue)
            if ret != 0:
                raise Exception("获取 enum 型数据 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
            return stEnumValue.nCurValue
        elif param_type == "bool_value":
            stBool = c_bool(False)
            ret = self.camera.MV_CC_GetBoolValue(node_name, stBool)
            if ret != 0:
                raise Exception("获取 bool 型数据 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
            return stBool.value
        elif param_type == "string_value":
            stStringValue = MVCC_STRINGVALUE()
            memset(byref(stStringValue), 0, sizeof(MVCC_STRINGVALUE))
            ret = self.camera.MV_CC_GetStringValue(node_name, stStringValue)
            if ret != 0:
                raise Exception("获取 string 型数据 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
            return stStringValue.chCurValue
        else:
            return None

    def set_Value(self, param_type, node_name, node_value):
        if param_type == "int_value":
            ret = self.camera.MV_CC_SetIntValueEx(node_name, int(node_value))
            if ret != 0:
                raise Exception("设置 int 型数据节点 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
        elif param_type == "float_value":
            ret = self.camera.MV_CC_SetFloatValue(node_name, float(node_value))
            if ret != 0:
                raise Exception("设置 float 型数据节点 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
        elif param_type == "enum_value":
            ret = self.camera.MV_CC_SetEnumValueByString(node_name, node_value)
            if ret != 0:
                raise Exception("设置 enum 型数据节点 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))
        elif param_type == "bool_value":
            ret = self.camera.MV_CC_SetBoolValue(node_name, node_value)
            if ret != 0:
                raise Exception("设置 bool 型数据节点 %s 失败 ！ 报错码 ret[0x%x]" % (node_name, ret))
        elif param_type == "string_value":
            ret = self.camera.MV_CC_SetStringValue(node_name, str(node_value))
            if ret != 0:
                raise Exception("设置 string 型数据节点 %s 失败 ! 报错码 ret[0x%x]" % (node_name, ret))

    def set_exposure_time(self, exp_time):
        self.set_Value(param_type="float_value", node_name="ExposureTime", node_value=exp_time)

    def get_exposure_time(self):
        return self.get_Value(param_type="float_value", node_name="ExposureTime")

    def get_image(self, width=None):
        ret = self.camera.MV_CC_GetOneFrameTimeout(self.pData, self.nDataSize, self.stFrameInfo, 5000)
        if ret == 0:
            bayer_data = np.frombuffer(self.pData, dtype=np.uint8).reshape(self.stFrameInfo.nHeight,
                                                                           self.stFrameInfo.nWidth)
            image = cv2.cvtColor(bayer_data, cv2.COLOR_BAYER_GB2RGB)
            return image
        else:
            return None

    def show_runtime_info(self, image):
        exp_time = self.get_exposure_time()
        cv2.putText(image, ("exposure time = %1.1fms" % (exp_time * 0.001)), (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    255, 1)
