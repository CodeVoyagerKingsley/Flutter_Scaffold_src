#!/usr/bin/env python3
"""git 可执行位与 shebang 一致性守卫

Windows 不记录可执行位，本地检查不出模式漂移；推到 Linux CI 后 ruff
EXE001（有 shebang 不可执行）/ EXE002（可执行无 shebang）才炸（NEVER-049）。
本测试直接查 git 索引模式（跨平台一致），把这类漂移拦截在 commit 阶段。
"""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent


def tracked_py_modes():
    """返回 {路径: (mode, 是否有shebang)}，仅 .py 文件"""
    out = subprocess.run(
        ["git", "ls-files", "-s"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=True,
    ).stdout
    result = {}
    for entry in out.splitlines():
        parts = entry.split()
        if len(parts) < 4 or not parts[3].endswith(".py"):
            continue
        path = parts[3]
        fp = ROOT / path
        if not fp.is_file():
            continue
        shebang = fp.open("rb").read(2) == b"#!"
        result[path] = (parts[0], shebang)
    return result


def test_exec_bit_matches_shebang():
    """有 shebang 的跟踪 .py 必须 mode 100755；无 shebang 必须 100644"""
    violations = []
    for path, (mode, shebang) in tracked_py_modes().items():
        is_exec = mode == "100755"
        if shebang and not is_exec:
            violations.append(
                f"{path}: 有 shebang 但 mode={mode}（应为 100755）→ git update-index --chmod=+x {path}"
            )
        if not shebang and is_exec:
            violations.append(
                f"{path}: 无 shebang 但 mode={mode}（应为 100644）→ git update-index --chmod=-x {path}"
            )
    assert not violations, "可执行位与 shebang 不一致（NEVER-049）:\n" + "\n".join(
        f"  {v}" for v in violations
    )
