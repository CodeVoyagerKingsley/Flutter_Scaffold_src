#!/usr/bin/env python3
"""utils/flutter_version.py 覆盖率提升测试 - 目标 60%+

覆盖：FlutterVersion 比较、_find_flutter_bin 三层查找、_find_flutter_root
（--version 解析/FLUTTER_ROOT env/常见路径）、get_flutter_version（version
文件/--version 兜底/缓存）、get_dependency_versions（pubspec 解析/默认值/缓存）、
单例与包装函数。全程 mock，绝不触发真实 flutter。
"""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.utils.flutter_version import (
    FlutterVersion,
    FlutterVersionResolver,
    get_flutter_dependency_versions,
    get_flutter_version,
    get_resolver,
)
from flutter_scaffold.utils.subprocess import _compare_versions


class TestFlutterVersionDataclass:
    def test_comparisons(self):
        v324 = FlutterVersion(3, 24, 0)
        v3105 = FlutterVersion(3, 10, 5)
        assert v324 >= v3105
        assert v3105 < v324
        assert v324 == FlutterVersion(3, 24, 0)
        assert v324.to_tuple() == (3, 24, 0)


class TestCompareVersions:
    def test_ordering(self):
        assert _compare_versions("3.24.0", "3.10.0") == 1
        assert _compare_versions("3.10.0", "3.24.0") == -1
        assert _compare_versions("3.13.3", "3.13.3") == 0

    def test_length_differences(self):
        assert _compare_versions("3.13", "3.13.0") == 0
        assert _compare_versions("3.13", "3.13.1") == -1


class TestFindFlutterBin:
    def test_which_found(self):
        r = FlutterVersionResolver()
        with patch("shutil.which", return_value="C:/flutter/bin/flutter.bat"):
            assert r._find_flutter_bin() == "C:/flutter/bin/flutter.bat"

    def test_common_paths(self):
        r = FlutterVersionResolver()
        with patch("shutil.which", return_value=None), patch(
            "os.path.exists", side_effect=lambda p: "I:" in str(p)
        ):
            result = r._find_flutter_bin()
        assert result is not None
        assert "I:" in str(result)

    def test_path_env_loop(self):
        r = FlutterVersionResolver()
        with patch("shutil.which", return_value=None), patch(
            "os.path.exists", side_effect=lambda p: "sdk" in str(p).lower()
        ), patch.dict("os.environ", {"PATH": "/sdk/bin" + __import__("os").pathsep + "/other"}):
            result = r._find_flutter_bin()
        assert result is not None
        assert "sdk" in str(result).lower()

    def test_nothing_found(self):
        r = FlutterVersionResolver()
        with patch("shutil.which", return_value=None), patch(
            "os.path.exists", return_value=False
        ), patch.dict("os.environ", {"PATH": ""}):
            assert r._find_flutter_bin() is None


class TestFindFlutterRoot:
    def _make_root(self, tmp_path: Path) -> Path:
        root = tmp_path / "flutter-sdk"
        (root / "bin").mkdir(parents=True)
        (root / "packages" / "flutter_localizations").mkdir(parents=True)
        return root

    def test_via_version_command(self, tmp_path):
        r = FlutterVersionResolver()
        fake_bin = str(tmp_path / "flutter-sdk" / "bin" / "flutter.bat")
        fake = subprocess.CompletedProcess(
            ["flutter", "--version"], 0, "Flutter 3.24.0 • channel stable", ""
        )
        with patch.object(r, "_get_flutter_bin", return_value=fake_bin), patch(
            "flutter_scaffold.utils.flutter_version.subprocess.run", return_value=fake
        ):
            root = r._find_flutter_root()
        assert root is not None
        assert root.name == "flutter-sdk"

    def test_via_flutter_root_env(self, tmp_path):
        r = FlutterVersionResolver()
        fake_root = self._make_root(tmp_path)
        with patch.object(r, "_get_flutter_bin", return_value=None), patch.dict(
            "os.environ", {"FLUTTER_ROOT": str(fake_root)}
        ):
            assert r._find_flutter_root() == fake_root

    def test_via_common_paths(self, tmp_path):
        r = FlutterVersionResolver()
        fake_root = tmp_path / "flutter"
        (fake_root / "packages" / "flutter_localizations").mkdir(parents=True)
        (fake_root / "packages" / "flutter_localizations" / "pubspec.yaml").write_text(
            "name: flutter_localizations\n", encoding="utf-8"
        )
        with patch.object(r, "_get_flutter_bin", return_value=None), patch.dict(
            "os.environ", {}, clear=True
        ), patch.object(Path, "home", return_value=tmp_path):
            assert r._find_flutter_root() == fake_root


