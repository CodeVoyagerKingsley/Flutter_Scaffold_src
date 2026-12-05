#!/usr/bin/env python3
"""test_never_005.py - NEVER-005 看门狗测试

NEVER-005: 不要在 ProjectConfig 中使用与向导收集键名不一致的字段

现象：向导收集 `org`，但 ProjectConfig 期望 `organization`，直接 `**self._collected` 会抛 TypeError。
后果：交互模式创建项目在最后一步崩溃。
正确做法：向导返回前做显式映射：`config_data["organization"] = config_data.pop("org")`。

看门狗验证：
1. ProjectConfig 类必须有 `organization` 字段，不能有 `org` 字段
2. 向导必须在返回前做 `org` -> `organization` 映射
3. ProjectConfig(**config_data) 必须在映射之后调用
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = ROOT / "src" / "flutter_scaffold"


def test_projectconfig_has_organization_not_org():
    """ProjectConfig 必须定义 organization 字段，不能有 org 字段"""
    config_file = SRC / "core" / "config.py"
    content = config_file.read_text(encoding="utf-8")
    tree = ast.parse(content)

    class ProjectConfigVisitor(ast.NodeVisitor):
        def __init__(self):
            self.fields = {}

        def visit_ClassDef(self, node):
            if node.name == "ProjectConfig":
                for item in node.body:
                    if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                        self.fields[item.target.id] = True

    visitor = ProjectConfigVisitor()
    visitor.visit(tree)

    assert "organization" in visitor.fields, "ProjectConfig 缺少 organization 字段"
    assert "org" not in visitor.fields, "ProjectConfig 不应有 org 字段（应由向导映射）"


def test_wizard_maps_org_to_organization():
    """CreateWizard.run() 必须在返回前显式映射 org -> organization"""
    wizard_file = SRC / "wizards" / "create.py"
    content = wizard_file.read_text(encoding="utf-8")

    # 直接文本搜索：映射必须存在且在 run 方法中
    assert (
        'config_data["organization"] = config_data.pop("org")' in content
    ), "向导缺少 org -> organization 映射"

    # 映射必须在 ProjectConfig 调用之前
    map_idx = content.index('config_data["organization"] = config_data.pop("org")')
    config_idx = content.index("return ProjectConfig(**config_data)")
    assert map_idx < config_idx, "映射必须在 ProjectConfig 实例化之前"


def test_no_direct_config_unpack():
    """不能直接用 **_collected 实例化 ProjectConfig（会因 org/organization 不匹配崩溃）"""
    wizard_file = SRC / "wizards" / "create.py"
    content = wizard_file.read_text(encoding="utf-8")

    # 禁止直接用 **self._collected 传给 ProjectConfig
    forbidden_patterns = [
        "ProjectConfig(**self._collected)",
        "ProjectConfig(**self._data)",
    ]
    for pattern in forbidden_patterns:
        assert pattern not in content, f"发现禁止模式: {pattern}（必须先映射 org->organization）"

    # 必须先复制到 config_data 再映射
    assert (
        "config_data = dict(self._collected)" in content
        or "config_data = dict(self._data)" in content
    )


def test_create_command_uses_mapped_config():
    """CreateCommand.execute 必须使用向导返回的已映射配置"""
    cmd_file = SRC / "commands" / "create.py"
    content = cmd_file.read_text(encoding="utf-8")

    # 必须通过向导获取配置（向导内部处理映射）
    assert "CreateWizard" in content
    assert "wizard.run" in content


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
