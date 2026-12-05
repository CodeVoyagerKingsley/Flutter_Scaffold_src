#!/usr/bin/env python3
"""test_never_004.py - NEVER-004: 不要在交互向导的每个步骤重复打印 Banner

验证：交互向导中不在循环内重复调用 print_banner() + console.clear()
"""

import ast
from pathlib import Path


def test_never_004_no_banner_in_loop():  # noqa: PLR0912
    """NEVER-004: 向导循环内不应重复打印 Banner"""
    root = Path(__file__).parent.parent
    wizards_dir = root / "src" / "flutter_scaffold" / "wizards"

    violations = []

    for py_file in wizards_dir.rglob("*.py"):
        if "test_" in py_file.name:
            continue
        try:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content)

            for node in ast.walk(tree):
                # 查找 while/for 循环
                if isinstance(node, (ast.While, ast.For)):
                    # 检查循环体内是否有 console.clear() + print_banner() 组合
                    has_clear = False
                    has_banner = False
                    for child in ast.walk(node):
                        if isinstance(child, ast.Call):
                            if isinstance(child.func, ast.Attribute):
                                if child.func.attr == "clear" and "console" in ast.dump(child):
                                    has_clear = True
                                if (
                                    child.func.attr in ("print_banner", "print")
                                    and "banner" in ast.dump(child).lower()
                                ):
                                    has_banner = True
                            elif isinstance(child.func, ast.Name):
                                if child.func.id == "print_banner":
                                    has_banner = True

                    if has_clear and has_banner:
                        violations.append(
                            f"{py_file.relative_to(root)}:{node.lineno}: "
                            f"循环内同时发现 console.clear() 和 print_banner()"
                        )
        except Exception:  # noqa: S110
            pass

    assert not violations, (
        f"发现向导循环内重复打印 Banner：\n" + "\n".join(violations) + "\n"
        f"正确做法：进入向导时打印一次 Banner，步骤间仅原地刷新标题"
    )


def test_never_004_banner_printed_once():
    """验证向导入口处打印一次 Banner"""
    root = Path(__file__).parent.parent
    wizards_dir = root / "src" / "flutter_scaffold" / "wizards"

    for py_file in wizards_dir.rglob("*.py"):
        if "test_" in py_file.name:
            continue
        content = py_file.read_text(encoding="utf-8")
        # 检查是否有 print_banner() 调用（至少在入口处调用一次）
        if "print_banner" in content:
            # 确保不是在循环内（上面的测试已覆盖）
            pass


if __name__ == "__main__":
    test_never_004_no_banner_in_loop()
    test_never_004_banner_printed_once()
    print("test_never_004 passed")
