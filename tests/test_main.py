#!/usr/bin/env python3
"""__main__.py 入口点测试"""

from flutter_scaffold import __main__


def test_main_module_imports():
    """测试 __main__ 模块可以正常导入"""
    assert hasattr(__main__, 'main')
    assert callable(__main__.main)


def test_main_module_has_main():
    """测试 main 函数存在且可调用"""
    from flutter_scaffold.__main__ import main
    assert callable(main)