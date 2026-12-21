#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# 混料校验启动脚本（Windows 用 run_mixing_check.bat，Linux/macOS 用这个）
#
# 需要：海康 MVS（两台 GigE 相机）、USB 摄像头、两个串口报警器、图形桌面
#
# 串口默认值按平台自动决定：
#   Windows  COM14 / COM16
#   Linux    自动探测 /dev/ttyUSB*，探测不到则用 /dev/ttyUSB0、/dev/ttyUSB1
# 需要指定时直接传参：./run_mixing_check.sh --SERIAL_PORT1 /dev/ttyUSB0
# ---------------------------------------------------------------------------
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
    echo "首次运行，正在安装依赖..."
    uv sync
fi

exec uv run python src/mixing_check/main.py "$@"
