#!/usr/bin/env python3
"""test_never_018.py - NEVER-018 看门狗测试

NEVER-018: 不要在 main.py 异常处理分支重复导入模块顶部已导入的变量

现象：`except Exception` 块内 `from flutter_scaffold.utils.console import console` 导致 `console` 成为局部变量。当 `KeyboardInterrupt` 在 `except KeyboardInterrupt` 分支被捕获时，`console` 还未赋值（另一分支的赋值语句未执行），抛出 `UnboundLocalError: cannot access local variable 'console' where it is not associated with a value`。

后果：用户按 Ctrl+C 取消操作时，程序不打印"已取消"而抛出异常堆栈，体验极差。

正确做法：
- 模块顶部已 `from flutter_scaffold.utils.console import console`，异常处理分支直接使用该变量
- **严禁**在函数内部任何分支重复导入已在模块顶部导入的变量
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
MAIN_FILE = ROOT / "src" / "flutter_scaffold" / "main.py"


def test_main_no_redundant_console_import():
    """main.py main() 函数内不得重复导入 console"""
    content = MAIN_FILE.read_text(encoding="utf-8")
    tree = ast.parse(content)

    class MainFunctionVisitor(ast.NodeVisitor):
        def __init__(self):
            self.main_node = None
            self.redundant_imports = []

        def visit_FunctionDef(self, node):
            if node.name == "main":
                self.main_node = node
                self.generic_visit(node)

        def visit_ImportFrom(self, node):
            if self.main_node and self._is_in_main(node):
                for alias in node.names:
                    if alias.name == "console" and node.module == "flutter_scaffold.utils.console":
                        self.redundant_imports.append(
                            {
                                "lineno": node.lineno,
                                "name": alias.name,
                            }
                        )

        def _is_in_main(self, node):
            """检查节点是否在 main 函数内"""
            parent = getattr(node, "parent", None)
            while parent:
                if isinstance(parent, ast.FunctionDef) and parent.name == "main":
                    return True
                parent = getattr(parent, "parent", None)
            return False

    # 为节点添加 parent 引用
    tree = ast.parse(MAIN_FILE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    visitor = MainFunctionVisitor()
    visitor.visit(tree)

    assert not visitor.redundant_imports, f"main() 内重复导入 console: {visitor.redundant_imports}"


def test_main_top_level_has_console_import():
    """模块顶部必须已导入 console"""
    content = MAIN_FILE.read_text(encoding="utf-8")
    assert (
        "from flutter_scaffold.utils.console import console" in content
    ), "模块顶部缺少 console 导入"


def test_except_keyboardinterrupt_uses_console():
    """Except KeyboardInterrupt 分支直接使用顶层 console 变量"""
    content = MAIN_FILE.read_text(encoding="utf-8")
    tree = ast.parse(content)

    class KeyboardInterruptVisitor(ast.NodeVisitor):
        def __init__(self):
            self.keyboardintercept_handlers = []

        def visit_ExceptHandler(self, node):
            if (
                node.type
                and isinstance(node.type, ast.Name)
                and node.type.id == "KeyboardInterrupt"
            ):
                # 检查处理器内是否使用了 console
                for stmt in node.body:
                    if (
                        isinstance(stmt, ast.Expr)
                        and isinstance(stmt.value, ast.Call)
                        and isinstance(stmt.value.func, ast.Attribute)
                        and isinstance(stmt.value.func.value, ast.Name)
                        and stmt.value.func.value.id == "console"
                    ):
                        self.keyboardintercept_handlers.append(node.lineno)
            self.generic_visit(node)

    tree = ast.parse(MAIN_FILE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    visitor = KeyboardInterruptVisitor()
    visitor.visit(tree)

    assert visitor.keyboardintercept_handlers, "except KeyboardInterrupt 必须使用 console 变量"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
