#!/usr/bin/env python3
"""test_never_020.py - NEVER-020 看门狗测试

NEVER-020: 不要在语言切换时遗漏 `argparse --help` 的静态生成限制

现象：用户切换界面语言后，`flutter_scaffold --help` 仍显示原语言。
后果：CLI 帮助与交互菜单语言不一致。
正确做法：
- 文档明确：`argparse` 帮助文本在解析器创建时静态生成，仅交互菜单支持动态切换
- 进阶方案（待定）：自定义 `HelpFormatter` 或延迟构建解析器
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
README_FILE = ROOT / "README.md"
README_EN_FILE = ROOT / "README.en.md"


def test_readme_documents_argparse_help_limitation():
    """README 必须文档化 argparse --help 静态文本限制"""
    # 中文 README 关键词
    zh_keywords = [
        "argparse",
        "--help",
        "静态",
        "限制",
        "语言",
        "帮助文本",
        "生成",
        "交互菜单",
    ]
    # 英文 README 关键词（不区分大小写）
    en_keywords = [
        "argparse",
        "--help",
        "static",
        "limitation",
        "language",
        "help text",
        "generated",
        "interactive menu",
    ]

    for readme_file, keywords in [(README_FILE, zh_keywords), (README_EN_FILE, en_keywords)]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")
        content_lower = content.lower()

        for kw in keywords:
            assert (
                kw.lower() in content_lower
            ), f"{readme_file.name} 缺少 argparse --help 静态限制文档: 关键词 '{kw}' 未找到"


def test_readme_has_help_limitation_section():
    """README 应包含专门的 CLI --help 静态限制章节"""
    zh_titles = [
        "CLI --help 静态文本限制",
        "argparse --help 限制",
        "Help 静态文本",
    ]
    en_titles = [
        "CLI --help Static Text Limitation",
        "argparse --help Limitation",
        "Help Static Text",
    ]

    for readme_file, titles in [(README_FILE, zh_titles), (README_EN_FILE, en_titles)]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")

        assert any(
            title in content for title in titles
        ), f"{readme_file.name} 缺少 CLI --help 静态限制专门章节"


def test_readme_mentions_never_015_020():
    """README 应引用 NEVER-015 和 NEVER-020"""
    for readme_file in [README_FILE, README_EN_FILE]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")

        assert (
            "NEVER-015" in content or "NEVER-020" in content
        ), f"{readme_file.name} 未引用 NEVER-015/NEVER-020"


def test_readme_describes_workaround():
    """README 应说明正确做法（接受限制、进阶方案）"""
    for readme_file in [README_FILE, README_EN_FILE]:
        if not readme_file.exists():
            continue
        content = readme_file.read_text(encoding="utf-8")

        # 应说明接受限制
        assert any(
            kw in content
            for kw in [
                "接受限制",
                "accept limitation",
                "仅交互菜单",
                "only interactive",
            ]
        ), f"{readme_file.name} 未说明接受限制"

        # 应说明进阶方案
        assert any(
            kw in content
            for kw in [
                "自定义 HelpFormatter",
                "延迟构建",
                "延迟构建解析器",
                "build_parser",
                "lang 参数",
            ]
        ), f"{readme_file.name} 未说明进阶方案"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
