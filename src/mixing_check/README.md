# 模块一：混料校验（mixing_check）

三路画面 OCR + 混料判定 + 声光报警。

```bash
python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16
```

| 文件 | 作用 |
|---|---|
| `engine.py` | **判定引擎**：三层过滤、众数投票、三路交叉验证（纯逻辑，无 GUI/硬件依赖） |
| `main.py` | 在线模式：取三路帧 → OCR → 交给 engine → 报警/截图 |
| `replay.py` | 离线回放：视频/图片/OCR 结果 → 同一引擎 → 报告 |
| `config.py` | 现场参数（串口、相机 IP、阈值、截图目录），支持命令行覆盖 |
| `ui_main.py` | Qt Designer 生成的界面代码（**不要手改**） |
| `ui_main.ui` | 界面源文件（改界面改这里，再 `pyuic5 ui_main.ui -o ui_main.py` 重新生成） |
| `reports/` | 回放产物（报告/时间轴/截图），已被 gitignore |

规则只写在 `engine.py` 一处；在线与离线共用，所以回放结论对现场有参考价值。

## 两种跑法

```bash
# 在线（需相机 + 报警器）
python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

# 离线（无需硬件，秒级）
python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv
```

依赖 `src/common/` 的：`code_filter`（编码正则）、`ocr_utils`（面积/众数/包含）、
`alarm`（串口报警）、`hk_camera`（海康取流）。

**先读业务规则**：[`docs/03-业务规则-混料校验.md`](../../docs/03-业务规则-混料校验.md)
**部署与排错**：[`docs/04-运行与部署.md`](../../docs/04-运行与部署.md)

⚠ 需要真实硬件（2 台 GigE 相机 + 1 个 USB 摄像头 + 2 个串口报警器 + 海康 MVS SDK），
无硬件时只能跑单测。
