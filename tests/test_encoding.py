#!/usr/bin/env python3
"""encoding.py 单元测试"""

import sys
import pytest
from unittest.mock import patch, MagicMock

from flutter_scaffold.utils.encoding import (
    _is_console_tty,
    get_console_codepage,
    get_console_encoding,
)

# Windows 专用测试跳过标记
windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestIsConsoleTTY:
    """_is_console_tty 测试"""

    def test_tty_true(self):
        """sys.__stdout__.isatty() 返回 True"""
        mock_stream = MagicMock()
        mock_stream.isatty.return_value = True
        with patch.object(sys, "__stdout__", mock_stream):
            assert _is_console_tty() is True

    def test_tty_false(self):
        """sys.__stdout__.isatty() 返回 False"""
        mock_stream = MagicMock()
        mock_stream.isatty.return_value = False
        with patch.object(sys, "__stdout__", mock_stream):
            assert _is_console_tty() is False

    def test_no_isatty_attr(self):
        """流对象没有 isatty 方法"""
        mock_stream = MagicMock()
        del mock_stream.isatty
        with patch.object(sys, "__stdout__", mock_stream):
            assert _is_console_tty() is False


class TestGetConsoleCodepage:
    """get_console_codepage 测试"""

    @windows_only
    def test_non_windows(self):
        """非 Windows 平台返回 None"""
        with patch.object(sys, "platform", "linux"):
            assert get_console_codepage() is None

    @windows_only
    def test_not_tty(self):
        """非 TTY 返回 None"""
        with patch.object(sys, "platform", "win32"):
            with patch("flutter_scaffold.utils.encoding._is_console_tty", return_value=False):
                assert get_console_codepage() is None

    @windows_only
    def test_windows_utf8(self):
        """Windows CP 65001 (UTF-8)"""
        with patch.object(sys, "platform", "win32"):
            with patch("flutter_scaffold.utils.encoding._is_console_tty", return_value=True):
                with patch("ctypes.windll.kernel32.GetConsoleOutputCP", return_value=65001):
                    assert get_console_codepage() == 65001

    @windows_only
    def test_windows_gbk(self):
        """Windows CP 936 (GBK)"""
        with patch.object(sys, "platform", "win32"):
            with patch("flutter_scaffold.utils.encoding._is_console_tty", return_value=True):
                with patch("ctypes.windll.kernel32.GetConsoleOutputCP", return_value=936):
                    assert get_console_codepage() == 936

    @windows_only
    def test_windows_other_cp(self):
        """Windows 其他代码页"""
        with patch.object(sys, "platform", "win32"):
            with patch("flutter_scaffold.utils.encoding._is_console_tty", return_value=True):
                with patch("ctypes.windll.kernel32.GetConsoleOutputCP", return_value=437):
                    assert get_console_codepage() == 437

    @windows_only
    def test_ctypes_exception(self):
        """Ctypes 调用异常返回 None"""
        with patch.object(sys, "platform", "win32"):
            with patch("flutter_scaffold.utils.encoding._is_console_tty", return_value=True):
                with patch(
                    "ctypes.windll.kernel32.GetConsoleOutputCP", side_effect=Exception("fail")
                ):
                    assert get_console_codepage() is None


class TestGetConsoleEncoding:
    """get_console_encoding 测试"""

    def test_utf8(self):
        """CP 65001 → utf-8"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=65001):
            assert get_console_encoding() == "utf-8"

    def test_gbk(self):
        """CP 936 → gbk"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=936):
            assert get_console_encoding() == "gbk"

    def test_other_cp(self):
        """其他代码页 → cp{cp}"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=437):
            assert get_console_encoding() == "cp437"

    def test_zero_cp(self):
        """CP 0 → 回退到 sys.__stdout__.encoding"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=0):
            with patch.object(sys, "__stdout__", MagicMock(encoding="utf-8")):
                assert get_console_encoding() == "utf-8"

    def test_negative_cp(self):
        """负数代码页 → 回退"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=-1):
            with patch.object(sys, "__stdout__", MagicMock(encoding="gbk")):
                assert get_console_encoding() == "gbk"

    def test_none_cp(self):
        """None → 回退"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=None):
            with patch.object(sys, "__stdout__", MagicMock(encoding="utf-8")):
                assert get_console_encoding() == "utf-8"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
