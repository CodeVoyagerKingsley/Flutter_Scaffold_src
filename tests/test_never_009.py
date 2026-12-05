#!/usr/bin/env python3
"""test_never_009.py - NEVER-009 看门狗测试

NEVER-009: 不要在模板 `pubspec_deps.yaml` 中使用与 Dart SDK 不兼容的依赖版本

现象：`ffigen: ^16.0.0` 导致 `flutter pub get` 版本解析失败。
后果：非交互模式在依赖安装阶段中断。
正确做法：发布前在真实 Flutter 环境中跑一次 `flutter pub get` 验证。
"""

import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "base_mvvm"
PUBSPEC_DEPS_FILE = Path(__file__).parent.parent / "templates" / "base_mvvm" / "pubspec_deps.yaml"


def test_pubspec_deps_no_known_bad_versions():
    """pubspec_deps.yaml 不应包含已知不兼容的依赖版本"""
    if not PUBSPEC_DEPS_FILE.exists():
        import pytest

        pytest.skip("pubspec_deps.yaml 不存在")

    content = PUBSPEC_DEPS_FILE.read_text(encoding="utf-8")

    # 已知不兼容的版本模式
    bad_patterns = [
        (r"ffigen:\s*\^?16\.", "ffigen ^16.x 与 Dart SDK 不兼容"),
        (r"ffigen:\s*\^?1[0-5]\.", "ffigen ^1x.x 版本过旧"),
    ]

    for pattern, reason in bad_patterns:
        assert not re.search(
            pattern, content
        ), f"pubspec_deps.yaml 包含不兼容版本: {reason} (模式: {pattern})"


def test_pubspec_deps_uses_compatible_versions():
    """pubspec_deps.yaml 应使用兼容的依赖版本"""
    if not PUBSPEC_DEPS_FILE.exists():
        import pytest

        pytest.skip("pubspec_deps.yaml 不存在")

    content = PUBSPEC_DEPS_FILE.read_text(encoding="utf-8")

    # 应使用兼容版本（当前兼容版本为 ^23.0.0 或更高）
    assert "ffigen:" in content, "pubspec_deps.yaml 应包含 ffigen 依赖"

    # 检查版本格式合理
    ffigen_match = re.search(r"ffigen:\s*([\^\~\d\.\*]+)", content)
    assert ffigen_match, "ffigen 版本格式不正确"

    version = ffigen_match.group(1)
    # 版本不应是已知坏版本
    assert not version.startswith("16."), f"ffigen 版本 {version} 不兼容"
    assert not version.startswith("15."), f"ffigen 版本 {version} 不兼容"


def test_template_pubspec_deps_valid_yaml():
    """pubspec_deps.yaml 应为有效 YAML"""
    if not PUBSPEC_DEPS_FILE.exists():
        import pytest

        pytest.skip("pubspec_deps.yaml 不存在")

    import yaml

    try:
        data = yaml.safe_load(PUBSPEC_DEPS_FILE.read_text(encoding="utf-8"))
        assert isinstance(data, dict), "pubspec_deps.yaml 应为字典"
        assert "dependencies" in data, "pubspec_deps.yaml 应包含 dependencies"
    except yaml.YAMLError as e:
        raise AssertionError(f"pubspec_deps.yaml YAML 解析失败: {e}") from e  # noqa: TRY003


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
