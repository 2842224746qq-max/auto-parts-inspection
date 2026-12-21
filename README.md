# 汽车零件视觉检测系统

面向汽车零件（密封圈）产线的两套视觉检测程序：

- **混料校验** —— 三路画面 OCR 比对喷码型号，防止不同型号混箱
- **缺陷检测** —— YOLOv10 判定外密封圈 / 固定板破损

两个模块服务于同一条产线的不同环节，运行环境与依赖不同，因此相互独立：
混料校验部署在产线工控机上（需要工业相机 + 串口报警器），缺陷检测是可离线运行的单机工具。

```
                        ┌──────────────────────────┐
                        │  src/common（公共组件）   │
                        │  编码规则 / OCR 后处理    │
                        │  报警器 / 海康相机        │
                        └────────────┬─────────────┘
                                     │
              ┌──────────────────────┴──────────────────┐
              ▼                                         ▼
   ┌─────────────────────────┐             ┌─────────────────────────┐
   │ 混料校验（OCR 比对）     │             │ 缺陷检测（YOLOv10）      │
   │ 三路相机 + 声光报警器    │             │ 图片 / 视频 / 摄像头      │
   └─────────────────────────┘             └─────────────────────────┘
```

> 混料校验内置**离线回放**：用视频 / 图片 / OCR 结果代替相机，跑同一套判定规则并生成报告。
> 没有硬件也能验证规则、调阈值、做回归对比。

---

## 目录结构

```
.
├── src/
│   ├── common/                公共组件（两个模块共用）
│   │   ├── code_filter.py       零件编码的正则筛选与字符归一化
│   │   ├── ocr_utils.py         文本框面积 / 众数投票 / 包含判断
│   │   ├── alarm.py             串口声光报警器（指令表 + 封装）
│   │   └── hk_camera.py         海康 GigE 相机封装（MVS SDK）
│   ├── mixing_check/          混料校验
│   │   ├── engine.py            判定引擎（纯逻辑，无 GUI / 硬件依赖）
│   │   ├── main.py              在线模式：三路取帧 + 界面 + 报警
│   │   ├── replay.py            离线回放：视频 / 图片 / OCR 结果 → 报告
│   │   ├── config.py            现场参数（串口 / IP / 阈值 / 截图目录）
│   │   ├── ui_main.py           界面代码（由 ui_main.ui 生成）
│   │   └── ui_main.ui           Qt Designer 界面源文件
│   └── defect_detection/      缺陷检测
│       ├── main.py              YOLOv10 + PyQt5
│       ├── config.py            模型路径 / 输出目录 / 阈值初值
│       ├── ui_main.py           界面代码
│       └── tools/
│           └── image_to_video.py  测试素材生成（图片 → 滑动视频）
├── tests/
│   ├── test_common.py           公共函数行为测试
│   └── test_engine.py           判定规则测试（三层过滤 / 报警条件 / 交叉验证）
├── examples/                  基础练习：PaddleOCR 用法、多线程
├── notebooks/                 技术笔记：相机 / OCR / 正则 / 装饰器 / HSV / 多线程
├── data/samples/              少量示例素材（OCR 样例图、零件近景图）
├── yolov10/                   训练脚本与数据配置示例（不含数据集与权重）
├── docs/                      设计与运行文档
├── pyproject.toml             依赖声明（uv 管理）
└── uv.lock
```

---

## 快速开始

