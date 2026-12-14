#!/usr/bin/env python3
"""版本号同步脚本：从 version.txt 读取版本号，同步到所有被动文件

用法:
    python scripts/sync_version.py           # 同步版本号
    python scripts/sync_version.py --check   # 仅检查一致性（CI 守门用，不一致退出码 1）
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Optional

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


ROOT = Path(__file__).parent.parent
VERSION_FILE = ROOT / "version.txt"  # 权威版本源


# 读取权威版本号
def get_version():
    """从 version.txt 读取版本号"""
    if not VERSION_FILE.exists():
        raise ValueError(f"版本文件不存在: {VERSION_FILE}")  # noqa: TRY003
    content = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"版本文件为空: {VERSION_FILE}")  # noqa: TRY003
    # 简单校验版本号格式
    if not re.match(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?$", content):
        raise ValueError(f"版本号格式不正确: {content}")  # noqa: TRY003
    return content


# 简单替换目标（README badges + pyproject.toml + setup.py + main.py + _version.py）
SIMPLE_TARGETS = [
    {
        "path": ROOT / "README.md",
        "pattern": r"(Flutter_Scaffold-v)[0-9]+\.[0-9]+\.[0-9]+",
        "repl": r"\g<1>{version}",
        "desc": "README.md badge",
    },
    {
        "path": ROOT / "README.en.md",
        "pattern": r"(Flutter_Scaffold-v)[0-9]+\.[0-9]+\.[0-9]+",
        "repl": r"\g<1>{version}",
        "desc": "README.en.md badge",
    },
    {
        "path": ROOT / "pyproject.toml",
        "pattern": r'(version\s*=\s*")[0-9]+\.[0-9]+\.[0-9]+(")',
        "repl": r"\g<1>{version}\g<2>",
        "desc": "pyproject.toml version",
    },
    {
        "path": ROOT / "setup.py",
        "pattern": r'(version\s*=\s*")[0-9]+\.[0-9]+\.[0-9]+(")',
        "repl": r"\g<1>{version}\g<2>",
        "desc": "setup.py version",
    },
    {
        "path": ROOT / "src" / "flutter_scaffold" / "main.py",
        "pattern": r"(版本:\s*)[0-9]+\.[0-9]+\.[0-9]+",
        "repl": r"\g<1>{version}",
        "desc": "main.py version docstring",
    },
    {
        "path": ROOT / "src" / "flutter_scaffold" / "_version.py",
        "pattern": r'(__version__\s*=\s*_VERSION_FILE\.read_text\(encoding="utf-8"\)\.strip\(\) if _VERSION_FILE\.exists\(\) else ")[0-9]+\.[0-9]+\.[0-9]+(-[a-zA-Z0-9]+)?(")',
        "repl": r"\g<1>{version}\g<2>",
        "desc": "_version.py fallback version",
    },
]


def sync_simple_targets(version: str, check_only: bool = False) -> bool:
    """同步简单替换目标"""
    all_ok = True
    for target in SIMPLE_TARGETS:
        path = target["path"]
        pattern = target["pattern"]
        repl = target["repl"].format(version=version)
        desc = target["desc"]

        content = path.read_text(encoding="utf-8")
        new_content = re.sub(pattern, repl, content)

        if new_content != content:
            if check_only:
                print(f"[FAIL] {desc} 需要更新: {path}")
                all_ok = False
            else:
                path.write_text(new_content, encoding="utf-8", newline="\n")
                print(f"[OK] 更新 {desc}: {path}")
        elif check_only:
            print(f"[OK] {desc} 已是最新: {path}")
    return all_ok


def sync_changelog(
    version: str, old_version: Optional[str] = None, check_only: bool = False
) -> bool:
    """同步 CHANGELOG.md（特殊处理）"""
    path = ROOT / "CHANGELOG.md"
    content = path.read_text(encoding="utf-8")
    new_content = content
    all_ok = True

    # 1. 版本升级记录：版本从 X.Y.Z 升级至 A.B.C
    if old_version is None:
        old_match = re.search(r"版本从\s+([0-9]+\.[0-9]+\.[0-9]+)\s+升级至", content)
        old_version = old_match.group(1) if old_match else "1.1.0"

    pattern = r"(版本从\s+)[0-9]+\.[0-9]+\.[0-9]+(\s+升级至\s+)[0-9]+\.[0-9]+\.[0-9]+"
    repl = rf"\g<1>{old_version}\g<2>{version}"
    new_content = re.sub(pattern, repl, new_content)

    # 2. 最新版本标题：## [Unreleased] 后面的 ## [X.Y.Z] - YYYY-MM-DD
    pattern = (
        r"(##\s+\[Unreleased\]\s*\n\s*##\s+\[)[0-9]+\.[0-9]+\.[0-9]+(\]\s+-\s+\d{4}-\d{2}-\d{2})"
    )
    repl = rf"\g<1>{version}\g<2>"
    new_content = re.sub(pattern, repl, new_content)

    # 3. Unreleased 链接：[Unreleased]: https://.../compare/vX.Y.Z...HEAD
    pattern = r"(\[Unreleased\]: https://github.com/[^/]+/[^/]+/compare/v)[0-9]+\.[0-9]+\.[0-9]+(\.\.\.HEAD)"
    repl = rf"\g<1>{version}\g<2>"
    new_content = re.sub(pattern, repl, new_content)

    # 4. 版本对比链接：[X.Y.Z]: https://.../compare/vA.B.C...vX.Y.Z (只改第一个，即最新版本)
    # 匹配格式：[1.2.0]: https://github.com/.../compare/v1.1.0...v1.2.0
    # 只替换第一次出现的（最新版本）
    def replace_first_version_link(content, version):
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if re.match(r"\[\d+\.\d+\.\d+\]: https://github.com/[^/]+/[^/]+/compare/v", line):
                # 找到第一个版本链接，替换它
                # 格式：[1.2.0]: https://.../compare/v1.1.0...v1.2.0
                # 替换为：[1.2.0]: https://.../compare/v{prev}...v{version}
                # 但我们不知道 prev_version，所以保持前半部分，只改后半部分
                new_line = re.sub(
                    r"(\[\d+\.\d+\.\d+\]: https://github.com/[^/]+/[^/]+/compare/v)[0-9]+\.[0-9]+\.[0-9]+(\.\.\.v)([0-9]+\.[0-9]+\.[0-9]+)",
                    rf"\g<1>{{prev}}\g<2>{version}",
                    line,
                )
                if new_line != line:
                    # 需要旧版本号，从当前行提取
                    prev_match = re.search(r"compare/v([0-9]+\.[0-9]+\.[0-9]+)\.\.\.v", line)
                    if prev_match:
                        prev_version = prev_match.group(1)
                        new_line = re.sub(
                            r"(\[\d+\.\d+\.\d+\]: https://github.com/[^/]+/[^/]+/compare/v)[0-9]+\.[0-9]+\.[0-9]+(\.\.\.v)([0-9]+\.[0-9]+\.[0-9]+)",
                            rf"\g<1>{prev_version}\g<2>{version}",
                            line,
                        )
                        lines[i] = new_line
                break
        return "\n".join(lines)

    new_content = replace_first_version_link(new_content, version)

    # 比较并处理
    if new_content != content:
        if check_only:
            print(f"[FAIL] CHANGELOG.md 需要更新")
            all_ok = False
        else:
            path.write_text(new_content, encoding="utf-8", newline="\n")
            print(f"[OK] 更新 CHANGELOG.md")
    elif check_only:
        print(f"[OK] CHANGELOG.md 已是最新")

    return all_ok


def check_pyproject_version(check_only: bool = False) -> bool:
    """检查 pyproject.toml 版本号"""
    pyproject = ROOT / "pyproject.toml"
    content = pyproject.read_text(encoding="utf-8")
    # 现在使用简单版本字符串，不再用 dynamic
    # 版本号由 sync_simple_targets 同步，这里只需验证格式正确
    if re.search(r'version\s*=\s*"[0-9]+\.[0-9]+\.[0-9]+"', content):
        if check_only:
            print(f"[OK] pyproject.toml 版本格式正确")
        return True
    if check_only:
        print(f"[FAIL] pyproject.toml 版本格式不正确")
    return False


def sync_version(version: str, old_version: Optional[str] = None, check_only: bool = False) -> bool:
    """同步版本号到所有目标文件

    Returns
    -------
        True if all files are consistent (or updated), False if any mismatch in check mode

    """
    all_ok = True
    all_ok &= sync_simple_targets(version, check_only)
    all_ok &= sync_changelog(version, old_version, check_only)
    all_ok &= check_pyproject_version(check_only)
    return all_ok


def main():
    parser = argparse.ArgumentParser(description="版本号同步脚本")
    parser.add_argument("--check", action="store_true", help="仅检查一致性，不修改文件")
    parser.add_argument("--old-version", help="旧版本号（用于 CHANGELOG 升级记录）")
    args = parser.parse_args()

    version = get_version()
    print(f"当前版本: {version}")

    ok = sync_version(version, args.old_version, check_only=args.check)

    if args.check:
        if ok:
            print("\n[OK] 所有版本号一致")
            return 0
        print("\n[FAIL] 存在版本号不一致，请运行: python scripts/sync_version.py")
        return 1
    print(f"\n[OK] 版本号同步完成: {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
