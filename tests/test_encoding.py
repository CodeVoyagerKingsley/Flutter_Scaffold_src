#!/usr/bin/env python3
"""跨平台编码处理测试"""

import sys
from unittest.mock import patch, MagicMock, PropertyMock

from flutter_scaffold.utils.encoding import (
    get_console_encoding,
    get_console_codepage,
    _is_console_tty,
)


class TestConsoleEncoding:
    """跨平台编码检测测试"""

    def test_get_console_codepage_linux(self):
        """Linux 下返回 None"""
        with patch("sys.platform", "linux"):
            with patch("sys.__stdout__.isatty", return_value=True):
                assert get_console_codepage() is None

    def test_get_console_codepage_macos(self):
        """MacOS 下返回 None"""
        with patch("sys.platform", "darwin"):
            with patch("sys.__stdout__.isatty", return_value=True):
                assert get_console_codepage() is None

    def test_get_console_codepage_windows_tty(self):
        """Windows TTY 下返回代码页"""
        # Mock ctypes.windll in sys.modules before the function is called
        mock_windll = MagicMock()
        mock_windll.kernel32.GetConsoleOutputCP.return_value = 65001

        with patch.dict("sys.modules", {"ctypes": MagicMock(windll=mock_windll)}):
            with patch("sys.platform", "win32"):
                with patch("sys.__stdout__.isatty", return_value=True):
                    assert get_console_codepage() == 65001

    def test_get_console_codepage_windows_not_tty(self):
        """Windows 非 TTY（重定向）返回 None"""
        with patch("sys.platform", "win32"):
            with patch("sys.__stdout__.isatty", return_value=False):
                assert get_console_codepage() is None

    def test_get_console_codepage_windows_cp936(self):
        """Windows GBK 代码页"""
        mock_windll = MagicMock()
        mock_windll.kernel32.GetConsoleOutputCP.return_value = 936

        with patch.dict(
            "sys.modules",
            {
                "ctypes": MagicMock(
                    windll=MagicMock(
                        kernel32=MagicMock(GetConsoleOutputCP=MagicMock(return_value=936))
                    )
                )
            },
        ):
            with patch("sys.platform", "win32"):
                with patch("sys.__stdout__.isatty", return_value=True):
                    assert get_console_codepage() == 936

    def test_get_console_codepage_windows_error(self):
        """Windows 获取代码页失败返回 None"""
        mock_windll = MagicMock()
        mock_windll.kernel32.GetConsoleOutputCP.side_effect = Exception("error")

        with patch.dict("sys.modules", {"ctypes": MagicMock(windll=mock_windll)}):
            with patch("sys.platform", "win32"):
                with patch("sys.__stdout__.isatty", return_value=True):
                    assert get_console_codepage() is None

    def test_get_console_encoding_utf8(self):
        """UTF-8 代码页返回 utf-8"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=65001):
            assert get_console_encoding() == "utf-8"

    def test_get_console_encoding_gbk(self):
        """GBK 代码页返回 gbk"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=936):
            assert get_console_encoding() == "gbk"

    def test_get_console_encoding_other_cp(self):
        """其他代码页返回 cp{num}"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=1252):
            assert get_console_encoding() == "cp1252"

    def test_get_console_encoding_unknown(self):
        """未知环境回退到 sys.__stdout__.encoding"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=None):
            # 需要 mock 整个 sys.__stdout__ 对象，因为 encoding 是只读属性
            mock_stdout = MagicMock()
            mock_stdout.encoding = "utf-8"
            with patch("sys.__stdout__", mock_stdout):
                assert get_console_encoding() == "utf-8"

    def test_get_console_encoding_none_encoding(self):
        """sys.__stdout__.encoding 为 None 时回退到 utf-8"""
        with patch("flutter_scaffold.utils.encoding.get_console_codepage", return_value=None):
            mock_stdout = MagicMock()
            mock_stdout.encoding = None
            with patch("sys.__stdout__", mock_stdout):
                assert get_console_encoding() == "utf-8"


class TestIsConsoleTty:
    """TTY 检测测试"""

    def test_is_console_tty_true(self):
        """真 TTY 返回 True"""
        mock_stream = MagicMock()
        mock_stream.isatty.return_value = True
        with patch("sys.__stdout__", mock_stream):
            assert _is_console_tty() is True

    def test_is_console_tty_false(self):
        """非 TTY 返回 False"""
        mock_stream = MagicMock()
        mock_stream.isatty.return_value = False
        with patch("sys.__stdout__", mock_stream):
            assert _is_console_tty() is False

    def test_is_console_tty_no_isatty(self):
        """无 isatty 属性返回 False"""
        mock_stream = MagicMock()
        del mock_stream.isatty
        with patch("sys.__stdout__", mock_stream):
            assert _is_console_tty() is False
