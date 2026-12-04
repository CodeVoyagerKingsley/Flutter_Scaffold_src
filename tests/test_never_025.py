#!/usr/bin/env python3
"""test_never_025.py - NEVER-025 看门狗测试

NEVER-025: 不要在 `.workflow/ci.yml` 中使用 `pip install -r requirements.txt` 当项目无此文件

现象：Gitee Go CI 配置写死 `pip install -r requirements.txt`。
后果：项目无 `requirements.txt`，CI 报错退出。
正确做法：检查仓库依赖管理方式。本项目依赖在 `pyproject.toml`，应用 `pip install -e ".[dev]"`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
GITEE_CI_FILE = ROOT / ".workflow" / "ci.yml"


def test_gitee_ci_uses_correct_install_command():
    """Gitee Go CI 必须使用正确的安装命令"""
    if not Path(__file__).parent.parent.joinpath(".workflow", "ci.yml").exists():
        # 如果文件不存在，跳过测试
        import pytest

        pytest.skip("Gitee CI 文件不存在")

    content = (
        Path(__file__).parent.parent.joinpath(".workflow", "ci.yml").read_text(encoding="utf-8")
    )

    # 不应使用 requirements.txt
    assert "requirements.txt" not in content, "Gitee CI 不应使用 requirements.txt (项目无此文件)"

    # 应使用 pip install -e ".[dev]"
    assert (
        'pip install -e ".[dev]"' in content or "pip install -e .[dev]" in content
    ), "Gitee CI 应使用 pip install -e '.[dev]' 安装依赖"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
