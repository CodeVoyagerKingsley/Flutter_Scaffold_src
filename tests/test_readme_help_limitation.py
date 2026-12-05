#!/usr/bin/env python3
"""test_readme_help_limitation.py - README argparse --help 静态文本限制文档看门狗测试

验证 README.md 中关于 CLI --help 静态文本限制的文档完整性：
1. 必须包含静态文本限制说明
2. 必须包含技术原因解释
3. 必须包含影响范围表格（交互菜单 vs CLI --help）
4. 必须包含正确做法说明
5. 必须包含文档引用 (ADR-017, NEVER-015/020)
"""

import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
README_FILE = ROOT / "README.md"


def test_readme_help_limitation_section_exists():
    """README 必须包含 CLI --help 静态文本限制章节"""
    content = README_FILE.read_text(encoding="utf-8")

    # 必须有标题
    assert "CLI" in content and "帮助限制" in content, "README 缺少 CLI --help 静态文本限制章节标题"  # noqa: PT018

    # 或英文标题
    assert (  # noqa: PT018
        "CLI" in content and "静态" in content and "限制" in content
    ), "README 缺少 CLI --help 静态文本限制相关内容"


def test_readme_help_limitation_technical_reason():
    """必须包含技术原因解释"""
    content = README_FILE.read_text(encoding="utf-8")

    # 必须解释技术原因：argparse/Typer 解析器构建时静态生成
    tech_keywords = ["argparse", "Typer", "解析器", "构建", "静态", "生成", "语言系统"]
    found_keywords = sum(1 for kw in tech_keywords if kw in content)
    assert (
        found_keywords >= 4
    ), f"README 缺少技术原因解释，关键词覆盖不足: {found_keywords}/{len(tech_keywords)}"


def test_readme_help_limitation_impact_table():
    """必须包含影响范围对比表格"""
    content = README_FILE.read_text(encoding="utf-8")

    # 必须有表格对比
    table_indicators = ["|", "功能", "语言切换", "交互菜单", "CLI", "--help"]
    table_score = sum(1 for ind in table_indicators if ind in content)
    assert (
        table_score >= 4
    ), f"README 缺少影响范围对比表格，指标覆盖: {table_score}/{len(table_indicators)}"

    # 必须明确标明交互菜单支持、CLI --help 不支持
    assert "交互菜单" in content and (  # noqa: PT018
        "✅" in content or "支持" in content
    ), "表格缺少交互菜单支持标记"
    assert "--help" in content and (  # noqa: PT018
        "❌" in content or "不支持" in content or "静态" in content
    ), "表格缺少 CLI --help 不支持/静态标记"


def test_readme_help_limitation_correct_practice():
    """必须包含正确做法说明"""
    content = README_FILE.read_text(encoding="utf-8")

    practice_keywords = [
        "接受",
        "限制",
        "进阶方案",
        "自定义",
        "HelpFormatter",
        "延迟构建",
        "build_parser",
    ]
    found = sum(1 for kw in practice_keywords if kw in content)
    assert found >= 3, f"README 缺少正确做法说明，关键词覆盖: {found}/{len(practice_keywords)}"


def test_readme_help_limitation_doc_references():
    """必须包含文档引用"""
    content = README_FILE.read_text(encoding="utf-8")

    required_refs = ["ADR-017", "NEVER-015", "NEVER-020"]
    for ref in required_refs:
        assert ref in content, f"README 缺少文档引用: {ref}"


def test_readme_help_limitation_no_placeholder():
    """不得包含占位符/TODO（排除表格中的合法内容）"""
    content = README_FILE.read_text(encoding="utf-8")

    # 移除表格内容后再检查
    # 简单方法：移除 |...| 表格行
    lines = content.split("\n")
    non_table_lines = [l for l in lines if not l.strip().startswith("|")]
    non_table_content = "\n".join(non_table_lines)

    placeholders = ["TODO", "FIXME", "XXX", "待补充", "待完成", "FIX ME"]
    for ph in placeholders:
        assert ph not in non_table_content, f"README 包含占位符: {ph}"


def test_readme_help_limitation_completeness():
    """整体完整性检查：章节长度不应过短"""
    content = README_FILE.read_text(encoding="utf-8")

    # 找到 CLI 帮助限制章节
    section_start = content.find("CLI")
    section_start = content.find("静态文本限制", section_start)
    if section_start == -1:
        section_start = content.find("CLI")
        section_start = content.find("静态", section_start)

    if section_start >= 0:
        section_end = content.find("\n## ", section_start + 1)
        if section_end == -1:
            section_end = len(content)
        section_content = content[section_start:section_end]

        # 章节内容应足够详细（至少 500 字符）
        assert (
            len(section_content) >= 500
        ), f"CLI --help 静态限制章节内容过少 ({len(section_content)} 字符)，需扩充"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-s"])
