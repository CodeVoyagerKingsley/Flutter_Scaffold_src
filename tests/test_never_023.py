#!/usr/bin/env python3
"""test_never_023.py - NEVER-023 看门狗测试

NEVER-023: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 pytest 参数为 `-q --tb=short`

现象：`stage_test()` 硬编码 `["-q", "--tb=short"]`，忽略 `pyproject.toml` 中的 `addopts = "-v --strict-markers --strict-config"`。
后果：CI 与本地运行输出不一致，`--tb=short` 可能掩盖关键堆栈。
正确做法：直接调用 `python -m pytest tests/`，让 `pyproject.toml` 的 `addopts` 生效；或显式传入 `addopts` 中的参数。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
LOCAL_CI_FILE = ROOT / "scripts" / "local_ci.py"


def test_local_ci_stage_test_uses_pyproject_addopts():
    """local_ci.py 的 stage_test 不应硬编码 pytest 参数"""
    content = Path(__file__).parent.parent / "scripts" / "local_ci.py"
    content = content.read_text(encoding="utf-8")

    # 不应硬编码 -q --tb=short
    assert (
        "-q" not in content or "--tb=short" not in content
    ), "local_ci.py 不应硬编码 -q --tb=short，应让 pyproject.toml 的 addopts 生效"

    # 应直接调用 pytest 让 addopts 生效
    assert (
        "python -m pytest tests/" in content or "pytest tests/" in content
    ), "应直接调用 pytest 让 pyproject.toml addopts 生效"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
