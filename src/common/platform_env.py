# -*- coding: utf-8 -*-
"""Windows 运行环境适配。

本项目**只支持 Windows 11**（见 README 的平台要求）。这里集中管理那些
"现场调通、写死在各处会很难改"的默认值：

======  ==============================  ======================================
项      默认值                          说明
======  ==============================  ======================================
串口    ``COM14`` / ``COM16``           两个串口声光报警器
摄像头  索引 ``1``                      第三路用普通摄像头（笔记本自带 / 外接 USB）
截图    ``D:\\MVS\\...\\baojing``       报警留证目录，按镜头建子目录
MVS     ``...\\MVS\\Development\\...``   海康 MVS 的 Python 接口目录
======  ==============================  ======================================

全部可被命令行参数或环境变量覆盖。集中在这里的目的是：换工控机时只改一处。

图形界面
--------
两个模块都是 PyQt5 桌面程序，必须在**有桌面的交互式会话**里运行。
:func:`gui_unavailable_reason` 用于启动前给出中文提示，而不是让 Qt 抛一大段英文栈。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

#: Windows 11 的起始 build 号。Windows 11 的 ``sys.getwindowsversion().major``
#: 仍然是 10（微软为兼容沿用 NT 10.0），只能用 build 号判断。
WINDOWS_11_MIN_BUILD = 22000

IS_WINDOWS = sys.platform.startswith("win")

# ---------------------------------------------------------------------------
# 版本
# ---------------------------------------------------------------------------
def windows_build() -> int:
    """当前 Windows 的 build 号；非 Windows 返回 0。"""
    if not IS_WINDOWS:
        return 0
    return int(sys.getwindowsversion().build)


def check_windows_version() -> Tuple[bool, str]:
    """检查是否满足 Windows 11 要求。

    :return: ``(是否满足, 人类可读的版本描述)``
    """
    if not IS_WINDOWS:
        return False, "当前系统不是 Windows（本项目只支持 Windows 11）"
    build = windows_build()
    if build >= WINDOWS_11_MIN_BUILD:
        return True, "Windows 11 build {0}".format(build)
    return False, "Windows build {0}（低于 Windows 11 要求，未验证）".format(build)


def platform_summary() -> str:
    """一行平台信息，写进日志便于排查。"""
    _ok, desc = check_windows_version()
    return desc


# ---------------------------------------------------------------------------
# 串口
# ---------------------------------------------------------------------------
#: 现场两个报警器的固定端口
DEFAULT_SERIAL_PORTS = ("COM14", "COM16")


def available_serial_ports() -> List[str]:
    """列出当前系统识别到的串口设备名，用于自检与日志。"""
    try:
        from serial.tools import list_ports
        return sorted(port.device for port in list_ports.comports())
    except Exception:
        return []


def default_serial_ports() -> Tuple[str, str]:
    """两个报警器的默认串口。

    用现场既有端口（COM14/COM16）；若机器上识别不到这两个端口，
    仍然返回它们，由启动时的串口打开失败给出明确报错，避免"猜端口"导致更难排查。
    """
    return DEFAULT_SERIAL_PORTS


# ---------------------------------------------------------------------------
# 目录与设备
# ---------------------------------------------------------------------------
def default_snapshot_root() -> str:
    """报警截图根目录（现场工控机的既有目录）。"""
    return r"D:\MVS\MVS\Development\Samples\Python\shiyan\baojing"


def default_usb_camera_index() -> int:
    """第三路（牛皮纸门控）摄像头的默认编号。

    现场这一路不用工业相机，而是普通摄像头——笔记本自带或外接 USB 摄像头都可以。
    用 cv2.VideoCapture(索引) 打开，因此需要按实际设备调整：
    笔记本自带摄像头通常是 0，外接 USB 摄像头通常是 1。
    """
    return 1


# ---------------------------------------------------------------------------
# 海康 MVS SDK
# ---------------------------------------------------------------------------
def mvs_sdk_candidates() -> List[str]:
    """MVS 的 Python 接口目录（MvImport）候选，按优先级排列。"""
    return [
        r"D:\Lenovo\AppData\MVS\Development\Samples\Python\MvImport",
        r"C:\Program Files (x86)\MVS\Development\Samples\Python\MvImport",
        r"C:\Program Files\MVS\Development\Samples\Python\MvImport",
        r"D:\MVS\MVS\Development\Samples\Python\MvImport",
    ]


def resolve_mvs_sdk_path() -> Optional[str]:
    """找 MVS 的 MvImport 目录：环境变量 ``MVS_SDK_PATH`` 优先，其次候选路径。"""
    env = os.environ.get("MVS_SDK_PATH", "").strip()
    if env and os.path.isdir(env):
        return env
    for candidate in mvs_sdk_candidates():
        if os.path.isdir(candidate):
            return candidate
    return None


def mvs_install_hint() -> str:
    """装不上 SDK 时给出的可操作提示。"""
    return (
        "请安装海康 MVS 客户端，然后把环境变量 MVS_SDK_PATH 指向其\n"
        "  <安装目录>\\Development\\Samples\\Python\\MvImport\n"
        "例如（管理员命令行）：\n"
        "  setx MVS_SDK_PATH \"C:\\Program Files (x86)\\MVS\\Development\\Samples\\Python\\MvImport\"\n"
        "设置后需要新开一个终端才会生效。"
    )


# ---------------------------------------------------------------------------
# 图形界面
# ---------------------------------------------------------------------------
def gui_unavailable_reason() -> Optional[str]:
    """检查当前环境能否起 PyQt5 窗口；能则返回 None。

    本项目要求在有桌面的交互式会话里运行。这里覆盖最常见的两种踩坑场景：
    远程会话未连接桌面、以及在无交互桌面的服务里被调度起来。
    """
    if not IS_WINDOWS:
        return "本项目只支持 Windows 11，当前系统不是 Windows。"

    # 通过计划任务/服务以 SYSTEM 身份启动时，SessionId 为 0，没有桌面
    try:
        import ctypes
        session_id = ctypes.c_ulong()
        ctypes.windll.kernel32.ProcessIdToSessionId(
            ctypes.windll.kernel32.GetCurrentProcessId(), ctypes.byref(session_id)
        )
        if session_id.value == 0:
            return (
                "当前进程运行在 Session 0（无桌面会话），无法显示画面。\n"
                "请以登录用户身份、在正常桌面会话中启动本程序，\n"
                "或使用「任务计划程序」并勾选「只在用户登录时运行」。"
            )
    except Exception:
        # 拿不到会话信息时不阻塞启动，让 Qt 自己去试
        pass
    return None


def gui_setup_hint() -> str:
    """窗口起不来时的补充说明（Windows 常见原因）。"""
    return (
        "Windows 上窗口起不来的常见原因：\n"
        "  1) 通过远程桌面断开连接后继续跑 —— 重新连接桌面即可\n"
        "  2) 以服务/计划任务方式在 Session 0 启动 —— 改为「只在用户登录时运行」\n"
        "  3) 显卡驱动异常 —— 更新驱动，或临时设置 QT_OPENGL=software 再启动"
    )
