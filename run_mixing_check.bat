@echo off
REM ---------------------------------------------------------------------------
REM 混料校验启动脚本（需要：海康 MVS SDK、两台 GigE 相机、USB 摄像头、两个串口报警器）
REM 改端口请改下面的 --SERIAL_PORT1 / --SERIAL_PORT2
REM ---------------------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate
) else (
    echo [警告] 未找到 .venv，请先执行：python -m venv .venv ^&^& pip install -r requirements.txt
)

python src\mixing_check\main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

REM 出错时停住窗口，方便看报错
if errorlevel 1 pause
