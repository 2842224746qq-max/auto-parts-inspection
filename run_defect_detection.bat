@echo off
REM ---------------------------------------------------------------------------
REM 缺陷检测启动脚本（只需模型文件，不需要相机）
REM 权重路径按实际修改；默认指向 datasets_new 训练产出的 best.pt
REM ---------------------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"

if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate
) else (
    echo [警告] 未找到 .venv，请先执行：pip install -r requirements.txt -r requirements-vision.txt
)

set MODEL=yolov10\yolov10-main\datasets_new\runs\detect\train\weights\best.pt
if not exist "%MODEL%" (
    echo [提示] 未找到默认权重，将使用 yolov10n.pt（COCO 预训练，仅能验证界面）
    set MODEL=yolov10n.pt
)

python src\defect_detection\main.py --model "%MODEL%"

if errorlevel 1 pause
