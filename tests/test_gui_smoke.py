# -*- coding: utf-8 -*-
"""界面冒烟测试：不接相机、不开显示器，也能验证"画面能出来"这条链路。

做法：强制 Qt 使用 ``offscreen`` 平台插件，然后真的构建两个窗口、真的往里塞
numpy 图像与表格行。这能覆盖最容易在 Linux 上坏掉的几件事：

- PyQt5 与 Qt 插件能否加载（Linux 缺 libxcb 时这里就会失败）
- ``QImage`` 的字节对齐与 ``Format_RGB888`` 用法是否正常
- 界面与业务的契约是否成立（界面会去调 ``openvideo`` / ``clearSet1`` 等方法）

Windows 与 Linux 跑同一套：CI 的 ubuntu-latest 会执行本文件。

运行::

    uv run python -m unittest tests.test_gui_smoke -v
    # Linux 无显示器时也可手动指定：QT_QPA_PLATFORM=offscreen
"""

import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (os.path.join(_ROOT, "src"),
           os.path.join(_ROOT, "src", "mixing_check"),
           os.path.join(_ROOT, "src", "defect_detection")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import importlib.util

    import numpy as np
    from PyQt5 import QtWidgets
    _QT_IMPORT_ERROR = None
except Exception as exc:                                  # pragma: no cover
    _QT_IMPORT_ERROR = exc


def _load_ui(relative_path, module_name):
    """按文件路径加载界面模块。

    两个模块都叫 ``ui_main.py``（一个由 Designer 生成、一个手写），
    同进程内 ``import ui_main`` 会互相覆盖，因此按路径加载。
    """
    path = os.path.join(_ROOT, relative_path)
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: 保活 QApplication：PyQt5 里 Python 端引用被 GC 回收后，Qt 控件再访问会直接崩溃
_APP_HOLDER = []


def _make_app():
    app = QtWidgets.QApplication.instance()
    if app is None:
        app = QtWidgets.QApplication(sys.argv[:1])
    _APP_HOLDER.append(app)
    return app


@unittest.skipIf(_QT_IMPORT_ERROR is not None,
                 "PyQt5/numpy 不可用：{0}".format(_QT_IMPORT_ERROR))
class TestMixingCheckUi(unittest.TestCase):
    """混料校验界面：三路画面 + 三行结果 + 复位按钮。"""

    def setUp(self):
        _make_app()
        Ui_MainWindow = _load_ui("src/mixing_check/ui_main.py", "mixing_ui_main").Ui_MainWindow

        # 界面在 setupUi 里会直接 connect 到业务方法，这里给一个最小桩窗口，
        # 顺便验证"界面依赖这 4 个方法"这一契约成立
        class _StubWindow(QtWidgets.QMainWindow):
            def openvideo(self):
                pass

            def clearSet1(self):
                pass

            def clearSet2(self):
                pass

            def open_folder(self):
                pass

        self.window = _StubWindow()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self.window)

    def test_widgets_exist(self):
        for name in ("label", "label_2", "label_3", "lineEdit", "lineEdit_2",
                     "lineEdit_3", "label_4", "label_5", "label_6",
                     "pushButton", "pushButton_2", "pushButton_3", "pushButton_4"):
            self.assertTrue(hasattr(self.ui, name), "缺少控件：{0}".format(name))

    def test_contract_methods_are_called(self):
        """按钮 click 不应抛异常（说明界面与业务方法已连上）。"""
        self.ui.pushButton.click()
        self.ui.pushButton_2.click()
        self.ui.pushButton_4.click()

    def test_window_title(self):
        self.assertTrue(self.window.windowTitle())


@unittest.skipIf(_QT_IMPORT_ERROR is not None,
                 "PyQt5/numpy 不可用：{0}".format(_QT_IMPORT_ERROR))
class TestDefectDetectionUi(unittest.TestCase):
    """缺陷检测界面：原图/结果图 + 结果表格。"""

    def setUp(self):
        _make_app()
        UiMainWindow = _load_ui("src/defect_detection/ui_main.py", "defect_ui_main").UiMainWindow

        self.window = QtWidgets.QMainWindow()
        self.ui = UiMainWindow()
        self.ui.setupUi(self.window)

    def test_image_display(self):
        """把一张 RGB numpy 图塞进 QLabel，验证 QImage 转换可用。"""
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        frame[:, :, 0] = 255                      # 纯红，确保不是空图
        self.ui.display_image(self.ui.original_image_label, frame)
        self.assertIsNotNone(self.ui.original_image_label.pixmap())
        self.assertFalse(self.ui.original_image_label.pixmap().isNull())

    def test_result_table(self):
        self.ui.clear_results()
        self.ui.add_detection_result("Outer broken", 0.87, 123.45, 67.89)
        self.assertEqual(self.ui.table_widget.rowCount(), 1)
        self.assertEqual(self.ui.table_widget.item(0, 0).text(), "Outer broken")
        self.assertEqual(self.ui.table_widget.item(0, 1).text(), "0.87")

    def test_status_bar(self):
        self.ui.update_status("测试状态")
        # showMessage 会在 5 秒后自动清空，立即读取应是刚设置的内容
        self.assertEqual(self.ui.statusbar.currentMessage(), "测试状态")


if __name__ == "__main__":
    unittest.main(verbosity=2)