环境：Windows + Python 3.10，依赖统一用 [uv](https://docs.astral.sh/uv/) 管理。

```bash
git clone <this-repo> && cd auto-parts-inspection

uv sync                    # 安装主依赖（OCR + 界面 + 串口）
uv sync --extra vision     # 需要缺陷检测或训练时，再装 torch / ultralytics
```

启动脚本按平台选：Windows 双击 `run_mixing_check.bat` / `run_defect_detection.bat`，
Linux 用 `./run_mixing_check.sh` / `./run_defect_detection.sh`（内部都是 `uv run`）。

### 混料校验

```bash
# 在线模式（需要两台 GigE 相机 + 一个 USB 摄像头 + 两个串口报警器）
uv run python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

# 离线回放（不需要硬件，秒级出结果）
uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv
```

| 参数                            | 含义                       | 默认                              |
| ------------------------------- | -------------------------- | --------------------------------- |
| `--SERIAL_PORT1`                | 镜头一对应报警器串口       | `COM14`                           |
| `--SERIAL_PORT2`                | 镜头二/三对应报警器串口    | `COM16`                           |
| `--CAMERA_IP1` / `--CAMERA_IP2` | 两台海康相机 IP            | `192.168.20.20` / `192.168.20.60` |
| `--cap_numb3`                   | 第三路 USB 摄像头编号      | `1`                               |
| `--frame_delay`                 | 取帧间隔（毫秒，约 15fps） | `67`                              |
| `--SNAPSHOT_ROOT`               | 报警截图根目录             | `D:\MVS\...\baojing`              |

海康相机需要另装 **MVS 客户端**，并把 `MVS_SDK_PATH` 指向其 `MvImport` 目录：

```bash
set MVS_SDK_PATH=D:\Lenovo\AppData\MVS\Development\Samples\Python\MvImport
```

### 缺陷检测

```bash
uv run python src/defect_detection/main.py --model path/to/best.pt
```

不给 `--model` 时使用 `yolov10n.pt`（COCO 预训练权重，只能验证界面流程）。
界面上也可以用「选择模型文件」随时切换 `.pt`。

### 测试

```bash
uv run python -m unittest discover -s tests -v
```

---

## 混料校验：三路画面怎么配合

```
三路取帧(15fps) ──┬─ 镜头一 OCR(每5帧) ─→ 二次出现过滤 ─→ 众数投票 ─→ 与本路标准答案比对 ─┐
                  ├─ 镜头二 OCR(每3帧) ─→ 同上（阈值独立标定）────────────────────────────┤
                  └─ 镜头三 牛皮纸占比≥20% → OCR(每3帧) → 最大面积编码 → 是否在一/二答案内 ─┤
                                                                                        ↓
                                                        报警：闪灯 + 界面⚠ + 截图留证（5s 后自动熄灭）
```

- **镜头一 / 镜头二**：各自统计一段时间窗口内出现最多的编码，作为该路"标准答案"；
  出现与答案不一致的编码即判定混料
- **镜头三**：检出的编码只要落在镜头一/二的答案之内就放行，否则报警

喷码识别在光照、反光、磨损下会偶发单帧错识别，因此叠了三层过滤：
**三次采样 → 二次出现 → 众数投票**。规则全部集中在 `src/mixing_check/engine.py`，
在线模式（`main.py`）与离线回放（`replay.py`）共用同一份实现。

业务规则细节见 [docs/03-业务规则-混料校验.md](docs/03-业务规则-混料校验.md)。

---

## 缺陷检测

三类缺陷：合格 / 外密封圈破损 / 密封圈固定板破损（部分数据集含"两者都破损"）。

- 检测跑在 `QThread` 里，通过信号把 (原图, 结果图, 结果列表) 回传主线程，界面不阻塞
- 三种输入：图片（单帧） / 视频（边检测边写 `result_*.mp4`） / 摄像头
- 结果表格列出「类别 / 置信度 / 中心 X / 中心 Y」

训练入口在 `yolov10/yolov10-main/{datasets,datasets_new}/ttrain.py`，推理演示是同目录的
`ppredict.py`。**仓库不含数据集与训练权重**，如何准备见下一节。

---

## 数据与模型

出于体积与数据合规考虑，本仓库只保留少量示例素材与训练脚本，**不包含**数据集、训练权重、
现场录像：

| 内容                  | 仓库是否包含 | 说明                                              |
| --------------------- | ------------ | ------------------------------------------------- |
| 示例图片              | 是           | `data/samples/` 下的 OCR 样例图与一张零件近景图   |
| 训练脚本与数据配置    | 是           | `yolov10/yolov10-main/*/ttrain.py`、`mydata.yaml` |
| 数据集（图片 + 标注） | 否           | 按 `mydata.yaml` 的目录结构自行准备               |
| 训练权重（`.pt`）     | 否           | 自行训练，或向项目维护者索取                      |
| 现场录像 / 报警截图   | 否           | 属现场数据                                        |

准备流程：

1. 按 `mydata.yaml` 里的 `train / val / test` 目录结构放好图片与 YOLO 格式标注
2. `uv sync --extra vision` 装好 ultralytics + torch
3. 修改 `mydata.yaml` 的 `path` 为实际路径，运行 `ttrain.py`
4. 训练产物在 `runs/detect/train/weights/best.pt`，用 `--model` 指向即可

---

## 文档

| 文档                                                 | 内容                                             |
| ---------------------------------------------------- | ------------------------------------------------ |
| [01-项目背景](docs/01-项目背景.md)                   | 业务痛点、现场约束、需求到实现的映射             |
| [02-系统架构](docs/02-系统架构.md)                   | 分层、数据流、线程模型、依赖方向                 |
| [03-业务规则-混料校验](docs/03-业务规则-混料校验.md) | 三路判定规则、阈值、报警动作、留证策略           |
| [04-运行与部署](docs/04-运行与部署.md)               | uv 环境、相机/串口配置、离线回放、现场部署与排错 |
| [05-已知问题与路线图](docs/05-已知问题与路线图.md)   | 已知限制、改进方向                               |

技术笔记在 [notebooks/](notebooks/)，逐项讲解相机 SDK、OCR、正则、装饰器、HSV 颜色检测与多线程，
每篇都对应现在生产代码里的一段实现。

---

## 环境要求

| 项 | 要求 | 说明 |
|---|---|---|
| 操作系统 | Windows 10/11 x64 或 Ubuntu 22.04+ | 见下方平台支持表 |
| Python | 3.10 | paddleocr 2.8.1 + paddlepaddle 2.6.2 的版本约束 |
| 包管理 | uv | 依赖由 pyproject.toml + uv.lock 管理 |
| 图形界面 | 必须有桌面会话 | 两个模块都是 PyQt5 程序；无显示时给中文提示而不会崩 |
| 相机 | 海康 GigE 工业相机 x2 | 需装对应平台的 MVS |
| 摄像头 | USB 摄像头 x1 | 第三路 |
| 报警器 | 串口声光报警器 x2 | Windows 是 COMx，Linux 是 /dev/ttyUSBx |
| GPU | 可选 | 无 GPU 时加 --cpu 参数 |

### 平台支持

| 平台 | 状态 | 说明 |
|---|---|---|
| Windows 11 25H2（build 26200, x64） | 现场主力，完整功能 | 实测环境 |
| Windows 10 x64 | 预期可用 | MVS 与串口驱动与 Win11 相同 |
| Ubuntu 22.04 / 24.04 x64 | 代码与界面已适配 | 每次提交由 CI 在 ubuntu-latest 上跑全套单测与界面冒烟测试 |
| 其他 Linux 发行版 | 预期可用 | 仅包名不同 |
| macOS | 未支持 | 无 MVS SDK |

平台差异（串口名、USB 摄像头编号、截图目录、MVS 路径、图形会话检查）统一在
`src/common/platform_env.py` 处理，业务代码里没有 `if windows` 这类分支。

Linux 图形依赖（Ubuntu）：

```bash
sudo apt install -y libxcb-xinerama0 libxcb-cursor0 libxkbcommon-x11-0 libgl1 libglib2.0-0 fonts-wqy-microhei
```

`paddleocr` 与 `paddlepaddle` 版本必须匹配，`numpy` 需锁在 1.26.x —— 这些约束已写入
`pyproject.toml`，请通过 `uv sync` 安装而不是手动 pip，避免版本漂移。
---

## License

暂未指定 License。如需开源，建议在仓库根目录添加 `LICENSE`（如 MIT / Apache-2.0）。
