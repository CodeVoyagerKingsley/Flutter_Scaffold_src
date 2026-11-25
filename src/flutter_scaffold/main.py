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


def main():
    """主入口"""
    parser = build_parser()
    
    # 无参数 -> 交互模式
    if len(sys.argv) == 1:
        run_interactive_mode()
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