#!/usr/bin/env python3
"""
test_never_031.py - NEVER-031 看门狗测试

NEVER-031: 不要在 CI 配置中写死 `pip install -r requirements.txt` 当项目无此文件

现象：`.workflow/ci.yml` 写死 `pip install -r requirements.txt`。
后果：项目无 `requirements.txt`，CI 报错退出。
正确做法：检查仓库依赖管理方式。本项目依赖在 `pyproject.toml`，应用 `pip install -e ".[dev]"`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
GITEE_CI_FILE = ROOT / ".workflow" / "ci.yml"


def test_gitee_ci_no_requirements_txt():
    """Gitee CI 不应使用 requirements.txt"""
    gitee_ci = Path(__file__).parent.parent / ".workflow" / "ci.yml"
    
    if not gitee_ci.exists():
        import pytest
        pytest.skip("Gitee CI 文件不存在")
    
    content = gitee_ci.read_text(encoding="utf-8")
    
    # 不应使用 requirements.txt
    assert "requirements.txt" not in content, \
        "Gitee CI 配置不应使用 requirements.txt (项目无此文件)"
    
    # 应使用 pip install -e ".[dev]"
    assert 'pip install -e ".[dev]"' in content or "pip install -e .[dev]" in content, \
        "Gitee CI 应使用 pip install -e '.[dev]' 安装依赖"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])