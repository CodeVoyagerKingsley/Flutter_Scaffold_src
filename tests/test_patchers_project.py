#!/usr/bin/env python3
"""patchers/project.py 覆盖率提升测试 - 目标 60%+

覆盖：严格项目判定、元数据扫描、组织推断、四大 patch 方法、
UAC 三分支（激活/注释/追加）、依赖幂等、降级汇报。
"""

import re
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.core.exceptions import ScaffoldError
from flutter_scaffold.patchers.project import ProjectPatcher

# ---------------------------------------------------------------------------
# 测试夹具：构造真实的最小 Flutter 项目结构
# ---------------------------------------------------------------------------

PUBSPEC = """name: demo_app
description: A demo Flutter application.
version: 1.0.0+1
environment:
  sdk: ">=3.0.0 <4.0.0"
"""

GRADLE = """plugins {
    id "com.android.application"
}

android {
    namespace "com.example.demo_app"
    compileSdk 34

    defaultConfig {
        applicationId "com.example.demo_app"
        minSdk 21
        versionName "1.0.0"
        versionCode 1
    }
}
"""

MANIFEST_XML = """<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.example.demo_app">
    <application android:label="demo_app">
        <activity android:name=".MainActivity" />
    </application>
</manifest>
"""

STRINGS_XML = """<resources>
    <string name="app_name">demo_app</string>
</resources>
"""

INFO_PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0">
<dict>
    <key>CFBundleDisplayName</key>
    <string>demo_app</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
</dict>
</plist>
"""

PBXPROJ = """buildSettings = {
    PRODUCT_BUNDLE_IDENTIFIER = com.example.demo_app;
    SWIFT_VERSION = 5.0;
};
"""

RUNNER_RC = """#include "flutter_window.h"
IDI_APP_ICON ICON "resources\\app_icon.ico"

VS_VERSION_INFO VERSIONINFO
 BEGIN
  VALUE "CompanyName", "Example Ltd"
  VALUE "LegalCopyright", "Copyright (C) 2026"
  VALUE "ProductName", "demo_app"
 END
"""

CMAKE_ACTIVE = """cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

set_target_properties(${BINARY_NAME} PROPERTIES
    LINK_FLAGS "/MANIFESTUAC:\\"level='asInvoker' uiAccess='false'\\""
)
"""

CMAKE_COMMENTED = """cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

#set_target_properties(${BINARY_NAME} PROPERTIES
#    LINK_FLAGS "/MANIFESTUAC:\\"level='asInvoker' uiAccess='false'\\""
#)
"""

CMAKE_NO_LINK_FLAGS = """cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

