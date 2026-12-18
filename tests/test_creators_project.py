#!/usr/bin/env python3
"""creators/project.py 覆盖率提升测试 - 目标 80%+
ProjectCreator 核心类的全面测试，包含大量 mock
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock, call, mock_open

import pytest

from flutter_scaffold.creators.project import ProjectCreator
from flutter_scaffold.core import ProjectConfig
from flutter_scaffold.utils.network import (
    ProbeResult,
    ProbeAttempt,
    SourceType,
    FailureReason,
    Region,
)


class TestProjectCreatorInit:
    """ProjectCreator 初始化测试"""

    def test_init_basic(self):
        """基本初始化"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        assert creator.config == config
        assert creator.console is not None
        assert creator.template_engine is not None
        assert creator.icon_generator is not None
        assert creator.stats == {"dirs": 0, "files": 0, "bytes": 0, "time": 0}
        assert creator._flutter_path is None

    def test_init_uses_module_console(self):
        """验证使用模块级 console（不接受自定义）"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        # ProjectCreator 内部直接使用模块导入的 console
        from flutter_scaffold.utils.console import console as module_console

        assert creator.console is module_console


class TestFindFlutter:
    """_find_flutter 方法测试"""

    def test_find_flutter_in_path(self):
        """从 PATH 中找到 flutter"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch("shutil.which", return_value="/usr/bin/flutter"):
            result = creator._find_flutter()
            assert result == "/usr/bin/flutter"

    def test_find_flutter_common_paths_windows(self):
        """Windows 常见路径查找"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch("shutil.which", return_value=None), patch(
            "os.path.exists", side_effect=[False, True]
        ), patch("os.path.expanduser", return_value=r"C:\Users\test\flutter\bin\flutter.bat"):
            result = creator._find_flutter()
            assert result is not None

    def test_find_flutter_not_found(self):
        """完全找不到 flutter"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch("shutil.which", return_value=None), patch(
            "os.path.exists", return_value=False
        ), patch.dict("os.environ", {"PATH": ""}):
            result = creator._find_flutter()
            assert result is None


class TestRunFlutterCreate:
    """_run_flutter_create 方法测试"""

    @pytest.fixture
    def creator_with_config(self):
        """创建带配置的 creator"""
        config = ProjectConfig(
            name="test_app",
            organization="com.test",
            platforms=["android", "ios"],
            path="/tmp/test",  # noqa: S108
            dry_run=False,
        )
        return ProjectCreator(config)

    def test_flutter_not_found(self, creator_with_config):
        """Flutter 未找到"""
        creator = creator_with_config

        with patch.object(creator, "_find_flutter", return_value=None):
            result = creator._run_flutter_create()
            assert result is False

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_windows_flutter_create_success(
        self, mock_env_copy, mock_subprocess, creator_with_config
    ):
        """Windows 下 flutter create 成功"""
        creator = creator_with_config

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        with patch("sys.platform", "win32"), patch.object(
            creator_with_config, "_find_flutter", return_value=r"C:\flutter\bin\flutter.bat"
        ):
            result = creator_with_config._run_flutter_create()
            assert result is True
            mock_subprocess.assert_called_once()

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_windows_flutter_create_failure(
        self, mock_env_copy, mock_subprocess, creator_with_config
    ):
        """Windows 下 flutter create 失败"""
        creator = creator_with_config

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "Error: invalid project name"
        mock_subprocess.return_value = mock_result

        with patch("sys.platform", "win32"), patch.object(
            creator_with_config, "_find_flutter", return_value=r"C:\flutter\bin\flutter.bat"
        ):
            result = creator_with_config._run_flutter_create()
            assert result is False

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_unix_flutter_create_with_progress(
        self, mock_env_copy, mock_subprocess, creator_with_config
    ):
        """非 Windows 系统使用 Progress 显示进度"""
        creator = creator_with_config

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        with patch("sys.platform", "linux"), patch.object(
            creator_with_config, "_find_flutter", return_value="/usr/bin/flutter"
        ), patch("flutter_scaffold.creators.project.Progress") as mock_progress_class:
            mock_progress = MagicMock()
            mock_progress_class.return_value.__enter__.return_value = mock_progress
            mock_progress.add_task.return_value = "task1"

            result = creator_with_config._run_flutter_create()
            assert result is True


