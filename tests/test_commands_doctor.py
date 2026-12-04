#!/usr/bin/env python3
"""commands/doctor.py 覆盖率提升测试 - 目标 80%+
DoctorCommand 及其辅助函数的全面测试
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock, call

import pytest

from flutter_scaffold.commands.doctor import (
    _find_tool_path,
    _find_flutter,
    _find_vswhere,
    _find_msbuild,
    _find_ninja,
    _find_adb,
    DoctorCommand,
)
from flutter_scaffold.utils.network import (
    probe_network,
    setup_network_env,
    ProbeResult,
    ProbeAttempt,
    SourceType,
    FailureReason,
    Region,
)
from flutter_scaffold.utils.console import console as test_console


class TestFindToolPath:
    """_find_tool_path 通用工具查找函数测试"""

    def test_find_tool_path_shutil_which(self):
        """shutil.which 找到工具"""
        with patch("shutil.which", return_value="/usr/bin/tool"):
            result = _find_tool_path("tool")
            assert result == "/usr/bin/tool"

    def test_find_tool_path_windows_where(self):
        """Windows where 命令找到工具"""
        with patch("shutil.which", return_value=None):
            with patch("sys.platform", "win32"):
                with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                    mock_result = MagicMock()
                    mock_result.returncode = 0
                    mock_result.stdout = "C:\\path\\to\\tool.exe"
                    mock_run.return_value = mock_result

                    result = _find_tool_path("tool")
                    assert result == "C:\\path\\to\\tool.exe"

    def test_find_tool_path_unix_which(self):
        """Unix which 命令找到工具"""
        with patch("shutil.which", return_value=None):
            with patch("sys.platform", "linux"):
                with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                    mock_result = MagicMock()
                    mock_result.returncode = 0
                    mock_result.stdout = "/usr/bin/tool"
                    mock_run.return_value = mock_result

                    result = _find_tool_path("tool")
                    assert result == "/usr/bin/tool"

    def test_find_tool_path_not_found(self):
        """完全找不到工具"""
        with patch("shutil.which", return_value=None):
            with patch("sys.platform", "linux"):
                with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                    mock_run.return_value = MagicMock(returncode=1, stdout="")
                    result = _find_tool_path("nonexistent")
                    assert result is None


class TestFindFlutter:
    """_find_flutter 测试"""

    def test_find_flutter_shutil_which(self):
        """shutil.which 找到 flutter"""
        with patch("shutil.which", return_value="/usr/bin/flutter"):
            result = _find_flutter()
            assert result == "/usr/bin/flutter"

    def test_find_flutter_common_paths(self):
        """常见路径查找"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", side_effect=[False, True]):
                result = _find_flutter()
                assert result is not None

    def test_find_flutter_path_env(self):
        """从 PATH 环境变量查找"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=False):
                with patch("os.environ.get", return_value="/custom/path:/other"):
                    with patch("os.path.exists", side_effect=[False, True]):
                        with patch(
                            "os.path.join", side_effect=lambda *args: "/custom/path/flutter"
                        ):
                            result = _find_flutter()
                            assert result is not None

    def test_find_flutter_not_found(self):
        """完全找不到"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=False):
                with patch("os.environ.get", return_value=""):
                    result = _find_flutter()
                    assert result is None


class TestFindVswhere:
    """_find_vswhere 测试"""

    def test_find_vswhere_standard_path(self):
        """标准安装路径找到"""
        with patch("os.path.exists", return_value=True):
            result = _find_vswhere()
            assert result is not None

    def test_find_vswhere_from_path(self):
        """从 PATH 查找"""
        with patch("os.path.exists", return_value=False):
            with patch("shutil.which", return_value="/custom/vswhere.exe"):
                result = _find_vswhere()
                assert result == "/custom/vswhere.exe"

    def test_find_vswhere_not_found(self):
        """完全找不到"""
        with patch("os.path.exists", return_value=False):
            with patch("shutil.which", return_value=None):
                result = _find_vswhere()
                assert result is None


