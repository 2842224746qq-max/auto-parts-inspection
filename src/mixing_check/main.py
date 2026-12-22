# -*- coding: utf-8 -*-
"""汽车零件混料校验 —— 在线模式（三路相机 + 界面 + 声光报警）。

本文件只负责"看得见、摸得着"的部分：

- 打开三路相机、定时取帧、显示画面
- 调 OCR、把结果交给判定引擎
- 判定为混料时：⚠ + 闪灯 + 截图留证

**判定规则不在这里**，全部在 :mod:`engine` 里，与离线回放（``replay.py``）共用同一套代码。
这样调阈值、验规则、写单测都不用接相机。

业务规则说明见 ``docs/03-业务规则-混料校验.md``；离线回放见 ``docs/04-运行与部署.md``。

运行::

    python src/mixing_check/main.py --SERIAL_PORT1 COM14 --SERIAL_PORT2 COM16

依赖：PyQt5、opencv-python、paddleocr、pyserial、海康 MVS SDK。
"""

from __future__ import annotations

import logging
import os
import sys
import threading
import time

import cv2
import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import QMainWindow

# ---------------------------------------------------------------------------
# 让脚本既能 `python src/mixing_check/main.py` 直接运行，
# 也能在仓库根目录用 `python -m src.mixing_check.main` 运行
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC_ROOT = os.path.dirname(_HERE)
for _path in (_HERE, _SRC_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from common import platform_env                       # noqa: E402  跨平台环境适配
from common.alarm import AlarmDevice                  # noqa: E402  串口声光报警器
from config import Config, build_config               # noqa: E402  本模块配置
from engine import MixingCheckEngine, Verdict, kraft_paper_ratio  # noqa: E402  判定引擎
from ui_main import Ui_MainWindow                     # noqa: E402  Qt Designer 生成的界面

logger = logging.getLogger("mixing_check")


class MixingCheckWindow(QMainWindow, Ui_MainWindow):
    """混料校验主窗口。

    界面控件名沿用 ``ui_main.ui`` 的定义（label / label_2 / label_3 为三路画面，
    lineEdit / lineEdit_2 / lineEdit_3 为三路识别结果，label_4/5/6 为 ⚠ 报警图标），
    因此下面直接使用这些控件名，便于对照原界面文件。
    """

    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.setupUi(self)

        # ---------------- 判定引擎（规则全在里面） ----------------
        self.engine = MixingCheckEngine(cfg)

        # ---------------- 报警器（串口） ----------------
        # 现场接线：报警器 1 接 COM14 负责镜头一；报警器 2 接 COM16 负责镜头二、三
        self.alarm1 = AlarmDevice(cfg.serial_port_1, cfg.serial_baudrate)
        self.alarm2 = AlarmDevice(cfg.serial_port_2, cfg.serial_baudrate)

        # ---------------- 界面初始状态 ----------------
        self.label_4.setVisible(False)   # 三路 ⚠ 默认隐藏
        self.label_5.setVisible(False)
        self.label_6.setVisible(False)

        # ---------------- 相机 ----------------
        self.camera1 = self._open_hk_camera(cfg.camera_ip_1)
        self.camera2 = self._open_hk_camera(cfg.camera_ip_2)
        self.camera3 = cv2.VideoCapture(cfg.camera_index_3)

        # 第三路普通摄像头长时间连续取流容易卡死，起后台线程定期释放重连
        threading.Thread(
            target=self._release_usb_camera_periodically,
            args=(self.camera3, cfg.camera_index_3, cfg.usb_camera_release_seconds),
            daemon=True,
        ).start()

        # ---------------- OCR 引擎 ----------------
        # 延迟导入：paddleocr 体积大，且无 GPU 的机器需要先装 paddlepaddle
        from paddleocr import PaddleOCR

        # 现场只用 ocr2（不做方向分类，速度更快）；ocr 保留定义以便需要时切换
        self.ocr = PaddleOCR(use_angle_cls=True, use_gpu=self.cfg.use_gpu, lang="en")
        self.ocr2 = PaddleOCR(use_angle_cls=False, use_gpu=self.cfg.use_gpu, lang="en")

        # ---------------- 定时取帧 ----------------
        self.is_camera_opened = False
        self.frame_counter = 0
        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._queryFrame)
        self._timer.setInterval(cfg.frame_interval_ms)

    # ------------------------------------------------------------------
    # 初始化
    # ------------------------------------------------------------------
    def _open_hk_camera(self, ip: str):
        """按 IP 打开一路海康 GigE 相机并套用现场参数。

        这里才导入相机模块：没有 MVS SDK 的机器仍能启动到"给出安装提示"这一步，
        而不是一 import 就抛 ImportError。
        """
        from common.hk_camera import HKCamera

        camera = HKCamera(CameraIp=ip)
        camera.set_Value(param_type="enum_value", node_name="PixelFormat",
                         node_value=self.cfg.camera_pixel_format)
        camera.set_Value(param_type="enum_value", node_name="GainAuto",
                         node_value=self.cfg.camera_gain_mode)
        camera.set_Value(param_type="float_value", node_name="AcquisitionFrameRate",
                         node_value=self.cfg.camera_frame_rate)
        camera.start_camera()
        return camera

    @staticmethod
    def _release_usb_camera_periodically(cap: cv2.VideoCapture, index: int, interval: int) -> None:
        """每隔 ``interval`` 秒释放并重开一次第三路摄像头。"""
        while True:
            time.sleep(interval)
            cap.release()
            cap.open(index)

    # ------------------------------------------------------------------
    # 界面按钮
    # ------------------------------------------------------------------
    def openvideo(self) -> None:
        """"开启 / 关闭"按钮：启停取帧，关闭时复位报警。"""
        self.is_camera_opened = not self.is_camera_opened
        if self.is_camera_opened:
            self.pushButton_4.setText("关闭")
            self._timer.start()
        else:
            self.pushButton_4.setText("打开")
            self._timer.stop()
            self.alarm1.close_all()          # 关闭闪光与声音
            self.alarm2.close_all()
            self.label_4.setVisible(False)
            self.label_5.setVisible(False)
            self.label_6.setVisible(False)

    def open_folder(self) -> None:
        """"报警信息"按钮：打开报警截图目录。"""
        QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(self.cfg.snapshot_root))

    def clearSet1(self) -> None:
        """镜头一"复位"按钮：清空投票历史与报警。"""
        self.engine.reset_channel_1()
        self.alarm1.close_all()
        self.label_4.setVisible(False)

    def clearSet2(self) -> None:
        """镜头二"复位"按钮：清空投票历史与报警。"""
        self.engine.reset_channel_2()
        self.alarm2.close_all()
        self.label_5.setVisible(False)

    # ------------------------------------------------------------------
    # 取帧
    # ------------------------------------------------------------------
    @QtCore.pyqtSlot()
    def _queryFrame(self) -> None:
        """定时器回调：取三路画面 → 显示 → 按帧号节流触发 OCR。"""
        try:
            if not self.camera3.grab():
                logger.warning("第三路画面取帧失败")
                self.camera3.release()
                self.close()
                return

            self.frame1: np.ndarray = self.camera1.get_image()
            self.frame2: np.ndarray = self.camera2.get_image()
            ret3, self.frame3 = self.camera3.read()

            if not ret3:
                logger.warning("第三路画面读取失败")
                self.camera3.release()
                self.close()
                return

            # 三路统一缩放到相同尺寸，OCR 参数才能按同一套像素阈值标定
            width, height = self.cfg.display_size
            self.frame11 = cv2.resize(self.frame1, (width, height))
            self.frame22 = cv2.resize(self.frame2, (width, height))
            self.frame33 = cv2.resize(self.frame3, (width, height))

            self.label.setPixmap(self._to_pixmap(self.frame11))
            self.label_3.setPixmap(self._to_pixmap(self.frame22))
            self.label_2.setPixmap(self._to_pixmap(self.frame33))

            # 按帧号节流：不同通道的 OCR 频率不同
            self.frame_counter += 1
            if self.frame_counter % self.cfg.channel_1.ocr_every_n_frames == 0:
                self._performOCR1()
            if self.frame_counter % self.cfg.channel_2.ocr_every_n_frames == 0:
                self._performOCR2()
            if self.frame_counter % self.cfg.channel_3.ocr_every_n_frames == 0:
                self._performOCR3()
        except Exception:
            # 单帧异常不应该终止整个取帧循环，但要留下日志便于现场排查
            logger.exception("取帧循环异常")

    @staticmethod
    def _to_pixmap(frame_bgr: np.ndarray) -> QtGui.QPixmap:
        """BGR 帧 → QPixmap（Qt 显示需要 RGB）。"""
        rgb = cv2.cvtColor(frame_bgr.copy(), cv2.COLOR_BGR2RGB)
        qimage = QtGui.QImage(rgb.data, rgb.shape[1], rgb.shape[0], QtGui.QImage.Format_RGB888)
        return QtGui.QPixmap.fromImage(qimage)

    # ------------------------------------------------------------------
    # OCR → 引擎 → 界面
    # ------------------------------------------------------------------
    def _performOCR1(self) -> None:
        """镜头一：OCR 后交给引擎判定。"""
        result = self.ocr2.ocr(self.frame1, cls=False)
        verdict = self.engine.push_channel_1(result, self.frame_counter)
        self._handle_verdict(verdict, self.label_4, self.alarm1, self.frame1,
                             self.cfg.snapshot_subdirs[0])

    def _performOCR2(self) -> None:
        """镜头二：OCR 后交给引擎判定。"""
        result = self.ocr2.ocr(self.frame2, cls=False)
        verdict = self.engine.push_channel_2(result, self.frame_counter)
        self._handle_verdict(verdict, self.label_5, self.alarm2, self.frame2,
                             self.cfg.snapshot_subdirs[1], font_scale=3, thickness=6)

    def _performOCR3(self) -> None:
        """镜头三：先做牛皮纸门控，再 OCR、再交给引擎判定。"""
        try:
            if kraft_paper_ratio(self.frame3, self.cfg) < self.cfg.kraft_paper_ratio:
                return                              # 没有料，跳过（挡掉空载/换箱画面）
            result = self.ocr2.ocr(self.frame3, cls=False)
            verdict = self.engine.push_channel_3(result, self.frame_counter)
            self._handle_verdict(verdict, self.label_6, self.alarm2, self.frame3,
                                 self.cfg.snapshot_subdirs[2])
        except Exception:
            logger.exception("镜头三 OCR 异常")

    def _handle_verdict(self, verdict, warn_label, alarm, frame_bgr: np.ndarray,
                        subdir: str, font_scale: int = 2, thickness: int = 5) -> None:
        """把引擎的判定结果落到界面与硬件上。"""
        if verdict is None:
            return

        # 刷新该路的识别结果文本（引擎已把编码拼好）
        if verdict.channel == 1:
            self.lineEdit.setText(verdict.text)
        elif verdict.channel == 2:
            self.lineEdit_2.setText(verdict.text)
        else:
            self.lineEdit_3.setText(verdict.text)

        if not verdict.is_alarm:
            return

        logger.warning("镜头%s 报警：本帧=%s 标准答案=%s（%s）",
                       verdict.channel, list(verdict.codes), verdict.answer, verdict.reason)

        # 截图文件名带上"标准答案"，便于事后追溯当时认为应该是什么
        tag = verdict.answer if verdict.channel != 3 else str(self.engine.answers)
        self._trigger_alarm(warn_label, alarm, frame_bgr, verdict.text,
                            subdir, tag, font_scale, thickness)

        # 镜头一/二报警后帧号归零，重新累计采样节流与投票窗口
        if verdict.channel in (1, 2):
            self.frame_counter = 0

    # ------------------------------------------------------------------
    # 报警与留证
    # ------------------------------------------------------------------
    def _trigger_alarm(self, warn_label, alarm: AlarmDevice, frame_bgr: np.ndarray,
                       text: str, subdir: str, filename_tag: str,
                       font_scale: float = 2, thickness: int = 5) -> None:
        """报警：保存带标注的截图 → 显示 ⚠ → 闪灯 → N 秒后自动熄灭。"""
        try:
            self._save_snapshot(frame_bgr, text, subdir, filename_tag, font_scale, thickness)
        except Exception:
            logger.exception("保存报警截图失败")
        warn_label.setVisible(True)
        # 现场默认只闪灯不响铃；需要声光同时报警时把 light() 换成 light_and_buzz()
        alarm.light()
        QtCore.QTimer.singleShot(self.cfg.alarm_hold_ms,
                                 lambda: self._clear_alarm(warn_label, alarm))

    @staticmethod
    def _clear_alarm(warn_label, alarm: AlarmDevice) -> None:
        """隐藏 ⚠ 并停止报警（原 ``hide_label_and_send_cmd``）。"""
        warn_label.setVisible(False)
        alarm.close_all()

    def _save_snapshot(self, frame_bgr: np.ndarray, text: str, subdir: str,
                       filename_tag: str, font_scale: float, thickness: int) -> str:
        """把当前画面 + 识别文本存为 jpg，文件名带时间戳与标准答案，便于事后追溯。"""
        target_dir = os.path.join(self.cfg.snapshot_root, subdir)
        os.makedirs(target_dir, exist_ok=True)   # 目录不存在时先建，否则写盘会失败
        annotated = cv2.putText(frame_bgr.copy(), text, (100, 200),
                                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 255),
                                thickness, cv2.LINE_AA)
        stamp = time.strftime("%Y_%m_%d_%H_%M", time.localtime())
        path = os.path.join(target_dir, "{0}-{1}.jpg".format(stamp, filename_tag))
        # 用 imencode + tofile 而不是 imwrite，才能正确写入中文路径
        cv2.imencode(".jpg", annotated)[1].tofile(path)
        return path

    # ------------------------------------------------------------------
    # 退出
    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:
        """关窗时停定时器、关相机、关串口，避免硬件资源泄漏。"""
        self._timer.stop()
        for camera in (self.camera1, self.camera2):
            try:
                camera.close_camera()
            except Exception:
                logger.warning("关闭海康相机失败")
        try:
            self.camera3.release()
        except Exception:
            logger.warning("关闭第三路摄像头失败")
        for alarm in (self.alarm1, self.alarm2):
            try:
                alarm.close()
            except Exception:
                logger.warning("关闭报警器失败：%s", alarm.port)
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
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    cfg = build_config(argv)
    ok, version = platform_env.check_windows_version()
    logger.info("运行环境：%s", version)
    if not ok:
        print("警告：" + version, file=sys.stderr)
        print("本项目按 Windows 11 验证，其他版本未测试。", file=sys.stderr)

    # 没有图形会话时给出中文提示，而不是让 Qt 抛一屏英文栈
    reason = platform_env.gui_unavailable_reason()
    if reason:
        print(reason, file=sys.stderr)
        hint = platform_env.gui_setup_hint()
        if hint:
            print("", file=sys.stderr)
            print(hint, file=sys.stderr)
        sys.exit(1)

    # 图形检查通过后再自检硬件相关依赖，报错更靠前、更可读
    try:
        import common.hk_camera  # noqa: F401
    except ImportError as exc:
        print("海康相机模块不可用：{0}".format(exc), file=sys.stderr)
        sys.exit(2)

    app = QtWidgets.QApplication(sys.argv[:1])
    try:
        window = MixingCheckWindow(cfg)
    except Exception as exc:
        # 相机 / 串口 / OCR 初始化失败时给出可操作的提示，而不是一屏 traceback
        print("初始化失败：" + str(exc), file=sys.stderr)
        print("请逐项检查：①相机已上电并与工控机同网段 ②报警器串口正确"
              " ③MVS SDK 可导入 ④第三路摄像头未被占用", file=sys.stderr)
        sys.exit(3)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