class TestRenderTemplates:
    """_render_templates 方法测试"""

    @pytest.fixture
    def creator_with_template(self):
        """创建带模板配置的 creator"""
        config = ProjectConfig(
            name="test_app",
            organization="com.test",
            template="base_mvvm",
            path="/tmp/test",  # noqa: S108
        )
        return ProjectCreator(config)

    def test_template_not_found(self, creator_with_template):
        """模板不存在"""
        creator = creator_with_template

        with patch("flutter_scaffold.templates.manager.TemplateManager") as mock_tm_class:
            mock_tm = MagicMock()
            mock_tm.get_template.return_value = None
            mock_tm_class.return_value = mock_tm

            # 回退路径也找不到模板
            with patch("pathlib.Path.exists", return_value=False):
                result = creator._render_templates()
                assert result is False

    def test_skel_dir_not_exists(self, creator_with_template):
        """Skel 目录不存在"""
        creator = creator_with_template

        with patch("flutter_scaffold.templates.manager.TemplateManager") as mock_tm_class:
            mock_tm = MagicMock()
            mock_template = {"skel": "/tmp/templates/base_mvvm/skel"}  # noqa: S108
            mock_tm.get_template.return_value = mock_template
            mock_tm_class.return_value = mock_tm

            # 只让 skel_dir.exists() 返回 False，template_dir.exists() 返回 True
            original_exists = Path.exists

            def mock_exists(path_self):
                # 只有 skel 目录返回 False
                return "skel" not in str(path_self)

            with patch("pathlib.Path.exists", new=mock_exists):
                result = creator._render_templates()
                # 模板找到但 skel 目录不存在，返回 True (仅警告)
                assert result is True

    def test_skel_empty(self, creator_with_template):
        """Skel 目录为空"""
        creator = creator_with_template

        with patch("flutter_scaffold.templates.manager.TemplateManager") as mock_tm_class:
            mock_tm = MagicMock()
            mock_template = {"skel": "/tmp/templates/base_mvvm/skel"}  # noqa: S108
            mock_tm.get_template.return_value = mock_template
            mock_tm_class.return_value = mock_tm

            with patch("pathlib.Path.exists", return_value=True), patch(
                "pathlib.Path.rglob", return_value=[]
            ):
                result = creator._render_templates()
                assert result is True

    def test_render_templates_success(self, creator_with_template):
        """模板渲染成功"""
        creator = creator_with_template

        # 创建临时 skel 文件
        with tempfile.TemporaryDirectory() as tmpdir:
            skel_dir = Path(tmpdir) / "skel"
            skel_dir.mkdir()
            (skel_dir / "test.txt.skel").write_text("Hello {{name}}")

            with patch("flutter_scaffold.templates.manager.TemplateManager") as mock_tm_class:
                mock_tm = MagicMock()
                mock_template = {"skel": str(Path(tmpdir) / "skel")}
                mock_tm.get_template.return_value = mock_template
                mock_tm_class.return_value = mock_tm

                result = creator._render_templates()
                assert result is True


class TestApplyUacLevel:
    """_apply_uac_level 方法测试"""

    @pytest.fixture
    def creator_with_uac(self):
        config = ProjectConfig(
            name="test_app",
            organization="com.test",
            uac_level="requireAdministrator",
            path="/tmp/test",  # noqa: S108
        )
        return ProjectCreator(config)

    def test_cmake_not_exists(self, creator_with_uac):
        """CMakeLists.txt 不存在"""
        creator = creator_with_uac

        with patch("pathlib.Path.exists", return_value=False):
            result = creator._apply_uac_level()
            assert result is True  # 只有警告，返回 True

    def test_uac_level_applied_to_commented_block(self, creator_with_uac):
        """激活被注释的 UAC 块"""
        creator = creator_with_uac

        original_content = """# 被注释的块
# set_target_properties(${BINARY_NAME} PROPERTIES
#         LINK_FLAGS "/MANIFESTUAC:\"level='asInvoker' uiAccess='false'""
# )"""

        with tempfile.TemporaryDirectory() as tmpdir:
            cmake_file = Path(tmpdir) / "CMakeLists.txt"
            cmake_file.write_text(original_content)

            creator.config.project_root = Path(tmpdir)
            creator.config.uac_level = "requireAdministrator"

            with patch("pathlib.Path.exists", return_value=True), patch(
                "pathlib.Path.read_text", return_value=original_content
            ), patch("pathlib.Path.write_text") as mock_write:
                result = creator._apply_uac_level()
                assert result is True

                # 验证写入内容包含激活的块
                written = mock_write.call_args[0][0]
                assert "set_target_properties" in written
                assert "requireAdministrator" in written
                assert "#set_target_properties" not in written

    def test_uac_replace_active_block(self, creator_with_uac):
        """替换已激活的 UAC 块"""
        creator = creator_with_uac

        original_content = """set_target_properties(${BINARY_NAME} PROPERTIES
        LINK_FLAGS "/MANIFESTUAC:\"level='asInvoker' uiAccess='false'""
)"""

        with tempfile.TemporaryDirectory() as tmpdir:
            cmake_file = Path(tmpdir) / "CMakeLists.txt"
            cmake_file.write_text(original_content)

            creator.config.project_root = Path(tmpdir)
            creator.config.uac_level = "requireAdministrator"

            with patch("pathlib.Path.exists", return_value=True), patch(
                "pathlib.Path.read_text", return_value=original_content
            ), patch("pathlib.Path.write_text") as mock_write:
                result = creator._apply_uac_level()
                assert result is True

                written = mock_write.call_args[0][0]
                assert "requireAdministrator" in written

    def test_append_new_block_when_no_block(self, creator_with_uac):
        """没有块时追加新块"""
        creator = creator_with_uac

        original_content = "# Some CMake content\n"

        with tempfile.TemporaryDirectory() as tmpdir:
            cmake_file = Path(tmpdir) / "CMakeLists.txt"
            cmake_file.write_text(original_content)

            creator.config.project_root = Path(tmpdir)
            creator.config.uac_level = "requireAdministrator"

            with patch("pathlib.Path.exists", return_value=True), patch(
                "pathlib.Path.read_text", return_value=original_content
            ), patch("pathlib.Path.write_text") as mock_write:
                result = creator._apply_uac_level()
                assert result is True

                written = mock_write.call_args[0][0]
                assert "set_target_properties" in written
                assert "requireAdministrator" in written


