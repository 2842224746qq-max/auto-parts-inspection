# -*- coding: utf-8 -*-
"""运行环境适配的单元测试（Windows 11）。

校验的是那些"换工控机时最容易漏改"的默认值，以及版本/图形会话检查。
这些用例不依赖相机、串口与显示器。

运行::

    uv run python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))

from common import platform_env  # noqa: E402


class TestWindowsVersion(unittest.TestCase):
    def test_build_and_summary(self):
        build = platform_env.windows_build()
        summary = platform_env.platform_summary()
        self.assertTrue(summary)
        if platform_env.IS_WINDOWS:
            self.assertGreater(build, 0)
            self.assertIn("build", summary)

    def test_win11_boundary(self):
        ok, desc = platform_env.check_windows_version()
        self.assertIsInstance(ok, bool)
        self.assertTrue(desc)
        if platform_env.IS_WINDOWS:
            # build >= 22000 认定 Windows 11
            self.assertEqual(ok, platform_env.windows_build() >= platform_env.WINDOWS_11_MIN_BUILD)


class TestDefaults(unittest.TestCase):
    def test_serial_ports_are_com_ports(self):
        port_1, port_2 = platform_env.default_serial_ports()
        self.assertTrue(port_1.upper().startswith("COM"))
        self.assertTrue(port_2.upper().startswith("COM"))
        self.assertNotEqual(port_1, port_2)

    def test_snapshot_root_is_absolute(self):
        root = platform_env.default_snapshot_root()
        self.assertTrue(os.path.isabs(root))

    def test_usb_camera_index(self):
        index = platform_env.default_usb_camera_index()
        self.assertIsInstance(index, int)
        self.assertGreaterEqual(index, 0)

    def test_mvs_candidates_and_hint(self):
        self.assertTrue(platform_env.mvs_sdk_candidates())
        self.assertIn("MVS_SDK_PATH", platform_env.mvs_install_hint())


class TestMvsResolution(unittest.TestCase):
    def test_env_var_has_priority(self):
        """MVS_SDK_PATH 指向存在的目录时应当被采纳。"""
        original = os.environ.get("MVS_SDK_PATH")
        try:
            os.environ["MVS_SDK_PATH"] = _ROOT
            self.assertEqual(platform_env.resolve_mvs_sdk_path(), _ROOT)
        finally:
            if original is None:
                os.environ.pop("MVS_SDK_PATH", None)
            else:
                os.environ["MVS_SDK_PATH"] = original

    def test_missing_env_falls_back(self):
        original = os.environ.get("MVS_SDK_PATH")
        try:
            bogus = os.path.join(_ROOT, "不存在的目录")
            os.environ["MVS_SDK_PATH"] = bogus
            resolved = platform_env.resolve_mvs_sdk_path()
            self.assertNotEqual(resolved, bogus)
            if resolved is not None:
                self.assertTrue(os.path.isdir(resolved))
        finally:
            if original is None:
                os.environ.pop("MVS_SDK_PATH", None)
            else:
                os.environ["MVS_SDK_PATH"] = original


class TestGuiCheck(unittest.TestCase):
    def test_gui_reason_type(self):
        reason = platform_env.gui_unavailable_reason()
        self.assertTrue(reason is None or isinstance(reason, str))

    def test_has_setup_hint(self):
        self.assertTrue(platform_env.gui_setup_hint())


if __name__ == "__main__":
    unittest.main(verbosity=2)
