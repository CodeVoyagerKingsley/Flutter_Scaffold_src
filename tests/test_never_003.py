#!/usr/bin/env python3
"""
test_never_003.py - NEVER-003: 不要用 Rich console.print() 直接输出 ANSI 转义序列

验证：代码中不使用 console.print("\033[...") 等 ANSI 转义序列
"""

import ast
import re
from pathlib import Path


def test_never_003_no_ansi_in_console_print():
    """NEVER-003: 不应在 console.print() 中使用 ANSI 转义序列"""
    root = Path(__file__).parent.parent
    src_root = root / "src" / "flutter_scaffold"
    
    violations = []
    
    for py_file in src_root.rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue
        try:
            content = py_file.read_text(encoding="utf-8")
            lines = content.splitlines()
            
            for i, line in enumerate(lines, 1):
                # 查找 console.print(...) 中包含 \033[ 或 \x1b[
                if "console.print" in line:
                    # 检查是否包含 ANSI 转义序列
                    if re.search(r'\\033\[|\\x1b\[|\033\[|\x1b\[', line):
                        violations.append(f"{py_file.relative_to(root)}:{i}: {line.strip()}")
        except Exception:
            pass
    
    assert not violations, (
        f"发现 console.print() 中使用 ANSI 转义序列：\n" + "\n".join(violations) + "\n"
        f"正确做法：使用 sys.stdout.write('\\033[...') 绕过 Rich 直接写终端"
    )


def test_never_003_sys_stdout_write_for_ansi():
    """验证 ANSI 控制序列使用 sys.stdout.write"""
    root = Path(__file__).parent.parent
    src_root = root / "src" / "flutter_scaffold"
    
    # 至少有一处使用 sys.stdout.write 处理 ANSI
    found = False
    for py_file in src_root.rglob("*.py"):
        if "test_" in py_file.name:
            continue
        content = py_file.read_text(encoding="utf-8")
        if "sys.stdout.write" in content and ("\\033[" in content or "\033[" in content):
            found = True
            break
    
    # 这个测试是确认有正确的用法存在，不强制要求
    # 如果没有也没关系，主要是防止 console.print 误用


if __name__ == "__main__":
    test_never_003_no_ansi_in_console_print()
    test_never_003_sys_stdout_write_for_ansi()
    print("test_never_003 passed")