class TestWritePubspec:
    """_write_pubspec 方法测试"""

    @pytest.fixture
    def creator_for_pubspec(self):
        config = ProjectConfig(
            name="test_app",
            organization="com.test",
            template="base_mvvm",
            path="/tmp/test",  # noqa: S108
        )
        return ProjectCreator(config)

    def test_pubspec_deps_not_exists(self, creator_for_pubspec):
        """pubspec_deps.yaml 不存在"""
        creator = creator_for_pubspec

        with patch("pathlib.Path.exists", return_value=False):
            creator._write_pubspec()  # 应该直接返回，不报错


class TestFlutterPubGet:
    """_flutter_pub_get 方法测试"""

    @pytest.fixture
    def creator_for_pub_get(self):
        config = ProjectConfig(name="test_app", organization="com.test")
        return ProjectCreator(config)

    def test_flutter_not_found(self, creator_for_pub_get):
        """Flutter 未找到"""
        creator = creator_for_pub_get

        with patch.object(creator, "_find_flutter", return_value=None):
            result = creator._flutter_pub_get()
            assert result is False

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_pub_get_success(self, mock_env_copy, mock_subprocess, creator_for_pub_get):
        """Pub get 成功"""
        creator = creator_for_pub_get

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Resolving dependencies... Done"
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        with patch.object(creator, "_find_flutter", return_value="/fake/flutter"), patch(
            "flutter_scaffold.creators.project.Progress"
        ) as mock_progress:
            mock_progress.return_value.__enter__.return_value = MagicMock()

            result = creator._flutter_pub_get()
            assert result is True

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_pub_get_failure_with_parsed_errors(
        self, mock_env_copy, mock_subprocess, creator_for_pub_get
    ):
        """Pub get 失败且解析错误"""
        creator = creator_for_pub_get

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = "Got socket error trying to find package protobuf at https://pub.dev"
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        with patch.object(creator, "_find_flutter", return_value="/fake/flutter"), patch(
            "flutter_scaffold.creators.project.parse_pubget_output"
        ) as mock_parse:
            mock_parse.return_value = [
                {
                    "error_type": "socket_error",
                    "package": "protobuf",
                    "source_url": "https://pub.dev",
                    "failure_reason": "network_unreachable",
                    "raw_output": "...",
                }
            ]

            with patch("flutter_scaffold.creators.project.Progress"):
                result = creator._flutter_pub_get()
                assert result is False


class TestFlutterAnalyze:
    """_flutter_analyze 方法测试"""

    @pytest.fixture
    def creator_for_analyze(self):
        config = ProjectConfig(name="test_app", organization="com.test")
        return ProjectCreator(config)

    def test_flutter_not_found(self, creator_for_analyze):
        """Flutter 未找到"""
        creator = creator_for_analyze

        with patch.object(creator, "_find_flutter", return_value=None):
            result = creator._flutter_analyze()
            assert result is False

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_analyze_success(self, mock_env_copy, mock_subprocess, creator_for_analyze):
        """Analyze 成功"""
        creator = creator_for_analyze

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Analyzing... No issues found!"
        mock_subprocess.return_value = mock_result

        with patch.object(creator, "_find_flutter", return_value="/fake/flutter"), patch(
            "flutter_scaffold.creators.project.Progress"
        ):
            result = creator._flutter_analyze()
            assert result is True

    @patch("flutter_scaffold.creators.project.subprocess.run")
    @patch("os.environ.copy")
    def test_analyze_failure(self, mock_env_copy, mock_subprocess, creator_for_analyze):
        """Analyze 失败"""
        creator = creator_for_analyze

        mock_env_copy.return_value = {}
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = "error: undefined variable"
        mock_subprocess.return_value = mock_result

        with patch.object(creator, "_find_flutter", return_value="/fake/flutter"), patch(
            "flutter_scaffold.creators.project.Progress"
        ):
            result = creator._flutter_analyze()
            assert result is False


