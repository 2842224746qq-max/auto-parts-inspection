# -*- coding: utf-8 -*-
"""混料校验模块的现场参数。

端口、相机 IP、阈值、截图路径全部集中在本文件，
所有参数都可以用命令行覆盖（见 :func:`build_config`）：

- dataclass 默认值 = 现场调通的一套配置
- 换机 / 换线时不用改代码，用参数覆盖即可
- 串口、第三路摄像头编号、截图目录的默认值集中在 :mod:`common.platform_env`

现场调参最常改的三个参数：``serial_port_1``、``serial_port_2``、``camera_ip_1/2``。
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from typing import List, Tuple

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC_ROOT = os.path.dirname(_HERE)
if _SRC_ROOT not in sys.path:
    sys.path.insert(0, _SRC_ROOT)

from common import platform_env  # noqa: E402

# ---------------------------- 报警器指令 ----------------------------
# 指令表统一放在 common/alarm.py，这里只引用端口


def _ports() -> Tuple[str, str]:
    """两个报警器的默认串口（随平台变化，Linux 会自动探测）。"""
    return platform_env.default_serial_ports()

# ---------------------------- OCR 判定阈值 ----------------------------
# 每个通道独立，都是现场逐台相机标定出来的经验值，改动前请先在现场复现误报/漏报样本


@dataclass
class ChannelConfig:
    """单路画面的采样与判定参数。"""

    name: str
    #: OCR 置信度下限
    conf_threshold: float
    #: 文本框最小面积（像素²），用于过滤背景噪点
    min_area: float
    #: 文本框左上角 x 坐标允许区间，用于排除画面边缘的干扰文字
    x_min: float = 0.0
    x_max: float = float("inf")
    #: 本路 OCR 的调用间隔（以画面帧计）
    ocr_every_n_frames: int = 3
    #: "标准答案"投票窗口：每 N 帧清空一次历史投票
    vote_reset_every_n_frames: int = 16


@dataclass
class Config:
    """整个混料校验程序的配置。"""

    # ---- 报警器串口 ----
    # Windows 默认 COM14 / COM16；Linux 自动探测 /dev/ttyUSB*（插上就能跑）
    serial_port_1: str = field(default_factory=lambda: _ports()[0])
    serial_port_2: str = field(default_factory=lambda: _ports()[1])
    serial_baudrate: int = 9600

    # ---- 相机 ----
    camera_ip_1: str = "192.168.20.20"   # 海康 GigE 相机 1（拍零件）
    camera_ip_2: str = "192.168.20.60"   # 海康 GigE 相机 2（拍零件）
    #: 第三路：普通摄像头（笔记本自带或外接 USB），用于牛皮纸门控
    #: 笔记本自带通常是 0，外接 USB 摄像头通常是 1；用 cv2 索引指定
    camera_index_3: int = field(default_factory=platform_env.default_usb_camera_index)
    camera_frame_rate: str = "15.0000"   # 三路统一 15 帧/s
    camera_gain_mode: str = "Continuous"  # 自动增益
    camera_pixel_format: str = "BayerGB8"

    # ---- 画面与刷新 ----
    display_size: tuple = (640, 480)     # 显示/OCR 统一缩放尺寸
    frame_interval_ms: int = 67          # 定时器间隔，约 15fps
    usb_camera_release_seconds: int = 1800  # 定期释放第三路摄像头资源，防止长时间占用卡死

    # ---- OCR 运行设备 ----
    #: 是否使用 GPU；无 GPU / 驱动不匹配的机器用 --cpu 关掉
    use_gpu: bool = True

    # ---- 报警 ----
    alarm_hold_ms: int = 5000            # ⚠ 图标与报警灯保持时长

    # ---- 截图（报警留证） ----
    #: 报警截图根目录，下面按镜头建子目录；换机器时用 --SNAPSHOT_ROOT 覆盖
    #: Windows 默认现场既有目录，Linux 默认 ~/part-inspection/snapshots
    snapshot_root: str = field(default_factory=platform_env.default_snapshot_root)
    snapshot_subdirs: List[str] = field(
        default_factory=lambda: ["镜头一", "镜头二", "镜头三"]
    )

    # ---- 牛皮纸门控（第三路） ----
    #: 只有画面里牛皮纸占比达到该值时，才对第三路画面做 OCR
    kraft_paper_ratio: float = 20.0
    kraft_hsv_lower: tuple = (10, 30, 30)
    kraft_hsv_upper: tuple = (30, 255, 255)

    # ---- 三路判定参数 ----
    channel_1: ChannelConfig = field(
        default_factory=lambda: ChannelConfig(
            name="镜头一", conf_threshold=0.92, min_area=1000,
            x_min=320, x_max=1060, ocr_every_n_frames=5, vote_reset_every_n_frames=16,
        )
    )
    channel_2: ChannelConfig = field(
        default_factory=lambda: ChannelConfig(
            name="镜头二", conf_threshold=0.84, min_area=1600,
            x_min=350, x_max=1060, ocr_every_n_frames=3, vote_reset_every_n_frames=25,
        )
    )
    channel_3: ChannelConfig = field(
        default_factory=lambda: ChannelConfig(
            name="镜头三", conf_threshold=0.93, min_area=0,
            x_min=0, x_max=float("inf"), ocr_every_n_frames=3, vote_reset_every_n_frames=16,
        )
    )


def build_config(argv: List[str] | None = None) -> Config:
    """解析命令行参数，生成运行配置。

    参数名（``--SERIAL_PORT1`` 等）与现场快捷方式保持一致，方便直接沿用；
    另外补充了相机 IP、截图目录等常用项。

    默认值随平台变化（串口、摄像头编号、截图目录），全部可用参数覆盖。
    """
    default_port_1, default_port_2 = _ports()
    parser = argparse.ArgumentParser(
        description="汽车零件混料校验（三路 OCR + 声光报警）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--SERIAL_PORT1", type=str, default=default_port_1,
                        help="第一个报警器的串口（Windows: COMx；Linux: /dev/ttyUSBx）")
    parser.add_argument("--SERIAL_PORT2", type=str, default=default_port_2,
                        help="第二、三个报警器的串口")
    parser.add_argument("--confid_level", type=float, default=0.88,
                        help="保留参数（未实际使用，实际阈值见各通道配置）")
    parser.add_argument("--cap_numb3", type=int, default=platform_env.default_usb_camera_index(),
                        help="第三路普通摄像头编号（笔记本自带常为 0，外接 USB 常为 1）")
    parser.add_argument("--frame_delay", type=int, default=67, help="画面刷新间隔（毫秒），约 15fps")
    parser.add_argument("--CAMERA_IP1", type=str, default="192.168.20.20", help="海康相机 1 的 IP")
    parser.add_argument("--CAMERA_IP2", type=str, default="192.168.20.60", help="海康相机 2 的 IP")
    parser.add_argument("--SNAPSHOT_ROOT", type=str, default=platform_env.default_snapshot_root(),
                        help="报警截图根目录（下面按镜头建子目录）")
    parser.add_argument("--cpu", action="store_true",
                        help="OCR 使用 CPU（无 GPU 或 CUDA 不匹配时用）")

    args = parser.parse_args(argv)
    return Config(
        serial_port_1=args.SERIAL_PORT1,
        serial_port_2=args.SERIAL_PORT2,
        camera_ip_1=args.CAMERA_IP1,
        camera_ip_2=args.CAMERA_IP2,
        camera_index_3=args.cap_numb3,
        frame_interval_ms=args.frame_delay,
        snapshot_root=args.SNAPSHOT_ROOT,
        use_gpu=not args.cpu,
    )
