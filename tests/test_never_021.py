#!/usr/bin/env python3
"""test_never_021.py - NEVER-021 看门狗测试

NEVER-021: 不要在源代码中硬编码 linter 路径为旧位置

现象：源代码中 `from plan_lint_v2 import ...` 或 `sys.path.insert(..., "Spec/plans/checkfiles")` 硬编码旧 linter 路径。
后果：linter 移动到 `scripts/` 后导入失败。
正确做法：源代码中动态计算路径 `Path(__file__).parent.parent / "scripts"` 或配置 `sys.path.insert(0, str(ROOT / "scripts"))`。
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC_DIR = ROOT / "src"


def test_no_hardcoded_old_linter_path_in_source():
    """源代码文件不应硬编码旧 linter 路径"""
    forbidden_patterns = [
        "Spec/plans/checkfiles",
        "Spec\\plans\\checkfiles",
        "plan_lint_v2",  # 旧导入路径
    ]

    violations = []
    for py_file in SRC_DIR.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for pattern in forbidden_patterns:
            if pattern in content:
                violations.append(f"{py_file.relative_to(ROOT)}: 包含硬编码旧路径 '{pattern}'")  # noqa: PERF401

    assert not violations, "源代码中发现硬编码旧 linter 路径:\n" + "\n".join(violations)


def test_tests_use_dynamic_scripts_path():
    """测试应动态计算 scripts 路径"""
    # 检查 test_local_ci.py 使用动态路径
    local_ci_test = Path(__file__).parent.parent / "tests" / "test_local_ci.py"
    content = local_ci_test.read_text(encoding="utf-8")

    # 应使用 ROOT / "scripts" 或类似动态计算
    assert (
        'ROOT / "scripts"' in content or "ROOT / 'scripts'" in content
    ), "test_local_ci.py 应动态计算 scripts 路径"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