class TestGetFlutterVersion:
    def test_version_file(self, tmp_path):
        r = FlutterVersionResolver()
        root = tmp_path / "flutter-sdk"
        (root / "bin").mkdir(parents=True)
        (root / "version").write_text("3.24.0\n", encoding="utf-8")
        r._flutter_root = root
        assert r.get_flutter_version() == (3, 24, 0)
        assert r._version_cache == (3, 24, 0)

    def test_fallback_command_parse(self, tmp_path):
        r = FlutterVersionResolver()
        root = tmp_path / "flutter-sdk"
        (root / "bin").mkdir(parents=True)
        r._flutter_root = root  # version 文件不存在 → 兜底 --version 解析
        fake_bin = str(root / "bin" / "flutter.bat")
        fake = subprocess.CompletedProcess(
            ["flutter", "--version"], 0, "Flutter 3.13.3 • channel stable", ""
        )
        with patch.object(r, "_get_flutter_bin", return_value=fake_bin), patch(
            "flutter_scaffold.utils.flutter_version.subprocess.run", return_value=fake
        ):
            assert r.get_flutter_version() == (3, 13, 3)

    def test_fallback_default_version(self, tmp_path):
        r = FlutterVersionResolver()
        root = tmp_path / "flutter-sdk"
        (root / "bin").mkdir(parents=True)
        r._flutter_root = root
        with patch.object(r, "_get_flutter_bin", return_value=None):
            assert r.get_flutter_version() == (3, 19, 0)

    def test_cache_hit_skips_probe(self, tmp_path):
        r = FlutterVersionResolver()
        r._version_cache = (9, 9, 9)
        assert r.get_flutter_version() == (9, 9, 9)


class TestDependencyVersions:
    def _make_root(self, tmp_path):
        root = tmp_path / "flutter-sdk"
        l10n = root / "packages" / "flutter_localizations"
        l10n.mkdir(parents=True)
        # 缩进的依赖行（匹配 _read_pubspec_deps 的解析模式）
        (l10n / "pubspec.yaml").write_text(
            "dependencies:\n  flutter_localizations: 3.24.0\n", encoding="utf-8"
        )
        svg = root / "packages" / "flutter_svg"
        svg.mkdir(parents=True)
        (svg / "pubspec.yaml").write_text("dependencies:\n  flutter_svg: 2.0.7\n", encoding="utf-8")
        return root

    def test_reads_pubspec_deps_with_defaults(self, tmp_path):
        r = FlutterVersionResolver()
        root = self._make_root(tmp_path)
        with patch.object(r, "_find_flutter_root", return_value=root):
            deps = r.get_dependency_versions()
        assert deps["flutter_localizations"] == "^3.24.0"
        assert deps["flutter_svg"] == "^2.0.7"
        assert deps["provider"] == "^6.0.0"  # 默认值兜底

    def test_missing_root_defaults_only(self):
        r = FlutterVersionResolver()
        with patch.object(r, "_find_flutter_root", return_value=None):
            deps = r.get_dependency_versions()
        assert deps["provider"] == "^6.0.0"

    def test_cache_hit(self, tmp_path):
        r = FlutterVersionResolver()
        r._deps_cache = {"cached": "^1.0.0"}
        assert r.get_dependency_versions() == {"cached": "^1.0.0"}

    def test_read_pubspec_deps_missing_file(self):
        r = FlutterVersionResolver()
        assert r._read_pubspec_deps(Path(r"E:/no/such/pubspec.yaml")) == {}


class TestWrappersAndSingleton:
    def test_singleton(self):
        import flutter_scaffold.utils.flutter_version as fv

        with patch.object(fv, "_resolver_instance", None):
            assert fv.get_resolver() is fv.get_resolver()

    def test_wrappers_delegate(self):
        r = MagicMock()
        r.get_dependency_versions.return_value = {"provider": "^6"}
        r.get_flutter_version.return_value = (3, 24, 0)
        with patch("flutter_scaffold.utils.flutter_version.get_resolver", return_value=r):
            assert get_flutter_dependency_versions() == {"provider": "^6"}
            assert get_flutter_version() == (3, 24, 0)

    def test_get_flutter_version_obj_drops_patch(self):
        r = FlutterVersionResolver()
        r._version_cache = (3, 24, 7)
        assert r.get_flutter_version_obj() == (3, 24, 0)
