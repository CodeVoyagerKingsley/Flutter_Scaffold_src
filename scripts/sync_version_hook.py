#!/usr/bin/env python3
"""pre-commit 钩子：检测 version.txt 变更，自动同步版本号到所有被动文件

逻辑：
1. 检查 version.txt 是否在暂存区修改
2. 若是，运行 sync_version.py 同步所有文件（工作区）
3. 同步后若有文件被修改，退出码 1 提示用户重新 git add && git commit
4. 若 version.txt 未变更，静默通过（退出码 0）

标准 pre-commit 模式：hook 修复文件但不自动暂存，用户手动 git add . && git commit。
第二次提交时文件已同步，hook 通过，后续 hook 正常跑。
"""

import subprocess
import sys
from pathlib import Path


def get_staged_files() -> list[str]:
    """获取暂存区修改的文件列表"""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [f.strip() for f in result.stdout.splitlines() if f.strip()]


def main() -> int:
    ROOT = Path(__file__).parent.parent
    VERSION_FILE = ROOT / "version.txt"

    staged = get_staged_files()

    # 检查 version.txt 是否在暂存区修改
    if "version.txt" not in staged:
        return 0  # 无变更，静默通过

    print("[sync_version] 检测到 version.txt 变更，自动同步版本号...")

    # 读取新版本号
    try:
        new_version = VERSION_FILE.read_text(encoding="utf-8").strip()
        print(f"[sync_version] 新版本: {new_version}")
    except Exception as e:
        print(f"[FAIL] 读取 version.txt 失败: {e}")
        return 1

    # 运行同步脚本
    sync_script = ROOT / "scripts" / "sync_version.py"
    result = subprocess.run(
        [sys.executable, str(sync_script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        print(f"[FAIL] sync_version.py 执行失败:\n{result.stderr}")
        return 1

    print(result.stdout)

    # 检查同步后是否有文件被修改（工作区脏）
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    if result.stdout.strip():
        print("\n[sync_version] 已同步以下文件，请重新暂存并提交：")
        for line in result.stdout.strip().splitlines():
            print(f"  {line}")
        print("\n请执行：")
        print("  git add .")
        print("  git commit")
        print("\n(第二次提交将通过所有检查)")
        return 1  # 非零退出，pre-commit 中止提交

    print("[sync_version] 无需同步，所有文件已一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
