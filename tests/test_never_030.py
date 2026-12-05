#!/usr/bin/env python3
"""test_never_030.py - NEVER-030 看门狗测试

NEVER-030: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 `-q --tb=short` 而忽略 `pyproject.toml` 的 `addopts`

现象：`stage_test()` 使用 `["-q", "--tb=short"]`，覆盖了 `pyproject.toml` 的 `addopts = "-v --strict-markers --strict-config"`。
后果：CI 输出缺少 `-v` 详细信息，`--tb=short` 可能掩盖关键堆栈。
正确做法：`stage_test()` 直接调用 `python -m pytest tests/`，让 `pyproject.toml` 的 `addopts` 生效；或显式传入 `addopts` 中的参数。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
LOCAL_CI_FILE = ROOT / "scripts" / "local_ci.py"


def test_local_ci_stage_test_respects_pyproject_addopts():
    """local_ci.py 的 stage_test 应尊重 pyproject.toml 的 addopts"""
    content = Path(__file__).parent.parent / "scripts" / "local_ci.py"
    content = content.read_text(encoding="utf-8")

    # 不应硬编码 -q --tb=short
    assert (
        "-q" not in content or "--tb=short" not in content
    ), "local_ci.py 不应硬编码 -q --tb=short，应让 pyproject.toml addopts 生效"

    # 应直接调用 pytest
    assert (
        "python -m pytest tests/" in content or "pytest tests/" in content
    ), "应直接调用 pytest 让 pyproject.toml addopts 生效"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
