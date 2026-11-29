#!/usr/bin/env python3
"""
版本一致性检查脚本

检查项目中所有版本号是否一致：
- pyproject.toml
- src/flutter_scaffold/__init__.py
- src/flutter_scaffold/core/constants.py
- src/flutter_scaffold/main.py
- setup.py
- README.md / README.en.md
"""

import re
import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent


def extract_version(file_path: Path, pattern: str) -> str | None:
    """从文件中提取版本号"""
    try:
        content = file_path.read_text(encoding="utf-8")
        match = re.search(pattern, content)
        return match.group(1) if match else None
    except Exception as e:
        print(f"[WARN] 读取 {file_path} 失败: {e}")
        return None


def main():
    print("[INFO] Starting version consistency check...")

    # 定义要检查的文件和版本提取模式
    checks = [
        {
            "file": ROOT / "pyproject.toml",
            "pattern": r'version\s*=\s*"([^"]+)"',
            "name": "pyproject.toml",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "__init__.py",
            "pattern": r'__version__\s*=\s*"([^"]+)"',
            "name": "src/flutter_scaffold/__init__.py",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "core" / "constants.py",
            "pattern": r'__version__\s*=\s*"([^"]+)"',
            "name": "src/flutter_scaffold/core/constants.py",
        },
        {
            "file": ROOT / "src" / "flutter_scaffold" / "main.py",
            "pattern": r'版本:\s*([\d\.]+)',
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
        version = extract_version(check["file"], check["pattern"])
        if version:
            versions[check["name"]] = version
            print(f"  OK {check['name']}: {version}")
        else:
            errors.append(f"{check['name']}: version not found")
            print(f"  FAIL {check['name']}: version not found")

    # 检查一致性
    if versions:
        unique_versions = set(versions.values())
        if len(unique_versions) > 1:
            errors.append("Version mismatch:")
            for name, ver in versions.items():
                errors.append(f"  {name}: {ver}")
        else:
            print(f"\nOK All versions consistent: {list(unique_versions)[0]}")

    if errors:
        print("\nFAIL Version check failed:")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)
    else:
        print("\nOK Version consistency check passed")
        sys.exit(0)


if __name__ == "__main__":
    main()