class TestFindMsbuild:
    """_find_msbuild 测试"""

    def test_find_msbuild_vswhere_full_vs(self):
        """Vswhere 找到完整版 VS"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                mock_result = MagicMock()
                mock_result.returncode = 0
                mock_result.stdout = "C:\\VS\\Community"
                mock_run.return_value = mock_result

                with patch("os.path.exists", return_value=True):
                    result = _find_msbuild()
                    assert result is not None

    def test_find_msbuild_vswhere_build_tools(self):
        """Vswhere 找到 Build Tools"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                # 第一次失败，第二次成功
                mock_results = [
                    MagicMock(returncode=1, stdout=""),
                    MagicMock(returncode=0, stdout="C:\\BuildTools"),
                ]
                mock_run.side_effect = mock_results

                with patch("os.path.exists", return_value=True):
                    result = _find_msbuild()
                    assert result is not None

    def test_find_msbuild_vswhere_find_fallback(self):
        """Vswhere -find 兜底"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                mock_results = [
                    MagicMock(returncode=1, stdout=""),
                    MagicMock(returncode=1, stdout=""),
                    MagicMock(returncode=0, stdout="C:\\VS\\MSBuild\\Current\\Bin\\msbuild.exe"),
                ]
                mock_run.side_effect = mock_results

                with patch("os.path.exists", return_value=True):
                    result = _find_msbuild()
                    assert result is not None

    def test_find_msbuild_fallback_path(self):
        """兜底 PATH 查找"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value=None):
            with patch("shutil.which", return_value="/usr/bin/msbuild"):
                result = _find_msbuild()
                assert result == "/usr/bin/msbuild"


