# -*- coding: utf-8 -*-
"""汽车零件缺陷检测（YOLOv10 + PyQt5 可视化工具）。

业务背景
--------
零件（密封圈）在装配前需要判定是否破损，缺陷共三类：
``合格 / 外密封圈破损 / 密封圈固定板破损``（4 分类数据集里还有"两者都破损"）。
人工目检强度大、判定标准不一致，因此用 YOLOv10 做目标检测式的缺陷判定，
再由本工具把结果实时叠加到画面上并支持留证。

功能
----
============  ==================================================
功能          说明
============  ==================================================
图片检测      选一张图 → 左右对比原图 / 检测结果 + 结果表格
视频检测      选一个视频 → 边检测边预览，自动把带框视频存到输出目录
摄像头检测    打开本机摄像头（编号 0）实时检测
停止检测      立即中断当前检测线程
保存结果      把当前帧（检测后）存成 jpg
模型选择      运行时切换 ``.pt`` 权重
============  ==================================================

线程模型
--------
检测跑在 :class:`DetectionThread`（``QThread``）里，通过信号把
"(原始帧, 检测后帧, 结果列表)" 回传主线程刷新界面，避免界面卡死。

运行
----
::

    python src/defect_detection/main.py --model path/to/best.pt

依赖：PyQt5、ultralytics、opencv-python、torch。
"""

from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PyQt5 import QtWidgets
from PyQt5.QtCore import QThread, pyqtSignal

