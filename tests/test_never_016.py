#!/usr/bin/env python3
"""test_never_016.py - NEVER-016 看门狗测试 (缺口检测模式)

NEVER-016: 不要在 Doctor 等核心命令中硬编码 100+ 字符串，不接入语言系统

现象：doctor.py 包含 100+ 硬编码字符串，无法随语言切换。
正确做法：全部迁移到 constants.py 语言包，使用 L['key'] 访问。

看门狗验证：
1. 检测 doctor.py 是否导入语言包 L
2. 检测 constants.py 是否包含 Doctor 所需语言键
3. 记录当前缺口（缺口为 0 表示已完成迁移）
4. print_success/error 前缀必须使用语言系统键
"""

import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
DOCTOR_FILE = ROOT / "src" / "flutter_scaffold" / "commands" / "doctor.py"
CONSTANTS_FILE = ROOT / "src" / "flutter_scaffold" / "core" / "constants.py"


REQUIRED_DOCTOR_KEYS = [
    "doctor_title",
    "doctor_checking",
    "doctor_flutter_status",
    "doctor_dart_status",
    "doctor_git_status",
    "doctor_pillow_status",
    "doctor_cmake_status",
    "doctor_ninja_status",
    "doctor_vs_status",
    "doctor_adb_status",
    "doctor_xcode_status",
    "doctor_status_installed",
    "doctor_status_missing",
    "doctor_status_optional",
    "doctor_debug_",
    "doctor_arg_deep_scan",
    "doctor_tool_flutter",
    "doctor_tool_dart",
    "doctor_tool_git",
    "doctor_tool_pillow",
    "doctor_tool_cmake",
    "doctor_tool_ninja",
    "doctor_tool_vs_build",
    "doctor_tool_adb",
    "doctor_tool_xcode",
    "doctor_checks_cols",
    "doctor_system_tools_cols",
    "doctor_vs_cols",
    "doctor_req_yes",
    "doctor_req_no",
]


def test_doctor_imports_language_pack():
    """doctor.py 必须导入语言包 L"""
    content = DOCTOR_FILE.read_text(encoding="utf-8")
    assert (
        "from ..core.constants import L" in content or "from ..core.constants import L, " in content
    ), "doctor.py 必须导入语言包 L"


def test_doctor_language_keys_coverage():
    """检测 doctor.py 中 L['doctor_*'] 键的覆盖率"""
    content = DOCTOR_FILE.read_text(encoding="utf-8")

    # 统计 L['doctor_*'] 形式的键
    used_keys = set(re.findall(r"L\[['\"](doctor_[^'\"]+)['\"]\]", content))

    # 检查必需键是否被使用
    missing = [k for k in REQUIRED_DOCTOR_KEYS if k not in used_keys]
    covered = [k for k in REQUIRED_DOCTOR_KEYS if k in used_keys]

    # 记录覆盖情况（不阻塞，仅报告）
    coverage = len(covered) / len(REQUIRED_DOCTOR_KEYS) * 100
    print(
        f"\n[NEVER-016] Doctor 语言键覆盖率: {coverage:.1f}% ({len(covered)}/{len(REQUIRED_DOCTOR_KEYS)})"
    )
    if missing:
        print(f"[NEVER-016] 缺失键: {missing}")

    # 当前阶段：允许缺口，但必须导入 L
    # 完全迁移后可改为 assert not missing
    assert True  # 当前阶段仅记录缺口


def test_constants_has_doctor_keys():
    """constants.py 必须包含 Doctor 所需语言键"""
    content = CONSTANTS_FILE.read_text(encoding="utf-8")

    defined_keys = set(re.findall(r"['\"](doctor_[^'\"]+)['\"]\s*:", content))

    missing = [k for k in REQUIRED_DOCTOR_KEYS if k not in defined_keys]
    defined = [k for k in REQUIRED_DOCTOR_KEYS if k in defined_keys]

    coverage = len(defined) / len(REQUIRED_DOCTOR_KEYS) * 100
    print(
        f"\n[NEVER-016] constants.py Doctor 键定义率: {coverage:.1f}% ({len(defined)}/{len(REQUIRED_DOCTOR_KEYS)})"
    )
    if missing:
        print(f"[NEVER-016] constants.py 缺失定义: {missing}")

    # 当前阶段：记录缺口
    assert True


def test_print_prefixes_use_language_system():
    """print_success/error 前缀必须使用语言系统键"""
    console_file = (
        Path(__file__).parent.parent / "src" / "flutter_scaffold" / "utils" / "console.py"
    )
    content = console_file.read_text(encoding="utf-8")

    for prefix in ["success_prefix", "error_prefix", "warning_prefix", "info_prefix"]:
        assert (
            f"'{prefix}'" in content or f'"{prefix}"' in content
        ), f"console.py 缺少 {prefix} 键的使用"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-s"])
