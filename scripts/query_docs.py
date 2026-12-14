#!/usr/bin/env python3
"""API 索引查询工具：python -m flutter_scaffold.docs <查询路径>
示例：
  python -m flutter_scaffold.docs flutter_scaffold.cli.dispatcher._show_full_help
  python -m flutter_scaffold.docs flutter_scaffold.commands.doctor.DoctorCommand.execute
  python -m flutter_scaffold.docs flutter_scaffold.utils.console.print_banner
"""

import json
import sys

# Windows: 进程级强制 UTF-8 控制台代码页，子进程自动继承
if sys.platform == "win32":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # 输出代码页
        kernel32.SetConsoleCP(65001)  # 输入代码页
    except Exception:  # noqa: S110
        pass  # 失败不影响主流程

# 强制当前进程 stdout/stderr 用 UTF-8（修复被管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass

import pathlib

INDEX_FILE = pathlib.Path(__file__).parent.parent / "spec" / "docs" / "api_index.json"


def main() -> int:  # noqa: PLR0911
    if len(sys.argv) < 2:  # noqa: PLR2004
        print("用法: python -m flutter_scaffold.docs <module>.<symbol> [sub_symbol]")
        print("示例:")
        print("  python -m flutter_scaffold.docs flutter_scaffold.cli.dispatcher._show_full_help")
        print(
            "  python -m flutter_scaffold.docs flutter_scaffold.commands.doctor.DoctorCommand.execute"
        )
        print("  python -m flutter_scaffold.docs flutter_scaffold.utils.console.print_banner")
        print(
            "  python -m flutter_scaffold.docs flutter_scaffold.utils.console  # 列出模块所有符号"
        )
        return 1

    if not INDEX_FILE.exists():
        print(f"[错误] 索引文件不存在: {INDEX_FILE}", file=sys.stderr)
        print("请先运行: python scripts/gen_api_docs.py", file=sys.stderr)
        return 1

    data = json.load(open(INDEX_FILE, encoding="utf-8"))  # noqa: PTH123,SIM115

    query = sys.argv[1]
    sub_symbol = sys.argv[2] if len(sys.argv) > 2 else None  # noqa: PLR2004

    # 1. 精确匹配 module key -> 列出该模块所有符号
    if query in data:
        sys.stdout.reconfigure(encoding="utf-8")
        print(
            json.dumps(
                {k: v.get("type", "object") for k, v in data[query].items()},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    # 2. 尝试最长匹配 module key + "." + symbol
    module_name = None
    symbol = None
    for key in sorted(data.keys(), key=len, reverse=True):
        if query.startswith(key + "."):
            module_name = key
            symbol = query[len(key) + 1 :]
            break

    if module_name is None:
        print(f"[错误] 无法解析模块: {query}", file=sys.stderr)
        print(f"可用模块: {', '.join(sorted(data.keys()))}", file=sys.stderr)
        return 1

    if module_name not in data:
        print(f"[错误] 模块未找到: {module_name}", file=sys.stderr)
        print(f"可用模块: {', '.join(sorted(data.keys()))}", file=sys.stderr)
        return 1

    module = data[module_name]

    if symbol not in module:
        print(f"[错误] 符号未找到: {symbol} 在模块 {module_name}", file=sys.stderr)
        print(f"可用符号: {', '.join(sorted(module.keys()))}", file=sys.stderr)
        return 1

    entry = module[symbol]

    # 如果是类且指定了子符号，查方法
    if entry.get("type") == "class" and sub_symbol:
        if "methods" in entry and sub_symbol in entry["methods"]:
            entry = entry["methods"][sub_symbol]
        else:
            print(f"[错误] 方法未找到: {sub_symbol} 在类 {symbol}", file=sys.stderr)
            if "methods" in entry:
                print(f"可用方法: {', '.join(sorted(entry['methods'].keys()))}", file=sys.stderr)
            return 1

    # 输出结果（强制 UTF-8）
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