class TestWriteMetadata:
    """_write_metadata 方法测试"""

    def test_write_metadata(self):
        """写入元数据"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            creator.config.project_root = tmpdir  # project_root 是字符串
            creator.config.name = "test_app"
            creator.config.organization = "com.test"
            creator.config.version = "1.0.0"
            creator.stats = {"files": 10, "dirs": 5, "bytes": 1024, "time": 30.5}

            creator._write_metadata()

            meta_file = Path(tmpdir) / "create_metadata.json"
            assert meta_file.exists()

            with open(meta_file, encoding="utf-8") as f:  # noqa: PTH123
                meta = json.load(f)

            assert meta["tool"] == "flutter_scaffold"
            assert meta["config"]["name"] == "test_app"
            assert meta["stats"]["files"] == 10


class TestShowSummary:
    """_show_summary 方法测试"""

    def test_show_summary(self):
        """显示创建摘要"""
        config = ProjectConfig(
            name="test_app",
            organization="com.test",
            display_name="Test App",
            version="1.0.0",
            platforms=["android", "ios"],
            uac_level="requireAdministrator",
            template="base_mvvm",
            modules=["auth", "home"],
        )
        creator = ProjectCreator(config)
        creator.stats = {"files": 15, "time": 45.2}
        creator.config.project_root = "/tmp/test_app"  # noqa: S108

        creator._show_summary()  # 只是打印，不报错即可


class TestDryRun:
    """dry_run 模式测试"""

    def test_create_dry_run(self):
        """dry_run 模式下创建"""
        config = ProjectConfig(name="test_app", organization="com.test", dry_run=True)
        creator = ProjectCreator(config)

        with patch.object(creator, "_show_dry_run_tree") as mock_show:
            result = creator.create()
            assert result is True
            mock_show.assert_called_once()


class TestCreateIntegration:
    """create 方法集成测试"""

    def test_create_network_probe_failure(self):
        """网络探测失败"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        failed_result = ProbeResult(
            region=Region.CHINA,
            source_used=None,
            success=False,
            latency_ms=0,
            attempts=[],
            error_reason="dns_failure",
            user_friendly_error="DNS 解析失败",
        )

        with patch(
            "flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = failed_result

            result = creator.create()
            assert result is False

    def test_create_network_probe_success_then_fail_flutter_create(self):
        """网络探测成功但 flutter create 失败"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        success_result = ProbeResult(
            region=Region.CHINA,
            source_used="cn-official",
            success=True,
            latency_ms=100,
            attempts=[],
            error_reason="",
        )

        with patch(
            "flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = success_result
            with patch(
                "flutter_scaffold.creators.project.setup_network_env", return_value={}
            ), patch.object(creator, "_run_flutter_create", return_value=False), patch(
                "pathlib.Path.exists", return_value=True
            ), patch("flutter_scaffold.utils.prompts.confirm_overwrite", return_value=True), patch(
                "shutil.rmtree"
            ), patch("pathlib.Path.mkdir"):
                result = creator.create()
                assert result is False


class TestCreateFullSuccess:
    """完整创建流程成功测试（需要大量 mock）"""

    @patch("flutter_scaffold.utils.prompts.confirm_overwrite", return_value=True)
    @patch("flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock)
    @patch("flutter_scaffold.creators.project.setup_network_env")
    @patch.object(ProjectCreator, "_run_flutter_create", return_value=True)
    @patch.object(ProjectCreator, "_render_templates", return_value=True)
    @patch.object(ProjectCreator, "_apply_uac_level", return_value=True)
    @patch.object(ProjectCreator, "_write_pubspec")
    @patch.object(ProjectCreator, "_flutter_pub_get", return_value=True)
    @patch.object(ProjectCreator, "_flutter_analyze", return_value=True)
    @patch.object(ProjectCreator, "_write_metadata")
    @patch.object(ProjectCreator, "_show_summary")
    @patch("pathlib.Path.exists", return_value=True)
    @patch("pathlib.Path.mkdir")
    @patch("shutil.rmtree")
    def test_create_full_success(  # noqa: PLR0913
        self,
        mock_rmtree,
        mock_mkdir,
        mock_exists,
        mock_summary,
        mock_meta,
        mock_analyze,
        mock_pub_get,
        mock_pubspec,
        mock_uac,
        mock_render,
        mock_flutter_create,
        mock_env,
        mock_probe,
        mock_confirm,
    ):
        """完整创建流程成功"""
        config = ProjectConfig(
            name="test_app", organization="com.test", auto_deps=True, verify_analyze=True
        )
        creator = ProjectCreator(config)

        success_result = ProbeResult(
            region=Region.CHINA,
            source_used="cn-official",
            success=True,
            latency_ms=100,
            attempts=[],
            error_reason="",
        )
        mock_probe.return_value = success_result
        mock_env.return_value = {}

        result = creator.create()
        assert result is True

        mock_probe.assert_called_once()
        mock_flutter_create.assert_called_once()
        mock_render.assert_called_once()
        mock_uac.assert_called_once()
        mock_pubspec.assert_called_once()
        mock_pub_get.assert_called_once()
        mock_analyze.assert_called_once()
        mock_meta.assert_called_once()
        mock_summary.assert_called_once()
        mock_confirm.assert_called_once()


class TestCreateDryRun:
    """dry_run 模式测试"""

    def test_create_dry_run_returns_true(self):
        """dry_run=True 时直接返回 True，不执行后续流程"""
        config = ProjectConfig(name="test_app", organization="com.test", dry_run=True)
        creator = ProjectCreator(config)

        with patch.object(creator, "_show_dry_run_tree") as mock_show_tree:
            result = creator.create()
            assert result is True
            mock_show_tree.assert_called_once()


class TestNetworkProbeSkipped:
    """网络探测跳过测试"""

    def test_create_network_probe_false_skips_probe(self):
        """network_probe=False 时跳过网络探测"""
        config = ProjectConfig(name="test_app", organization="com.test", network_probe=False)
        creator = ProjectCreator(config)

        with patch(
            "flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock
        ) as mock_probe, patch(
            "flutter_scaffold.creators.project.setup_network_env"
        ) as mock_setup_env, patch.object(
            creator, "_run_flutter_create", return_value=True
        ), patch.object(creator, "_render_templates", return_value=True), patch.object(
            creator, "_apply_uac_level", return_value=True
        ), patch.object(creator, "_write_pubspec"), patch.object(
            creator, "_flutter_pub_get", return_value=True
        ), patch.object(creator, "_flutter_analyze", return_value=True), patch.object(
            creator, "_write_metadata"
        ), patch.object(creator, "_show_summary"), patch(
            "pathlib.Path.exists", return_value=False
        ), patch("pathlib.Path.mkdir"):
            result = creator.create()
            assert result is True
            mock_probe.assert_not_called()
            mock_setup_env.assert_not_called()


class TestNetworkProbeFailure:
    """网络探测失败测试"""

    def test_create_network_probe_failure_with_user_friendly_error(self):
        """网络探测失败时使用 user_friendly_error"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        failed_result = ProbeResult(
            region=Region.CHINA,
            source_used="",
            success=False,
            latency_ms=0,
            attempts=[],
            error_reason="DNS resolution failed",
            user_friendly_error="网络不可达，请检查网络连接",
        )

        with patch(
            "flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = failed_result
            with patch(
                "flutter_scaffold.creators.project.setup_network_env"
            ) as mock_setup_env, patch(
                "flutter_scaffold.creators.project.print_error"
            ) as mock_print_error:
                result = creator.create()
                assert result is False
                mock_print_error.assert_called()
                # 验证调用了 user_friendly_error
                args = mock_print_error.call_args[0]
                assert "网络不可达" in args[0]

    def test_create_network_probe_failure_without_user_friendly_error(self):
        """网络探测失败且无 user_friendly_error 时使用 error_reason"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        failed_result = ProbeResult(
            region=Region.CHINA,
            source_used="",
            success=False,
            latency_ms=0,
            attempts=[],
            error_reason="Connection timeout",
            user_friendly_error="",
        )

        with patch(
            "flutter_scaffold.creators.project.probe_network", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = failed_result
            with patch(
                "flutter_scaffold.creators.project.setup_network_env"
            ) as mock_setup_env, patch(
                "flutter_scaffold.creators.project.print_error"
            ) as mock_print_error:
                result = creator.create()
                assert result is False
                # print_error 被调用 3 次：error_reason、建议检查网络、建议指定地域
                assert mock_print_error.call_count == 3
                # 验证第一次调用包含 error_reason
                args = mock_print_error.call_args_list[0][0]
                assert "Connection timeout" in args[0]


class TestRunFlutterCreateFileNotFoundError:
    """_run_flutter_create FileNotFoundError 测试"""

    @patch("flutter_scaffold.creators.project.shutil.which", return_value="/usr/bin/flutter")
    def test_run_flutter_create_file_not_found_windows(self, mock_which):
        """Windows 下 FileNotFoundError 处理"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch(
            "flutter_scaffold.creators.project.subprocess.run", side_effect=FileNotFoundError
        ), patch("flutter_scaffold.creators.project.print_error") as mock_print_error:
            result = creator._run_flutter_create()
            assert result is False
            mock_print_error.assert_called_with(
                "未找到 flutter 命令，请确保 Flutter SDK 已安装并添加到 PATH"
            )

    @patch("flutter_scaffold.creators.project.shutil.which", return_value="/usr/bin/flutter")
    def test_run_flutter_create_file_not_found_unix(self, mock_which):
        """Unix 下 FileNotFoundError 处理"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch("sys.platform", "linux"), patch(
            "flutter_scaffold.creators.project.subprocess.run", side_effect=FileNotFoundError
        ), patch("flutter_scaffold.creators.project.print_error") as mock_print_error:
            result = creator._run_flutter_create()
            assert result is False
            mock_print_error.assert_called_with(
                "未找到 flutter 命令，请确保 Flutter SDK 已安装并添加到 PATH"
            )


class TestRenderTemplatesFallback:
    """_render_templates 回退逻辑测试"""

    def test_render_templates_template_manager_exception_fallback(self):
        """TemplateManager 抛出异常时回退到直接路径"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch(
            "flutter_scaffold.creators.project.TemplateManager",
            side_effect=Exception("TemplateManager failed"),
        ), patch("pathlib.Path.exists", return_value=True), patch(
            "pathlib.Path.rglob", return_value=[]
        ), patch.object(creator, "template_engine") as mock_engine:
            mock_engine.render_string.return_value = "test"
            result = creator._render_templates()
            assert result is True


