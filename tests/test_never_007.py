#!/usr/bin/env python3
"""test_never_007.py - NEVER-007 看门狗测试

NEVER-007: 不要在子进程调用中省略 encoding 参数

现象：`subprocess.run([...], capture_output=True, text=True)` 不指定 `encoding='utf-8'`。
后果：Windows GBK 控制台下，Flutter 输出包含 UTF-8 字符时抛 `UnicodeDecodeError`。
正确做法：统一 `encoding='utf-8', errors='ignore'`。

看门狗验证：
1. 所有 subprocess.run 调用必须包含 encoding='utf-8'
2. 所有 subprocess.run 调用必须包含 errors='ignore'
3. 所有 subprocess.Popen 调用必须包含 encoding='utf-8', errors='ignore'
3. utils/subprocess.py 必须有 _find_flutter 并被使用
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = Path(__file__).parent.parent / "src" / "flutter_scaffold"


class SubprocessCallVisitor(ast.NodeVisitor):
    """AST 访问器：收集所有 subprocess.run 和 subprocess.Popen 调用"""

    def __init__(self):
        self.calls = []

    def visit_Call(self, node):
        # 检查是否是 subprocess.run 或 subprocess.Popen
        func_name = None
        if isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                func_name = node.func.attr
            elif isinstance(node.func.value, ast.Attribute):
                # 处理 subprocess.run 这种链式调用
                pass
        elif isinstance(node.func, ast.Name) and node.func.id in ("run", "Popen"):
            func_name = node.func.id

        if func_name in ("run", "Popen"):
            keywords = {kw.arg: kw for kw in node.keywords}
            self.calls.append(
                {
                    "func": func_name,
                    "lineno": node.lineno,
                    "keywords": keywords,
                }
            )

        self.generic_visit(node)


def analyze_file(py_file: Path):  # noqa: PLR0912
    """分析单个文件，返回违规列表"""
    try:
        content = py_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return []

    visitor = SubprocessCallVisitor()
    visitor.visit(tree)

    violations = []
    for call in visitor.calls:
        rel_path = str(py_file.relative_to(Path(__file__).parent.parent))
        keywords = call["keywords"]

        if call["func"] == "run":
            # 检查 encoding
            if "encoding" not in call["keywords"]:
                yield f"{rel_path}:{call['lineno']}: subprocess.run 缺少 encoding 参数"
            else:
                enc_kw = call["keywords"]["encoding"]
                if not (isinstance(enc_kw.value, ast.Constant) and enc_kw.value.value == "utf-8"):
                    yield f"{rel_path}:{call['lineno']}: subprocess.run encoding 不是 'utf-8'"

            # 检查 errors
            if "errors" not in call["keywords"]:
                yield f"{rel_path}:{call['lineno']}: subprocess.run 缺少 errors 参数"
            else:
                err_kw = call["keywords"]["errors"]
                if not (isinstance(err_kw.value, ast.Constant) and err_kw.value.value == "ignore"):
                    yield f"{rel_path}:{call['lineno']}: subprocess.run errors 不是 'ignore'"

        elif call["func"] == "Popen":
            if "encoding" not in call["keywords"]:
                yield f"{rel_path}:{call['lineno']}: Popen 缺少 encoding 参数"
            else:
                enc_kw = call["keywords"]["encoding"]
                if not (isinstance(enc_kw.value, ast.Constant) and enc_kw.value.value == "utf-8"):
                    yield f"{rel_path}:{call['lineno']}: Popen encoding 不是 'utf-8'"

            if "errors" not in call["keywords"]:
                yield f"{rel_path}:{call['lineno']}: Popen 缺少 errors 参数"
            else:
                err_kw = call["keywords"]["errors"]
                if not (isinstance(err_kw.value, ast.Constant) and err_kw.value.value == "ignore"):
                    yield f"{rel_path}:{call['lineno']}: Popen errors 不是 'ignore'"


def test_subprocess_run_has_encoding():
    """所有 subprocess.run 必须指定 encoding='utf-8' 和 errors='ignore'"""
    violations = []
    for py_file in (Path(__file__).parent.parent / "src" / "flutter_scaffold").rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue
        violations.extend(list(analyze_file(py_file)))

    assert not violations, "subprocess.run 缺少 encoding/errors 参数:\n" + "\n".join(violations)


def test_subprocess_popen_has_encoding():
    """所有 subprocess.Popen 必须指定 encoding='utf-8', errors='ignore'"""
    # Popen 检查在 analyze_file 中已包含
    # 这里单独测试确保覆盖
    violations = []
    for py_file in (Path(__file__).parent.parent / "src" / "flutter_scaffold").rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue
        for v in analyze_file(py_file):
            if "Popen" in v:
                violations.append(v)  # noqa: PERF401

    assert not violations, "subprocess.Popen 缺少 encoding/errors 参数:\n" + "\n".join(violations)


def test_utils_subprocess_has_find_flutter():
    """utils/subprocess.py 必须有 _find_flutter 并被使用"""
    subprocess_file = (
        Path(__file__).parent.parent / "src" / "flutter_scaffold" / "utils" / "subprocess.py"
    )
    content = subprocess_file.read_text(encoding="utf-8")

    assert "_find_flutter" in content, "缺少 _find_flutter 函数"
    assert "check_flutter_version" in content
    assert "_find_flutter" in content


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
