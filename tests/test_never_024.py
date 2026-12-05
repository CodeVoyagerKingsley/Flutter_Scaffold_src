#!/usr/bin/env python3
"""test_never_024.py - NEVER-024 看门狗测试

NEVER-024: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 `python -m pytest` 而不带 `-m "not slow"`

现象：`stage_test()` 调用 `python -m pytest tests/ -q --tb=short`，未过滤慢速测试。
后果：CI 跑满 60 秒超时，slow 标记测试（如 smoke test）拖慢流水线。
正确做法：`stage_test()` 追加 `-m "not slow"`，或在 CI 配置中显式传入 `-m "not slow"`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
LOCAL_CI_FILE = ROOT / "scripts" / "local_ci.py"


def test_local_ci_stage_test_filters_slow_tests():
    """local_ci.py 的 stage_test 必须过滤慢速测试"""
    content = Path(__file__).parent.parent / "scripts" / "local_ci.py"
    content = content.read_text(encoding="utf-8")

    # 应包含 -m "not slow" 或类似过滤
    assert "not slow" in content or "not slow" in content.replace(
        '"', "'"
    ), "local_ci.py 的 stage_test 必须过滤慢速测试 (-m 'not slow')"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