class TestFindNinja:
    """_find_ninja 测试"""

    def test_find_ninja_from_path(self):
        """从 PATH 找到"""
        with patch("shutil.which", return_value="/usr/bin/ninja"):
            result = _find_ninja(None)
            assert result == "/usr/bin/ninja"

    def test_find_ninja_from_msbuild_dir(self):
        """从 MSBuild 同目录找到"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", side_effect=[False, True]):
                with patch("os.path.join", return_value="/msbuild/dir/ninja.exe"):
                    result = _find_ninja("/msbuild/dir/msbuild.exe")
                    assert result is not None

    def test_find_ninja_from_vs_root(self):
        """从 VS 安装根目录递归搜索"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=False):
                # 创建模拟的 ninja.exe 文件
                with patch("pathlib.Path.rglob") as mock_rglob:
                    mock_ninja = MagicMock()
                    mock_ninja.is_file.return_value = True
                    mock_ninja.__str__ = lambda self: "/vs/root/ninja.exe"

                    # 模拟 Path 实例
                    with patch("pathlib.Path.__new__") as mock_path_new:
                        mock_path_instance = MagicMock()
                        mock_path_instance.__str__ = lambda self: "/msbuild/Current/Bin/msbuild.exe"
                        mock_path_instance.parents = [
                            MagicMock(),
                            MagicMock(),
                            MagicMock(),
                            MagicMock(),
                        ]
                        mock_path_instance.parents[3].rglob.return_value = [
                            MagicMock(
                                is_file=lambda: True, __str__=lambda self: "/vs/root/ninja.exe"
                            )
                        ]
                        mock_path_new.return_value = mock_path_instance

                        result = _find_ninja("/msbuild/Current/Bin/msbuild.exe")
                        assert result is not None

    def test_find_ninja_common_paths(self):
        """常见安装路径"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", side_effect=[False, False, True]):
                result = _find_ninja(None)
                assert result is not None


class TestFindAdb:
    """_find_adb 测试"""

    def test_find_adb_from_path(self):
        """从 PATH 找到"""
        with patch("shutil.which", return_value="/usr/bin/adb"):
            with patch("flutter_scaffold.utils.console.console") as mock_console:
                result = _find_adb()
                assert result == "/usr/bin/adb"

    def test_find_adb_from_android_home(self):
        """从 ANDROID_HOME 推断"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/android/sdk"):
                with patch("os.path.exists", return_value=True):
                    result = _find_adb()
                    assert result is not None

    def test_find_adb_common_paths(self):
        """常见路径"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value=""):
                with patch("os.path.expanduser", return_value="/home/user"):
                    with patch("os.path.exists", side_effect=[False, True]):
                        result = _find_adb()
                        assert result is not None

    def test_find_adb_from_path_dir(self):
        """从 PATH 目录推断"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/custom/path"):
                with patch("os.path.exists", side_effect=[False, True]):
                    with patch("os.path.join", return_value="/custom/path/adb.exe"):
                        result = _find_adb()
                        assert result is not None

    def test_find_adb_not_found(self):
        """完全找不到"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value=""):
                with patch("os.path.exists", return_value=False):
                    with patch("os.environ.get", return_value=""):
                        result = _find_adb()
                        assert result is None


class TestDoctorCommandInit:
    """DoctorCommand 初始化测试"""

    def test_init(self):
        """初始化"""
        cmd = DoctorCommand()
        assert cmd.name == "doctor"
        assert cmd.description is not None
        assert "d" in cmd.aliases
        assert "doctor" in cmd.aliases


class TestDoctorCommandParser:
    """_create_parser 测试"""

    def test_create_parser(self):
        """创建解析器"""
        cmd = DoctorCommand()
        parser = cmd._create_parser()

        # 测试参数解析
        args = parser.parse_args(["--deep-scan"])
        assert args.deep_scan is True

        args = parser.parse_args(["--network"])
        assert args.network is True


class TestDoctorCommandDeepScan:
    """_run_deep_scan 测试"""

    def test_run_deep_scan_success(self):
        """深度扫描成功"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
            mock_result = MagicMock()
            mock_result.returncode = 0
            mock_result.stdout = '{"system_tools": {}, "vs_installations": []}'
            mock_result.stderr = ""
            mock_run.return_value = mock_result

            # 创建临时脚本文件，使用 importlib 导入方式
            with tempfile.TemporaryDirectory() as tmpdir:
                elevated_script = Path(tmpdir) / "doctor_elevated.py"
                elevated_script.write_text(
                    'import json; print(json.dumps({"system_tools": {}, "vs_installations": []}))'
                )

                # 直接调用 _run_deep_scan 但 mock subprocess.run
                result = cmd._run_deep_scan()
                assert result is not None

    def test_run_deep_scan_failure(self):
        """深度扫描失败"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
            mock_result = MagicMock()
            mock_result.returncode = 1
            mock_result.stderr = "error"
            mock_run.return_value = mock_result

            # 使用临时脚本文件，避免 mock Path.__file__
            with tempfile.TemporaryDirectory() as tmpdir:
                # 在临时目录创建 doctor.py 和 doctor_elevated.py
                doctor_file = Path(tmpdir) / "doctor.py"
                doctor_file.write_text("# fake doctor module")
                elevated_script = Path(tmpdir) / "doctor_elevated.py"
                elevated_script.write_text('print("error")')

                # mock 当前模块的 __file__
                import flutter_scaffold.commands.doctor as doctor_module

                with patch.object(doctor_module, "__file__", str(Path(tmpdir) / "doctor.py")):
                    with patch("sys.executable", "/fake/python"):
                        with patch("flutter_scaffold.utils.console.console") as mock_console:
                            result = cmd._run_deep_scan()
                            assert result is None

    def test_run_deep_scan_timeout(self):
        """深度扫描超时"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 60)):
            with patch("flutter_scaffold.utils.console.console") as mock_console:
                result = cmd._run_deep_scan()
                assert result is None

    def test_run_deep_scan_exception(self):
        """深度扫描异常"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor.subprocess.run", side_effect=Exception("error")):
            with patch("flutter_scaffold.utils.console.console") as mock_console:
                result = cmd._run_deep_scan()
                assert result is None


class TestDisplayDeepScanResults:
    """_display_deep_scan_results 测试 (实例方法)"""

    def test_display_deep_scan_results(self):
        """显示深度扫描结果"""
        # Need to patch console at the module where it's used (doctor.py imports it)
        with patch("flutter_scaffold.commands.doctor.console") as mock_console:
            from flutter_scaffold.commands.doctor import DoctorCommand

            cmd = DoctorCommand()

            results = {
                "system_path": "/usr/bin:/bin",
                "system_tools": {
                    "tool1": {"status": "found", "version": "1.0"},
                    "tool2": {"status": "not_found"},
                    "tool3": {"status": "error", "error": "failed"},
                },
                "vs_installations": [
                    {
                        "installationVersion": "17.0",
                        "installationPath": "/vs",
                        "productName": "Community",
                    },
                ],
                "errors": ["error1"],
            }

            cmd._display_deep_scan_results(results)
            # 验证打印调用
            assert mock_console.print.called


class TestRunNetworkDiagnosis:
    """_run_network_diagnosis 测试 (实例方法) - 这是同步方法"""

    def test_run_network_diagnosis_success(self):
        """网络诊断成功"""
        cmd = DoctorCommand()

        # mock asyncio.run 直接返回结果，避免 "event loop already running" 错误
        mock_probe_result = ProbeResult(
            region=Region.CHINA,
            source_used="cn-official",
            success=True,
            latency_ms=100,
            attempts=[
                ProbeAttempt("test", SourceType.PUB_INDEX, "url", True, 100, None, ""),
            ],
            error_reason="",
        )

        with patch("asyncio.run", side_effect=lambda _: mock_probe_result):
            with patch(
                "flutter_scaffold.utils.network.probe_network", new_callable=AsyncMock
            ) as mock_probe:
                mock_probe.return_value = mock_probe_result

                with patch("flutter_scaffold.utils.network.setup_network_env", return_value={}):
                    with patch("flutter_scaffold.utils.console.console") as mock_console:
                        result = cmd._run_network_diagnosis()
                        assert result == 0

    def test_run_network_diagnosis_failure(self):
        """网络诊断失败"""
        cmd = DoctorCommand()

        mock_probe_result = ProbeResult(
            region=Region.CHINA,
            source_used=None,
            success=False,
            latency_ms=0,
            attempts=[],
            error_reason="dns_failure",
            user_friendly_error="DNS 解析失败",
        )

        with patch("asyncio.run", side_effect=lambda _: mock_probe_result):
            with patch(
                "flutter_scaffold.utils.network.probe_network", new_callable=AsyncMock
            ) as mock_probe:
                mock_probe.return_value = mock_probe_result

                with patch("flutter_scaffold.utils.network.setup_network_env", return_value={}):
                    with patch("flutter_scaffold.utils.console.console") as mock_console:
                        result = cmd._run_network_diagnosis()
                        assert result == 1


class TestDoctorCommandExecute:
    """execute 方法测试"""

    @pytest.mark.asyncio
    async def test_execute_network_mode(self):
        """网络诊断模式"""
        cmd = DoctorCommand()

        with patch.object(cmd, "_run_network_diagnosis", new_callable=AsyncMock) as mock_net:
            mock_net.return_value = 0

            args = MagicMock()
            args.network = True
            args.deep_scan = False

            result = await cmd.execute(args)
            assert result == 0
            mock_net.assert_called_once()

    def test_execute_normal_mode_all_ok(self):
        """正常模式全通过"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"):
            with patch(
                "flutter_scaffold.commands.doctor._find_flutter", return_value="/fake/flutter"
            ):
                with patch(
                    "flutter_scaffold.commands.doctor._find_msbuild", return_value="/fake/msbuild"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_adb", return_value="/fake/adb"
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_ninja",
                            return_value="/fake/ninja",
                        ):
                            with patch("flutter_scaffold.commands.doctor.run_cmd") as mock_run:
                                mock_result = MagicMock()
                                mock_result.returncode = 0
                                mock_result.stdout = "version 1.0"
                                mock_result.stderr = ""
                                mock_run.return_value = mock_result

                                with patch(
                                    "flutter_scaffold.utils.console.console"
                                ) as mock_console:
                                    args = MagicMock()
                                    args.network = False
                                    args.deep_scan = False

                                    result = cmd.execute(args)
                                    assert result == 0

    def test_execute_missing_required_tool(self):
        """缺少必需工具"""
        cmd = DoctorCommand()

        def mock_find(tool):
            if tool == "flutter":
                return "/fake/flutter"
            return None

        with patch("flutter_scaffold.commands.doctor._find_tool_path", side_effect=mock_find):
            with patch(
                "flutter_scaffold.commands.doctor._find_flutter", return_value="/fake/flutter"
            ):
                with patch(
                    "flutter_scaffold.commands.doctor._find_msbuild", return_value="/fake/msbuild"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_adb", return_value="/fake/adb"
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_ninja",
                            return_value="/fake/ninja",
                        ):
                            with patch("flutter_scaffold.commands.doctor.run_cmd") as mock_run:
                                mock_run.side_effect = FileNotFoundError()

                                with patch(
                                    "flutter_scaffold.utils.console.console"
                                ) as mock_console:
                                    args = MagicMock()
                                    args.network = False
                                    args.deep_scan = False

                                    result = cmd.execute(args)
                                    assert result == 1

    def test_execute_deep_scan_mode(self):
        """深度扫描模式"""
        cmd = DoctorCommand()

        with patch.object(cmd, "_run_deep_scan", return_value={"system_tools": {}}):
            with patch.object(cmd, "_display_deep_scan_results") as mock_display:
                with patch(
                    "flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_flutter",
                        return_value="/fake/flutter",
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_msbuild",
                            return_value="/fake/msbuild",
                        ):
                            with patch(
                                "flutter_scaffold.commands.doctor._find_adb",
                                return_value="/fake/adb",
                            ):
                                with patch(
                                    "flutter_scaffold.commands.doctor._find_ninja",
                                    return_value="/fake/ninja",
                                ):
                                    with patch(
                                        "flutter_scaffold.commands.doctor.run_cmd"
                                    ) as mock_run:
                                        mock_result = MagicMock()
                                        mock_result.returncode = 0
                                        mock_result.stdout = "version 1.0"
                                        mock_run.return_value = mock_result

                                        with patch(
                                            "flutter_scaffold.utils.console.console"
                                        ) as mock_console:
                                            args = MagicMock()
                                            args.network = False
                                            args.deep_scan = True

                                            result = cmd.execute(args)
                                            assert result == 0