# .skel 后缀处理已由文末 TestRenderSkelSuffix 真实覆盖（原占位类已移除）


class TestWritePubspecNoDepsFile:
    """_write_pubspec 无依赖文件测试"""

    def test_write_pubspec_no_deps_file(self):
        """pubspec_deps.yaml 不存在时直接返回"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch("pathlib.Path.exists", return_value=False):
            # 不应抛出异常
            creator._write_pubspec()


class TestFlutterPubGetNoFlutter:
    """_flutter_pub_get 未找到 flutter 测试"""

    def test_flutter_pub_get_no_flutter(self):
        """未找到 flutter 命令时返回 False"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch.object(creator, "_find_flutter", return_value=None), patch(
            "flutter_scaffold.creators.project.print_error"
        ) as mock_print_error:
            result = creator._flutter_pub_get()
            assert result is False
            mock_print_error.assert_called_with("未找到 flutter 命令")


class TestFlutterAnalyzeNoFlutter:
    """_flutter_analyze 未找到 flutter 测试"""

    def test_flutter_analyze_no_flutter(self):
        """未找到 flutter 命令时返回 False"""
        config = ProjectConfig(name="test_app", organization="com.test")
        creator = ProjectCreator(config)

        with patch.object(creator, "_find_flutter", return_value=None), patch(
            "flutter_scaffold.creators.project.print_error"
        ) as mock_print_error:
            result = creator._flutter_analyze()
            assert result is False
            mock_print_error.assert_called_with("未找到 flutter 命令")


