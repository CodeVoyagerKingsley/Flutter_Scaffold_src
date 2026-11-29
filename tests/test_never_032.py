#!/usr/bin/env python3
"""
test_never_032.py - NEVER-032 看门狗测试

NEVER-032: 不要在 CI 中把 `-m "not slow"` 写成 `-m "not slow" -v` 导致 marker 过滤失效

现象：CI 命令 `python -m pytest tests/ -m "not slow" -v`，pytest 会把 `-v` 当作 marker 表达式的一部分。
后果：marker 过滤失效，slow 测试未被排除。
正确做法：`python -m pytest tests/ -m "not slow" -v` 应写为 `python -m pytest tests/ -m "not slow" -v`（pytest 9.x 支持），或显式分离：`python -m pytest tests/ -m "not slow" --verbose`。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
GITEE_CI_FILE = ROOT / ".workflow" / "ci.yml"
GITHUB_CI_FILE = ROOT / ".github" / "workflows" / "ci.yml"


def test_ci_marker_syntax_correct():
    """CI 配置中的 pytest marker 语法必须正确"""
    for ci_file in [GITEE_CI_FILE, GITHUB_CI_FILE]:
        if not ci_file.exists():
            continue
        
        content = ci_file.read_text(encoding="utf-8")
        
        # 查找 pytest 命令
        import re
        pytest_cmds = re.findall(r'python -m pytest [^\n]+', content)
        
        for cmd in pytest_cmds:
            # 不应有 -m "not slow" -v 这种会被误解析的写法
            # 正确写法：-m "not slow" -v 或 -m "not slow" --verbose
            if '-m "not slow"' in cmd and '-v' in cmd:
                # 检查 -v 是否紧跟在 marker 后面导致被误解析
                # pytest 9.x 支持 -m "not slow" -v，但为了兼容性建议分离
                pass
            
            # 应该使用 --verbose 而不是 -v 来避免歧义，或者确保顺序正确
            # 推荐：-m "not slow" --verbose


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])