set_target_properties(${BINARY_NAME} PROPERTIES
    CXX_VISIBILITY_PRESET hidden
)
"""


def make_flutter_project(
    root: Path,
    platforms: tuple = ("windows", "android", "ios"),
    cmake: str = CMAKE_ACTIVE,
) -> Path:
    """在 root 下构造一个真实结构的最小 Flutter 项目。"""
    root.mkdir(parents=True, exist_ok=True)
    (root / "pubspec.yaml").write_text(PUBSPEC, encoding="utf-8")

    if "windows" in platforms:
        runner = root / "windows" / "runner"
        (runner / "resources").mkdir(parents=True, exist_ok=True)
        (runner / "CMakeLists.txt").write_text(cmake, encoding="utf-8")
        (runner / "Runner.rc").write_text(RUNNER_RC, encoding="utf-8")

    if "android" in platforms:
        app = root / "android" / "app"
        (app / "src" / "main" / "res" / "values").mkdir(parents=True, exist_ok=True)
        (app / "build.gradle").write_text(GRADLE, encoding="utf-8")
        (app / "src" / "main" / "AndroidManifest.xml").write_text(MANIFEST_XML, encoding="utf-8")
        (app / "src" / "main" / "res" / "values" / "strings.xml").write_text(
            STRINGS_XML, encoding="utf-8"
        )

    if "ios" in platforms:
        xproj = root / "ios" / "Runner.xcodeproj"
        (root / "ios" / "Runner").mkdir(parents=True, exist_ok=True)
        xproj.mkdir(parents=True, exist_ok=True)
        (xproj / "project.pbxproj").write_text(PBXPROJ, encoding="utf-8")
        (root / "ios" / "Runner" / "Info.plist").write_text(INFO_PLIST, encoding="utf-8")

    return root


@pytest.fixture
def flutter_project(tmp_path):
    """默认：三平台齐全 + 激活 UAC 块。"""
    return make_flutter_project(tmp_path / "demo_app")


@pytest.fixture
def patcher(flutter_project):
    return ProjectPatcher(str(flutter_project))


# ---------------------------------------------------------------------------
# 项目判定与初始化
# ---------------------------------------------------------------------------


class TestProjectJudgment:
    def test_non_flutter_dir_raises(self, tmp_path):
        """非 Flutter 目录直接抛 ScaffoldError（严格模式）"""
        empty = tmp_path / "empty"
        empty.mkdir()
        with pytest.raises(ScaffoldError):
            ProjectPatcher(str(empty))

    def test_pubspec_without_name_raises(self, tmp_path):
        bad = tmp_path / "bad"
        bad.mkdir()
        (bad / "pubspec.yaml").write_text("description: no name here\n", encoding="utf-8")
        with pytest.raises(ScaffoldError):
            ProjectPatcher(str(bad))

    def test_invalid_yaml_returns_false(self, tmp_path):
        bad = tmp_path / "invalid"
        bad.mkdir()
        (bad / "pubspec.yaml").write_text(":::: not yaml {{{\n", encoding="utf-8")
        p = ProjectPatcher.__new__(ProjectPatcher)
        p.project_path = bad
        assert p.is_flutter_project() is False

    def test_missing_pubspec_returns_false(self, tmp_path):
        p = ProjectPatcher.__new__(ProjectPatcher)
        p.project_path = tmp_path
        assert p.is_flutter_project() is False

    def test_valid_project_initializes(self, patcher, flutter_project):
        assert patcher.is_flutter_project() is True
        assert patcher.meta["name"] == "demo_app"
        assert patcher.meta["version"] == "1.0.0+1"
        assert patcher.meta["uac_level"] == "asInvoker"
        assert patcher.meta["is_flutter"] is True
        assert set(patcher.meta["platforms_detected"]) == {"windows", "android", "ios"}

    def test_get_app_name(self, patcher):
        assert patcher.get_app_name() == "demo_app"

    def test_get_organization_from_gradle_namespace(self, patcher):
        assert patcher.get_organization() == "com.example"


# ---------------------------------------------------------------------------
# 组织推断
# ---------------------------------------------------------------------------


class TestInferOrganization:
    def test_gradle_namespace(self, flutter_project):
        p = ProjectPatcher(str(flutter_project))
        assert p.get_organization() == "com.example"

    def test_gradle_application_id_fallback(self, flutter_project):
        gradle = flutter_project / "android" / "app" / "build.gradle"
        gradle.write_text(
            GRADLE.replace('namespace "com.example.demo_app"\n    ', ""), encoding="utf-8"
        )
        p = ProjectPatcher(str(flutter_project))
        assert p.get_organization() == "com.example"

    def test_pbxproj_fallback(self, tmp_path):
        make_flutter_project(tmp_path / "p", platforms=("ios",))
        gradle = tmp_path / "p" / "android"
        import shutil

        shutil.rmtree(gradle, ignore_errors=True)
        p = ProjectPatcher(str(tmp_path / "p"))
        assert p.get_organization() == "com.example"

    def test_default_when_nothing_found(self, tmp_path):
        make_flutter_project(tmp_path / "p", platforms=())
        p = ProjectPatcher(str(tmp_path / "p"))
        assert p.get_organization() == "com.example"


# ---------------------------------------------------------------------------
# 平台检测与编译能力
# ---------------------------------------------------------------------------


class TestPlatforms:
    def test_detect_platform_dirs(self, patcher):
        assert set(patcher.detect_platforms()) == {"windows", "android", "ios"}

    def test_current_os_mapping(self):
        assert ProjectPatcher._current_os() in ("windows", "macos", "linux", "unknown")

    def test_can_compile_windows_host(self):
        with patch("flutter_scaffold.patchers.project.pf.system", return_value="Windows"):
            assert ProjectPatcher.can_compile("windows") is True
            assert ProjectPatcher.can_compile("ios") is False

    def test_can_compile_linux_host(self):
        with patch("flutter_scaffold.patchers.project.pf.system", return_value="Linux"):
            assert ProjectPatcher.can_compile("linux") is True
            assert ProjectPatcher.can_compile("windows") is False

    def test_can_compile_unknown_host(self):
        with patch("flutter_scaffold.patchers.project.pf.system", return_value="SunOS"):
            assert ProjectPatcher.can_compile("windows") is False


# ---------------------------------------------------------------------------
# Runner.rc / manifest / 图标读取
# ---------------------------------------------------------------------------


class TestMetaReaders:
    def test_read_windows_rc_fields(self, patcher):
        meta = patcher.meta
        assert meta["windows_company_name"] == "Example Ltd"
        assert meta["windows_legal_copyright"] == "Copyright (C) 2026"
        assert meta["windows_product_name"] == "demo_app"

    def test_read_windows_rc_missing_file(self, tmp_path):
        make_flutter_project(tmp_path / "p", platforms=())
        (tmp_path / "p" / "windows" / "runner").mkdir(parents=True, exist_ok=True)
        p = ProjectPatcher(str(tmp_path / "p"))
        assert "windows_company_name" not in p.meta

    def test_read_manifest_uac_level(self, tmp_path):
        root = make_flutter_project(tmp_path / "p")
        runner = root / "windows" / "runner"
        (runner / "runner.exe.manifest").write_text(
            "<assembly><trustInfo><security><requestedPrivileges>"
            '<requestedExecutionLevel level="requireAdministrator"/>'
            "</requestedPrivileges></security></trustInfo></assembly>",
            encoding="utf-8",
        )
        p = ProjectPatcher(str(root))
        assert p.meta["uac_level"] == "requireAdministrator"

    def test_has_icon(self, flutter_project):
        p = ProjectPatcher(str(flutter_project))
        assert p.meta["has_icon"] is False
        icon = flutter_project / "windows" / "runner" / "resources" / "app_icon.ico"
        icon.write_bytes(b"ico")
        p2 = ProjectPatcher(str(flutter_project))
        assert p2.meta["has_icon"] is True


# ---------------------------------------------------------------------------
# _replace_in_files 与幂等性
# ---------------------------------------------------------------------------


class TestReplaceInFiles:
    def test_missing_file_warns_and_continues(self, patcher):
        files = [("no/such/file.txt", r"old", "new")]
        assert patcher._replace_in_files(files) is True

    def test_replacement_applied(self, patcher, flutter_project):
        target = flutter_project / "pubspec.yaml"
        files = [("pubspec.yaml", r"description: .*", "description: patched")]
        assert patcher._replace_in_files(files) is True
        assert "description: patched" in target.read_text(encoding="utf-8")

    def test_idempotent_second_run_no_change(self, patcher, flutter_project):
        target = flutter_project / "pubspec.yaml"
        files = [("pubspec.yaml", r"description: .*", "description: patched")]
        patcher._replace_in_files(files)
        first = target.read_text(encoding="utf-8")
        patcher._replace_in_files(files)
        assert target.read_text(encoding="utf-8") == first


# ---------------------------------------------------------------------------
# 组织 / 显示名 / 版本补丁
# ---------------------------------------------------------------------------


class TestPatchOrganization:
    def test_updates_all_files(self, patcher, flutter_project):
        assert patcher._patch_organization("com.neworg") is True
        gradle = (flutter_project / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        assert 'namespace "com.neworg.demo_app"' in gradle
        assert 'applicationId "com.neworg.demo_app"' in gradle
        manifest = (
            flutter_project / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
        ).read_text(encoding="utf-8")
        assert 'package="com.neworg.demo_app"' in manifest
        pbxproj = (flutter_project / "ios" / "Runner.xcodeproj" / "project.pbxproj").read_text(
            encoding="utf-8"
        )
        assert "PRODUCT_BUNDLE_IDENTIFIER = com.neworg.demo_app;" in pbxproj

    def test_idempotent(self, patcher, flutter_project):
        patcher._patch_organization("com.neworg")
        before = (flutter_project / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        patcher._patch_organization("com.neworg")
        after = (flutter_project / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        assert before == after


class TestPatchDisplayName:
    def test_updates_all_files(self, patcher, flutter_project):
        assert patcher._patch_display_name("New Name") is True
        strings = (
            flutter_project / "android" / "app" / "src" / "main" / "res" / "values" / "strings.xml"
        ).read_text(encoding="utf-8")
        assert '<string name="app_name">New Name</string>' in strings
        plist = (flutter_project / "ios" / "Runner" / "Info.plist").read_text(encoding="utf-8")
        assert "<string>New Name</string>" in plist
        rc = (flutter_project / "windows" / "runner" / "Runner.rc").read_text(encoding="utf-8")
        assert 'VALUE "ProductName", "New Name"' in rc


class TestPatchVersion:
    def test_updates_all_files_with_build_number(self, patcher, flutter_project):
        assert patcher._patch_version("2.3.4+7") is True
        pubspec = flutter_project.joinpath("pubspec.yaml").read_text(encoding="utf-8")
        assert "version: 2.3.4+7" in pubspec
        gradle = (flutter_project / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        assert 'versionName "2.3.4"' in gradle
        assert "versionCode 7" in gradle
        plist = (flutter_project / "ios" / "Runner" / "Info.plist").read_text(encoding="utf-8")
        assert "<string>2.3.4</string>" in plist
        assert "<string>7</string>" in plist

    def test_version_without_build_number(self, patcher, flutter_project):
        assert patcher._patch_version("3.0.0") is True
        gradle = (flutter_project / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        assert "versionCode 1" in gradle


# ---------------------------------------------------------------------------
# UAC 三分支
# ---------------------------------------------------------------------------


class TestPatchUacLevel:
    def test_active_block_replaced(self, patcher, flutter_project):
        assert patcher._patch_uac_level("highestAvailable") is True
        cmake = (flutter_project / "windows" / "runner" / "CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        assert "level='highestAvailable'" in cmake
        assert "asInvoker" not in cmake

    def test_commented_block_uncommented(self, tmp_path):
        root = make_flutter_project(tmp_path / "p", cmake=CMAKE_COMMENTED)
        p = ProjectPatcher(str(root))
        assert p._patch_uac_level("highestAvailable") is True
        cmake = (root / "windows" / "runner" / "CMakeLists.txt").read_text(encoding="utf-8")
        assert "#set_target_properties" not in cmake
        assert "level='highestAvailable'" in cmake

    def test_no_block_appended(self, tmp_path):
        root = make_flutter_project(tmp_path / "p", cmake="cmake_minimum_required(VERSION 3.14)\n")
        p = ProjectPatcher(str(root))
        assert p._patch_uac_level("highestAvailable") is True
        cmake = (root / "windows" / "runner" / "CMakeLists.txt").read_text(encoding="utf-8")
        assert "level='highestAvailable'" in cmake

    def test_block_without_link_flags_warns(self, tmp_path):
        root = make_flutter_project(tmp_path / "p", cmake=CMAKE_NO_LINK_FLAGS)
        p = ProjectPatcher(str(root))
        assert p._patch_uac_level("highestAvailable") is True

    def test_missing_cmake_fails(self, tmp_path):
        make_flutter_project(tmp_path / "p", platforms=())
        p = ProjectPatcher(str(tmp_path / "p"))
        assert p._patch_uac_level("highestAvailable") is False

    def test_idempotent(self, patcher, flutter_project):
        patcher._patch_uac_level("highestAvailable")
        cmake_path = flutter_project / "windows" / "runner" / "CMakeLists.txt"
        before = cmake_path.read_text(encoding="utf-8")
        patcher._patch_uac_level("highestAvailable")
        assert cmake_path.read_text(encoding="utf-8") == before


# ---------------------------------------------------------------------------
# Windows RC 与依赖
# ---------------------------------------------------------------------------


class TestPatchWindowsRc:
    def test_company_name_replaced(self, patcher, flutter_project):
        assert patcher._patch_windows_rc("CompanyName", "New Co") is True
        rc = (flutter_project / "windows" / "runner" / "Runner.rc").read_text(encoding="utf-8")
        assert 'VALUE "CompanyName", "New Co"' in rc

    def test_missing_rc_fails(self, tmp_path):
        make_flutter_project(tmp_path / "p", platforms=())
        p = ProjectPatcher(str(tmp_path / "p"))
        assert p._patch_windows_rc("CompanyName", "New Co") is False


class TestPatchDeps:
    def _mock_run(self, codes):
        results = [MagicMock(returncode=c, stdout="", stderr="") for c in codes]
        return patch("flutter_scaffold.patchers.project.run_cmd", side_effect=results)

    def test_add_success(self, patcher):
        with self._mock_run([0, 0]):
            assert patcher._patch_deps(["provider"], "add") is True

    def test_add_already_exists_idempotent(self, patcher):
        r1 = MagicMock(returncode=1, stdout="", stderr="package already exists")
        r2 = MagicMock(returncode=0, stdout="", stderr="")
        with patch("flutter_scaffold.patchers.project.run_cmd", side_effect=[r1, r2]):
            assert patcher._patch_deps(["provider"], "add") is True

    def test_remove_failure(self, patcher):
        r1 = MagicMock(returncode=1, stdout="", stderr="boom")
        with patch("flutter_scaffold.patchers.project.run_cmd", side_effect=[r1]):
            assert patcher._patch_deps(["provider"], "remove") is False

    def test_pub_get_failure(self, patcher):
        r1 = MagicMock(returncode=0, stdout="", stderr="")
        r2 = MagicMock(returncode=1, stdout="", stderr="")
        with patch("flutter_scaffold.patchers.project.run_cmd", side_effect=[r1, r2]):
            assert patcher._patch_deps(["provider"], "add") is False


class TestPatchIcon:
    def test_delegates_to_icon_generator(self, patcher):
        fake_gen = MagicMock()
        fake_gen.generate.return_value = True
        with patch("flutter_scaffold.utils.icons.IconGenerator", return_value=fake_gen):
            assert patcher._patch_icon("icon.png") is True
            fake_gen.generate.assert_called_once()


# ---------------------------------------------------------------------------
# patch() 集成：成功路径与降级路径
# ---------------------------------------------------------------------------


class TestPatchIntegration:
    def test_full_updates_success(self, patcher):
        updates = {
            "organization": "com.acme",
            "display_name": "Acme App",
            "version": "2.0.0+3",
            "windows_company_name": "Acme Corp",
            "windows_legal_copyright": "(C) Acme",
        }
        assert patcher.patch(updates) is True
        assert patcher.meta["organization"] == "com.example"  # meta 不回写，文件为准
        gradle = patcher.project_path.joinpath("android", "app", "build.gradle").read_text(
            encoding="utf-8"
        )
        assert 'namespace "com.acme.demo_app"' in gradle

    def test_patch_still_flutter_guard(self, patcher, flutter_project):
        # 破坏 pubspec 后 patch 应拒绝
        (flutter_project / "pubspec.yaml").write_text("broken: yes\n", encoding="utf-8")
        assert patcher.patch({"display_name": "X"}) is False

    def test_degraded_warning_on_non_compilable_platform(self, patcher, flutter_project):
        """Linux 宿主上修改 windows 字段 → 降级警告"""
        with patch("flutter_scaffold.patchers.project.pf.system", return_value="Linux"), patch(
            "flutter_scaffold.patchers.project.print_warning"
        ) as mock_warn:
            assert patcher.patch({"windows_company_name": "Acme"}) is True
            assert mock_warn.called

    def test_empty_updates_success(self, patcher):
        assert patcher.patch({}) is True


# ---------------------------------------------------------------------------
# Coverage batch: exception branches, os detection, degraded paths, deps
# ---------------------------------------------------------------------------


class TestJudgmentExceptions:
    def test_invalid_pubspec_yaml_returns_false(self, patcher):
        (patcher.project_path / "pubspec.yaml").write_text("name: [unclosed\n", encoding="utf-8")
        with patch("yaml.safe_load", side_effect=RuntimeError("bad yaml")):
            assert patcher.is_flutter_project() is False


class TestCurrentOsDetection:
    @pytest.mark.parametrize(
        ("system", "expected"),
        [("Windows", "windows"), ("Darwin", "macos"), ("Linux", "linux"), ("FreeBSD", "unknown")],
    )
    def test_current_os(self, system, expected):
        with patch("flutter_scaffold.patchers.project.pf.system", return_value=system):
            assert ProjectPatcher._current_os() == expected


class TestOrganizationInferenceExceptions:
    def test_gradle_read_error_falls_back_to_default(self, patcher, flutter_project):
        (flutter_project / "ios" / "Runner.xcodeproj" / "project.pbxproj").unlink(missing_ok=True)
        with patch.object(Path, "read_text", side_effect=OSError("denied")):
            assert patcher._infer_organization() == "com.example"

    def test_pbxproj_read_error_falls_back_to_default(self, patcher, flutter_project):
        gradle = flutter_project / "android" / "app" / "build.gradle"
        gradle.unlink()
        with patch.object(Path, "read_text", side_effect=OSError("denied")):
            assert patcher._infer_organization() == "com.example"


class TestMetadataReadExceptions:
    def test_runner_rc_read_error_is_ignored(self, patcher, flutter_project):
        meta = {}
        with patch.object(Path, "read_text", side_effect=OSError("denied")):
            patcher._read_windows_rc(meta)
        assert meta == {}

    def test_manifest_read_error_is_ignored(self, patcher, flutter_project):
        manifest = flutter_project / "windows" / "runner" / "runner.exe.manifest"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text('<requestedExecutionLevel level="asInvoker" />', encoding="utf-8")
        meta = {}
        with patch.object(Path, "read_text", side_effect=OSError("denied")):
            patcher._read_manifest(meta)
        assert meta == {}


class TestPatchDepsAndDegraded:
    def test_add_and_remove_deps(self, patcher):
        with patch.object(patcher, "_patch_deps", return_value=True) as deps:
            assert patcher.patch({"add_deps": ["dio"], "remove_deps": ["http"]}) is True
        assert deps.call_args_list[0].args == (["dio"], "add")
        assert deps.call_args_list[1].args == (["http"], "remove")

    def test_patch_failure_reports_error(self, patcher):
        with patch.object(patcher, "_patch_version", return_value=False), patch(
            "flutter_scaffold.patchers.project.print_error"
        ) as print_error:
            assert patcher.patch({"version": "2.0.0+1"}) is False
        print_error.assert_called_once()

    def test_icon_degraded_warning(self, patcher):
        with patch.object(patcher, "_patch_icon", return_value=True) as icon, patch.object(
            ProjectPatcher, "can_compile", return_value=False
        ), patch("flutter_scaffold.patchers.project.print_warning") as warn:
            assert patcher.patch({"icon_path": "icon.png"}) is True
        icon.assert_called_once_with("icon.png")
        warn.assert_called_once()

    def test_uac_degraded_warning(self, patcher):
        with patch.object(patcher, "_patch_uac_level", return_value=True), patch.object(
            ProjectPatcher, "can_compile", return_value=False
        ), patch("flutter_scaffold.patchers.project.print_warning") as warn:
            assert patcher.patch({"uac_level": "highestAvailable"}) is True
        warn.assert_called_once()

    def test_copyright_degraded_warning(self, patcher):
        with patch.object(patcher, "_patch_windows_rc", return_value=True), patch.object(
            ProjectPatcher, "can_compile", return_value=False
        ), patch("flutter_scaffold.patchers.project.print_warning") as warn:
            assert patcher.patch({"windows_legal_copyright": "2026 Acme"}) is True
        warn.assert_called_once()


class TestPatchUacLevelAppendAndError:
    def test_append_block_when_file_without_trailing_newline(self, patcher):
        cmake = patcher.project_path / "windows" / "runner" / "CMakeLists.txt"
        cmake.write_text("cmake_minimum_required(VERSION 3.14)", encoding="utf-8")
        assert patcher._patch_uac_level("highestAvailable") is True
        content = cmake.read_text(encoding="utf-8")
        assert content.startswith("cmake_minimum_required(VERSION 3.14)\n")
        assert "highestAvailable" in content

    def test_write_error_returns_false(self, patcher):
        cmake = patcher.project_path / "windows" / "runner" / "CMakeLists.txt"
        cmake.write_text("cmake_minimum_required(VERSION 3.14)\n", encoding="utf-8")
        with patch.object(Path, "write_text", side_effect=OSError("denied")), patch(
            "flutter_scaffold.patchers.project.print_error"
        ) as print_error:
            assert patcher._patch_uac_level("highestAvailable") is False
        print_error.assert_called_once()