class TestShowDryRunTree:
    """_show_dry_run_tree 测试"""

    def test_show_dry_run_tree(self):
        """Dry run 树显示"""
        config = ProjectConfig(name="test_app", organization="com.test", dry_run=True)
        creator = ProjectCreator(config)

        with patch("flutter_scaffold.creators.project.Tree") as mock_tree, patch(
            "flutter_scaffold.creators.project.console.print"
        ) as mock_print, patch("pathlib.Path.exists", return_value=False):
            creator._show_dry_run_tree()
            mock_tree.assert_called_once()
            mock_print.assert_called()


# =====================================================================
# Coverage batch 2: flow branches, pubspec merge, UAC blocks, env scan
# =====================================================================

import yaml
from types import SimpleNamespace


def _flow_creator(tmp_path, **overrides):
    defaults = {
        "name": "demo_app",
        "organization": "com.demo",
        "path": str(tmp_path),
        "dry_run": False,
        "network_probe": False,
        "auto_deps": False,
        "verify_analyze": False,
        "icon_path": "",
    }
    defaults.update(overrides)
    return ProjectCreator(ProjectConfig(**defaults), MagicMock())


class TestFindFlutterEnvScan:
    def _creator(self):
        return ProjectCreator(ProjectConfig(name="t", organization="c"))

    def test_find_flutter_from_path_env_bat(self):
        with patch("shutil.which", return_value=None), patch(
            "os.path.exists",
            side_effect=lambda p: "custom" in str(p) and str(p).endswith("flutter.bat"),
        ), patch.dict(os.environ, {"PATH": os.pathsep + str(Path("custom") / "bin")}):
            result = self._creator()._find_flutter()
        assert result is not None
        assert "custom" in result
        assert result.endswith("flutter.bat")

    def test_find_flutter_from_path_env_plain(self):
        with patch("shutil.which", return_value=None), patch(
            "os.path.exists",
            side_effect=lambda p: "custom" in str(p) and str(p).endswith("flutter"),
        ), patch.dict(os.environ, {"PATH": os.pathsep + str(Path("custom") / "bin")}):
            result = self._creator()._find_flutter()
        assert result is not None
        assert result.endswith("flutter")


