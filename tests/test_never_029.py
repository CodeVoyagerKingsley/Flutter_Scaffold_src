#!/usr/bin/env python3
"""test_never_029.py - NEVER-029 看门狗测试

NEVER-029: 不要在 `test_local_ci.py` 的 `test_lint_stage_exits_1_on_lint_failure` 中用 `shutil.copytree(CHECKFILES_DIR, ...)` 复制整个 checkfiles 目录

现象：测试复制 `Spec/plans/checkfiles` 但该目录已删除。
后果：`FileNotFoundError` 导致测试报错而非预期的 exit 1。
正确做法：仅复制单文件 `shutil.copy2(ROOT / "scripts" / "plan_lint_v2.py", fake_checkfiles / "plan_lint_v2.py")`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
TEST_LOCAL_CI_FILE = ROOT / "tests" / "test_local_ci.py"


def test_test_local_ci_no_copytree_checkfiles():
    """test_local_ci.py 不应复制整个 checkfiles 目录"""
    content = Path(__file__).parent.parent / "tests" / "test_local_ci.py"
    content = content.read_text(encoding="utf-8")

    # 不应使用 copytree 复制 checkfiles
    assert (
        "copytree" not in content or "checkfiles" not in content
    ), "test_local_ci.py 不应使用 copytree 复制 checkfiles 目录"

    # 应使用 copy2 复制单个 linter 文件
    assert (
        "copy2" in content or "shutil.copy" in content
    ), "test_local_ci.py 应使用 copy2 复制单个 linter 文件"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
