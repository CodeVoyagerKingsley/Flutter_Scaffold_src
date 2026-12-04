#!/usr/bin/env python3
"""test_never_015.py - NEVER-015 看门狗测试

NEVER-015: 不要在 `argparse` 解析器创建后才决定帮助文本语言

现象：`parser.add_argument("--deep-scan", help="深度扫描...")` 在模块导入时就生成静态帮助文本，无法随运行时语言切换。
后果：用户切换界面语言后，`flutter_scaffold --help` 仍显示原语言文本。
正确做法：
- 当前方案：接受 `argparse` 静态生成的限制，文档说明仅交互菜单支持语言切换
- 进阶方案（未实施）：自定义 `HelpFormatter` 或延迟构建解析器（如 `build_parser()` 接受 `lang` 参数）

看门狗验证：
1. 解析器构建函数不应在模块级别立即执行（避免静态帮助文本提前生成）
2. 文档/注释中应明确标注静态限制
3. 交互菜单使用语言系统动态切换
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = ROOT / "src" / "flutter_scaffold"


def test_argparse_parser_not_built_at_module_level():
    """解析器构建不应在模块导入时立即执行（避免静态帮助文本提前生成）"""
    parser_file = SRC / "cli" / "parser.py"
    content = parser_file.read_text(encoding="utf-8")
    tree = ast.parse(content)

    # 为 AST 节点添加 parent 属性
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    # 检查模块级别没有直接调用 build_parser() 或 build_parser_v2()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id in ("build_parser", "build_parser_v2"):
                    # 检查是否在模块级别（不在函数/类内部）
                    parent = node
                    while hasattr(parent, "parent"):
                        parent = parent.parent
                        if isinstance(parent, (ast.FunctionDef, ast.ClassDef)):
                            break
                    else:
                        # 到达模块级别
                        raise AssertionError(
                            f"{parser_file} 模块级别直接调用 {node.func.id}()，"
                            f"会导致 argparse 帮助文本在导入时静态生成，无法动态切换语言"
                        )


def test_help_static_limitation_documented():
    """代码/注释中应标注 argparse 静态帮助文本限制"""
    # 检查 parser.py 有相关注释
    parser_file = SRC / "cli" / "parser.py"
    content = parser_file.read_text(encoding="utf-8")

    assert (
        "静态" in content or "static" in content.lower()
    ), "parser.py 应包含关于 argparse 静态帮助文本限制的说明"

    assert (
        "语言" in content or "language" in content.lower() or "lang" in content.lower()
    ), "parser.py 应提及语言切换相关内容"


def test_interactive_menu_uses_language_system():
    """交互菜单必须使用语言系统动态切换（非 argparse）"""
    # 检查 dispatcher.py 中交互菜单使用 L[]
    dispatcher_file = SRC / "cli" / "dispatcher.py"
    content = dispatcher_file.read_text(encoding="utf-8")

    # 交互菜单项应使用 L[] 键
    menu_keys = [
        "menu_create",
        "menu_patch",
        "menu_verify",
        "menu_doctor",
        "menu_help",
        "menu_language",
        "menu_exit",
        "select_mode",
        "language_select",
        "language_zh",
        "language_en",
        "language_back",
    ]

    missing = [k for k in menu_keys if f"L['{k}']" not in content and f'L["{k}"]' not in content]

    assert not missing, f"交互菜单缺少语言键: {missing}"


def test_dynamic_help_formatter_implemented():
    """确认已实现动态 HelpFormatter（进阶方案已实施）"""
    parser_file = SRC / "cli" / "parser.py"
    content = parser_file.read_text(encoding="utf-8")

    # 应有自定义 DynamicHelpFormatter
    assert "DynamicHelpFormatter" in content, "已实施进阶方案，应有自定义 DynamicHelpFormatter"

    # 应继承自 argparse.HelpFormatter
    assert (
        "argparse.HelpFormatter" in content
    ), "DynamicHelpFormatter 应继承自 argparse.HelpFormatter"

    # build_parser 应接受 lang 参数
    tree = ast.parse(content)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in ("build_parser", "build_parser_v2"):
            args = [arg.arg for arg in node.args.args]
            assert "lang" in args, "build_parser 应接受 lang 参数（进阶方案已实施）"

    # help 字符串应使用字典格式支持多语言
    assert '"zh"' in content and '"en"' in content, "帮助文本应包含中英文字典格式"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