class TestCreateFlowBranches:
    def test_existing_target_cancelled(self, tmp_path):
        creator = _flow_creator(tmp_path)
        Path(creator.config.project_root).mkdir(parents=True)
        with patch("flutter_scaffold.utils.prompts.confirm_overwrite", return_value=False):
            assert creator.create() is False
        creator.console.print.assert_called_with("[yellow]已取消[/yellow]")

    def test_render_templates_failure(self, tmp_path):
        creator = _flow_creator(tmp_path)
        with patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
            ProjectCreator, "_render_templates", return_value=False
        ):
            assert creator.create() is False

    def test_apply_uac_failure(self, tmp_path):
        creator = _flow_creator(tmp_path)
        with patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
            ProjectCreator, "_render_templates", return_value=True
        ), patch.object(ProjectCreator, "_apply_uac_level", return_value=False):
            assert creator.create() is False

    def test_icon_generated_when_icon_path_set(self, tmp_path):
        creator = _flow_creator(tmp_path, icon_path="icon.png")
        with patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
            ProjectCreator, "_render_templates", return_value=True
        ), patch.object(ProjectCreator, "_apply_uac_level", return_value=True), patch.object(
            creator.icon_generator, "generate"
        ) as generate, patch(
            "flutter_scaffold.utils.get_flutter_dependency_versions", return_value={}
        ):
            assert creator.create() is True
        generate.assert_called_once_with("icon.png", Path(creator.config.project_root), "demo_app")

    def test_pub_get_failure(self, tmp_path):
        creator = _flow_creator(tmp_path, auto_deps=True)
        with patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
            ProjectCreator, "_render_templates", return_value=True
        ), patch.object(ProjectCreator, "_apply_uac_level", return_value=True), patch.object(
            ProjectCreator, "_flutter_pub_get", return_value=False
        ), patch("flutter_scaffold.utils.get_flutter_dependency_versions", return_value={}):
            assert creator.create() is False

    def test_analyze_failure(self, tmp_path):
        creator = _flow_creator(tmp_path, verify_analyze=True)
        with patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
            ProjectCreator, "_render_templates", return_value=True
        ), patch.object(ProjectCreator, "_apply_uac_level", return_value=True), patch.object(
            ProjectCreator, "_flutter_analyze", return_value=False
        ), patch("flutter_scaffold.utils.get_flutter_dependency_versions", return_value={}):
            assert creator.create() is False

    def test_probe_success_sets_missing_env(self, tmp_path):
        creator = _flow_creator(tmp_path, network_probe=True)
        probe = SimpleNamespace(
            success=True, user_friendly_error=None, source_used="mirror", latency_ms=12
        )
        env_key = "FSC_COV_TEST_KEY_2026"
        os.environ.pop(env_key, None)
        try:
            with patch("asyncio.run", return_value=probe), patch(
                "flutter_scaffold.utils.network.ProbeCache"
            ), patch(
                "flutter_scaffold.creators.project.setup_network_env",
                return_value={env_key: "value"},
            ), patch.object(ProjectCreator, "_run_flutter_create", return_value=True), patch.object(
                ProjectCreator, "_render_templates", return_value=True
            ), patch.object(ProjectCreator, "_apply_uac_level", return_value=True), patch(
                "flutter_scaffold.utils.get_flutter_dependency_versions", return_value={}
            ):
                assert creator.create() is True
            assert os.environ[env_key] == "value"
        finally:
            os.environ.pop(env_key, None)


class TestWritePubspecMerge:
    def _creator(self, tmp_path):
        (tmp_path / "tpl").mkdir(parents=True, exist_ok=True)
        return ProjectCreator(
            ProjectConfig(name="proj", path=str(tmp_path), template=str(tmp_path / "tpl")),
            MagicMock(),
        )

    def test_missing_deps_file_is_noop(self, tmp_path):
        creator = self._creator(tmp_path)
        creator._write_pubspec()
        assert not (Path(creator.config.project_root) / "pubspec.yaml").exists()

    def test_merge_replaces_material_ui_and_injects_versions(self, tmp_path):
        creator = self._creator(tmp_path)
        (tmp_path / "tpl" / "pubspec_deps.yaml").write_text(
            "dependencies:\n  intl:\n  dio: auto\n  custom_pkg: ^2.0.0\n"
            "dev_dependencies:\n  build_runner: ^2.0.0\n",
            encoding="utf-8",
        )
        project_root = Path(creator.config.project_root)
        project_root.mkdir(parents=True)
        (project_root / "pubspec.yaml").write_text(
            "dependencies:\n  material_ui: ^1.0.0\n  flutter:\n    sdk: flutter\n",
            encoding="utf-8",
        )
        with patch(
            "flutter_scaffold.utils.get_flutter_dependency_versions",
            return_value={"intl": "^0.19.0", "dio": "^5.0.0", "provider": "^6.0.0"},
        ):
            creator._write_pubspec()
        data = yaml.safe_load((project_root / "pubspec.yaml").read_text(encoding="utf-8"))
        assert "material_ui" not in data["dependencies"]
        assert data["dependencies"]["intl"] == "^0.19.0"
        assert data["dependencies"]["dio"] == "^5.0.0"
        assert data["dependencies"]["custom_pkg"] == "^2.0.0"
        assert data["dependencies"]["provider"] == "^6.0.0"
        assert data["dependencies"]["flutter"] == {"sdk": "flutter"}
        assert data["dev_dependencies"]["build_runner"] == "^2.0.0"

    def test_no_existing_pubspec_creates_one(self, tmp_path):
        creator = self._creator(tmp_path)
        (tmp_path / "tpl" / "pubspec_deps.yaml").write_text(
            "dependencies:\n  intl:\n", encoding="utf-8"
        )
        Path(creator.config.project_root).mkdir(parents=True)
        with patch(
            "flutter_scaffold.utils.get_flutter_dependency_versions",
            return_value={"intl": "^0.19.0"},
        ):
            creator._write_pubspec()
        data = yaml.safe_load(
            (Path(creator.config.project_root) / "pubspec.yaml").read_text(encoding="utf-8")
        )
        assert data["dependencies"]["intl"] == "^0.19.0"


