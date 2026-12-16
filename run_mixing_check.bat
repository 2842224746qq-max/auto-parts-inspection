@echo off
REM ---------------------------------------------------------------------------
REM 混料校验启动脚本（需要：海康 MVS SDK、两台 GigE 相机、USB 摄像头、两个串口报警器）
REM 端口按现场实际修改
REM ---------------------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

if not exist .venv (
    echo 首次运行，正在安装依赖...
    uv sync || (echo 依赖安装失败，请检查 uv 与网络 && pause && exit /b 1)
)

uv run python src\mixing_check\main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

REM 出错时停住窗口，方便看报错
if errorlevel 1 pause