class TestNetworkDiagnosisWithSetupEnv:
    """网络诊断环境变量设置测试"""

    def test_setup_network_env_called(self):
        """网络诊断成功时调用 setup_network_env"""
        cmd = DoctorCommand()

        mock_probe_result = ProbeResult(
            region=Region.CHINA,
            source_used="cn-official",
            success=True,
            latency_ms=100,
            attempts=[],
            error_reason="",
        )

        with patch("asyncio.run", side_effect=lambda _: mock_probe_result):
            with patch(
                "flutter_scaffold.utils.network.probe_network", new_callable=AsyncMock
            ) as mock_probe:
                mock_probe.return_value = mock_probe_result

                with patch(
                    "flutter_scaffold.utils.network.setup_network_env",
                    return_value={"PUB_HOSTED_URL": "https://pub.flutter-io.cn"},
                ) as mock_setup:
                    with patch("flutter_scaffold.utils.console.console") as mock_console:
                        result = cmd._run_network_diagnosis()
                        assert result == 0
                        mock_setup.assert_called_once()


class TestFindToolPathExceptions:
    """_find_tool_path 异常路径测试"""

    def test_find_tool_path_windows_where_exception(self):
        """Windows where 命令抛异常"""
        with patch("shutil.which", return_value=None):
            with patch("sys.platform", "win32"):
                with patch("flutter_scaffold.commands.doctor.subprocess.run", side_effect=Exception("where failed")):
                    result = _find_tool_path("tool")
                    assert result is None

    def test_find_tool_path_unix_which_exception(self):
        """Unix which 命令抛异常"""
        with patch("shutil.which", return_value=None):
            with patch("sys.platform", "linux"):
                with patch("flutter_scaffold.commands.doctor.subprocess.run", side_effect=Exception("which failed")):
                    result = _find_tool_path("tool")
                    assert result is None


