# -*- coding: utf-8 -*-
"""跨平台运行环境适配。

这个项目要在两类机器上跑：现场工控机（Windows）和 Linux 工控机（Ubuntu 等，带桌面）。
两者差别集中在四件事上，全部收在本模块，业务代码不再出现平台判断：

============  ==============================  ================================
事项          Windows                          Linux
============  ==============================  ================================
串口报警器    ``COM14`` / ``COM16``            ``/dev/ttyUSB0`` / ``/dev/ttyUSB1``
截图目录      ``D:\\MVS\\...\\baojing``          ``~/part-inspection/snapshots``
USB 摄像头    索引 1（索引 0 常被占）           索引 0（``/dev/video0``）
海康 MVS SDK  ``...\\MVS\\Development\\...``     ``/opt/MVS/Samples/64/Python/MvImport``
============  ==============================  ================================

所有默认值都可以被命令行参数或环境变量覆盖，本模块只提供"开箱能跑"的起点。

图形界面
--------
两个模块都是 PyQt5 桌面程序，必须有图形会话。Linux 下没有 ``DISPLAY`` /
``WAYLAND_DISPLAY`` 时启动会失败，:func:`gui_unavailable_reason` 用于在启动前给出
中文提示而不是让 Qt 抛一大段英文报错。
"""

from __future__ import annotations

import glob
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX = sys.platform.startswith("linux")
IS_MACOS = sys.platform == "darwin"

# ---------------------------------------------------------------------------
# 串口设备
# ---------------------------------------------------------------------------
#: 未检测到设备时使用的占位名，用户可用 --SERIAL_PORTx 覆盖
WINDOWS_SERIAL_DEFAULTS = ("COM14", "COM16")
LINUX_SERIAL_DEFAULTS = ("/dev/ttyUSB0", "/dev/ttyUSB1")


def available_serial_ports() -> List[str]:
    """列出当前系统上可用的串口设备名（按名称排序）。"""
    try:
        from serial.tools import list_ports
        return sorted(port.device for port in list_ports.comports())
    except Exception:
        # pyserial 不可用或枚举失败时退回 glob
        if IS_WINDOWS:
            return []
        return sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))


def default_serial_ports() -> Tuple[str, str]:
    """两个报警器的默认串口。

    Linux 上优先用实际探测到的 USB 串口（插上就能跑，不用改参数）；
    探测不到时退回约定名，并提示用 ``--SERIAL_PORTx`` 指定。
    """
    if IS_WINDOWS:
        return WINDOWS_SERIAL_DEFAULTS
    ports = available_serial_ports()
    if len(ports) >= 2:
        return ports[0], ports[1]
    if len(ports) == 1:
        return ports[0], ports[0]
    return LINUX_SERIAL_DEFAULTS


# ---------------------------------------------------------------------------
# 目录与设备索引
# ---------------------------------------------------------------------------
def default_snapshot_root() -> str:
    """报警截图根目录。"""
    if IS_WINDOWS:
        # 现场工控机的既有目录，换机器用 --SNAPSHOT_ROOT 覆盖
        return r"D:\MVS\MVS\Development\Samples\Python\shiyan\baojing"
    return str(Path.home() / "part-inspection" / "snapshots")


def default_usb_camera_index() -> int:
    """第三路 USB 摄像头的默认编号。"""
    # Windows 上索引 0 常被内置摄像头/虚拟设备占用，现场用的是 1；
    # Linux 上 /dev/video0 就是第一个摄像头。
    return 1 if IS_WINDOWS else 0


# ---------------------------------------------------------------------------
# 海康 MVS SDK
# ---------------------------------------------------------------------------
def mvs_sdk_candidates() -> List[str]:
    """MVS 的 Python 接口目录（MvImport）候选，按优先级排列。"""
    if IS_WINDOWS:
        return [
            r"D:\Lenovo\AppData\MVS\Development\Samples\Python\MvImport",
            r"C:\Program Files (x86)\MVS\Development\Samples\Python\MvImport",
            r"C:\Program Files\MVS\Development\Samples\Python\MvImport",
            r"D:\MVS\MVS\Development\Samples\Python\MvImport",
        ]
    return [
        "/opt/MVS/Samples/64/Python/MvImport",
        "/opt/MVS/Samples/aarch64/Python/MvImport",
        "/opt/MVS/Samples/32/Python/MvImport",
        "/opt/MVS/Samples/arm/Python/MvImport",
    ]


