#!/usr/bin/env python3
"""CRLF 自动纠正脚本

扫描 git 跟踪的文本文件，把 CRLF 归一为 LF（与 .gitattributes `* text=auto eol=lf` 一致）。
配合 mixed-line-ending 钩子的 auto-heal 流程使用：钩子报 Failed（修复了文件）→
重跑本脚本兜底 → 复检通过即视为 Passed。

用法：
    python scripts/fix_crlf.py          # 扫描并修复，打印清单
"""

import subprocess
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

from pathlib import Path

ROOT = Path(__file__).parent.parent

TEXT_EXTS = {".py", ".md", ".yaml", ".yml", ".toml", ".json", ".txt", ".cfg", ".ini", ".sh"}


def tracked_text_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    ).stdout
    return [
        f.strip()
        for f in out.splitlines()
        if f.strip() and Path(f.strip()).suffix.lower() in TEXT_EXTS
    ]


def main() -> int:
    fixed: list[tuple[str, int]] = []
    for f in tracked_text_files():
        path = ROOT / f
        if not path.is_file():
            continue
        data = path.read_bytes()
        n = data.count(b"\r\n")
        if n:
            path.write_bytes(data.replace(b"\r\n", b"\n"))
            fixed.append((f, n))

    for f, n in fixed:
        print(f"  CRLF->LF  {f} ({n} lines)")
    print(f"fix_crlf: {len(fixed)} file(s) fixed, {sum(n for _, n in fixed)} lines normalized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
