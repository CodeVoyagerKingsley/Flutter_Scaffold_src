#!/usr/bin/env python3
"""test_never_002.py - NEVER-002: 不要在 Windows 上依赖系统 PATH 查找 flutter 命令

验证：subprocess 调用 flutter 时使用 _find_flutter() 定位全路径并注入 PATH
"""

import ast
import re
from pathlib import Path


def find_flutter_calls(root: Path):
    """查找所有 subprocess.run 调用 flutter 的位置"""
    calls = []
    for py_file in root.rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue
        try:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    # 检查是否是 subprocess.run([...])
                    if isinstance(node.func, ast.Attribute):
                        if node.func.attr == "run":
                            # 获取第一个参数（命令列表）
                            if node.args and isinstance(node.args[0], ast.List):
                                cmd_list = node.args[0]
                                for elt in cmd_list.elts:
                                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                        if "flutter" in elt.value.lower():
                                            calls.append(
                                                {
                                                    "file": str(py_file.relative_to(root)),
                                                    "line": node.lineno,
                                                    "cmd": elt.value,
                                                }
                                            )
        except Exception:
            pass
    return calls


def test_never_002_no_bare_flutter_in_subprocess():
    """NEVER-002: 不应直接用 ['flutter', ...] 调用，而应用 _find_flutter() 全路径"""
    root = Path(__file__).parent.parent
    src_root = root / "src" / "flutter_scaffold"

    calls = find_flutter_calls(src_root)

    # 检查是否有直接用 "flutter" 或 "flutter.bat" 而非全路径变量的调用
    bare_flutter = []
    for call in calls:
        cmd = call["cmd"]
        # 允许通过变量引用（如 flutter_path, flutter_cmd 等）
        # 但禁止直接写死 "flutter" 或 "flutter.bat"
        if cmd in ("flutter", "flutter.bat"):
            bare_flutter.append(f"{call['file']}:{call['line']} -> {cmd}")

    assert not bare_flutter, (
        f"发现直接使用系统 PATH 查找 flutter 的调用：\n" + "\n".join(bare_flutter) + "\n"
        f"正确做法：使用 _find_flutter() 定位 flutter.bat 全路径，并注入 env['PATH']"
    )


def test_never_002_find_flutter_exists():
    """验证 _find_flutter() 函数存在"""
    root = Path(__file__).parent.parent
    # 检查 utils/subprocess.py 或 creators/project.py 中有 _find_flutter
    found = False
    for py_file in (root / "src" / "flutter_scaffold").rglob("*.py"):
        if "test_" in py_file.name:
            continue
        content = py_file.read_text(encoding="utf-8")
        if "_find_flutter" in content:
            found = True
            break

    assert found, "_find_flutter() 函数未在代码库中找到"


if __name__ == "__main__":
    test_never_002_no_bare_flutter_in_subprocess()
    test_never_002_find_flutter_exists()
    print("test_never_002 passed")
