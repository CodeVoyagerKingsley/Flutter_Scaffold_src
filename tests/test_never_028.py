#!/usr/bin/env python3
"""
test_never_028.py - NEVER-028 看门狗测试

NEVER-028: 不要在测试中硬编码 linter 旧路径 `Spec/plans/checkfiles/plan_lint_v2.py`

现象：`test_local_ci.py` 中 `CHECKFILES_DIR = PLANS_DIR / "checkfiles"`。
后果：linter 移动到 `scripts/` 后测试找不到文件。
正确做法：`CHECKFILES_DIR = ROOT / "scripts"`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
TEST_LOCAL_CI_FILE = ROOT / "tests" / "test_local_ci.py"


def test_test_local_ci_uses_correct_linter_path():
    """test_local_ci.py 不应硬编码旧 linter 路径"""
    content = Path(__file__).parent.parent / "tests" / "test_local_ci.py"
    content = content.read_text(encoding="utf-8")
    
    # 不应包含 checkfiles 旧路径
    assert "checkfiles" not in content, \
        "test_local_ci.py 不应包含旧的 checkfiles 路径引用"
    
    # 应使用 scripts 路径
    assert 'ROOT / "scripts"' in content or "ROOT / 'scripts'" in content, \
        "test_local_ci.py 应使用 ROOT / 'scripts' 动态计算路径"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])