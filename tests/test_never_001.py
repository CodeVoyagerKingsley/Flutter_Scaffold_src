#!/usr/bin/env python3
"""
test_never_001.py - NEVER-001: 不要在根目录维护单文件整合版 Flutter_Scaffold.py

验证：项目根目录不存在 Flutter_Scaffold.py 单文件整合版
"""

import os
from pathlib import Path


def test_never_001_no_single_file_in_root():
    """NEVER-001: 根目录不应存在 Flutter_Scaffold.py 单文件整合版"""
    root = Path(__file__).parent.parent
    single_file = root / "Flutter_Scaffold.py"
    
    assert not single_file.exists(), (
        f"根目录发现单文件整合版 {single_file}。"
        f"正确做法：所有代码应位于 src/flutter_scaffold/ 模块化目录中。"
    )


def test_never_001_src_module_exists():
    """验证 src/flutter_scaffold/ 模块化结构存在"""
    root = Path(__file__).parent.parent
    src_module = root / "src" / "flutter_scaffold"
    
    assert src_module.exists(), "src/flutter_scaffold/ 模块目录不存在"
    assert (src_module / "main.py").exists(), "src/flutter_scaffold/main.py 入口不存在"
    assert (src_module / "cli").exists(), "src/flutter_scaffold/cli/ 不存在"
    assert (src_module / "commands").exists(), "src/flutter_scaffold/commands/ 不存在"
    assert (src_module / "creators").exists(), "src/flutter_scaffold/creators/ 不存在"
    assert (src_module / "core").exists(), "src/flutter_scaffold/core/ 不存在"


if __name__ == "__main__":
    test_never_001_no_single_file_in_root()
    test_never_001_src_module_exists()
    print("test_never_001 passed")