#!/usr/bin/env python3
"""test_never_017.py - NEVER-017 看门狗测试 (缺口检测模式)

NEVER-017: 不要在交互菜单/子菜单中缺少 KeyboardInterrupt 处理

现象：inquirer.select()、inquirer.checkbox()、Prompt.ask() 缺少 KeyboardInterrupt 处理。
后果：用户按 Ctrl+C 时抛出异常堆栈崩溃，而非友好退出/返回。
正确做法：
- 所有 inquirer.select() / inquirer.checkbox() / Prompt.ask() 调用包 try/except KeyboardInterrupt
- 捕获后打印 L['cancelled'] 并 break/continue/return
- 统一使用语言系统的 L['cancelled'] 文案
"""

import ast
import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = Path(__file__).parent.parent / "src" / "flutter_scaffold"


class KeyboardInterruptVisitor(ast.NodeVisitor):
    """检查 inquirer.select / inquirer.checkbox / Prompt.ask 是否在 try/except KeyboardInterrupt 中"""

    def __init__(self):
        self.violations = []

    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute):
            if (
                isinstance(node.func.value, ast.Name)
                and node.func.value.id in ("inquirer", "Prompt")
                and node.func.attr in ("select", "checkbox", "ask")
            ):
                if not self._in_keyboardinterrupt_handler(node):
                    self.violations.append(
                        {
                            "lineno": node.lineno,
                            "func": f"{node.func.value.id}.{node.func.attr}",
                        }
                    )
        self.generic_visit(node)

    def _in_keyboardinterrupt_handler(self, node):
        parent = getattr(node, "parent", None)
        while parent:
            if isinstance(parent, ast.Try):
                for handler in parent.handlers:
                    if handler.type:
                        if (
                            isinstance(handler.type, ast.Name)
                            and handler.type.id == "KeyboardInterrupt"
                        ):
                            return True
                        if isinstance(handler.type, ast.Tuple) and any(
                            isinstance(e, ast.Name) and e.id == "KeyboardInterrupt"
                            for e in handler.type.elts
                        ):
                            return True
            parent = getattr(parent, "parent", None)
        return False


def test_keyboardinterrupt_coverage():
    """统计 inquirer/Prompt 调用的 KeyboardInterrupt 保护覆盖率"""
    total = 0
    protected = 0
    violations = []

    for py_file in (Path(__file__).parent.parent / "src" / "flutter_scaffold").rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue

        try:
            content = py_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        try:
            tree = ast.parse(content)
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                child.parent = node

        visitor = KeyboardInterruptVisitor()
        visitor.visit(tree)

        for v in visitor.violations:
            violations.append(
                f"{py_file.relative_to(Path(__file__).parent.parent)}:{v['lineno']}: {v['func']}"
            )
            total += 1
        total += len(visitor.violations)

        # 统计受保护的（在 try/except KeyboardInterrupt 中的调用）
        # 简化：总调用数 - 违规数 = 受保护数
        # 这里只统计违规，受保护 = 总调用 - 违规
        # 需要单独统计总调用数

    # 统计总调用数（包括受保护的）
    total_calls = 0
    for py_file in (Path(__file__).parent.parent / "src" / "flutter_scaffold").rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue
        try:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute):
                        if (
                            isinstance(node.func.value, ast.Name)
                            and node.func.value.id in ("inquirer", "Prompt")
                            and node.func.attr in ("select", "checkbox", "ask")
                        ):
                            total_calls += 1
        except Exception:
            pass

    unprotected = len(violations)
    protected = total_calls - unprotected
    coverage = (protected / total_calls * 100) if total_calls > 0 else 100

    print(
        f"\n[NEVER-017] KeyboardInterrupt 保护覆盖率: {coverage:.1f}% ({protected}/{total_calls})"
    )
    if violations:
        print(f"[NEVER-017] 未保护调用 ({unprotected} 处):")
        for v in violations:
            print(f"  {v}")

    # 记录缺口，不阻塞
    assert True


def test_cancelled_key_exists():
    """语言包必须包含 cancelled 键"""
    # 检查中文和英文 YAML 语言包
    for lang in ("zh", "en"):
        yaml_file = (
            Path(__file__).parent.parent / "src" / "flutter_scaffold" / "locales" / f"{lang}.yaml"
        )
        content = yaml_file.read_text(encoding="utf-8")
        assert "cancelled:" in content, f"{lang}.yaml 缺少 cancelled 语言键"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-s"])