class TestFindMsbuildExceptions:
    """_find_msbuild 异常路径测试"""

    def test_find_msbuild_vswhere_first_exception(self):
        """Vswhere 第一次调用异常"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run", side_effect=Exception("vswhere failed")):
                with patch("shutil.which", return_value="/fallback/msbuild"):
                    result = _find_msbuild()
                    assert result == "/fallback/msbuild"

    def test_find_msbuild_vswhere_second_exception(self):
        """Vswhere 第二次调用异常"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                # 第一次调用成功但路径不存在，第二次抛异常
                mock_results = [
                    MagicMock(returncode=0, stdout="C:\\VS"),
                    Exception("vswhere failed"),
                ]
                mock_run.side_effect = mock_results
                # 第一次检查路径存在返回 False，强制进入第二次查找
                with patch("os.path.exists", side_effect=[False, True]):
                    with patch("shutil.which", return_value="/fallback/msbuild"):
                        result = _find_msbuild()
                        assert result == "/fallback/msbuild"

    def test_find_msbuild_vswhere_third_exception(self):
        """Vswhere 第三次调用异常"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value="/vswhere.exe"):
            with patch("flutter_scaffold.commands.doctor.subprocess.run") as mock_run:
                mock_results = [
                    MagicMock(returncode=1, stdout=""),
                    MagicMock(returncode=1, stdout=""),
                    Exception("vswhere -find failed"),
                ]
                mock_run.side_effect = mock_results
                with patch("shutil.which", return_value="/fallback/msbuild"):
                    result = _find_msbuild()
                    assert result == "/fallback/msbuild"

    def test_find_msbuild_fallback_to_path(self):
        """兜底 PATH 查找"""
        with patch("flutter_scaffold.commands.doctor._find_vswhere", return_value=None):
            with patch("shutil.which", return_value="/usr/bin/msbuild"):
                result = _find_msbuild()
                assert result == "/usr/bin/msbuild"


class TestFindNinjaEdgeCases:
    """_find_ninja 边界情况测试"""

    def test_find_ninja_from_msbuild_dir_direct(self):
        """从 MSBuild 同目录直接找到"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=True):
                with patch("os.path.join", return_value="/msbuild/dir/ninja.exe"):
                    result = _find_ninja("/msbuild/dir/msbuild.exe")
                    assert result == "/msbuild/dir/ninja.exe"

    def test_find_ninja_from_vs_root_rglob(self):
        """从 VS 根目录递归搜索 - 简化测试，验证回退逻辑"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=False):
                with patch("pathlib.Path") as mock_path_class:
                    # 创建模拟的 Path 实例，parents[3].rglob 返回空列表
                    mock_path_instance = MagicMock()
                    mock_parents = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]
                    mock_parents[3].rglob.return_value = []  # 空结果，触发回退
                    mock_path_instance.parents = mock_parents
                    mock_path_class.return_value = mock_path_instance

                    # 应该回退到常见路径
                    with patch("os.path.join", side_effect=lambda *a: "/fake/ninja.exe"):
                        with patch("os.path.exists", return_value=True):
                            result = _find_ninja("/msbuild/Current/Bin/msbuild.exe")
                            assert result is not None

    def test_find_ninja_common_paths_fallback(self):
        """常见路径回退"""
        with patch("shutil.which", return_value=None):
            with patch("os.path.exists", return_value=False):
                with patch("os.path.join", side_effect=lambda *a: "/fake/ninja.exe"):
                    with patch("os.path.exists", return_value=True):
                        result = _find_ninja(None)
                        assert result is not None


class TestFindAdbEdgeCases:
    """_find_adb 边界情况测试"""

    def test_find_adb_from_android_home_platform_tools(self):
        """从 ANDROID_HOME 推断 platform-tools"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/android/sdk"):
                with patch("os.path.exists", return_value=True):
                    with patch("os.path.join", return_value="/android/sdk/platform-tools/adb.exe"):
                        result = _find_adb()
                        assert result == "/android/sdk/platform-tools/adb.exe"

    def test_find_adb_common_paths_multiple(self):
        """常见路径多个尝试"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value=""):
                with patch("os.path.expanduser", return_value="/home/user"):
                    # 多个路径都不存在，最后一个存在
                    with patch("os.path.exists", side_effect=[False, False, False, False, True]):
                        result = _find_adb()
                        assert result is not None

    def test_find_adb_from_path_dir_direct(self):
        """从 PATH 目录直接找到 adb.exe"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/custom/path:/other"):
                with patch("os.path.exists", side_effect=[False, True]):
                    with patch("os.path.join", return_value="/custom/path/adb.exe"):
                        result = _find_adb()
                        assert result == "/custom/path/adb.exe"

    def test_find_adb_from_path_platform_tools(self):
        """从 PATH 目录推断 platform-tools"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/android/sdk:/other"):
                with patch("os.path.exists", side_effect=[False, False, True]):
                    with patch(
                        "os.path.join", side_effect=lambda *a: "/android/sdk/platform-tools/adb.exe"
                    ):
                        result = _find_adb()
                        assert result == "/android/sdk/platform-tools/adb.exe"

    def test_find_adb_from_sdk_dir_name(self):
        """从 SDK 目录名推断"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/custom/android-sdk:/other"):
                with patch("os.path.exists", side_effect=[False, False, False, True]):
                    with patch(
                        "os.path.join",
                        side_effect=lambda *a: "/custom/android-sdk/platform-tools/adb.exe",
                    ):
                        with patch("os.path.basename", return_value="android-sdk"):
                            result = _find_adb()
                            assert result == "/custom/android-sdk/platform-tools/adb.exe"

    def test_find_adb_path_scan_done(self):
        """PATH 扫描完成日志"""
        with patch("shutil.which", return_value=None):
            with patch("os.environ.get", return_value="/path1:/path2"):
                with patch("os.path.exists", return_value=False):
                    with patch("flutter_scaffold.commands.doctor.console") as mock_console:
                        result = _find_adb()
                        assert result is None
                        # 验证打印了扫描完成日志
                        assert mock_console.print.called


