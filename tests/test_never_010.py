#!/usr/bin/env python3
"""
test_never_010.py - NEVER-010 看门狗测试

NEVER-010: 不要在 `log/` 中修改已写入的条目

现象：回改历史日志。
后果：丢失变更溯源信息。
正确做法：`log/` 仅追加，不回改。
"""

import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
LOG_DIR = Path(__file__).parent.parent / "Spec" / "log"


def test_log_dir_exists():
    """log/ 目录应存在"""
    assert LOG_DIR.exists(), "Spec/log/ 目录不存在"
    assert LOG_DIR.is_dir(), "Spec/log/ 应为目录"


def test_log_files_append_only():
    """log/ 文件应仅追加（不检查内容，仅检查格式规范）"""
    if not LOG_DIR.exists():
        import pytest
        pytest.skip("log/ 目录不存在")
    
    log_files = [f for f in LOG_DIR.glob("*.md") if f.name != "README.md"]
    assert log_files, "log/ 目录下应有日志文件"
    
    for log_file in log_files:
        content = log_file.read_text(encoding="utf-8")
        
        # 每个日志文件应有标题和日期格式
        lines = content.strip().split('\n')
        assert len(lines) >= 2, f"{log_file.name} 至少应有标题和一条记录"
        
        # 检查是否有日期格式的标题行 (如 # 2026-11-29)
        header = lines[0]
        assert header.startswith("# "), f"{log_file.name} 首行应为 # 日期 格式"
        
        # 日期格式检查：# YYYY-MM-DD
        date_match = re.search(r"#\s+(\d{4}-\d{2}-\d{2})", header)
        assert date_match, f"{log_file.name} 标题应包含 YYYY-MM-DD 日期格式"


def test_log_index_readme_exists():
    """log/ 目录应有 README.md 索引"""
    readme = LOG_DIR / "README.md"
    assert readme.exists(), "log/ 目录应有 README.md 索引"
    
    content = readme.read_text(encoding="utf-8")
    assert "log" in content.lower(), "log README 应包含 'log' 相关说明"


def test_log_no_manual_edits_marker():
    """日志文件不应包含手动修改标记（如 EDIT、MODIFIED、FIXED 等）"""
    if not LOG_DIR.exists():
        import pytest
        pytest.skip("log/ 目录不存在")
    
    for log_file in LOG_DIR.glob("*.md"):
        if log_file.name == "README.md":
            continue
        content = log_file.read_text(encoding="utf-8")
        
        # 检查是否有手动修改的痕迹
        bad_markers = ["EDIT:", "MODIFIED:", "FIXED:", "CHANGED:", "UPDATED:"]
        for marker in bad_markers:
            assert marker not in content, \
                f"{log_file.name} 包含疑似手动修改标记: {marker}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])