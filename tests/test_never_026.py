#!/usr/bin/env python3
"""test_never_026.py - NEVER-026 看门狗测试

NEVER-026: 不要在 `pyproject.toml` 中配置 `addopts` 与 CI 命令行参数冲突

现象：`pyproject.toml` 有 `addopts = "-v --strict-markers --strict-config"`，CI 命令再加 `-q --tb=short`，导致 `-q` 覆盖 `-v`，输出变少。
后果：CI 日志缺少关键堆栈，排查困难。
正确做法：CI 直接运行 `pytest tests/ -m "not slow"`，让 `addopts` 生效；或显式覆盖为 `-v --tb=short`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
PYPROJECT_FILE = ROOT / "pyproject.toml"
GITHUB_CI_FILE = ROOT / ".github" / "workflows" / "ci.yml"
GITEE_CI_FILE = ROOT / ".workflow" / "ci.yml"


def test_pyproject_has_addopts():
    """pyproject.toml 应配置 addopts"""
    content = PYPROJECT_FILE.read_text(encoding="utf-8")

    assert "addopts" in content, "pyproject.toml 缺少 addopts 配置"
    assert "-v" in content, "addopts 应包含 -v"
    assert "--strict-markers" in content, "addopts 应包含 --strict-markers"
    assert "--strict-config" in content, "addopts 应包含 --strict-config"


def test_github_ci_uses_addopts():
    """GitHub Actions CI 应让 addopts 生效"""
    content = GITHUB_CI_FILE.read_text(encoding="utf-8")

    # 不应硬编码 -q --tb=short 覆盖 addopts（排除 mutmut 命令）
    pytest_lines = [
        line for line in content.split("\n") if "pytest" in line and "mutmut" not in line
    ]
    for line in pytest_lines:
        # 不应同时包含 -q 和 --tb=short（这会覆盖 addopts 的 -v）
        has_q = "-q" in line
        has_tb_short = "--tb=short" in line
        if has_q and has_tb_short:
            # 这种组合会覆盖 addopts，应该避免
            raise AssertionError(f"GitHub CI 包含覆盖 addopts 的参数: {line.strip()}")  # noqa: TRY003

    # 应直接调用 pytest 让 addopts 生效，或显式使用 -v --tb=short
    assert any("pytest" in line for line in content.split("\n")), "GitHub CI 应包含 pytest 命令"


def test_gitee_ci_uses_addopts():
    """Gitee Go CI 应让 addopts 生效"""
    if not GITEE_CI_FILE.exists():
        import pytest

        pytest.skip("Gitee CI 文件不存在")

    content = GITEE_CI_FILE.read_text(encoding="utf-8")

    # 不应硬编码 -q --tb=short 覆盖 addopts（排除 mutmut 命令）
    pytest_lines = [
        line for line in content.split("\n") if "pytest" in line and "mutmut" not in line
    ]
    for line in pytest_lines:
        has_q = "-q" in line
        has_tb_short = "--tb=short" in line
        if has_q and has_tb_short:
            raise AssertionError(f"Gitee CI 包含覆盖 addopts 的参数: {line.strip()}")  # noqa: TRY003

    # 应直接调用 pytest 让 addopts 生效
    assert any("pytest" in line for line in content.split("\n")), "Gitee CI 应包含 pytest 命令"


def test_ci_commands_respect_addopts():
    """所有 CI 配置应尊重 addopts"""
    for ci_file, name in [(GITHUB_CI_FILE, "GitHub"), (GITEE_CI_FILE, "Gitee")]:
        if not ci_file.exists():
            continue
        content = ci_file.read_text(encoding="utf-8")

        # 查找 pytest 命令行（排除 mutmut 相关行）
        import re

        pytest_cmds = []
        for match in re.finditer(r"python -m pytest [^\n]+", content):
            cmd = match.group(0)
            # 检查前后 200 字符是否包含 mutmut
            start = max(0, match.start() - 200)
            end = min(len(content), match.end() + 200)
            context = content[start:end]
            if "mutmut" not in context:
                pytest_cmds.append(cmd)

        for cmd in pytest_cmds:
            # 不应有 -q --tb=short 组合（会覆盖 -v）
            if "-q" in cmd and "--tb=short" in cmd:
                raise AssertionError(f"{name} CI 的 pytest 命令 {cmd} 会覆盖 addopts 的 -v")  # noqa: TRY003

            # 推荐写法：直接运行 pytest tests/ -m "not slow"，让 addopts 生效
            # 或显式使用 -v --tb=short（保留 -v）


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
