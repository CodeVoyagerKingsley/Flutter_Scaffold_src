#!/usr/bin/env python3
"""CONTRIBUTING.md & CHANGELOG.md Watchdog Tests - 严格看门狗测试

验证：
1. CONTRIBUTING.md 存在且包含必要章节
2. CHANGELOG.md 存在且格式规范
3. 两者符合项目规范（Keep a Changelog 格式）
"""

from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).parent.parent
CONTRIBUTING_FILE = PROJECT_ROOT / "CONTRIBUTING.md"
CHANGELOG_FILE = PROJECT_ROOT / "CHANGELOG.md"


# ============================================================
# CONTRIBUTING.md 看门狗测试
# ============================================================


def test_contributing_exists():
    """CONTRIBUTING.md 文件存在"""
    assert CONTRIBUTING_FILE.exists(), "CONTRIBUTING.md 不存在"


def test_contributing_not_empty():
    """CONTRIBUTING.md 不为空"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    assert len(content.strip()) > 500, "CONTRIBUTING.md 内容过少（需 > 500 字符）"


def test_contributing_required_sections():
    """CONTRIBUTING.md 包含必要章节"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")

    required_sections = [
        "## 贡献指南",  # 或 "## Contributing"
        "## 行为准则",  # 或 "## Code of Conduct"
        "## 如何贡献",  # 或 "## How to Contribute"
        "## 开发环境搭建",  # 或 "## Development Setup"
        "## 测试规范",  # 或 "## Testing"
        "## 代码风格",  # 或 "## Code Style"
        "## 提交规范",  # 或 "## Commit Convention"
        "## Pull Request 流程",  # 或 "## Pull Request Process"
    ]

    for section in required_sections:
        # 支持中英文标题
        found = section in content or section.replace("## ", "## ").lower() in content.lower()
        assert found, f"CONTRIBUTING.md 缺少必要章节: {section}"


def test_contributing_has_code_of_conduct():
    """CONTRIBUTING.md 包含行为准则引用"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    # 应该引用 Contributor Covenant 或自定义行为准则
    assert any(
        kw in content.lower()
        for kw in [
            "contributor covenant",
            "行为准则",
            "code of conduct",
            "礼貌",
            "尊重",
            "包容",
            "骚扰",
        ]
    ), "CONTRIBUTING.md 缺少行为准则"


def test_contributing_has_dev_setup():
    """CONTRIBUTING.md 包含开发环境搭建说明"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    assert any(
        kw in content.lower()
        for kw in [
            "pip install",
            "poetry",
            "uv",
            "虚拟环境",
            "venv",
            "pre-commit",
            "ruff",
            "black",
            "mypy",
            "pytest",
        ]
    ), "CONTRIBUTING.md 缺少开发环境搭建说明"


def test_contributing_has_test_instructions():
    """CONTRIBUTING.md 包含测试运行说明"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    assert any(
        kw in content for kw in ["pytest", "test", "测试", "mutation", "覆盖率", "coverage"]
    ), "CONTRIBUTING.md 缺少测试运行说明"


def test_contributing_has_commit_convention():
    """CONTRIBUTING.md 包含提交规范（Conventional Commits）"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    assert any(
        kw in content.lower()
        for kw in [
            "conventional commit",
            "提交规范",
            "commit message",
            "feat:",
            "fix:",
            "docs:",
            "chore:",
            "refactor:",
        ]
    ), "CONTRIBUTING.md 缺少提交规范"


def test_contributing_has_pr_process():
    """CONTRIBUTING.md 包含 PR 流程"""
    content = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    assert any(
        kw in content.lower() for kw in ["pull request", "pr ", "merge", "review", "代码审查"]
    ), "CONTRIBUTING.md 缺少 PR 流程"


# ============================================================
# CHANGELOG.md 看门狗测试
# ============================================================


def test_changelog_exists():
    """CHANGELOG.md 文件存在"""
    assert CHANGELOG_FILE.exists(), "CHANGELOG.md 不存在"


def test_changelog_not_empty():
    """CHANGELOG.md 不为空"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")
    assert len(content.strip()) > 200, "CHANGELOG.md 内容过少（需 > 200 字符）"


def test_changelog_keep_a_changelog_format():
    """CHANGELOG.md 遵循 Keep a Changelog 格式"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    # 必须包含 "Keep a Changelog" 引用或格式特征
    assert any(
        kw in content
        for kw in [
            "Keep a Changelog",
            "keepachangelog.com",
            "## [Unreleased]",
            "## [1.1.0]",
            "## [1.0.",
        ]
    ), "CHANGELOG.md 不符合 Keep a Changelog 格式"


def test_changelog_has_unreleased_section():
    """CHANGELOG.md 包含 [Unreleased] 章节"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")
    assert "## [Unreleased]" in content, "CHANGELOG.md 缺少 [Unreleased] 章节"


def test_changelog_has_version_sections():
    """CHANGELOG.md 包含版本发布章节"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    # 应该有至少一个版本章节
    version_pattern = r"## \[(\d+\.\d+\.\d+)\]"
    matches = re.findall(version_pattern, content)
    assert len(matches) >= 1, f"CHANGELOG.md 缺少版本章节，找到: {matches}"


def test_changelog_version_order():
    """CHANGELOG.md 版本按降序排列（最新在前）"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    version_pattern = r"## \[(\d+\.\d+\.\d+)\]"
    matches = re.findall(version_pattern, content)

    if len(matches) >= 2:
        # 解析版本号并检查顺序
        versions = [tuple(map(int, v.split("."))) for v in matches]
        # 应该是降序
        for i in range(len(versions) - 1):
            assert (
                versions[i] >= versions[i + 1]
            ), f"版本顺序错误: {matches[i]} 应在 {matches[i+1]} 之前"


def test_changelog_categories():
    """CHANGELOG.md 包含标准分类"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    categories = ["Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"]
    found_categories = [cat for cat in categories if f"### {cat}" in content]

    assert (
        len(found_categories) >= 3
    ), f"CHANGELOG.md 分类不足（需至少 3 个标准分类），找到: {found_categories}"


def test_changelog_links_to_github():
    """CHANGELOG.md 版本链接指向 GitHub/Gitee"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    # 应该有比较链接
    assert any(
        kw in content for kw in ["github.com", "gitee.com", "compare/", "releases/tag/"]
    ), "CHANGELOG.md 缺少版本比较链接"


def test_changelog_current_version_present():
    """CHANGELOG.md 包含当前版本 (1.1.0)"""
    content = CHANGELOG_FILE.read_text(encoding="utf-8")

    # 当前版本应该在发布列表中
    assert "1.1.0" in content, "CHANGELOG.md 缺少当前版本 1.1.0"


# ============================================================
# 一致性检查
# ============================================================


def test_both_files_exist():
    """两个文件都存在"""
    assert CONTRIBUTING_FILE.exists(), "CONTRIBUTING.md 不存在"
    assert CHANGELOG_FILE.exists(), "CHANGELOG.md 不存在"


def test_both_files_have_content():
    """两个文件都有实质内容"""
    contributing = CONTRIBUTING_FILE.read_text(encoding="utf-8")
    changelog = CHANGELOG_FILE.read_text(encoding="utf-8")

    assert len(contributing.strip()) > 500, "CONTRIBUTING.md 太短"
    assert len(changelog.strip()) > 200, "CHANGELOG.md 太短"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-x"])
