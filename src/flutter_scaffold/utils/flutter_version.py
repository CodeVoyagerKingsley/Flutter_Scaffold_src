#!/usr/bin/env python3
"""Flutter 版本动态解析与依赖版本自动推导
直接读取 Flutter SDK 内部配置，零维护成本
"""

import re
import subprocess
import shutil
import os
import sys
from pathlib import Path
from typing import Optional, Dict, Tuple, List
from dataclasses import dataclass


@dataclass
class FlutterVersion:
    """Flutter 版本信息"""

    major: int
    minor: int
    patch: int
    channel: str = "stable"

    def __ge__(self, other: "FlutterVersion") -> bool:
        return (self.major, self.minor, self.patch) >= (other.major, other.minor, other.patch)

    def __lt__(self, other: "FlutterVersion") -> bool:
        return (self.major, self.minor, self.patch) < (other.major, other.minor, other.patch)

    def __eq__(self, other: "FlutterVersion") -> bool:
        return (self.major, self.minor, self.patch) == (other.major, other.minor, other.patch)

    def to_tuple(self) -> tuple:
        return (self.major, self.minor, self.patch)


class FlutterVersionResolver:
    """Flutter 版本解析器，动态读取 Flutter SDK 内部配置"""

    def __init__(self):
        self._flutter_root: Optional[Path] = None
        self._version_cache: Optional[tuple] = None
        self._deps_cache: Optional[Dict[str, str]] = None

    def _find_flutter_bin(self) -> Optional[str]:
        """查找 flutter 可执行文件的完整路径（避免使用裸命令）"""
        # 1. 尝试从 PATH 中查找
        flutter_path = shutil.which("flutter")
        if flutter_path:
            return flutter_path

        # 2. 常见安装路径
        common_paths = [
            r"I:\FlutterProjects\flutter\bin\flutter.bat",
            r"C:\flutter\bin\flutter.bat",
            r"C:\flutter\bin\flutter",
            os.path.expanduser(r"~\flutter\bin\flutter.bat"),  # noqa: PTH111
            os.path.expanduser(r"~\flutter\bin\flutter"),  # noqa: PTH111
            os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Flutter\bin\flutter.bat"),  # noqa: PTH118
            os.path.join(os.environ.get("USERPROFILE", ""), r"flutter\bin\flutter.bat"),  # noqa: PTH118
        ]

        for path in common_paths:
            if os.path.exists(path):  # noqa: PTH110
                return path

        # 3. 从环境变量 PATH 查找
        for path_dir in os.environ.get("PATH", "").split(os.pathsep):
            for name in ("flutter.bat", "flutter"):
                flutter_path = os.path.join(path_dir, name)  # noqa: PTH118
                if os.path.exists(flutter_path):  # noqa: PTH110
                    return flutter_path

        return None

    def _get_flutter_bin(self) -> Optional[str]:
        """获取 flutter 可执行文件路径（缓存）"""
        if not hasattr(self, "_flutter_bin_cache"):
            self._flutter_bin_cache = self._find_flutter_bin()
        return self._flutter_bin_cache

    def _find_flutter_root(self) -> Optional[Path]:
        """查找 Flutter SDK 根目录"""
        # 1. 尝试从 flutter 命令推导 (Windows 下需要 shell=True 处理 .bat 文件)
        try:
            # Windows 下使用 shell=True 来正确执行 .bat 文件
            use_shell = sys.platform == "win32"
            flutter_bin = self._get_flutter_bin()
            if flutter_bin:
                result = subprocess.run(
                    [flutter_bin, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    encoding="utf-8",
                    errors="ignore",
                    shell=use_shell,
                    check=False,
                )
                if result.returncode == 0:
                    match = re.search(r"Flutter (\d+)\.(\d+)\.(\d+)", result.stdout)
                    if match:
                        flutter_bin_path = Path(flutter_bin).resolve()
                        # flutter/bin/flutter -> flutter_root/bin/flutter
                        return flutter_bin_path.parent.parent
        except Exception:  # noqa: S110
            pass

        # 2. 环境变量
        if flutter_root := os.environ.get("FLUTTER_ROOT"):
            path = Path(flutter_root)
            if path.exists():
                return path

        # 3. 常见安装路径
        common_paths = [
            Path.home() / "flutter",
            Path("/usr/local/flutter"),
            Path("/opt/flutter"),
            Path("C:/flutter"),
            Path("C:/tools/flutter"),
        ]
        for path in common_paths:
            if (path / "packages" / "flutter_localizations" / "pubspec.yaml").exists():
                return path

        return None

    def get_flutter_version(self) -> tuple[int, int, int]:
        """获取 Flutter 版本 (major, minor, patch)"""
        if self._version_cache:
            return self._version_cache

        if not self._flutter_root:
            self._flutter_root = self._find_flutter_root()

        if self._flutter_root:
            # 读取 version 文件
            version_file = self._flutter_root / "version"
            if version_file.exists():
                content = version_file.read_text(encoding="utf-8").strip()
                match = re.match(r"(\d+)\.(\d+)\.(\d+)", content)
                if match:
                    self._version_cache = tuple(map(int, match.groups()))
                    return self._version_cache

        # 兜底：从 flutter --version 解析
        flutter_bin = self._get_flutter_bin()
        if flutter_bin:
            try:
                # Windows 下使用 shell=True 来正确执行 .bat 文件
                use_shell = sys.platform == "win32"
                result = subprocess.run(
                    [flutter_bin, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    encoding="utf-8",
                    errors="ignore",
                    shell=use_shell,
                    check=False,
                )
                if result.returncode == 0:
                    match = re.search(r"Flutter (\d+)\.(\d+)\.(\d+)", result.stdout)
                    if match:
                        self._version_cache = tuple(map(int, match.groups()))
                        return self._version_cache
            except Exception:  # noqa: S110
                pass

        return (3, 19, 0)  # 兜底默认版本

    def _read_pubspec_deps(self, pubspec_path: Path) -> Dict[str, str]:
        """读取 pubspec.yaml 中的依赖版本"""
        deps = {}
        if not pubspec_path.exists():
            return {}
        try:
            content = pubspec_path.read_text(encoding="utf-8")
            # 匹配 dependencies 下的版本
            # 格式: name: ^version 或 name: ^version
            pattern = re.compile(r"^\s+(\w+):\s*[\^~]?([\d.]+)", re.MULTILINE)
            for match in pattern.finditer(content):
                name = match.group(1)
                version = match.group(2)
                deps[name] = f"^{version}"
        except Exception:  # noqa: S110
            pass
        return deps

    def get_dependency_versions(self) -> Dict[str, str]:
        """获取当前 Flutter 环境对应的依赖版本映射"""
        if self._deps_cache is not None:
            return self._deps_cache

        deps = {}
        flutter_root = self._find_flutter_root()

        if flutter_root:
            # 1. 读取 flutter_localizations 的 pubspec.yaml (权威来源)
            l10n_pubspec = flutter_root / "packages" / "flutter_localizations" / "pubspec.yaml"
            if l10n_pubspec.exists():
                deps.update(self._read_pubspec_deps(l10n_pubspec))

            # 2. 读取 flutter_test
            test_pubspec = flutter_root / "packages" / "flutter_test" / "pubspec.yaml"
            if test_pubspec.exists():
                deps.update(self._read_pubspec_deps(test_pubspec))

            # 3. 读取 flutter_svg 等常用包
            for pkg_name in ["flutter_svg", "provider", "dio", "go_router", "get_it"]:
                pkg_pubspec = flutter_root / "packages" / pkg_name / "pubspec.yaml"
                if pkg_pubspec.exists():
                    deps.update(self._read_pubspec_deps(pkg_pubspec))

        # 兜底默认版本
        defaults = {
            "intl": "^0.18.0",
            "flutter_svg": "^2.0.7",
            "provider": "^6.0.0",
            "dio": "^5.0.0",
            "go_router": "^10.0.0",
            "get_it": "^7.0.0",
            "flutter_animate": "^4.0.0",
            "animated_text_kit": "^4.0.0",
        }

        self._deps_cache = {**defaults, **deps}
        return self._deps_cache

    def get_flutter_version_obj(self):
        major, minor, patch = self.get_flutter_version()
        return (major, minor, 0)  # 返回元组兼容旧代码


# 单例
_resolver_instance: Optional["FlutterVersionResolver"] = None


def get_resolver() -> "FlutterVersionResolver":
    global _resolver_instance  # noqa: PLW0603 -- 模块级单例的惯用写法
    if _resolver_instance is None:
        _resolver_instance = FlutterVersionResolver()
    return _resolver_instance


def get_flutter_dependency_versions() -> Dict[str, str]:
    """获取当前 Flutter 环境对应的依赖版本映射"""
    return get_resolver().get_dependency_versions()


def get_flutter_version() -> tuple[int, int, int]:
    return get_resolver().get_flutter_version()


def get_flutter_version_obj():
    return get_resolver().get_flutter_version_obj()


if __name__ == "__main__":
    # 简单测试
    resolver = FlutterVersionResolver()
    print("Flutter 版本:", resolver.get_flutter_version())
    print("依赖版本:", get_flutter_dependency_versions())
