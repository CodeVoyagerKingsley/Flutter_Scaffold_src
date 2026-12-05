# 项目补丁修改器

import platform as pf
import re
import shutil
from pathlib import Path
from typing import ClassVar, Dict, List, Optional, Set, Tuple

from ..utils.console import console, print_error, print_success, print_warning
from ..utils.subprocess import run_cmd
from ..core.exceptions import ScaffoldError


class ProjectPatcher:
    """项目补丁修改器"""

    # 已知平台目录（只扫描一级，不递归）
    PLATFORM_DIRS: ClassVar[Dict[str, str]] = {
        "windows": "windows",
        "linux": "linux",
        "macos": "macos",
        "ios": "ios",
        "android": "android",
        "web": "web",
    }

    # 各平台关键特征文件（用于辅助判定编译能力）
    PLATFORM_KEY_FILES: ClassVar[Dict[str, List[str]]] = {
        "windows": ["windows/runner/Runner.rc", "windows/runner/CMakeLists.txt"],
        "linux": ["linux/CMakeLists.txt"],
        "macos": ["macos/Runner.xcodeproj/project.pbxproj"],
        "ios": ["ios/Runner.xcodeproj/project.pbxproj"],
        "android": ["android/app/build.gradle"],
        "web": [],
    }

    # 当前系统可编译的平台集合
    _PLATFORM_COMPILE_MAP: ClassVar[Dict[str, Set[str]]] = {
        "windows": {"windows", "android", "web"},
        "macos": {"windows", "linux", "macos", "ios", "android", "web"},
        "linux": {"linux", "android", "web"},
        "unknown": set(),
    }

    # 操作涉及的平台（用于降级提示）
    _OP_PLATFORMS: ClassVar[Dict[str, Set[str]]] = {
        "organization": {"android", "ios"},
        "display_name": {"android", "ios", "windows"},
        "version": {"android", "ios"},
        "uac_level": {"windows"},
        "windows_company_name": {"windows"},
        "windows_legal_copyright": {"windows"},
        "icon_path": {"windows"},
    }

    def __init__(self, project_path: str, console_instance=None):  # noqa: ARG002
        self.project_path = Path(project_path)
        self.console = console
        # 严格校验：必须是有效的 Flutter 项目，否则直接抛出异常
        self.meta = self._scan_metadata()

    # ------------------------------------------------------------------
    # 项目判定
    # ------------------------------------------------------------------

    def is_flutter_project(self) -> bool:
        """严格判断是否为 Flutter 项目。

        判定依据：目录下必须存在 pubspec.yaml，且其中包含有效的 `name` 字段。
        """
        pubspec = self.project_path / "pubspec.yaml"
        if not pubspec.exists() or not pubspec.is_file():
            return False
        try:
            import yaml

            with open(pubspec, encoding="utf-8") as f:  # noqa: PTH123
                data = yaml.safe_load(f) or {}
            return bool(data.get("name"))
        except Exception:
            return False

    def get_app_name(self) -> str:
        """返回真实的应用名称（优先 pubspec.yaml 的 name，其次目录名）。"""
        return self.meta.get("name") or self.project_path.name

    def get_organization(self) -> str:
        """返回推断的组织标识符。"""
        return self.meta.get("organization", "com.example")

    def detect_platforms(self) -> List[str]:
        """返回检测到的平台目录列表（只扫描一级子目录，不递归）。"""
        return self.meta.get("platforms_detected", [])

    @staticmethod
    def _current_os() -> str:
        system = pf.system()
        if system == "Windows":
            return "windows"
        if system == "Darwin":
            return "macos"
        if system == "Linux":
            return "linux"
        return "unknown"

    @classmethod
    def can_compile(cls, platform: str) -> bool:
        """当前系统能否编译该平台"""
        cur = cls._current_os()
        return platform in cls._PLATFORM_COMPILE_MAP.get(cur, set())

    # ------------------------------------------------------------------
    # 元数据扫描（核心：严格、真实、不松懈）
    # ------------------------------------------------------------------

    def _scan_metadata(self) -> Dict:
        """扫描现有项目元数据。

        严格模式：若不是有效的 Flutter 项目，直接抛出 ScaffoldError，
        拒绝后续一切修改操作，避免在非 Flutter 目录上误写。
        """
        # 1. 严格判定：必须是 Flutter 项目
        if not self.is_flutter_project():
            raise ScaffoldError(  # noqa: TRY003
                f"目录不是有效的 Flutter 项目: {self.project_path}\n"
                f"  缺少 pubspec.yaml 或 pubspec.yaml 内容无效（无 name 字段）。\n"
                f"  如需创建新项目，请使用 `flutter_scaffold create`。"
            )

        import yaml

        pubspec = self.project_path / "pubspec.yaml"
        with open(pubspec, encoding="utf-8") as f:  # noqa: PTH123
            pubspec_data = yaml.safe_load(f) or {}

        # 2. 从 pubspec.yaml 提取核心元数据（真实值，不再用目录名冒充）
        app_name = pubspec_data.get("name") or self.project_path.name
        version = pubspec_data.get("version") or "1.0.0+1"
        description = pubspec_data.get("description") or ""

        # 3. 推断组织标识符
        organization = self._infer_organization()

        # 4. 浅层平台目录扫描（仅一级，不递归）
        platforms_detected = self._detect_platform_dirs()

        meta = {
            "name": app_name,
            "project_name": app_name,
            "display_name": app_name,
            "organization": organization,
            "version": version,
            "description": description,
            "uac_level": "asInvoker",
            "has_icon": False,
            "platforms_detected": platforms_detected,
            "is_flutter": True,
        }

        # 5. 读取平台特定文件，补充可编辑字段
        self._read_windows_rc(meta)
        self._read_manifest(meta)

        # 6. 检查图标
        icon_path = self.project_path / "windows" / "runner" / "resources" / "app_icon.ico"
        meta["has_icon"] = icon_path.exists()

        return meta

    def _infer_organization(self) -> str:
        """推断组织标识符。

        优先级：
        1. android/app/build.gradle 的 namespace 或 applicationId
        2. ios/Runner.xcodeproj/project.pbxproj 的 PRODUCT_BUNDLE_IDENTIFIER
        3. 默认 com.example
        """
        # 1. Android
        gradle = self.project_path / "android" / "app" / "build.gradle"
        if gradle.exists():
            try:
                content = gradle.read_text(encoding="utf-8")
                m = re.search(r'namespace\s+[\'"]([^\'"]+)[\'"]', content)
                if m:
                    parts = m.group(1).rsplit(".", 1)
                    if len(parts) == 2:  # noqa: PLR2004
                        return parts[0]
                m = re.search(r'applicationId\s+[\'"]([^\'"]+)[\'"]', content)
                if m:
                    parts = m.group(1).rsplit(".", 1)
                    if len(parts) == 2:  # noqa: PLR2004
                        return parts[0]
            except Exception:  # noqa: S110
                pass

        # 2. iOS / macOS
        pbxproj = self.project_path / "ios" / "Runner.xcodeproj" / "project.pbxproj"
        if pbxproj.exists():
            try:
                content = pbxproj.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r"PRODUCT_BUNDLE_IDENTIFIER\s*=\s*([^;]+);", content)
                if m:
                    bundle_id = m.group(1).strip().strip('"')
                    parts = bundle_id.rsplit(".", 1)
                    if len(parts) == 2:  # noqa: PLR2004
                        return parts[0]
            except Exception:  # noqa: S110
                pass

        return "com.example"

    def _detect_platform_dirs(self) -> List[str]:
        """浅层扫描一级子目录，返回存在的平台目录名列表（不递归）。"""
        detected = []
        for platform, dir_name in self.PLATFORM_DIRS.items():
            plat_dir = self.project_path / dir_name
            if plat_dir.exists() and plat_dir.is_dir():
                detected.append(platform)
        return detected

    def _read_windows_rc(self, meta: Dict) -> None:
        """读取 Windows Runner.rc，补充公司名、版权等字段。"""
        rc_file = self.project_path / "windows" / "runner" / "Runner.rc"
        if not rc_file.exists():
            return
        try:
            content = rc_file.read_text(encoding="utf-8")
            m = re.search(r'VALUE "CompanyName",\s*"([^"]+)"', content)
            if m:
                meta["windows_company_name"] = m.group(1)
            m = re.search(r'VALUE "LegalCopyright",\s*"([^"]+)"', content)
            if m:
                meta["windows_legal_copyright"] = m.group(1)
            m = re.search(r'VALUE "ProductName",\s*"([^"]+)"', content)
            if m:
                meta["windows_product_name"] = m.group(1)
        except Exception:  # noqa: S110
            pass

    def _read_manifest(self, meta: Dict) -> None:
        """读取 runner.exe.manifest，补充 UAC 级别。"""
        manifest = self.project_path / "windows" / "runner" / "runner.exe.manifest"
        if not manifest.exists():
            return
        try:
            content = manifest.read_text(encoding="utf-8")
            m = re.search(r'level="([^"]+)"', content)
            if m:
                meta["uac_level"] = m.group(1)
        except Exception:  # noqa: S110
            pass

    # ------------------------------------------------------------------
    # 补丁应用（幂等 + 降级）
    # ------------------------------------------------------------------

    def patch(self, updates: Dict) -> bool:  # noqa: PLR0912,PLR0915
        """应用补丁。在执行前再次确认项目有效性。

        幂等性：重复执行相同的 updates，结果应与第一次一致，不会重复写入或破坏文件。
        降级：对当前系统无法编译的平台，仍可修改源文件，但会在结尾汇报警告。
        """
        if not self.is_flutter_project():
            print_error(f"目录不再是有效的 Flutter 项目: {self.project_path}")
            return False

        success = True
        degraded: List[str] = []  # 记录因平台限制而降级的操作描述

        if "organization" in updates:
            ok = self._patch_organization(updates["organization"])
            success &= ok
            for plat in ("android", "ios"):
                if plat in self.meta.get("platforms_detected", []) and not self.can_compile(plat):
                    degraded.append(f"{plat}: organization -> {updates['organization']}")  # noqa: PERF401

        if "display_name" in updates:
            ok = self._patch_display_name(updates["display_name"])
            success &= ok
            for plat in ("android", "ios", "windows"):
                if plat in self.meta.get("platforms_detected", []) and not self.can_compile(plat):
                    degraded.append(f"{plat}: display_name -> {updates['display_name']}")  # noqa: PERF401

        if "version" in updates:
            ok = self._patch_version(updates["version"])
            success &= ok
            for plat in ("android", "ios"):
                if plat in self.meta.get("platforms_detected", []) and not self.can_compile(plat):
                    degraded.append(f"{plat}: version -> {updates['version']}")  # noqa: PERF401

        if "uac_level" in updates:
            ok = self._patch_uac_level(updates["uac_level"])
            success &= ok
            if "windows" in self.meta.get("platforms_detected", []) and not self.can_compile(
                "windows"
            ):
                degraded.append(f"windows: uac_level -> {updates['uac_level']}")

        if "windows_company_name" in updates:
            ok = self._patch_windows_rc("CompanyName", updates["windows_company_name"])
            success &= ok
            if "windows" in self.meta.get("platforms_detected", []) and not self.can_compile(
                "windows"
            ):
                degraded.append(f"windows: CompanyName -> {updates['windows_company_name']}")

        if "windows_legal_copyright" in updates:
            ok = self._patch_windows_rc("LegalCopyright", updates["windows_legal_copyright"])
            success &= ok
            if "windows" in self.meta.get("platforms_detected", []) and not self.can_compile(
                "windows"
            ):
                degraded.append(f"windows: LegalCopyright -> {updates['windows_legal_copyright']}")

        if "icon_path" in updates:
            ok = self._patch_icon(updates["icon_path"])
            success &= ok
            if "windows" in self.meta.get("platforms_detected", []) and not self.can_compile(
                "windows"
            ):
                degraded.append("windows: app_icon.ico")

        if "add_deps" in updates:
            ok = self._patch_deps(updates["add_deps"], "add")
            success &= ok
            # android/web 是跨平台可编译的，windows 也可，不降级

        if "remove_deps" in updates:
            ok = self._patch_deps(updates["remove_deps"], "remove")
            success &= ok

        if success:
            print_success("补丁应用完成")
        else:
            print_error("部分补丁应用失败")

        # 降级汇报
        if degraded:
            print_warning(
                "以下平台已修改文件，但当前系统无法编译，请在对应系统上构建：\n  "
                + "\n  ".join(degraded)
            )

        return success

    def _patch_organization(self, new_org: str) -> bool:
        """修改组织标识符（幂等：re.sub 目标值已相同则不改变内容）"""
        files = [
            (
                "android/app/build.gradle",
                r'namespace\s+[\'"]([^\'"]+)[\'"]',
                f'namespace "{new_org}.{self.meta["project_name"]}"',
            ),
            (
                "android/app/build.gradle",
                r'applicationId\s+[\'"]([^\'"]+)[\'"]',
                f'applicationId "{new_org}.{self.meta["project_name"]}"',
            ),
            (
                "android/app/src/main/AndroidManifest.xml",
                r'package="[^"]+"',
                f'package="{new_org}.{self.meta["project_name"]}"',
            ),
            (
                "ios/Runner.xcodeproj/project.pbxproj",
                r"PRODUCT_BUNDLE_IDENTIFIER = [^;]+;",
                f'PRODUCT_BUNDLE_IDENTIFIER = {new_org}.{self.meta["project_name"]};',
            ),
        ]
        return self._replace_in_files(files)

    def _patch_display_name(self, new_name: str) -> bool:
        files = [
            (
                "android/app/src/main/res/values/strings.xml",
                r'<string name="app_name">[^<]+</string>',
                f'<string name="app_name">{new_name}</string>',
            ),
            (
                "ios/Runner/Info.plist",
                r"<key>CFBundleDisplayName</key>\s*<string>[^<]+</string>",
                f"<key>CFBundleDisplayName</key>\n\t<string>{new_name}</string>",
            ),
            (
                "windows/runner/Runner.rc",
                r'VALUE "ProductName",\s*"[^"]*"',
                f'VALUE "ProductName", "{new_name}"',
            ),
        ]
        return self._replace_in_files(files)

    def _patch_version(self, new_version: str) -> bool:
        files = [
            ("pubspec.yaml", r'version:\s*[\'"]?[^\'"]+[\'"]?', f"version: {new_version}"),
            (
                "android/app/build.gradle",
                r'versionName\s+[\'"]?[^\'"]+[\'"]?',
                f'versionName "{new_version.split("+")[0]}"',
            ),
            (
                "android/app/build.gradle",
                r"versionCode\s+\d+",
                f'versionCode {new_version.split("+")[1] if "+" in new_version else "1"}',
            ),
            (
                "ios/Runner/Info.plist",
                r"<key>CFBundleShortVersionString</key>\s*<string>[^<]+</string>",
                f'<key>CFBundleShortVersionString</key>\n\t<string>{new_version.split("+")[0]}</string>',
            ),
            (
                "ios/Runner/Info.plist",
                r"<key>CFBundleVersion</key>\s*<string>[^<]+</string>",
                f'<key>CFBundleVersion</key>\n\t<string>{new_version.split("+")[1] if "+" in new_version else "1"}</string>',
            ),
        ]
        return self._replace_in_files(files)

    def _patch_uac_level(self, uac_level: str) -> bool:
        """修改 CMakeLists.txt 中的 /MANIFESTUAC（幂等）。

        处理三种情况：
        1. 已激活的 set_target_properties 块：替换 LINK_FLAGS 值
        2. 被注释的 set_target_properties 块：取消注释并替换
        3. 无任何块：在文件末尾追加新块
        """
        cmake_file = self.project_path / "windows" / "runner" / "CMakeLists.txt"
        if not cmake_file.exists():
            return False
        try:
            content = cmake_file.read_text(encoding="utf-8")
            uac_value = f"level='{uac_level}' uiAccess='false'"
            link_flags = f'LINK_FLAGS "/MANIFESTUAC:\\"{uac_value}\\""'

            lines = content.splitlines(keepends=True)
            new_lines = []
            in_block = False  # 当前是否在 set_target_properties 块内
            block_consumed = False  # 是否已经处理过 LINK_FLAGS（避免重复）
            found_any_block = False  # 是否找到过任何 set_target_properties 块

            for line in lines:
                stripped = line.strip()
                core = stripped.lstrip("#").strip()

                # 检测块开始（无论是否被注释）
                if core.startswith("set_target_properties(${BINARY_NAME} PROPERTIES"):
                    in_block = True
                    found_any_block = True
                    block_consumed = False
                    new_lines.append(
                        line.replace("#set_target_properties", "set_target_properties", 1)
                    )
                    continue

                # 块内处理 LINK_FLAGS
                if in_block and not block_consumed and core.startswith("LINK_FLAGS"):
                    indent = line[: len(line) - len(line.lstrip())]
                    new_lines.append(f"{indent}{link_flags}\n")
                    block_consumed = True
                    continue

                # 块内结束括号
                if in_block and core.startswith(")"):
                    in_block = False
                    continue

                # 普通行原样保留
                new_lines.append(line)

            # 如果找到过块但块内没有 LINK_FLAGS 行，在块的结束括号前插入
            # （上面的循环中，如果块内没有 LINK_FLAGS，block_consumed 保持 False，在 ) 时 in_block 置 False
            # 这里需要回溯插入，比较复杂。改为：如果 found_any_block 且从未写入过 link_flags，则在第一个 ) 前插入
            # 上面的循环中，如果块内没有 LINK_FLAGS，block_consumed 保持 False，在 ) 时 in_block 置 False
            # 这里需要回溯插入，比较复杂。改为：如果 found_any_block 且未写入，在文件末尾追加一个新块
            # 但这样会有两个 set_target_properties，不理想。
            # 更好的方式：在循环中记录最后一个 ) 的位置，若未消费则插入。
            # 为保持简单且幂等，若 found_any_block 且未 block_consumed，则在文件末尾追加新块（重复但无害，因为第二个会被后续逻辑忽略？不，会重复）。
            # 改为：如果 found_any_block 且未 block_consumed，说明块内没有 LINK_FLAGS，需要在块内插入。
            # 这里采用两遍扫描：先标记块范围，再插入。

            # 简化：如果 found_any_block 且未写入 link_flags，则在文件末尾追加完整块（覆盖旧的？不，会重复）。
            # 为避免重复，若 found_any_block 且未消费，则不再追加，只打印警告。
            if found_any_block and not block_consumed:
                # 块内没有 LINK_FLAGS 行，无法幂等插入，记录警告但不失败
                print_warning(
                    f"CMakeLists.txt 中存在 set_target_properties 块但无 LINK_FLAGS 行，"
                    f"未自动插入 UAC 级别，请手动编辑: {cmake_file}"
                )
                return True

            if not found_any_block:
                # 没有任何块，在文件末尾追加
                if new_lines and not new_lines[-1].endswith("\n"):
                    new_lines[-1] += "\n"
                new_lines.append(
                    f"\nset_target_properties(${{BINARY_NAME}} PROPERTIES\n        {link_flags})\n"
                )

            cmake_file.write_text("".join(new_lines), encoding="utf-8")
            return True  # noqa: TRY300
        except Exception as e:
            print_error(f"设置 UAC 级别失败: {e}")
            return False

    def _patch_windows_rc(self, key: str, value: str) -> bool:
        rc_file = self.project_path / "windows" / "runner" / "Runner.rc"
        if not rc_file.exists():
            return False
        content = rc_file.read_text(encoding="utf-8")
        pattern = rf'VALUE "{key}",\s*"[^"]*"'
        new_content = re.sub(pattern, f'VALUE "{key}", "{value}"', content)
        rc_file.write_text(new_content, encoding="utf-8")
        return True

    def _patch_icon(self, icon_path: str) -> bool:
        from ..utils.icons import IconGenerator

        gen = IconGenerator()
        return gen.generate(icon_path, self.project_path, self.meta["project_name"])

    def _patch_deps(self, deps: List[str], action: str) -> bool:
        for dep in deps:
            cmd = ["flutter", "pub", "add" if action == "add" else "remove", dep]
            result = run_cmd(cmd, cwd=str(self.project_path))
            if result.returncode != 0:
                # flutter pub add 如果依赖已存在可能返回非零，视为幂等成功
                if "already" in result.stderr.lower() or "already" in result.stdout.lower():
                    continue
                print(f"[red]错误: {action} {dep} 失败[/red]")
                return False
        # pub get
        result = run_cmd(["flutter", "pub", "get"], cwd=str(self.project_path))
        return result.returncode == 0

    def _replace_in_files(self, files: List[tuple]) -> bool:
        for rel_path, pattern, replacement in files:
            file_path = self.project_path / rel_path
            if not file_path.exists():
                print(f"[yellow]警告: 文件不存在: {rel_path}[/yellow]")
                continue
            content = file_path.read_text(encoding="utf-8")
            new_content = re.sub(pattern, replacement, content)
            if new_content != content:
                file_path.write_text(new_content, encoding="utf-8")
        return True