def mvs_lib_candidates() -> List[str]:
    """MVS 的本地库目录（Linux 下放 libMvCameraControl.so）。"""
    if IS_WINDOWS:
        return []
    return [
        "/opt/MVS/lib/64",
        "/opt/MVS/lib/aarch64",
        "/opt/MVS/lib/32",
        "/opt/MVS/lib/arm",
    ]


def resolve_mvs_sdk_path() -> Optional[str]:
    """找 MVS 的 MvImport 目录。

    优先级：环境变量 ``MVS_SDK_PATH`` → 各平台候选路径。
    """
    env = os.environ.get("MVS_SDK_PATH", "").strip()
    if env and os.path.isdir(env):
        return env
    for candidate in mvs_sdk_candidates():
        if os.path.isdir(candidate):
            return candidate
    return None


def mvs_install_hint() -> str:
    """装不上 SDK 时给出的可操作提示（按平台区分）。"""
    if IS_WINDOWS:
        return (
            "请安装海康 MVS 客户端，然后把环境变量 MVS_SDK_PATH 指向其\n"
            "  <安装目录>\\Development\\Samples\\Python\\MvImport\n"
            "例如：setx MVS_SDK_PATH \"C:\\Program Files (x86)\\MVS\\Development\\Samples\\Python\\MvImport\""
        )
    return (
        "请安装海康 MVS 的 Linux 版（官方 tar 包），默认安装到 /opt/MVS，然后确认：\n"
        "  1) Python 接口目录存在：/opt/MVS/Samples/64/Python/MvImport\n"
        "  2) 本地库可加载：ls /opt/MVS/lib/64/libMvCameraControl.so\n"
        "若装在非默认路径，用环境变量指定：\n"
        "  export MVS_SDK_PATH=/your/path/MvImport\n"
        "  export LD_LIBRARY_PATH=/your/path/lib/64:$LD_LIBRARY_PATH"
    )


# ---------------------------------------------------------------------------
# 图形界面可用性
# ---------------------------------------------------------------------------
def gui_unavailable_reason() -> Optional[str]:
    """检查当前环境能否起 PyQt5 窗口；能则返回 None，不能则返回原因。

    只在启动前做一次轻量判断，避免 Qt 抛一堆英文栈让人看不懂。
    """
    if IS_WINDOWS or IS_MACOS:
        return None

    # Linux：需要 X11 或 Wayland 会话
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return (
            "当前没有图形会话（DISPLAY / WAYLAND_DISPLAY 都为空），无法显示画面。\n"
            "请任选其一：\n"
            "  1) 在带桌面的机器上运行（现场工控机一般有桌面）\n"
            "  2) SSH 转发图形：ssh -X user@host，然后在本机看窗口\n"
            "  3) 只想验规则/调参：用离线回放\n"
            "       uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv"
        )
    return None


def gui_setup_hint() -> str:
    """Linux 下窗口起不来的常见原因与修法（xcb 插件缺失 / 缺中文字体）。"""
    if IS_WINDOWS or IS_MACOS:
        return ""
    return (
        "Linux 上 PyQt5 起不来的常见原因是缺系统库或中文字体，安装后重试：\n"
        "  sudo apt install -y libxcb-xinerama0 libxcb-cursor0 libxkbcommon-x11-0 \\\n"
        "                      libgl1 libglib2.0-0 fonts-wqy-microhei\n"
        "若提示 'could not load the Qt platform plugin \"xcb\"'，就是缺上面这几个 libxcb。"
    )


def platform_summary() -> str:
    """一行平台信息，写进日志便于排查。

    注意：Windows 11 的 ``sys.getwindowsversion().major`` 仍然是 10
    （微软为了兼容性沿用 NT 10.0），必须用 build 号区分：>=22000 即 Windows 11。
    """
    if IS_WINDOWS:
        version = sys.getwindowsversion()
        name = "Windows 11" if version.build >= 22000 else "Windows 10"
        return "{0} build {1}".format(name, version.build)
    if IS_LINUX:
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
        except OSError:
            pass
        return "Linux"
    return sys.platform
