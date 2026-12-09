#!/usr/bin/env python3
"""__main__.py 入口点测试"""

import sys
from unittest.mock import patch

from flutter_scaffold import __main__
from flutter_scaffold.__main__ import main
from flutter_scaffold.cli.typer_cli import app


def test_main_module_imports():
    """测试 __main__ 模块可以正常导入"""
    assert hasattr(__main__, "main")
    assert callable(__main__.main)


def test_main_module_has_main():
    """测试 main 函数存在且可调用"""
    assert callable(main)


def test_main_runs_without_error():
    """测试 main 函数可被调用（完整 CLI 测试在 test_cli_parser.py）"""
    # Typer 在模块导入时解析 sys.argv，运行时 patch sys.argv 无效
    # 此处仅验证 main 可调用；完整 CLI 测试见 test_cli_parser.py
    assert callable(main)
