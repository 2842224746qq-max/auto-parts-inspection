# 汽车零件视觉检测系统

汽车零件（密封圈）产线的两套视觉检测程序：

| 模块 | 作用 | 依赖硬件 |
|---|---|---|
| **混料校验** | 三路画面 OCR 比对喷码型号，防止不同型号混箱 | 2 台海康 GigE 相机 + 1 个普通摄像头 + 2 个串口报警器 |
| **缺陷检测** | YOLOv10 判定外密封圈 / 固定板破损 | 无（图片 / 视频 / 摄像头） |

```
src/common/                 公共组件：编码规则、OCR 后处理、报警器、海康相机、环境适配
src/mixing_check/           混料校验：engine.py 判定规则 / main.py 在线 / replay.py 离线回放
src/defect_detection/       缺陷检测：YOLOv10 + PyQt5
```

---

## 目录

```
├── src/                    业务代码（见上）
├── tests/                  单元测试（58 个，不需要硬件）
├── docs/                   文档：背景 / 架构 / 业务规则 / 运行部署 / 已知问题
├── examples/               PaddleOCR、多线程示例
├── notebooks/              技术笔记（相机 / OCR / 正则 / 装饰器 / HSV / 多线程）
├── data/samples/           少量示例素材
├── yolov10/                训练脚本与数据配置（不含数据集与权重）
├── pyproject.toml          依赖声明（uv 管理）
└── uv.lock
```

---

## 快速开始

环境：**Windows 11 + Python 3.10**，依赖用 [uv](https://docs.astral.sh/uv/) 管理。

```bash
git clone <this-repo> && cd auto-parts-inspection
uv sync                    # 主依赖：OCR + 界面 + 串口
uv sync --extra vision     # 需要缺陷检测 / 训练时，补 torch + ultralytics
```

### 混料校验

```bash
# 在线（需要硬件）
run_mixing_check.bat
uv run python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

# 离线回放（不需要硬件）
uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv
```

| 参数 | 含义 | 默认 |
|---|---|---|
| `--SERIAL_PORT1` / `--SERIAL_PORT2` | 两个报警器的串口 | `COM14` / `COM16` |
| `--CAMERA_IP1` / `--CAMERA_IP2` | 相机 1 / 相机 2 的 IP | `192.168.20.20` / `192.168.20.60` |
| `--cap_numb3` | 第三路摄像头编号（自带通常 0，外接 USB 通常 1） | `1` |
| `--frame_delay` | 取帧间隔（毫秒） | `67` |
| `--SNAPSHOT_ROOT` | 报警截图目录 | `D:\MVS\...\baojing` |
| `--cpu` | OCR 用 CPU | 关（用 GPU） |

海康相机需另装 MVS，并把 `MVS_SDK_PATH` 指向其 `MvImport` 目录：

```bat
setx MVS_SDK_PATH "C:\Program Files (x86)\MVS\Development\Samples\Python\MvImport"
```

### 缺陷检测

```bash
uv run python src/defect_detection/main.py --model path/to/best.pt
```

不给 `--model` 时用 `yolov10n.pt`（COCO 预训练，仅用于验证界面流程）。

### 测试

```bash
uv run python -m unittest discover -s tests -v
```

---

## 混料校验：三路分工

| 通道 | 硬件 | 判定 |
|---|---|---|
| 镜头一 | 相机 1（海康 GigE） | 时间窗口内众数编码 = 本路标准答案；出现不一致编码即报警 |
| 镜头二 | 相机 2（海康 GigE） | 同上，阈值独立标定 |
| 镜头三 | 普通摄像头 | 编码落在镜头一/二标准答案之内则放行，否则报警 |

抗误识别三层：**三次采样 → 二次出现 → 众数投票**。规则集中在 `src/mixing_check/engine.py`，
在线（`main.py`）与离线回放（`replay.py`）共用同一份实现。

完整规则见 [docs/03-业务规则-混料校验.md](docs/03-业务规则-混料校验.md)。

---

## 数据与模型

仓库只保留示例素材与训练脚本，**不含**数据集、训练权重、现场录像。

| 内容 | 是否包含 | 说明 |
|---|---|---|
| 示例图片 | 是 | `data/samples/` |
| 训练脚本与数据配置 | 是 | `yolov10/yolov10-main/*/` |
| 数据集（图片 + 标注） | 否 | 按 `mydata.yaml` 目录结构自备 |
| 训练权重（`.pt`） | 否 | 自行训练，或向维护者索取 |

训练流程：

```bash
uv sync --extra vision
# 1) 按 mydata.yaml 放好 images/{train,val,test} 与 labels/{train,val,test}
# 2) 改 mydata.yaml 的 path 为数据集绝对路径
# 3) 训练
uv run python yolov10/yolov10-main/datasets_new/ttrain.py --epochs 100 --batch 8
# 4) 产物 runs/detect/train/weights/best.pt 交给缺陷检测工具
```

---

## 环境要求

| 项 | 要求 |
|---|---|
| 操作系统 | **Windows 11 x64**（build ≥ 22000，实测 25H2 / 26200） |
| Python | 3.10（`paddleocr 2.8.1` + `paddlepaddle 2.6.2` 约束） |
| 图形界面 | 必须有桌面会话（Session 0 会提示后退出） |
| 相机 | 海康 GigE ×2 |
| 摄像头 | 普通摄像头 ×1（第三路） |
| 报警器 | 串口声光报警器 ×2（COM14 / COM16） |
| GPU | 可选，无 GPU 加 `--cpu` |

启动时会打印 `运行环境：Windows 11 build 26200`。现场默认值（串口、摄像头索引、截图目录、
MVS 路径）集中在 `src/common/platform_env.py`。

---

## 文档

| 文档 | 内容 |
|---|---|
| [01-项目背景](docs/01-项目背景.md) | 业务问题、现场约束、需求映射 |
| [02-系统架构](docs/02-系统架构.md) | 分层、数据流、线程模型 |
| [03-业务规则-混料校验](docs/03-业务规则-混料校验.md) | 判定规则、阈值、报警动作 |
| [04-运行与部署](docs/04-运行与部署.md) | 环境搭建、离线回放、现场部署、故障排查 |
| [05-已知问题与路线图](docs/05-已知问题与路线图.md) | 已知限制、改进方向 |

技术笔记见 [notebooks/](notebooks/README.md)。

---

## License

未指定。开源前请补充 `LICENSE`（如 MIT / Apache-2.0）。
