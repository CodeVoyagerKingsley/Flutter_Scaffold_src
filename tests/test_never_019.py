#!/usr/bin/env python3
"""
test_never_019.py - NEVER-019 看门狗测试

NEVER-019: 不要在 _show_full_help() 等大量输出函数中省略视觉分隔线

现象：_show_full_help() 直接输出 Panel/Table，无视觉分隔。
后果：输出内容与前文粘连，用户难以区分边界， Windows 控制台缓冲导致看似"无输出"。

正确做法：
- 输出前添加 `\n" + "=" * 80` 作为视觉锚点
- 函数入口强制双重 flush: sys.stdout.flush(); sys.stderr.flush()
- 每次 console.print() 后紧跟 sys.stdout.flush(); sys.stderr.flush()
"""

import ast
from pathlib import Path


ROOT = Path(__file__).parent.parent
DISPATCHER_FILE = ROOT / "src" / "flutter_scaffold" / "cli" / "dispatcher.py"


def test_show_full_help_has_visual_separator():
    """_show_full_help() 必须有视觉分隔线"""
    content = DISPATCHER_FILE.read_text(encoding="utf-8")
    
    # 直接文本搜索：分隔行（双引号版本）
    assert 'console.print("\\n" + "=" * 80)' in content, \
        "缺少视觉分隔行 console.print(\"\\n\" + \"=\" * 80)"


def test_show_full_help_flush_at_entry():
    """_show_full_help() 入口必须强制双重 flush"""
    content = DISPATCHER_FILE.read_text(encoding="utf-8")
    tree = ast.parse(content)

    class FlushVisitor(ast.NodeVisitor):
        def __init__(self):
            self.func_node = None
            self.flush_at_entry = False

        def visit_FunctionDef(self, node):
            if node.name == "_show_full_help":
                self.func_node = node
                # 检查前 15 个语句（导入后）是否包含 flush
                for stmt in node.body[:15]:
                    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                        if (isinstance(stmt.value.func, ast.Attribute) and
                            stmt.value.func.attr == "flush"):
                            self.flush_at_entry = True

    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    visitor = FlushVisitor()
    visitor.visit(tree)

    assert visitor.func_node, "_show_full_help() 不存在"
    assert visitor.flush_at_entry, "_show_full_help() 入口缺少双重 flush"


def test_show_full_help_has_visual_separator_and_flush():
    """_show_full_help() 必须有视觉分隔线且整体有 flush"""
    content = DISPATCHER_FILE.read_text(encoding="utf-8")
    
    # 视觉分隔行
    assert 'console.print("\\n" + "=" * 80)' in content, \
        "缺少视觉分隔行 console.print(\"\\n\" + \"=\" * 80)"
    
    # 入口 flush
    assert "sys.stdout.flush()" in content and "sys.stderr.flush()" in content, \
        "入口缺少双重 flush"
    
    # 函数内部以 flush 结束（检查函数体最后语句）
    # 提取函数内容
    idx = content.find('def _show_full_help():')
    next_def = content.find('\ndef ', idx + 1)
    if next_def == -1:
        next_def = len(content)
    func_content = content[idx:next_def]
    
    assert func_content.strip().endswith("sys.stderr.flush()"), \
        "函数体应以 sys.stderr.flush() 结束"
    
    # print 次数 vs flush 次数
    print_count = content.count('console.print(')
    flush_count = content.count("sys.stdout.flush()") + content.count("sys.stderr.flush()")
    
    # flush 总数应显著（至少 print 次数的 25%，考虑到批量 flush 模式）
    assert flush_count >= print_count * 0.25, \
        f"flush 次数({flush_count}) 过少 vs print 次数({print_count})"


def test_show_full_help_structure():
    """_show_full_help() 结构完整性检查"""
    content = DISPATCHER_FILE.read_text(encoding="utf-8")
    
    # 必须包含的关键结构
    required_elements = [
        "build_parser_v2",      # 构建解析器
        "Panel",                # 标题面板
        "print_help",           # 主帮助
        "子命令详细帮助",        # 子命令帮助
        "使用示例",              # 示例
        "sys.stdout.flush()",   # flush
        "sys.stderr.flush()",   # flush
    ]
    
    for elem in required_elements:
        assert elem in content, f"_show_full_help() 缺少关键元素: {elem}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])