class TestFlutterPubGetDiagnostics:
    def test_unparsed_failure_prints_stderr(self, tmp_path):
        creator = _flow_creator(tmp_path)
        with patch.object(creator, "_find_flutter", return_value="flutter"), patch(
            "flutter_scaffold.creators.project.subprocess.run",
            return_value=SimpleNamespace(returncode=1, stdout="", stderr="raw boom"),
        ), patch("flutter_scaffold.creators.project.parse_pubget_output", return_value=[]), patch(
            "flutter_scaffold.creators.project.console"
        ) as global_console:
            assert creator._flutter_pub_get() is False
        global_console.print.assert_called_with("raw boom")


class TestRunFlutterCreateNonWindows:
    def test_non_windows_failure_prints_stderr(self, tmp_path):
        creator = _flow_creator(tmp_path)
        with patch.object(sys, "platform", "linux"), patch.object(
            creator, "_find_flutter", return_value="flutter"
        ), patch(
            "flutter_scaffold.creators.project.subprocess.run",
            return_value=SimpleNamespace(returncode=1, stdout="", stderr="nix boom"),
        ), patch("flutter_scaffold.creators.project.console") as global_console:
            assert creator._run_flutter_create() is False
        global_console.print.assert_called_with("nix boom")


class TestApplyUacLevelBranches:
    def _creator_with_cmake(self, tmp_path, content):
        creator = _flow_creator(tmp_path, uac_level="highestAvailable")
        cmake = Path(creator.config.project_root) / "windows" / "runner" / "CMakeLists.txt"
        cmake.parent.mkdir(parents=True)
        cmake.write_text(content, encoding="utf-8")
        return creator, cmake

    def test_commented_block_is_activated_and_link_flags_replaced(self, tmp_path):
        content = (
            "#set_target_properties(${BINARY_NAME} PROPERTIES\n"
            "#    LINK_FLAGS \"/MANIFESTUAC:\\\"level='asInvoker' uiAccess='false'\\\"\"\n"
            ")\n"
        )
        creator, cmake = self._creator_with_cmake(tmp_path, content)
        assert creator._apply_uac_level() is True
        new_content = cmake.read_text(encoding="utf-8")
        assert "highestAvailable" in new_content
        assert "#set_target_properties" not in new_content

    def test_commented_block_without_link_flags_drops_close_paren(self, tmp_path):
        creator, cmake = self._creator_with_cmake(
            tmp_path, "#set_target_properties(${BINARY_NAME} PROPERTIES\n#)\n"
        )
        assert creator._apply_uac_level() is True
        assert "#)" not in cmake.read_text(encoding="utf-8")

    def test_active_block_link_flags_updated(self, tmp_path):
        content = (
            "set_target_properties(${BINARY_NAME} PROPERTIES\n"
            "    LINK_FLAGS \"/MANIFESTUAC:\\\"level='asInvoker' uiAccess='false'\\\"\"\n"
            ")\n"
        )
        creator, cmake = self._creator_with_cmake(tmp_path, content)
        assert creator._apply_uac_level() is True
        new_content = cmake.read_text(encoding="utf-8")
        assert "highestAvailable" in new_content
        assert "asInvoker" not in new_content

    def test_read_error_returns_false(self, tmp_path):
        creator, _cmake = self._creator_with_cmake(tmp_path, "set_target_properties(x)\n")
        with patch.object(Path, "read_text", side_effect=OSError("denied")), patch(
            "flutter_scaffold.creators.project.print_error"
        ) as print_error:
            assert creator._apply_uac_level() is False
        print_error.assert_called_once()


class TestRenderSkelSuffix:
    def test_skel_suffix_removed_and_content_rendered(self, tmp_path):
        tpl = tmp_path / "tpl"
        skel = tpl / "skel"
        skel.mkdir(parents=True)
        (skel / "main.dart.skel").write_text("void main() {}\n", encoding="utf-8")
        config = ProjectConfig(
            name="demo_app",
            organization="com.demo",
            path=str(tmp_path / "parent"),
            template=str(tpl),
        )
        creator = ProjectCreator(config, MagicMock())
        with patch("flutter_scaffold.creators.project.TemplateManager") as tm:
            tm.return_value.get_template.return_value = None
            assert creator._render_templates() is True
        written = (Path(config.project_root) / "main.dart").read_text(encoding="utf-8")
        assert written == "void main() {}\n"
        assert creator.stats["files"] == 1


class TestShowDryRunTreeWithFiles:
    def test_lists_skel_files_when_template_exists(self):
        config = ProjectConfig(name="demo_app", organization="com.demo", template="base_mvvm")
        creator = ProjectCreator(config, MagicMock())
        with patch("flutter_scaffold.creators.project.console") as global_console:
            creator._show_dry_run_tree()
        assert global_console.print.call_count == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
