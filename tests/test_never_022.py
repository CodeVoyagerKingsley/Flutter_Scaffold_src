#!/usr/bin/env python3
"""test_never_022.py - NEVER-022 看门狗测试

NEVER-022: 不要在 `local_ci.py` 的 `stage_lint()` 中硬编码 linter 路径

现象：`CHECK = ROOT / "Spec" / "plans" / "checkfiles" / "plan_lint_v2.py"` 硬编码旧路径。
后果：linter 移动后 `stage_lint()` 找不到文件，报 `Errno 2`。
正确做法：`CHECK = ROOT / "scripts" / "plan_lint_v2.py"`，与 `plan_lint_v2.py` 实际位置对齐。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
LOCAL_CI_FILE = ROOT / "scripts" / "local_ci.py"


def test_local_ci_stage_lint_uses_correct_path():
    """local_ci.py 的 stage_lint 必须使用正确的 linter 路径"""
    content = Path(LOCAL_CI_FILE).read_text(encoding="utf-8")

    # 不应包含旧路径
    assert (
        'Spec / "plans" / "checkfiles"' not in content
    ), "local_ci.py 不应包含旧的 checkfiles 路径"

    # 应使用 scripts 路径
    assert (
        'scripts / "plan_lint_v2.py"' in content or "scripts / 'plan_lint_v2.py'" in content
    ), "local_ci.py 应使用 scripts/plan_lint_v2.py 路径"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
