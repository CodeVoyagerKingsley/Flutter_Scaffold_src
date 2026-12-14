#!/usr/bin/env python3
"""自动生成 API 索引：扫描 src/flutter_scaffold 下所有 public class/function，
输出 spec/docs/api_index.json，供 AI/工具查询完整签名。
用法：python scripts/gen_api_docs.py
"""

import ast
import json
import pathlib
import sys
from typing import Any, Dict, List, Optional

# Windows: 进程级强制 UTF-8 控制台代码页，子进程自动继承
if sys.platform == "win32":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # 输出代码页
        kernel32.SetConsoleCP(65001)  # 输入代码页
    except Exception:  # noqa: S110
        pass  # 失败不影响主流程

# 强制当前进程 stdout/stderr 用 UTF-8（修复被 pre-commit/管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass


SRC_ROOT = pathlib.Path(__file__).parent.parent / "src" / "flutter_scaffold"
OUT_FILE = pathlib.Path(__file__).parent.parent / "spec" / "docs" / "api_index.json"


# 需要显式导出的「内部但重要」函数（以下划线开头但对外可见/被外部调用）
IMPORTANT_PRIVATE = {
    "_show_full_help",
    "_clear_screen",
}


def is_public(name: str) -> bool:
    """判断是否为公开 API（不以下划线开头，或是 dunder 但非私有，或在显式白名单中）"""
    if name in IMPORTANT_PRIVATE:
        return True
    return not name.startswith("_")


def get_func_signature(node: ast.FunctionDef) -> str:
    """提取函数签名字符串：func_name(arg1: type, arg2: type = default) -> return_type"""
    args = []
    for arg in node.args.args:
        arg_str = arg.arg
        if arg.annotation:
            arg_str += f": {ast.unparse(arg.annotation)}"
        args.append(arg_str)
    # defaults
    defaults = node.args.defaults
    if defaults:
        # defaults 对应最后 N 个参数
        for i, default in enumerate(defaults):
            idx = len(args) - len(defaults) + i
            args[idx] += f" = {ast.unparse(default)}"
    # varargs / kwargs
    if node.args.vararg:
        args.append(f"*{node.args.vararg.arg}")
    if node.args.kwarg:
        args.append(f"**{node.args.kwarg.arg}")

    ret = ""
    if node.returns:
        ret = f" -> {ast.unparse(node.returns)}"
    return f"{node.name}({', '.join(args)}){ret}"


def get_class_signature(node: ast.ClassDef) -> str:
    """提取类签名：ClassName(Base1, Base2)"""
    bases = [ast.unparse(b) for b in node.bases]
    return f"{node.name}({', '.join(bases)})" if bases else node.name


def extract_docstring(node: ast.AST) -> str:
    """提取 docstring 首行（去首尾空白）"""
    doc = ast.get_docstring(node, clean=True)
    if not doc:
        return ""
    first_line = doc.strip().split("\n")[0]
    return first_line[:200]  # 截断过长


def walk_module(file_path: pathlib.Path) -> Dict[str, Any]:
    """解析单个 .py 文件，返回模块级 public API 字典"""
    # 尝试多种编码读取，避免中文 docstring 乱码
    source = None
    for enc in ("utf-8", "utf-8-sig", "gbk", "gb18030"):
        try:
            source = file_path.read_text(encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    if source is None:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=str(file_path))
    except SyntaxError:
        return {}

    module_name = (
        file_path.relative_to(SRC_ROOT.parent).with_suffix("").as_posix().replace("/", ".")
    )
    result: Dict[str, Any] = {}

    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and is_public(node.name):
            result[node.name] = {
                "type": "function",
                "signature": get_func_signature(node),
                "docstring": extract_docstring(node),
            }
        elif isinstance(node, ast.ClassDef) and is_public(node.name):
            class_info: Dict[str, Any] = {
                "type": "class",
                "signature": get_class_signature(node),
                "docstring": extract_docstring(node),
                "methods": {},
            }
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and is_public(item.name):
                    class_info["methods"][item.name] = {
                        "signature": get_func_signature(item),
                        "docstring": extract_docstring(item),
                    }
            result[node.name] = class_info
        elif isinstance(node, ast.Assign):
            # 模块级常量/单例导出（如 console = SafeConsole()）
            for target in node.targets:
                if isinstance(target, ast.Name) and is_public(target.id):
                    # 尝试推断类型
                    val_repr = ast.unparse(node.value)[:100]
                    result[target.id] = {
                        "type": "object",
                        "value": val_repr,
                        "docstring": "",
                    }

    return {module_name: result} if result else {}


def main() -> int:
    if not SRC_ROOT.exists():
        print(f"[错误] 源码目录不存在: {SRC_ROOT}", file=sys.stderr)
        return 1

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    all_api: Dict[str, Any] = {}
    py_files = list(SRC_ROOT.rglob("*.py"))
    print(f"扫描 {len(py_files)} 个 Python 文件...")

    for py_file in py_files:
        # 跳过 __pycache__ 和测试文件
        if "__pycache__" in py_file.parts or py_file.name.startswith("test_"):
            continue
        module_api = walk_module(py_file)
        all_api.update(module_api)

    # 写入 JSON
    # 强制 LF 输出：Windows 默认 newline 会写 CRLF，导致 end-of-file-fixer /
    # mixed-line-ending / gen-api-docs 三个钩子在提交时互相打架（详见 ADR-022）
    OUT_FILE.write_text(
        json.dumps(all_api, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"已生成: {OUT_FILE} ({len(all_api)} 个模块)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
