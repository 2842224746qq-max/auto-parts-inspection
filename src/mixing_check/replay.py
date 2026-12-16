# -*- coding: utf-8 -*-
"""混料校验离线回放：不接相机，也能验证规则与阈值。

为什么需要它
------------
在线模式必须有三路相机 + 两个串口报警器才能启动，导致：

- 改完阈值无法立刻验证，只能等上产线
- 无法回答"这次改动到底是变好还是变坏"（没有基线）
- 新同事没法在工位外把规则跑一遍

本工具用**与在线模式完全相同的判定引擎**（:mod:`engine`）跑三种回放源，
产出可留档、可对比的报告。

三种回放源
----------
=================  =========================================  ==========================
源                 命令                                        用途
=================  =========================================  ==========================
视频               ``--video 1=a.mp4 2=b.mp4 3=c.mp4``        最接近现场（含真实 OCR）
图片目录           ``--images 1=frames/``                      素材只有截图时
OCR 结果 CSV       ``--ocr-csv ocr_dump.csv``                  纯规则回归，秒级，调阈值首选
=================  =========================================  ==========================

推荐工作流（先录一次，再反复调参）::

    # ① 用现场录像跑一次，把 OCR 结果录下来
    python src/mixing_check/replay.py --video 1=a.mp4 2=b.mp4 3=c.mp4 --dump-ocr runs/ocr.csv

    # ② 之后只改 config.py 的阈值，反复回放 CSV（不需要相机、不需要 OCR，几秒出结果）
    python src/mixing_check/replay.py --ocr-csv runs/ocr.csv --out runs/tuned

产出
----
``<out>/report.md``     人读的报告：摘要 + 判定时间轴 + 报警清单
``<out>/timeline.csv``  机读的时间轴，便于做统计或画图
``<out>/snapshots/``    报警时刻的画面（视频/图片模式才有）
``<out>/ocr_dump.csv``  仅在 ``--dump-ocr`` 时生成

示例::

    python src/mixing_check/replay.py \\
        --video 1=data/samples/site_photos/现场画面1.mp4 \\
        --video 2=data/samples/site_photos/现场画面2.mp4 \\
        --video 3=data/samples/site_photos/现场画面3.mp4 \\
        --limit 300
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC_ROOT = os.path.dirname(_HERE)
for _path in (_HERE, _SRC_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import Config, build_config        # noqa: E402
from engine import (                            # noqa: E402
    STATUS_ALARM,
    STATUS_OK,
    STATUS_SKIP,
    MixingCheckEngine,
    Verdict,
    kraft_paper_ratio,
)

logger = logging.getLogger("mixing_check.replay")

IMAGE_EXTS = (".bmp", ".jpg", ".jpeg", ".png")
CHANNELS = (1, 2, 3)


# ---------------------------------------------------------------------------
# 帧源
# ---------------------------------------------------------------------------
class FrameSource:
    """一帧一帧地给出画面（视频或图片序列）。"""

    def read(self) -> Optional[np.ndarray]:
        raise NotImplementedError

    def release(self) -> None:
        pass

    @property
    def name(self) -> str:
        return getattr(self, "_name", "unknown")


class VideoSource(FrameSource):
    """视频文件源。"""

    def __init__(self, path: str, size: Tuple[int, int]):
        self._name = path
        self.size = size
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise SystemExit("无法打开视频：{0}".format(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 15.0

    def read(self) -> Optional[np.ndarray]:
        ok, frame = self.cap.read()
        if not ok:
            return None
        return cv2.resize(frame, self.size)

    def release(self) -> None:
        self.cap.release()


class ImageSeqSource(FrameSource):
    """图片目录源：按文件名排序后逐张给出。"""

    def __init__(self, folder: str, size: Tuple[int, int]):
        self._name = folder
        self.size = size
        self.paths: List[str] = sorted(
            os.path.join(folder, f) for f in os.listdir(folder)
            if f.lower().endswith(IMAGE_EXTS)
        )
        if not self.paths:
            raise SystemExit("目录里没有图片：{0}".format(folder))
        self.fps = 15.0         # 图片没有帧率，统一按现场 15fps 折算时间轴
        self._idx = 0

    def read(self) -> Optional[np.ndarray]:
        if self._idx >= len(self.paths):
            return None
        path = self.paths[self._idx]
        self._idx += 1
        # 用 imdecode 读，才能处理中文路径
        data = np.fromfile(path, dtype=np.uint8)
        frame = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if frame is None:
            return None
        return cv2.resize(frame, self.size)


def build_source(spec: str, size: Tuple[int, int], use_images: bool) -> FrameSource:
    """解析 ``CH=PATH`` 形式的来源参数。"""
    if "=" not in spec:
        raise SystemExit("来源参数必须是 CH=PATH 形式，例如 1=video.mp4，收到：{0}".format(spec))
    channel, path = spec.split("=", 1)
    channel = channel.strip()
    if channel not in ("1", "2", "3"):
        raise SystemExit("通道号只能是 1/2/3，收到：{0}".format(channel))
    path = path.strip()
    if not os.path.exists(path):
        raise SystemExit("路径不存在：{0}".format(path))
    is_dir = os.path.isdir(path)
    if use_images and not is_dir:
        raise SystemExit("--images 需要目录：{0}".format(path))
    if not use_images and is_dir:
        raise SystemExit("--video 需要文件（目录请用 --images）：{0}".format(path))
    return ImageSeqSource(path, size) if is_dir else VideoSource(path, size)


# ---------------------------------------------------------------------------
# OCR-CSV 回放：把一行 CSV 还原成 PaddleOCR 的结果结构
# ---------------------------------------------------------------------------
@dataclass
class OcrRow:
    frame: int
    channel: int
    text: str
    conf: float
    x: float
    area: float


def load_ocr_csv(path: str) -> Dict[int, Dict[int, List[OcrRow]]]:
    """读 OCR 结果 CSV → ``{frame: {channel: [row, ...]}}``。"""
    table: Dict[int, Dict[int, List[OcrRow]]] = {}
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                item = OcrRow(
                    frame=int(float(row["frame"])),
                    channel=int(float(row["channel"])),
                    text=row["text"],
                    conf=float(row["conf"]),
                    x=float(row["x"]),
                    area=float(row["area"]),
                )
            except (KeyError, ValueError):
                logger.warning("跳过无法解析的 CSV 行：%s", row)
                continue
            table.setdefault(item.frame, {}).setdefault(item.channel, []).append(item)
    return table


def row_to_ocr_result(row: OcrRow) -> list:
    """把 CSV 行还原成 ``[[item, ...]]`` 结构，面积用 w*h 近似等于原始面积。

    这样置信度 / 面积 / 坐标三个过滤条件仍然生效——改阈值能立刻看到效果。
    """
    side = max(1.0, row.area ** 0.5)
    left, top = row.x, 0.0
    points = [[left, top], [left + side, top], [left + side, top + side], [left, top + side]]
    return [[points, (row.text, row.conf)]]


def ocr_result_to_rows(frame: int, channel: int, ocr_result) -> List[OcrRow]:
    """把真实 OCR 结果转成 CSV 行（用于 ``--dump-ocr``）。"""
    from engine import iter_ocr_items
    from common.ocr_utils import box_area

    rows: List[OcrRow] = []
    for item in iter_ocr_items(ocr_result):
        try:
            rows.append(OcrRow(frame=frame, channel=channel, text=item[1][0],
                               conf=float(item[1][1]), x=float(item[0][0][0]),
                               area=float(box_area(item))))
        except Exception:
            continue
    return rows


# ---------------------------------------------------------------------------
# 回放
# ---------------------------------------------------------------------------
@dataclass
class ReplayStats:
    frames: int = 0
    ocr_calls: int = 0
    ocr_seconds: float = 0.0
    skipped_by_kraft: int = 0
    per_channel_ocr: Dict[int, int] = field(default_factory=dict)
    per_channel_status: Dict[int, Dict[str, int]] = field(default_factory=dict)
    alarms: List[Verdict] = field(default_factory=list)
    verdicts: List[Verdict] = field(default_factory=list)
    snapshots: List[Tuple[Verdict, str]] = field(default_factory=list)

    def note(self, verdict: Verdict) -> None:
        self.verdicts.append(verdict)
        bucket = self.per_channel_status.setdefault(verdict.channel, {})
        bucket[verdict.status] = bucket.get(verdict.status, 0) + 1
        if verdict.is_alarm:
            self.alarms.append(verdict)


def _channel_cfg(cfg: Config, channel: int):
    return {1: cfg.channel_1, 2: cfg.channel_2, 3: cfg.channel_3}[channel]


def _push(engine: MixingCheckEngine, channel: int, payload, frame: int) -> Optional[Verdict]:
    if channel == 1:
        return engine.push_channel_1(payload, frame)
    if channel == 2:
        return engine.push_channel_2(payload, frame)
    return engine.push_channel_3(payload, frame)


def replay_video(cfg: Config, specs: Dict[int, FrameSource], limit: int, stride: int,
                 out_dir: str, save_snapshot: bool, engine: MixingCheckEngine,
                 ocr, stats: ReplayStats, dump_rows: Optional[List[OcrRow]] = None) -> None:
    """视频/图片回放。"""
    snap_dir = os.path.join(out_dir, "snapshots")
    if save_snapshot:
        os.makedirs(snap_dir, exist_ok=True)

    frame_counter = 0
    processed = 0
    while True:
        if limit and processed >= limit:
            break
        # 三路同步推进；任一路结束就停（取最短长度）
        frames: Dict[int, np.ndarray] = {}
        ended = False
        for channel in CHANNELS:
            src = specs.get(channel)
            if src is None:
                continue
            frame = src.read()
            if frame is None:
                ended = True
                break
            frames[channel] = frame
        if ended or not frames:
            break

        processed += 1
        frame_counter += 1
        if stride > 1 and frame_counter % stride != 0:
            continue
        stats.frames += 1

        for channel in sorted(frames):
            ch_cfg = _channel_cfg(cfg, channel)
            if frame_counter % ch_cfg.ocr_every_n_frames != 0:
                continue
            frame = frames[channel]

            # 镜头三：牛皮纸门控（与在线模式同一函数）
            if channel == 3:
                ratio = kraft_paper_ratio(frame, cfg)
                if ratio < cfg.kraft_paper_ratio:
                    stats.skipped_by_kraft += 1
                    continue

            t0 = time.perf_counter()
            result = ocr.ocr(frame, cls=False)
            stats.ocr_seconds += time.perf_counter() - t0
            stats.ocr_calls += 1
            stats.per_channel_ocr[channel] = stats.per_channel_ocr.get(channel, 0) + 1

            if dump_rows is not None:
                dump_rows.extend(ocr_result_to_rows(frame_counter, channel, result))

            verdict = _push(engine, channel, result, frame_counter)
            if verdict is None:
                continue
            stats.note(verdict)

            if verdict.is_alarm and save_snapshot:
                path = os.path.join(snap_dir, "f{0:06d}_ch{1}.jpg".format(frame_counter, channel))
                annotated = cv2.putText(frame.copy(), verdict.text, (30, 60),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3, cv2.LINE_AA)
                cv2.imencode(".jpg", annotated)[1].tofile(path)
                stats.snapshots.append((verdict, os.path.basename(path)))

            # 与在线模式一致：镜头一/二报警后帧号归零
            if verdict.is_alarm and channel in (1, 2):
                frame_counter = 0

    for src in specs.values():
        src.release()


def replay_ocr_csv(cfg: Config, table: Dict[int, Dict[int, List[OcrRow]]],
                   engine: MixingCheckEngine, stats: ReplayStats, out_dir: str) -> None:
    """OCR 结果回放（纯规则）。"""
    for frame_no in sorted(table):
        stats.frames += 1
        for channel in sorted(table[frame_no]):
            rows = table[frame_no][channel]
            # 合并成一次"OCR 结果"：每个 row 都是 PaddleOCR 结构里的一个 item
            payload = [row_to_ocr_result(row) for row in rows]
            payload = [item for group in payload for item in group]
            verdict = _push(engine, channel, [payload] if payload else [None], frame_no)
            if verdict is not None:
                stats.note(verdict)


# ---------------------------------------------------------------------------
# 报告
# ---------------------------------------------------------------------------
def write_report(cfg: Config, stats: ReplayStats, out_dir: str, meta: Dict[str, str],
                 fps: float) -> str:
    """生成 report.md 与 timeline.csv，返回 report.md 路径。"""
    os.makedirs(out_dir, exist_ok=True)
    duration = stats.frames / fps if fps else 0.0

    lines: List[str] = []
    add = lines.append

    add("# 混料校验离线回放报告")
    add("")
    add("> 由 `src/mixing_check/replay.py` 自动生成。判定规则与在线模式完全相同（共用 `engine.py`）。")
    add("")
    add("## 一、运行信息")
    add("")
    add("| 项 | 值 |")
    add("|---|---|")
    for key, value in meta.items():
        add("| {0} | {1} |".format(key, value))
    add("| 处理帧数 | {0} |".format(stats.frames))
    add("| 折算时长（按 {0:.0f}fps） | {1:.1f} 秒 |".format(fps, duration))
    add("| OCR 次数 | {0}（按通道：{1}） |".format(
        stats.ocr_calls,
        "、".join("ch{0}={1}".format(k, v) for k, v in sorted(stats.per_channel_ocr.items())) or "—"))
    if stats.ocr_calls:
        add("| 单次 OCR 平均耗时 | {0:.1f} ms |".format(
            stats.ocr_seconds / stats.ocr_calls * 1000))
    if stats.skipped_by_kraft:
        add("| 镜头三被牛皮纸门控跳过 | {0} 次 |".format(stats.skipped_by_kraft))
    add("")

    add("## 二、判定小结")
    add("")
    add("| 通道 | ok | alarm | skip | 最终标准答案 |")
    add("|---|---|---|---|---|")
    used_channels = [ch for ch in CHANNELS
                     if ch in stats.per_channel_status or ch in stats.per_channel_ocr]
    if not used_channels:
        add("| — | 0 | 0 | 0 | — |")
    for channel in used_channels:
        bucket = stats.per_channel_status.get(channel, {})
        answer = stats_answer(stats, channel) if channel in (1, 2) else "—"
        add("| 镜头{0} | {1} | {2} | {3} | {4} |".format(
            channel, bucket.get(STATUS_OK, 0), bucket.get(STATUS_ALARM, 0),
            bucket.get(STATUS_SKIP, 0), answer))
    add("")
    add("**报警次数：{0}**".format(len(stats.alarms)))
    if not stats.alarms:
        add("")
        add("> 本次回放没有产生报警。可能原因：①素材里没有混料（正常）；"
            "②画面里编码太小/太糊，被面积或置信度过滤掉了；③阈值偏严。"
            "建议先看 timeline 里有没有 `skip` 记录，确认是「没检出」还是「没触发」。")
    add("")

    add("## 三、报警清单")
    add("")
    snapshot_map = {id(v): name for v, name in stats.snapshots}
    if stats.alarms:
        add("| 帧号 | 通道 | 本帧编码 | 标准答案 | 理由 | 截图 |")
        add("|---|---|---|---|---|---|")
        for v in stats.alarms:
            add("| {0} | 镜头{1} | {2} | {3} | {4} | {5} |".format(
                v.frame, v.channel, ", ".join(v.codes) or "—", v.answer or "—",
                v.reason, snapshot_map.get(id(v), "—")))
    else:
        add("（无）")
    add("")

    add("## 四、判定时间轴")
    add("")
    if stats.verdicts:
        add("| 帧号 | 时间(s) | 通道 | 本帧编码 | 标准答案 | 判定 | 理由 |")
        add("|---|---|---|---|---|---|---|")
        for v in stats.verdicts:
            add("| {0} | {1:.2f} | 镜头{2} | {3} | {4} | {5} | {6} |".format(
                v.frame, v.frame / fps if fps else 0.0, v.channel,
                ", ".join(v.codes) or "—", v.answer or "—", v.status, v.reason))
    else:
        add("（本次回放没有产生任何判定：可能素材里没有可识别的编码，或采样节流未达到判定轮次。）")
    add("")

    add("## 五、本次使用的阈值")
    add("")
    add("| 通道 | 置信度 | 面积下限 | x 区间 | OCR 间隔 | 投票窗口 |")
    add("|---|---|---|---|---|---|")
    for channel in CHANNELS:
        c = _channel_cfg(cfg, channel)
        add("| 镜头{0} | >{1} | >{2} | {3}~{4} | 每{5}帧 | {6} |".format(
            channel, c.conf_threshold, c.min_area or "—",
            c.x_min, "∞" if c.x_max == float("inf") else c.x_max,
            c.ocr_every_n_frames, c.vote_reset_every_n_frames or "—"))
    add("")
    add("牛皮纸占比门槛：{0}%（HSV {1}~{2}）".format(
        cfg.kraft_paper_ratio, list(cfg.kraft_hsv_lower), list(cfg.kraft_hsv_upper)))
    add("")

    report_path = os.path.join(out_dir, "report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    csv_path = os.path.join(out_dir, "timeline.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["frame", "time_s", "channel", "codes", "answer", "status", "reason"])
        for v in stats.verdicts:
            writer.writerow([v.frame, "{0:.3f}".format(v.frame / fps if fps else 0),
                             v.channel, "|".join(v.codes), v.answer, v.status, v.reason])
    return report_path


def stats_answer(stats: ReplayStats, channel: int) -> str:
    """从判定记录里取该通道最后一个非空标准答案（报告展示用）。"""
    answer = ""
    for v in stats.verdicts:
        if v.channel == channel and v.answer:
            answer = v.answer
    return answer or "—"


# ---------------------------------------------------------------------------
# 命令行
# ---------------------------------------------------------------------------
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="混料校验离线回放（用视频/图片/OCR结果代替相机）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--video", action="append", default=[], metavar="CH=PATH",
                        help="视频来源，可重复，例如 --video 1=a.mp4 --video 2=b.mp4")
    parser.add_argument("--images", action="append", default=[], metavar="CH=DIR",
                        help="图片目录来源，可重复")
    parser.add_argument("--ocr-csv", type=str, default="", metavar="PATH",
                        help="OCR 结果 CSV（列：frame,channel,text,conf,x,area），纯规则回放")
    parser.add_argument("--limit", type=int, default=0, help="最多处理多少帧（0=不限）")
    parser.add_argument("--stride", type=int, default=1, help="每 N 帧取 1 帧（加速用）")
    parser.add_argument("--gpu", action="store_true", help="OCR 使用 GPU（默认用 CPU，兼容性更好）")
    parser.add_argument("--out", type=str, default="", help="报告输出目录（默认 reports/replay_<时间>）")
    parser.add_argument("--dump-ocr", type=str, default="", metavar="PATH",
                        help="把本次 OCR 结果导出为 CSV，供后续 --ocr-csv 快速回放")
    parser.add_argument("--no-snapshot", action="store_true", help="不保存报警截图")
    # 复用在线模式的现场参数（串口/IP 与回放无关，仅阈值有用）
    args, _unknown = parser.parse_known_args(argv)
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    args = parse_args(argv)
    cfg = build_config([])          # 阈值取 config.py 默认值（现场已调通的配置）

    if not (args.video or args.images or args.ocr_csv):
        print("请至少指定一种来源：--video / --images / --ocr-csv（见 --help）")
        return 2

    out_dir = args.out or os.path.join(_HERE, "reports",
                                       "replay_" + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out_dir, exist_ok=True)

    engine = MixingCheckEngine(cfg)
    stats = ReplayStats()
    fps = 15.0
    meta: Dict[str, str] = {"来源": ""}

    if args.ocr_csv:
        table = load_ocr_csv(args.ocr_csv)
        if not table:
            print("CSV 里没有有效数据：{0}".format(args.ocr_csv))
            return 2
        meta["来源"] = "OCR 结果 CSV：{0}（共 {1} 帧记录）".format(args.ocr_csv, len(table))
        meta["说明"] = "纯规则回放：不跑 OCR，只验证判定链路与阈值"
        replay_ocr_csv(cfg, table, engine, stats, out_dir)
    else:
        # 视频 / 图片模式才需要 PaddleOCR
        from paddleocr import PaddleOCR
        ocr = PaddleOCR(use_angle_cls=False, use_gpu=args.gpu, lang="en", show_log=False)

        specs: Dict[int, FrameSource] = {}
        for spec in args.video:
            channel = int(spec.split("=", 1)[0])
            specs[channel] = build_source(spec, cfg.display_size, use_images=False)
        for spec in args.images:
            channel = int(spec.split("=", 1)[0])
            if channel in specs:
                raise SystemExit("通道 {0} 被指定了两次".format(channel))
            specs[channel] = build_source(spec, cfg.display_size, use_images=True)

        meta["来源"] = "；".join("镜头{0}={1}".format(ch, s.name) for ch, s in sorted(specs.items()))
        meta["说明"] = "视频/图片回放：真实 OCR + 同一套判定规则"
        meta["limit / stride"] = "{0} / {1}".format(args.limit or "不限", args.stride)
        fps = next(iter(specs.values())).fps if specs else 15.0

        dump_rows: Optional[List[OcrRow]] = [] if args.dump_ocr else None
        replay_video(cfg, specs, args.limit, args.stride, out_dir,
                     not args.no_snapshot, engine, ocr, stats, dump_rows)

        if args.dump_ocr:
            dump_rows = dump_rows or []
            dump_path = args.dump_ocr if os.path.isabs(args.dump_ocr) \
                else os.path.join(out_dir, args.dump_ocr)
            os.makedirs(os.path.dirname(os.path.abspath(dump_path)) or ".", exist_ok=True)
            with open(dump_path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["frame", "channel", "text", "conf", "x", "area"])
                for row in dump_rows:
                    writer.writerow([row.frame, row.channel, row.text,
                                     "{0:.4f}".format(row.conf), "{0:.1f}".format(row.x),
                                     "{0:.1f}".format(row.area)])
            meta["OCR 结果已导出"] = "{0}（{1} 条）".format(dump_path, len(dump_rows))

    report = write_report(cfg, stats, out_dir, meta, fps)

    print("")
    print("回放完成：{0} 帧，判定 {1} 次，报警 {2} 次".format(
        stats.frames, len(stats.verdicts), len(stats.alarms)))
    print("报告：{0}".format(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