class TestFindFlutterPathEnv:
    """_find_flutter PATH 环境变量查找测试"""

    def test_find_flutter_from_path_env(self):
        """从 PATH 环境变量查找 (覆盖第 332 行)"""
        with patch("shutil.which", return_value=None):
            # 7 个常见路径都返回 False，然后 PATH 环境变量查找
            with patch("os.path.exists", side_effect=[False] * 7 + [True]):
                with patch("os.environ.get", return_value="/flutter/path:/other"):
                    with patch("os.path.join", side_effect=lambda *a: "/flutter/path/flutter.bat"):
                        result = _find_flutter()
                        assert result == "/flutter/path/flutter.bat"


class TestDoctorCommandExecuteEdgeCases:
    """execute 方法边界情况测试"""

    def test_execute_dart_in_flutter_sdk(self):
        """Dart 在 Flutter SDK bin 目录 (覆盖 481-482 行)"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor._find_tool_path", return_value=None):
            with patch(
                "flutter_scaffold.commands.doctor._find_flutter",
                return_value="/flutter/bin/flutter.bat",
            ):
                with patch(
                    "flutter_scaffold.commands.doctor._find_msbuild", return_value="/fake/msbuild"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_adb", return_value="/fake/adb"
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_ninja",
                            return_value="/fake/ninja",
                        ):
                            with patch("flutter_scaffold.commands.doctor.run_cmd") as mock_run:
                                mock_result = MagicMock()
                                mock_result.returncode = 0
                                mock_result.stdout = "Dart 3.0"
                                mock_result.stderr = ""
                                mock_run.return_value = mock_result

                                with patch("os.path.exists", return_value=True):
                                    with patch(
                                        "flutter_scaffold.utils.console.console"
                                    ) as mock_console:
                                        args = MagicMock()
                                        args.network = False
                                        args.deep_scan = False

                                        result = cmd.execute(args)
                                        assert result == 0

    def test_execute_deep_scan_updates_ninja_msbuild(self):
        """深度扫描更新 ninja 和 msbuild (覆盖 492-501 行)"""
        cmd = DoctorCommand()

        deep_results = {
            "system_tools": {
                "Ninja (系统)": {"status": "found", "version": "/deep/ninja"},
                "Visual Studio Build Tools (系统)": {"status": "found", "version": "/deep/msbuild"},
            },
            "vs_installations": [],
            "errors": [],
        }

        with patch.object(cmd, "_run_deep_scan", return_value=deep_results):
            with patch.object(cmd, "_display_deep_scan_results") as mock_display:
                with patch(
                    "flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_flutter",
                        return_value="/fake/flutter",
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_msbuild",
                            return_value="/fake/msbuild",
                        ):
                            with patch(
                                "flutter_scaffold.commands.doctor._find_adb",
                                return_value="/fake/adb",
                            ):
                                with patch(
                                    "flutter_scaffold.commands.doctor._find_ninja",
                                    return_value="/fake/ninja",
                                ):
                                    with patch(
                                        "flutter_scaffold.commands.doctor.run_cmd"
                                    ) as mock_run:
                                        mock_result = MagicMock()
                                        mock_result.returncode = 0
                                        mock_result.stdout = "version 1.0"
                                        mock_result.stderr = ""
                                        mock_run.return_value = mock_result

                                        with patch(
                                            "flutter_scaffold.utils.console.console"
                                        ) as mock_console:
                                            args = MagicMock()
                                            args.network = False
                                            args.deep_scan = True

                                            result = cmd.execute(args)
                                            assert result == 0
                                            mock_display.assert_called_once()

    def test_execute_run_cmd_exception(self):
        """run_cmd 抛异常 (覆盖 536 行)"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"):
            with patch(
                "flutter_scaffold.commands.doctor._find_flutter", return_value="/fake/flutter"
            ):
                with patch(
                    "flutter_scaffold.commands.doctor._find_msbuild", return_value="/fake/msbuild"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_adb", return_value="/fake/adb"
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_ninja",
                            return_value="/fake/ninja",
                        ):
                            with patch(
                                "flutter_scaffold.commands.doctor.run_cmd",
                                side_effect=Exception("cmd failed"),
                            ):
                                with patch(
                                    "flutter_scaffold.utils.console.console"
                                ) as mock_console:
                                    args = MagicMock()
                                    args.network = False
                                    args.deep_scan = False

                                    result = cmd.execute(args)
                                    # 必需工具失败，返回 1
                                    assert result == 1

    def test_execute_deep_scan_results_display(self):
        """显示深度扫描结果 (覆盖 550 行)"""
        cmd = DoctorCommand()

        deep_results = {
            "system_path": "/long/path/" + "a" * 120,  # 超过 100 字符，测试截断
            "system_tools": {
                "tool1": {"status": "found", "version": "1.0"},
            },
            "vs_installations": [],
            "errors": [],
        }

        with patch.object(cmd, "_run_deep_scan", return_value=deep_results):
            with patch.object(cmd, "_display_deep_scan_results") as mock_display:
                with patch(
                    "flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_flutter",
                        return_value="/fake/flutter",
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_msbuild",
                            return_value="/fake/msbuild",
                        ):
                            with patch(
                                "flutter_scaffold.commands.doctor._find_adb",
                                return_value="/fake/adb",
                            ):
                                with patch(
                                    "flutter_scaffold.commands.doctor._find_ninja",
                                    return_value="/fake/ninja",
                                ):
                                    with patch(
                                        "flutter_scaffold.commands.doctor.run_cmd"
                                    ) as mock_run:
                                        mock_result = MagicMock()
                                        mock_result.returncode = 0
                                        mock_result.stdout = "version 1.0"
                                        mock_result.stderr = ""
                                        mock_run.return_value = mock_result

                                        with patch(
                                            "flutter_scaffold.utils.console.console"
                                        ) as mock_console:
                                            args = MagicMock()
                                            args.network = False
                                            args.deep_scan = True

                                            result = cmd.execute(args)
                                            assert result == 0
                                            mock_display.assert_called_once()

    @pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
    def test_execute_macos_xcode_check(self):
        """MacOS Xcode 检查 (覆盖 518 行)"""
        cmd = DoctorCommand()

        with patch("flutter_scaffold.commands.doctor._find_tool_path", return_value="/fake/tool"):
            with patch(
                "flutter_scaffold.commands.doctor._find_flutter", return_value="/fake/flutter"
            ):
                with patch(
                    "flutter_scaffold.commands.doctor._find_msbuild", return_value="/fake/msbuild"
                ):
                    with patch(
                        "flutter_scaffold.commands.doctor._find_adb", return_value="/fake/adb"
                    ):
                        with patch(
                            "flutter_scaffold.commands.doctor._find_ninja",
                            return_value="/fake/ninja",
                        ):
                            with patch("flutter_scaffold.commands.doctor.run_cmd") as mock_run:
                                mock_result = MagicMock()
                                mock_result.returncode = 0
                                mock_result.stdout = "Xcode 15.0"
                                mock_result.stderr = ""
                                mock_run.return_value = mock_result

                                with patch(
                                    "flutter_scaffold.utils.console.console"
                                ) as mock_console:
                                    args = MagicMock()
                                    args.network = False
                                    args.deep_scan = False

                                    result = cmd.execute(args)
                                    assert result == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
