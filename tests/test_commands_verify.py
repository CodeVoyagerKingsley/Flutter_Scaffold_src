#!/usr/bin/env python3
"""commands/verify.py 覆盖率提升测试 - 目标 60%+

覆盖：_parse_analyze_issues（JSONL/三段正则回退/空输出）、_level_style、
_find_flutter、_create_parser、execute（项目缺失/有问题/无问题+完整性检查）、
run_verify 包装。
"""

import json
from argparse import Namespace
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.commands.verify import (
    VerifyCommand,
    _find_flutter,
    _level_style,
    _parse_analyze_issues,
    run_verify,
)


# ---------------------------------------------------------------------------
# _parse_analyze_issues
# ---------------------------------------------------------------------------


class TestParseAnalyzeIssues:
    def test_jsonl_format(self):
        output = "\n".join(
            [
                json.dumps(
                    {
                        "type": "issue",
                        "file": "lib/main.dart",
                        "line": 10,
                        "column": 5,
                        "level": "error",
                        "message": "undefined name",
                    }
                ),
                json.dumps({"type": "other"}),
                "",
            ]
        )
        issues = _parse_analyze_issues(output)
        assert len(issues) == 1
        assert issues[0]["file"] == "lib/main.dart"
        assert issues[0]["line"] == "10"
        assert issues[0]["level"] == "ERROR"

    def test_jsonl_ignores_non_issue_types(self):
        output = json.dumps({"type": "progress", "message": "analyzing"})
        assert _parse_analyze_issues(output) == []

    def test_text_bracketed_level(self):
        output = "[error] lib/foo.dart:10:5: undefined name"
        issues = _parse_analyze_issues(output)
        assert len(issues) == 1
        assert issues[0]["level"] == "ERROR"
        assert issues[0]["file"] == "lib/foo.dart"

    def test_text_level_after_location(self):
        output = "lib/foo.dart:10:5: warning: unused import"
        issues = _parse_analyze_issues(output)
        assert len(issues) == 1
        assert issues[0]["level"] == "WARNING"

    def test_text_no_level_defaults_info(self):
        output = "lib/foo.dart:10:5: something odd"
        issues = _parse_analyze_issues(output)
        assert len(issues) == 1
        assert issues[0]["level"] == "INFO"

    def test_empty_output(self):
        assert _parse_analyze_issues("") == []

    def test_blank_lines_skipped(self):
        assert _parse_analyze_issues("\n\n   \n") == []

    def test_unparseable_lines_skipped(self):
        output = "flutter analyze ran fine\nNo issues found!"
        assert _parse_analyze_issues(output) == []


# ---------------------------------------------------------------------------
# _level_style
# ---------------------------------------------------------------------------


class TestLevelStyle:
    def test_levels(self):
        assert _level_style("ERROR") == "red"
        assert _level_style("severe") == "red"
        assert _level_style("warning") == "yellow"
        assert _level_style("info") == "cyan"
        assert _level_style("whatever") == "white"


# ---------------------------------------------------------------------------
# _find_flutter
# ---------------------------------------------------------------------------


class TestFindFlutter:
    def test_which_found(self):
        with patch("shutil.which", return_value="C:/flutter/bin/flutter.bat"):
            assert _find_flutter() == "C:/flutter/bin/flutter.bat"

    def test_not_found(self):
        with patch("shutil.which", return_value=None), patch("os.path.exists", return_value=False):
            assert _find_flutter() is None


# ---------------------------------------------------------------------------
# VerifyCommand
# ---------------------------------------------------------------------------


@pytest.fixture
def cmd():
    with patch("flutter_scaffold.commands.verify.console"):
        c = VerifyCommand()
    c.console = MagicMock()
    c.print_error = MagicMock()
    return c


def make_project(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pubspec.yaml").write_text("name: demo\n", encoding="utf-8")
    (root / "lib").mkdir(parents=True, exist_ok=True)
    (root / "lib" / "main.dart").write_text("void main() {}\n", encoding="utf-8")
    return root


class TestCreateParser:
    def test_parses_args(self, cmd):
        parser = cmd._create_parser()
        args = parser.parse_args(["--project", "C:/proj", "--strict"])
        assert args.project == "C:/proj"
        assert args.strict is True


class TestExecute:
    def test_project_missing(self, cmd):
        args = Namespace(project="Z:/no/such/dir", strict=True)
        assert cmd.execute(args) == 1
        cmd.print_error.assert_called_once()

    def _mock_analyze(self, stdout):
        return patch(
            "flutter_scaffold.commands.verify.run_cmd",
            return_value=MagicMock(returncode=0, stdout=stdout, stderr=""),
        )

    def test_issues_found_returns_1(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        machine = json.dumps(
            {
                "type": "issue",
                "file": "lib/main.dart",
                "line": 3,
                "column": 1,
                "level": "error",
                "message": "oops",
            }
        )
        with self._mock_analyze(machine + "\n"), patch(
            "flutter_scaffold.commands.verify._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ):
            code = cmd.execute(Namespace(project=str(root), strict=True))
        assert code == 1

    def test_clean_project_returns_0(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        with self._mock_analyze(""), patch(
            "flutter_scaffold.commands.verify._find_flutter", return_value=None
        ):
            code = cmd.execute(Namespace(project=str(root), strict=True))
        assert code == 0

    def test_integrity_table_lists_missing_files(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        # 不创建 windows/ 目录 → Runner.rc / manifest 缺失应在表格中体现
        with self._mock_analyze(""), patch(
            "flutter_scaffold.commands.verify._find_flutter", return_value=None
        ), patch("flutter_scaffold.commands.verify.console") as mock_console:
            code = cmd.execute(Namespace(project=str(root), strict=True))
        assert code == 0
        # mock console 拿到的是 Table 对象：检查其标题与行数（4 个检查项）
        printed = [c.args[0] for c in mock_console.print.call_args_list if c.args]
        tables = [p for p in printed if type(p).__name__ == "Table"]
        assert tables, "应打印完整性检查表格"
        assert tables[-1].title == "完整性检查"
        assert tables[-1].row_count == 4

    def test_uses_full_flutter_path_when_found(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        with patch("flutter_scaffold.commands.verify.run_cmd") as mock_run, patch(
            "flutter_scaffold.commands.verify._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ):
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            cmd.execute(Namespace(project=str(root), strict=True))
        executed_cmd = mock_run.call_args[0][0]
        assert executed_cmd[0] == "C:/flutter/bin/flutter.bat"
        assert "analyze" in executed_cmd

    def test_env_gets_flutter_bin(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        with patch("flutter_scaffold.commands.verify.run_cmd") as mock_run, patch(
            "flutter_scaffold.commands.verify._find_flutter",
            return_value="C:/flutter/bin/flutter.bat",
        ):
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            cmd.execute(Namespace(project=str(root), strict=True))
        env = mock_run.call_args[1]["env"]
        assert "C:/flutter/bin" in env["PATH"]


class TestRunVerify:
    def test_wraps_execute(self, tmp_path):
        root = make_project(tmp_path / "proj")
        with patch("flutter_scaffold.commands.verify.run_cmd") as mock_run, patch(
            "flutter_scaffold.commands.verify._find_flutter", return_value=None
        ):
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            code = run_verify(str(root), strict=True)
        assert code == 0

    def test_missing_project_returns_1(self):
        assert run_verify("Z:/no/such", strict=True) == 1
