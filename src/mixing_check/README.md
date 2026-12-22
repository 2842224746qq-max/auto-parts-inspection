# 模块一：混料校验

三路画面 OCR + 混料判定 + 声光报警。

```bash
run_mixing_check.bat
uv run python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16
```

| 文件 | 作用 |
|---|---|
| `engine.py` | 判定引擎：三层过滤、众数投票、三路交叉验证（纯逻辑） |
| `main.py` | 在线模式：取帧 → OCR → engine → 报警 / 截图 |
| `replay.py` | 离线回放：视频 / 图片 / OCR 结果 → engine → 报告 |
| `config.py` | 现场参数（串口、IP、阈值、截图目录） |
| `ui_main.py` | 由 `ui_main.ui` 生成，**不要手改** |
| `ui_main.ui` | 界面源文件（改 `pyuic5 ui_main.ui -o ui_main.py` 重新生成） |
| `reports/` | 回放产物（已 gitignore） |

规则只在 `engine.py` 实现一次，在线与回放共用。

```bash
# 离线（无需硬件）
uv run python src/mixing_check/replay.py --ocr-csv data/samples/ocr_demo.csv
```

硬件：相机 1、相机 2（海康 GigE）+ 第三路普通摄像头 + 2 个串口报警器。
业务规则见 [`docs/03`](../../docs/03-业务规则-混料校验.md)，部署见 [`docs/04`](../../docs/04-运行与部署.md)。
