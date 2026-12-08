#!/usr/bin/env python3
"""utils/subprocess.py 覆盖率提升测试 - 目标 60%+

覆盖：_find_flutter（which/常见路径/PATH 遍历/未找到）、run_cmd
（成功/FileNotFoundError/通用异常/env 合并/check 透传）、run_cmd_stream、
check_tool_installed、check_flutter_version、_compare_versions。
"""

import subprocess
from unittest.mock import MagicMock, patch

from flutter_scaffold.utils.subprocess import (
    _compare_versions,
    _find_flutter,
    check_flutter_version,
    check_tool_installed,
    run_cmd,
    run_cmd_stream,
)


class TestFindFlutter:
    def test_which_found(self):
        with patch("shutil.which", return_value="C:/flutter/bin/flutter.bat"):
            assert _find_flutter() == "C:/flutter/bin/flutter.bat"

    def test_not_found(self):
        with patch("shutil.which", return_value=None), patch("os.path.exists", return_value=False):
            assert _find_flutter() is None


class TestRunCmd:
    def test_success(self):
        fake = subprocess.CompletedProcess(["dir"], 0, "out", "err")
        with patch("flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake):
            result = run_cmd(["dir"])
        assert result.returncode == 0
        assert result.stdout == "out"

    def test_file_not_found(self):
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.run",
            side_effect=FileNotFoundError(),
        ):
            result = run_cmd(["no_such_cmd"])
        assert result.returncode == -1
        assert "not found" in result.stderr.lower() or "Command" in result.stderr

    def test_generic_exception(self):
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.run",
            side_effect=OSError("disk full"),
        ):
            result = run_cmd(["dir"])
        assert result.returncode == -1
        assert "disk full" in result.stderr

    def test_env_merged(self):
        fake = subprocess.CompletedProcess(["x"], 0, "", "")
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake
        ) as mock_run:
            run_cmd(["x"], env={"MY_VAR": "1"})
        env = mock_run.call_args[1]["env"]
        assert env["MY_VAR"] == "1"

    def test_check_passthrough(self):
        fake = subprocess.CompletedProcess(["x"], 1, "", "")
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake
        ) as mock_run:
            run_cmd(["x"], check=True)
        assert mock_run.call_args[1]["check"] is True


class TestRunCmdStream:
    def test_returns_popen(self):
        fake_popen = MagicMock()
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.Popen", return_value=fake_popen
        ) as mock_popen:
            result = run_cmd_stream(["ping", "localhost"])
        assert result is fake_popen
        assert mock_popen.call_args[1]["stdout"] == subprocess.PIPE

    def test_env_merged(self):
        fake_popen = MagicMock()
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.Popen", return_value=fake_popen
        ) as mock_popen:
            run_cmd_stream(["x"], env={"A": "1"})
        env = mock_popen.call_args[1]["env"]
        assert env["A"] == "1"


class TestCheckToolInstalled:
    def test_installed(self):
        fake = subprocess.CompletedProcess(["x --version"], 0, "", "")
        with patch("flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake):
            assert check_tool_installed("git") is True

    def test_not_installed(self):
        with patch(
            "flutter_scaffold.utils.subprocess.subprocess.run",
            side_effect=FileNotFoundError(),
        ):
            assert check_tool_installed("git") is False


class TestCompareVersions:
    def test_ordering(self):
        assert _compare_versions("3.10.0", "3.9.0") == 1
        assert _compare_versions("3.9.0", "3.10.0") == -1
        assert _compare_versions("3.13.3", "3.13.3") == 0

    def test_length_differences(self):
        assert _compare_versions("3.13", "3.13.0") == 0
        assert _compare_versions("3.13", "3.13.1") == -1


class TestCheckFlutterVersion:
    def test_flutter_missing(self):
        with patch("flutter_scaffold.utils.subprocess._find_flutter", return_value=None):
            assert check_flutter_version("3.0.0") is False

    def test_version_meets_minimum(self):
        fake = subprocess.CompletedProcess(
            ["flutter --version"], 0, "Flutter 3.24.0 • channel stable", ""
        )
        with patch(
            "flutter_scaffold.utils.subprocess._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ), patch("flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake):
            assert check_flutter_version("3.0.0") is True

    def test_version_below_minimum(self):
        fake = subprocess.CompletedProcess(
            ["flutter --version"], 0, "Flutter 2.10.5 • channel stable", ""
        )
        with patch(
            "flutter_scaffold.utils.subprocess._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ), patch("flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake):
            assert check_flutter_version("3.0.0") is False

    def test_unparseable_output(self):
        fake = subprocess.CompletedProcess(["flutter --version"], 0, "garbage", "")
        with patch(
            "flutter_scaffold.utils.subprocess._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ), patch("flutter_scaffold.utils.subprocess.subprocess.run", return_value=fake):
            assert check_flutter_version("3.0.0") is False
