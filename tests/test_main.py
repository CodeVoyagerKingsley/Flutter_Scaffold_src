#!/usr/bin/env python3
"""main.py 覆盖率测试

覆盖：_enable_windows_vt_processing 的 win32 早退 / 非 win32 ctypes 三分支、
main() 的成功路径、KeyboardInterrupt → exit 0、异常 → exit 1、--verbose 回溯。
"""

import sys
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold import main as main_mod
from flutter_scaffold.main import _enable_windows_vt_processing, main


class TestEnableVtProcessing:
    """VT 处理启用函数的三分支"""

    def test_win32_returns_early(self):
        """Windows 上直接返回，不触碰 ctypes"""
        with patch("sys.platform", "win32"):
            _enable_windows_vt_processing()  # 早退，不应有任何异常

    def test_non_win32_enables_vt(self):
        """非 win32 平台走 ctypes 启用路径"""
        mock_kernel32 = MagicMock()
        mock_kernel32.GetStdHandle.return_value = 7  # 真句柄
        mock_kernel32.GetConsoleMode.return_value = 1  # 成功 → SetConsoleMode 被调

        with patch("sys.platform", "linux"), patch(
            "ctypes.windll", create=True
        ) as mock_windll:  # Linux 无 windll 属性，create=True 允许补建
            mock_windll.kernel32 = mock_kernel32
            _enable_windows_vt_processing()

        mock_kernel32.GetStdHandle.assert_called_once_with(-11)
        mock_kernel32.SetConsoleMode.assert_called_once()

    def test_non_win32_null_handle_skips_setmode(self):
        """GetStdHandle 返回空句柄 → 不调用 SetConsoleMode"""
        mock_kernel32 = MagicMock()
        mock_kernel32.GetStdHandle.return_value = 0  # 空句柄

        with patch("sys.platform", "linux"), patch(
            "ctypes.windll", create=True
        ) as mock_windll:  # Linux 无 windll 属性，create=True 允许补建
            mock_windll.kernel32 = mock_kernel32
            _enable_windows_vt_processing()

        mock_kernel32.SetConsoleMode.assert_not_called()

    def test_non_win32_getconsolemode_zero_skips_setmode(self):
        """GetConsoleMode 失败（返回 0）→ 不调用 SetConsoleMode"""
        mock_kernel32 = MagicMock()
        mock_kernel32.GetStdHandle.return_value = 7
        mock_kernel32.GetConsoleMode.return_value = 0

        with patch("sys.platform", "linux"), patch(
            "ctypes.windll", create=True
        ) as mock_windll:  # Linux 无 windll 属性，create=True 允许补建
            mock_windll.kernel32 = mock_kernel32
            _enable_windows_vt_processing()

        mock_kernel32.SetConsoleMode.assert_not_called()

    def test_ctypes_missing_suppressed(self):
        """Ctypes 导入失败 → 静默吞掉，不影响主流程"""
        with patch("sys.platform", "linux"), patch.dict(sys.modules, {"ctypes": None}):
            _enable_windows_vt_processing()  # 不应抛出 ImportError


class TestMain:
    """main() 主入口分支"""

    def test_success_no_exit(self):
        """正常路径：app() 不抛异常 → 不退出"""
        with patch("flutter_scaffold.main.app") as mock_app, patch(
            "flutter_scaffold.main._enable_windows_vt_processing"
        ):
            main()  # 不应 SystemExit
        mock_app.assert_called_once()

    def test_keyboard_interrupt_exits_zero(self):
        """Ctrl+C → 友好退出，exit 0"""
        with patch("flutter_scaffold.main.app", side_effect=KeyboardInterrupt), patch(
            "flutter_scaffold.main.console"
        ) as mock_console, pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 0
        assert any("已取消" in str(c.args[0]) for c in mock_console.print.call_args_list)

    def test_exception_exits_one_with_localized_message(self):
        """普通异常 → 红色错误提示，exit 1"""
        with patch("flutter_scaffold.main.app", side_effect=Exception("测试错误")), patch(
            "flutter_scaffold.main.console"
        ) as mock_console, patch("sys.argv", ["flutter_scaffold"]), pytest.raises(
            SystemExit
        ) as exc_info:
            main()
        assert exc_info.value.code == 1
        printed = "".join(str(c.args[0]) for c in mock_console.print.call_args_list)
        assert "测试错误" in printed
        assert "错误" in printed

    def test_exception_with_verbose_prints_traceback(self):
        """--verbose 模式：打印完整 traceback 而非单行错误"""
        with patch("flutter_scaffold.main.app", side_effect=Exception("详细错误")), patch(
            "flutter_scaffold.main.console"
        ) as mock_console, patch("sys.argv", ["flutter_scaffold", "--verbose"]), patch(
            "traceback.print_exc"
        ) as mock_tb, pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 1
        mock_tb.assert_called_once()
        mock_console.print.assert_not_called()  # verbose 时走 traceback 不走单行
