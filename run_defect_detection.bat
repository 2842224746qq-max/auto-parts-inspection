@echo off
REM ---------------------------------------------------------------------------
REM 缺陷检测启动脚本（只需模型文件，不需要相机）
REM 权重路径按实际修改；默认指向 datasets_new 的训练产物
REM ---------------------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

if not exist .venv (
    echo 首次运行，正在安装依赖（含 torch，约 2GB）...
    uv sync --extra vision || (echo 依赖安装失败，请检查 uv 与网络 && pause && exit /b 1)
)

set MODEL=yolov10\yolov10-main\datasets_new\runs\detect\train\weights\best.pt
if not exist "%MODEL%" (
    echo [提示] 未找到默认权重，将使用 yolov10n.pt（COCO 预训练，仅能验证界面）
    set MODEL=yolov10n.pt
)

uv run python src\defect_detection\main.py --model "%MODEL%"

if errorlevel 1 pause
