#!/usr/bin/env python3
"""commands/doctor_elevated.py 覆盖率测试

高权限扫描子进程：HKLM 系统 PATH、系统级工具扫描、VS 安装扫描、main() JSON 输出。
全部通过 mock 完成模拟，不依赖管理员权限。
"""

import json
from unittest.mock import MagicMock, patch

from flutter_scaffold.commands import doctor_elevated as de


class TestGetSystemPathFromRegistry:
    """HKLM 系统 PATH 读取（patch 模块本地的 winreg，跨平台可跑）"""

    def _fake_winreg(self):
        fake = MagicMock()
        fake.OpenKey.return_value = MagicMock()  # 上下文管理器
        fake.QueryValueEx.return_value = ("C:\\SystemTools\\Path", 2)
        return fake

    def test_success(self):
        with patch.object(de, "_winreg", self._fake_winreg()):
            result = de.get_system_path_from_registry()
        assert result == "C:\\SystemTools\\Path"

    def test_failure_returns_error_string(self):
        fake = MagicMock()
        fake.OpenKey.side_effect = OSError("拒绝访问")
        with patch.object(de, "_winreg", fake):
            result = de.get_system_path_from_registry()
        assert result.startswith("ERROR:")
        assert "拒绝访问" in result

    def test_posix_guard(self):
        """Winreg 不可用（POSIX）→ 返回 ERROR 而非崩溃（NEVER-047 污染教训的作用域化）"""
        with patch.object(de, "_winreg", None):
            result = de.get_system_path_from_registry()
        assert result.startswith("ERROR:")


class TestScanSystemTools:
    """系统级工具扫描（found / not_found / error 三态）"""

    def test_mixed_results(self):
        responses = iter(
            [
                MagicMock(returncode=0, stdout="MSBuild 17.9", stderr=""),  # msbuild
                MagicMock(returncode=0, stdout="", stderr="cmake version 3.28"),  # cmake 走 stderr
                MagicMock(returncode=1, stdout="", stderr=""),  # ninja 未找到
                MagicMock(returncode=0, stdout="git version 2.47", stderr=""),  # git
                MagicMock(returncode=0, stdout="3.14.0", stderr=""),  # python
            ]
        )

        def fake_run(_cmd, **_kwargs):
            return next(responses)

        with patch.object(de, "run_cmd", side_effect=fake_run):
            tools = de.scan_system_tools("C:\\SystemPath")

        assert tools["Visual Studio Build Tools (系统)"] == {
            "status": "found",
            "version": "MSBuild 17.9",
        }
        assert tools["CMake (系统)"] == {"status": "found", "version": "cmake version 3.28"}
        assert tools["Ninja (系统)"] == {"status": "not_found"}
        assert tools["Git (系统)"] == {"status": "found", "version": "git version 2.47"}
        assert tools["Python (系统)"] == {"status": "found", "version": "3.14.0"}

    def test_env_path_injected(self):
        """扫描时使用传入的 system_path 作为子进程 PATH"""
        seen = {}

        def fake_run(_cmd, **kwargs):
            seen["env"] = kwargs.get("env")
            return MagicMock(returncode=0, stdout="1.0", stderr="")

        with patch.object(de, "run_cmd", side_effect=fake_run):
            de.scan_system_tools("C:\\InjectedPath")

        assert seen["env"]["PATH"] == "C:\\InjectedPath"

    def test_exception_captured(self):
        with patch.object(de, "run_cmd", side_effect=Exception("boom")):
            tools = de.scan_system_tools("X")
        assert tools["Visual Studio Build Tools (系统)"] == {"status": "error", "error": "boom"}


class TestScanVsInstallations:
    """VS 安装扫描（vswhere）"""

    def test_vswhere_missing_returns_empty(self):
        with patch("os.path.exists", return_value=False):
            assert de.scan_vs_installations() == []

    def test_vswhere_returns_json_list(self):
        data = [
            {"installationName": "Visual Studio Community 2022"},
            {"installationName": "Build Tools"},
        ]
        mock_result = MagicMock(returncode=0, stdout=json.dumps(data))
        with patch("os.path.exists", return_value=True), patch(
            "subprocess.run", return_value=mock_result
        ):
            assert de.scan_vs_installations() == data

    def test_vswhere_nonzero_returns_empty(self):
        mock_result = MagicMock(returncode=2, stdout="")
        with patch("os.path.exists", return_value=True), patch(
            "subprocess.run", return_value=mock_result
        ):
            assert de.scan_vs_installations() == []

    def test_vswhere_bad_json_returns_empty(self):
        mock_result = MagicMock(returncode=0, stdout="{not json")
        with patch("os.path.exists", return_value=True), patch(
            "subprocess.run", return_value=mock_result
        ):
            assert de.scan_vs_installations() == []


class TestMain:
    """main() 编排与 JSON 输出"""

    def test_main_full_success(self, capsys):
        with patch.object(de, "get_system_path_from_registry", return_value="C:\\P"), patch.object(
            de, "scan_system_tools", return_value={"T": {"status": "found"}}
        ), patch.object(de, "scan_vs_installations", return_value=[{"v": 1}]):
            rc = de.main()
        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["system_path"] == "C:\\P"
        assert payload["system_tools"]["T"]["status"] == "found"
        assert payload["vs_installations"] == [{"v": 1}]
        assert payload["errors"] == []

    def test_main_path_error_skips_tool_scan(self, capsys):
        """PATH 读取失败时跳过工具扫描，不产生 errors 条目"""
        with patch.object(
            de, "get_system_path_from_registry", return_value="ERROR: denied"
        ), patch.object(de, "scan_system_tools", return_value={}) as mock_scan, patch.object(
            de, "scan_vs_installations", return_value=[]
        ):
            rc = de.main()
        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["system_path"].startswith("ERROR")
        mock_scan.assert_not_called()
        assert payload["errors"] == []

    def test_main_tool_scan_exception_recorded(self, capsys):
        with patch.object(de, "get_system_path_from_registry", return_value="C:\\P"), patch.object(
            de, "scan_system_tools", side_effect=Exception("工具扫描崩了")
        ), patch.object(de, "scan_vs_installations", return_value=[]):
            rc = de.main()
        payload = json.loads(capsys.readouterr().out)
        assert any("扫描系统工具失败" in e for e in payload["errors"])
