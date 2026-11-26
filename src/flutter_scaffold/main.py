#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flutter_Scaffold - Flutter 专用脚手架生成器
从零到可跑的 MVVM 项目一条龙

版本: 1.0.0
作者: Kingsley|Kaixin9611
"""

import sys
from pathlib import Path

from flutter_scaffold.utils.console import console
from flutter_scaffold.cli.parser import build_parser
from flutter_scaffold.cli.dispatcher import dispatch, run_interactive_mode
from flutter_scaffold.core.exceptions import UserCancelledError, ScaffoldError


def _enable_windows_vt_processing():
    """在 Windows 上启用虚拟终端处理（Virtual Terminal Processing）。

    默认情况下 Windows 控制台不处理 ANSI 转义序列，导致
    ``\\033[12;1H\\033[J`` 等原地刷新指令无法生效（只会滚动条下滑，
    不会真正清除内容）。
    启用后，所有 ANSI 转义序列均能被终端正确解释，Banner 区域可
    保持不动、内容区可原地刷新，不再需要 console.clear() + 重印 Banner。
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        STD_OUTPUT_HANDLE = -11
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        hStdOut = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        if hStdOut:
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(hStdOut, ctypes.byref(mode)):
                kernel32.SetConsoleMode(hStdOut, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING)
    except Exception:
        # 启用失败不影响主程序运行，ANSI 序列可能无法工作，但程序仍可正常运行
        pass


def main():
    """主入口"""
    _enable_windows_vt_processing()

    parser = build_parser()
    
    # 无参数 -> 交互模式
    if len(sys.argv) == 1:
        try:
            run_interactive_mode()
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
        return
    
    try:
        args = parser.parse_args()
        sys.exit(dispatch(args))
    except KeyboardInterrupt:
        console.print("\n[yellow]已取消[/yellow]")
        sys.exit(0)
    except Exception as e:
        if "--verbose" in sys.argv or "-v" in sys.argv:
            import traceback
            traceback.print_exc()
        else:
            from flutter_scaffold.utils.console import console
            console.print(f"[red]错误: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()