# ---------------------------------------------------------------------------
# 兼容"脚本直接运行"与"模块方式运行"两种启动方式
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC_ROOT = os.path.dirname(_HERE)      # src/，为了让 common 包可导入
for _path in (_HERE, _SRC_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from common import platform_env              # noqa: E402  跨平台环境适配
from config import Config, build_config      # noqa: E402
from ui_main import UiMainWindow             # noqa: E402


class DetectionThread(QThread):
    """检测线程：把"取帧 → 推理 → 解析 → 发信号"放在子线程，界面不阻塞。"""

    #: (原始帧, 检测后帧, 检测结果列表)，均为 RGB 格式
    frame_received = pyqtSignal(np.ndarray, np.ndarray, list)
    #: 线程结束通知
    finished_signal = pyqtSignal()

    def __init__(self, model, source, conf: float, iou: float, frame_delay: float = 0.03, parent=None):
        """
        :param model: 已加载的 YOLO 模型
        :param source: 检测源：图片路径 / 视频路径 / 摄像头编号(int)
        :param conf: 置信度阈值
        :param iou: IoU 阈值
        :param frame_delay: 每帧额外延时，用于限制检测帧率
        """
        super().__init__(parent)
        self.model = model
        self.source = source
        self.conf = conf
        self.iou = iou
        self.frame_delay = frame_delay
        self.running = True

    # ------------------------------------------------------------------
    def run(self) -> None:
        """线程入口：按检测源类型分流。"""
        cap = None
        try:
            if isinstance(self.source, int) or str(self.source).endswith((".mp4", ".avi", ".mov")):
                cap = cv2.VideoCapture(self.source)
                while self.running and cap.isOpened():
                    ok, frame = cap.read()
                    if not ok:
                        break
                    self._process_frame(frame)
                    # 限制处理速度（约 30fps），避免占满 CPU
                    import time
                    time.sleep(self.frame_delay)
            else:
                frame = cv2.imread(self.source)
                if frame is not None:
                    self._process_frame(frame)
        except Exception as exc:  # 交给主线程弹窗提示
            print("Detection error:", exc)
            QtWidgets.QMessageBox.critical(None, "检测错误", "检测过程中出现错误：{0}".format(exc))
        finally:
            # 无论正常结束还是异常退出，都要释放 VideoCapture
            if cap is not None:
                cap.release()
            self.finished_signal.emit()

    def _process_frame(self, frame: np.ndarray) -> None:
        """单帧推理 + 绘制 + 结果解析 + 信号发送。"""
        original = frame.copy()
        results = self.model(frame, conf=self.conf, iou=self.iou)
        annotated = results[0].plot()

        detections = []
        for result in results:
            for box in result.boxes:
                class_id = int(box.cls)
                class_name = self.model.names[class_id]
                confidence = float(box.conf)
                x, y, _w, _h = box.xywh[0].tolist()   # 中心点坐标 + 宽高
                detections.append((class_name, confidence, x, y))

        # Qt 显示要求 RGB，OpenCV 是 BGR
        self.frame_received.emit(
            cv2.cvtColor(original, cv2.COLOR_BGR2RGB),
            cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
            detections,
        )

    def stop(self) -> None:
        """请求停止（下一帧循环处生效）。"""
        self.running = False


class MainWindow(QtWidgets.QMainWindow):
    """主窗口：界面交互 + 检测任务调度。"""

    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg

        # 1. 界面
        self.ui = UiMainWindow()
        self.ui.setupUi(self)

        # 2. 信号连接
        self.ui.image_btn.clicked.connect(self.detect_image)
        self.ui.video_btn.clicked.connect(self.detect_video)
        self.ui.camera_btn.clicked.connect(self.detect_camera)
        self.ui.stop_btn.clicked.connect(self.stop_detection)
        self.ui.save_btn.clicked.connect(self.save_result)
        self.ui.model_btn.clicked.connect(self.select_model_file)

        # 3. 业务状态
        self.model = None               # YOLO 模型实例
        self.detection_thread = None    # 当前检测线程
        self.current_image = None       # 当前原始图片（RGB）
        self.current_result = None      # 当前检测结果（RGB）
        self.video_writer = None        # 视频写入器
        self.is_camera_running = False
        self.is_video_running = False
        self.last_detection_result = None
        self.selected_model_path = None

        # 4. 阈值初值取自配置
        self.ui.confidence_spinbox.setValue(cfg.default_conf)
        self.ui.iou_spinbox.setValue(cfg.default_iou)

        # 5. 预加载模型（运行时也可用界面上的"选择模型文件"切换）
        if cfg.model_path and os.path.exists(cfg.model_path):
            self.load_model(cfg.model_path)
            self.selected_model_path = cfg.model_path
            self.ui.model_path_label.setText(os.path.basename(cfg.model_path))

    # ------------------------------------------------------------------
    # 模型
    # ------------------------------------------------------------------
    def select_model_file(self) -> None:
        """弹出文件对话框选择本地 ``.pt`` 权重并加载。"""
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择YOLO模型文件", "", "PyTorch模型文件 (*.pt);;所有文件 (*.*)"
        )
        if file_path:
            self.selected_model_path = file_path
            self.ui.model_path_label.setText(os.path.basename(file_path))
            self.load_model(file_path)

    def load_model(self, model_path: str | None = None) -> None:
        """加载模型；未指定时依次回退到已选路径、配置默认权重。"""
        try:
            # 延迟导入：没装 torch/ultralytics 的机器也能启动界面并看到明确提示
            from ultralytics import YOLO

            path = model_path or self.selected_model_path or self.cfg.model_path
            self.model = YOLO(path)
            self.ui.update_status("模型加载成功：{0}".format(os.path.basename(path)))
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "错误", "模型加载失败: {0}".format(exc))
            self.ui.update_status("模型加载失败")

    # ------------------------------------------------------------------
    # 三种检测入口（前置校验逻辑一致，抽成 _ready()）
    # ------------------------------------------------------------------
    def _ready(self) -> bool:
        """检测前置校验：模型已加载、没有正在跑的任务。"""
        if self.model is None:
            QtWidgets.QMessageBox.warning(self, "警告", "请先选择并加载模型！")
            return False
        if self.detection_thread and self.detection_thread.isRunning():
            QtWidgets.QMessageBox.warning(self, "警告", "请先停止当前检测任务")
            return False
        return True

    def _start_thread(self, source) -> None:
        """创建并启动检测线程。"""
        conf = self.ui.confidence_spinbox.value()
        iou = self.ui.iou_spinbox.value()
        self.detection_thread = DetectionThread(
            self.model, source, conf, iou, self.cfg.frame_delay_seconds
        )
        self.detection_thread.frame_received.connect(self.on_frame_received)
        self.detection_thread.finished_signal.connect(self.on_detection_finished)
        self.detection_thread.start()

    def detect_image(self) -> None:
        """图片检测。"""
        if not self._ready():
            return
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片文件 (*.jpg *.jpeg *.png *.bmp)"
        )
        if not file_path:
            return

        self.ui.clear_results()
        self.current_image = cv2.cvtColor(cv2.imread(file_path), cv2.COLOR_BGR2RGB)
        self.ui.display_image(self.ui.original_image_label, self.current_image)
        self._start_thread(file_path)
        self.ui.update_status("正在检测图片: {0}".format(os.path.basename(file_path)))

    def detect_video(self) -> None:
        """视频检测：先按源视频参数建好写入器，边检测边保存。"""
        if not self._ready():
            return
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择视频", "", "视频文件 (*.mp4 *.avi *.mov)"
        )
        if not file_path:
            return

        self.ui.clear_results()
        self.is_video_running = True

        cap = cv2.VideoCapture(file_path)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()

        os.makedirs(self.cfg.output_dir, exist_ok=True)
        import time
        save_path = os.path.join(self.cfg.output_dir, "result_{0}.mp4".format(time.strftime("%Y%m%d_%H%M%S")))
        fourcc = cv2.VideoWriter_fourcc(*self.cfg.video_fourcc)
        self.video_writer = cv2.VideoWriter(save_path, fourcc, fps, (width, height))

        self._start_thread(file_path)
        self.ui.update_status("正在检测视频: {0}".format(os.path.basename(file_path)))

    def detect_camera(self) -> None:
        """摄像头实时检测（默认编号 0）。"""
        if not self._ready():
            return
        self.ui.clear_results()
        self.is_camera_running = True
        self._start_thread(0)
        self.ui.update_status("正在从摄像头检测...")

    def stop_detection(self) -> None:
        """停止当前检测并释放资源。"""
        if self.detection_thread and self.detection_thread.isRunning():
            self.detection_thread.stop()
            self.detection_thread.quit()
            self.detection_thread.wait()

        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None

        self.is_camera_running = False
        self.is_video_running = False
        self.ui.update_status("检测已停止")

    # ------------------------------------------------------------------
    # 回调
    # ------------------------------------------------------------------
    def on_frame_received(self, original_frame, result_frame, detections) -> None:
        """收到一帧检测结果：刷新显示、结果表格，必要时写入视频。"""
        self.ui.display_image(self.ui.original_image_label, original_frame)
        self.ui.display_image(self.ui.result_image_label, result_frame)
        self.last_detection_result = result_frame

        self.ui.clear_results()
        for class_name, confidence, x, y in detections:
            self.ui.add_detection_result(class_name, confidence, x, y)

        if self.video_writer:
            self.video_writer.write(cv2.cvtColor(result_frame, cv2.COLOR_RGB2BGR))

    def on_detection_finished(self) -> None:
        """检测线程结束回调。"""
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
            self.ui.update_status("视频检测完成，结果已保存到 {0}".format(self.cfg.output_dir))
        elif self.is_camera_running:
            self.ui.update_status("摄像头检测已停止")
        else:
            self.ui.update_status("图片检测完成")

    def save_result(self) -> None:
        """把当前检测结果帧保存为 jpg（视频/摄像头场景即"截图"）。"""
        if self.last_detection_result is None:
            QtWidgets.QMessageBox.warning(self, "警告", "没有可保存的检测结果")
            return

        os.makedirs(self.cfg.output_dir, exist_ok=True)
        import time
        stamp = time.strftime("%Y%m%d_%H%M%S")
        prefix = "snapshot" if (self.is_camera_running or self.is_video_running) else "result"
        save_path = os.path.join(self.cfg.output_dir, "{0}_{1}.jpg".format(prefix, stamp))
        cv2.imwrite(save_path, cv2.cvtColor(self.last_detection_result, cv2.COLOR_RGB2BGR))
        self.ui.update_status("已保存: {0}".format(save_path))

    def closeEvent(self, event) -> None:
        """关窗前停止检测，避免线程残留。"""
        self.stop_detection()
        event.accept()


def _ensure_utf8_stdio() -> None:
    """把标准输出切到 UTF-8。

    Windows 控制台默认是 GBK，英文版系统是 cp1252；一旦用管道重定向日志
    （`... 2>&1 | tee run.log`）或进入 CI，打印中文就会 UnicodeEncodeError 直接退出。
    这里做一次兜底，失败也不影响启动。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv=None) -> None:
    """程序入口。"""
    _ensure_utf8_stdio()
    cfg = build_config(argv)

    # 没有图形会话时给出中文提示，而不是让 Qt 抛一屏英文栈
    reason = platform_env.gui_unavailable_reason()
    if reason:
        print(reason, file=sys.stderr)
        hint = platform_env.gui_setup_hint()
        if hint:
            print("", file=sys.stderr)
            print(hint, file=sys.stderr)
        sys.exit(1)

    app = QtWidgets.QApplication(sys.argv[:1])
    app.setStyle("Fusion")            # 跨平台外观一致
    try:
        window = MainWindow(cfg)
    except Exception as exc:
        print("初始化失败：" + str(exc), file=sys.stderr)
        print("请检查模型文件与 PyQt5 环境。", file=sys.stderr)
        sys.exit(3)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
