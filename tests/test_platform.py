# -*- coding: utf-8 -*-
"""跨平台环境适配的单元测试。

这些用例在 Windows 与 Linux 上都能跑（GitHub Actions 的 ubuntu-latest 会跑同一套），
用来保证"平台默认值"这类容易悄悄坏掉的东西不会退化。

运行::

    uv run python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))

from common import platform_env  # noqa: E402


class TestPlatformFlags(unittest.TestCase):
    def test_exactly_one_platform(self):
        """三个平台标志里应当恰好命中一个（或都不命中，其他平台）。"""
        flags = [platform_env.IS_WINDOWS, platform_env.IS_LINUX, platform_env.IS_MACOS]
        self.assertLessEqual(sum(flags), 1)

    def test_summary_not_empty(self):
        summary = platform_env.platform_summary()
        self.assertTrue(summary)
        if platform_env.IS_WINDOWS:
            self.assertIn("Windows", summary)
            self.assertIn("build", summary)


class TestDefaults(unittest.TestCase):
    def test_serial_ports_pair(self):
        port_1, port_2 = platform_env.default_serial_ports()
        self.assertIsInstance(port_1, str)
        self.assertIsInstance(port_2, str)
        self.assertTrue(port_1)
        self.assertTrue(port_2)
        if platform_env.IS_WINDOWS:
            self.assertTrue(port_1.upper().startswith("COM"))
            self.assertTrue(port_2.upper().startswith("COM"))
        else:
            self.assertTrue(port_1.startswith("/dev/"))

    def test_snapshot_root_is_absolute(self):
        root = platform_env.default_snapshot_root()
        self.assertTrue(os.path.isabs(root))

    def test_usb_camera_index(self):
        index = platform_env.default_usb_camera_index()
        self.assertIsInstance(index, int)
        self.assertGreaterEqual(index, 0)

    def test_mvs_candidates_non_empty(self):
        self.assertTrue(platform_env.mvs_sdk_candidates())
        self.assertTrue(platform_env.mvs_install_hint())


class TestMvsResolution(unittest.TestCase):
    def test_env_var_has_priority(self):
        """MVS_SDK_PATH 指向存在的目录时应当被采纳。"""
        original = os.environ.get("MVS_SDK_PATH")
        try:
            os.environ["MVS_SDK_PATH"] = _ROOT           # 一个必然存在的目录
            self.assertEqual(platform_env.resolve_mvs_sdk_path(), _ROOT)
        finally:
            if original is None:
                os.environ.pop("MVS_SDK_PATH", None)
            else:
                os.environ["MVS_SDK_PATH"] = original

    def test_missing_env_falls_back_or_none(self):
        original = os.environ.get("MVS_SDK_PATH")
        try:
            os.environ["MVS_SDK_PATH"] = os.path.join(_ROOT, "不存在的目录")
            resolved = platform_env.resolve_mvs_sdk_path()
            # 要么退回候选路径，要么返回 None，不能是那个不存在的目录
            self.assertNotEqual(resolved, os.path.join(_ROOT, "不存在的目录"))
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

    def test_windows_always_has_gui(self):
        if platform_env.IS_WINDOWS:
            self.assertIsNone(platform_env.gui_unavailable_reason())


if __name__ == "__main__":
    unittest.main(verbosity=2)
