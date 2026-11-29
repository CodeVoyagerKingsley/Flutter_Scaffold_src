#!/usr/bin/env python3
"""
test_never_008.py - NEVER-008 看门狗测试

NEVER-008: 不要在 README 中保留指向旧单文件入口的命令

现象：README 安装部分仍写 `python src/Flutter_Scaffold.py`。
后果：用户按文档操作会找不到文件或运行旧版代码。
正确做法：README 应推荐 `flutter_scaffold` 命令或 `python -m flutter_scaffold`。
"""

import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
README_FILE = ROOT / "README.md"
README_EN_FILE = ROOT / "README.en.md"


def test_readme_no_old_single_file_command():
    """README 中不应包含旧单文件入口命令"""
    for readme_file in [README_FILE, README_EN_FILE]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")
        
        # 禁止的旧命令模式
        forbidden_patterns = [
            r"python\s+src/Flutter_Scaffold\.py",
            r"python\s+Flutter_Scaffold\.py",
            r"src/Flutter_Scaffold\.py",
        ]
        
        for pattern in forbidden_patterns:
            assert not re.search(pattern, content), (
                f"{readme_file.name} 包含旧单文件入口命令: {pattern}\n"
                f"正确做法：推荐 `flutter_scaffold` 或 `python -m flutter_scaffold`"
            )


def test_readme_recommends_correct_command():
    """README 应推荐正确的命令"""
    for readme_file in [README_FILE, README_EN_FILE]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")
        
        # 应包含推荐命令
        recommended_patterns = [
            r"flutter_scaffold\b",
            r"python\s+-m\s+flutter_scaffold",
        ]
        
        found = any(re.search(p, content) for p in recommended_patterns)
        assert found, f"{readme_file.name} 应推荐 `flutter_scaffold` 或 `python -m flutter_scaffold`"


def test_readme_no_old_install_instruction():
    """README 安装说明不应包含旧方式"""
    for readme_file in [README_FILE, README_EN_FILE]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")
        
        # 不应有安装旧文件的说明
        bad_patterns = [
            r"安装.*src/Flutter_Scaffold\.py",
            r"install.*src/Flutter_Scaffold\.py",
            r"下载.*Flutter_Scaffold\.py",
        ]
        
        for pattern in bad_patterns:
            assert not re.search(pattern, content, re.IGNORECASE), \
                f"{readme_file.name} 包含旧安装说明: {pattern}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])