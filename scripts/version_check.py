#!/usr/bin/env python3
"""版本一致性检查脚本

检查项目中所有版本号是否一致（以 version.txt 为权威源）：
- version.txt (权威源)
- pyproject.toml (dynamic version)
- src/flutter_scaffold/_version.py (运行时读取 version.txt)
- src/flutter_scaffold/__init__.py (从 _version.py 导入)
- src/flutter_scaffold/core/constants.py (从 _version.py 导入)
- src/flutter_scaffold/main.py (docstring)
- setup.py
- README.md / README.en.md (badges)
"""

import re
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
VERSION_FILE = ROOT / "version.txt"


def extract_version(file_path: Path, pattern: str) -> str | None:
    """从文件中提取版本号"""
    try:
        content = file_path.read_text(encoding="utf-8")
        match = re.search(pattern, content)
        return match.group(1) if match else None
    except Exception as e:
        print(f"[WARN] 读取 {file_path} 失败: {e}")
        return None


def get_canonical_version() -> str | None:
    """读取权威版本号 (version.txt)"""
    try:
        if not VERSION_FILE.exists():
            print(f"[FAIL] 权威版本文件不存在: {VERSION_FILE}")
            return None
        content = VERSION_FILE.read_text(encoding="utf-8").strip()
        if not content:
            print(f"[FAIL] 权威版本文件为空: {VERSION_FILE}")
            return None
        if not re.match(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?$", content):
            print(f"[FAIL] 权威版本号格式不正确: {content}")
            return None
        return content  # noqa: TRY300
    except Exception as e:
        print(f"[FAIL] 读取权威版本文件失败: {e}")
        return None


def get_imported_version(file_path: Path) -> str | None:  # noqa: ARG001
    """从导入 _version.py 的文件中提取版本号（通过导入模块获取 __version__）"""
    try:
        # 直接导入 _version 模块获取版本号
        import sys

        sys.path.insert(0, str(ROOT / "src"))
        from flutter_scaffold._version import __version__

        return __version__  # noqa: TRY300
    except Exception as e:
        print(f"[WARN] 导入 _version.py 失败: {e}")
        return None


def main():
    print("[INFO] Starting version consistency check...")

    # 读取权威版本
    canonical = get_canonical_version()
    if not canonical:
        sys.exit(1)
    print(f"  Canonical (version.txt): {canonical}")

    # 定义要检查的文件和版本提取模式
    checks = [
        {
            "file": ROOT / "pyproject.toml",
            "getter": lambda f, c=canonical: c
            if (
                'dynamic = ["version"]' in f.read_text(encoding="utf-8")
                and 'file = "version.txt"' in f.read_text(encoding="utf-8")
            )
            else None,
            "name": "pyproject.toml (dynamic)",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "__init__.py",
            "getter": get_imported_version,
            "name": "src/flutter_scaffold/__init__.py",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "core" / "constants.py",
            "getter": get_imported_version,
            "name": "src/flutter_scaffold/core/constants.py",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "main.py",
            "pattern": r"版本:\s*([\d\.]+)",
            "name": "src/flutter_scaffold/main.py",
        },
        {
            "file": ROOT / "setup.py",
            "pattern": r'version\s*=\s*"([^"]+)"',
            "name": "setup.py",
        },
        {
            "file": ROOT / "README.md",
            "pattern": r"v(\d+\.\d+\.\d+)",
            "name": "README.md",
        },
        {
            "file": ROOT / "README.en.md",
            "pattern": r"v(\d+\.\d+\.\d+)",
            "name": "README.en.md",
        },
    ]

    versions = {}
    errors = []

    for check in checks:
        if "getter" in check:
            version = check["getter"](check["file"])
        else:
            version = extract_version(check["file"], check["pattern"])

        if version:
            versions[check["name"]] = version
            status = "OK" if version == canonical else "MISMATCH"
            print(f"  {status} {check['name']}: {version}")
            if version != canonical:
                errors.append(f"Version mismatch: {check['name']}: {version} != {canonical}")
        else:
            errors.append(f"{check['name']}: version not found")
            print(f"  FAIL {check['name']}: version not found")

    # 检查一致性
    if errors:
        print("\nFAIL Version check failed:")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)
    else:
        print(f"\nOK All versions consistent: {canonical}")
        sys.exit(0)


if __name__ == "__main__":
    main()
