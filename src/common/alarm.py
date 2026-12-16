# -*- coding: utf-8 -*-
"""串口三色报警器控制。

现场使用的是串口驱动的声光报警器：上位机通过 8 字节十六进制指令控制闪光与声音，
报警器插在 USB 转串口上，因此先要确认端口号（设备管理器 / ``--SERIAL_PORT1``）。

指令表说明
----------
指令为固定帧格式 ``01 10 00 1A 00 01 XX YY``（YY 为校验），
现场调试时用串口助手抓过，直接照抄即可，不要随意改动校验位。

用法
----
>>> alarm = AlarmDevice("COM14")          # doctest: +SKIP
>>> alarm.light()                          # doctest: +SKIP
>>> alarm.close_all()                      # doctest: +SKIP
"""

from __future__ import annotations

import logging

import serial

logger = logging.getLogger(__name__)

# ---------------------------- 报警器指令表 ----------------------------
LIGHT_BUZZ1 = "0110001A000101CE18"      # 闪光 + 声音1
LIGHT_BUZZ2 = "0110001A0001040E1B"      # 闪光 + 声音2
LIGHT = "0110001A0001028E19"            # 仅闪光
BUZZ1 = "0110001A0001034FD9"            # 仅声音1
BUZZ2 = "0110001A000105CFDB"            # 仅声音2
BUZZ_CMD_CLOSE = "0110001A0001000FD8"   # 关闭声音与闪光

DEFAULT_BAUDRATE = 9600
DEFAULT_TIMEOUT = 2.5


def send_cmd(cmd: str, ser) -> None:
    """向报警器发送一条十六进制指令。

    :param cmd: 指令字符串，例如 :data:`LIGHT`
    :param ser: 已打开的 ``serial.Serial`` 对象；为 None 时静默跳过（便于无硬件调试）
    """
    if ser is None:
        return
    ser.write(bytes.fromhex(cmd))


class AlarmDevice:
    """一路报警器（一个串口）。"""

    def __init__(self, port: str, baudrate: int = DEFAULT_BAUDRATE,
                 timeout: float = DEFAULT_TIMEOUT) -> None:
        self.port = port
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        logger.info("报警器已连接：%s", port)

    # ---------------- 指令封装 ----------------
    def light(self) -> None:
        """只闪光（现场默认只闪灯，不响蜂鸣器）。"""
        send_cmd(LIGHT, self.ser)

    def light_and_buzz(self) -> None:
        """闪光 + 声音。"""
        send_cmd(LIGHT_BUZZ1, self.ser)

    def buzz(self) -> None:
        """只响声音。"""
        send_cmd(BUZZ1, self.ser)

    def close_all(self) -> None:
        """关闭声音与闪光。"""
        send_cmd(BUZZ_CMD_CLOSE, self.ser)

    def send(self, cmd: str) -> None:
        """发送自定义指令。"""
        send_cmd(cmd, self.ser)

    def close(self) -> None:
        """关闭串口（程序退出时调用）。"""
        try:
            self.close_all()
        except Exception:  # 串口可能已拔出
            logger.warning("关闭报警器前发送静音指令失败：%s", self.port)
        try:
            self.ser.close()
        except Exception:
            logger.warning("关闭串口失败：%s", self.port)
