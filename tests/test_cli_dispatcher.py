#!/usr/bin/env python3
"""Unit tests for command dispatch, project checks, and safe prompt helpers."""

import argparse
from argparse import Namespace
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.cli import dispatcher


def _selection(value=None, error=None):
    prompt = MagicMock()
    if error is not None:
        prompt.execute.side_effect = error
    else:
        prompt.execute.return_value = value
    return prompt


class TestDispatch:
    @patch.object(dispatcher, "run_interactive_mode", return_value=0)
    def test_no_command_enters_interactive_mode(self, interactive):
        assert dispatcher.dispatch(Namespace(command=None)) == 0
        interactive.assert_called_once_with()

    @patch.object(dispatcher, "run_interactive_mode", return_value=0)
    def test_missing_command_enters_interactive_mode(self, interactive):
        assert dispatcher.dispatch(Namespace()) == 0
        interactive.assert_called_once_with()

    @patch.object(dispatcher, "_show_full_help")
    def test_help(self, show_help):
        assert dispatcher.dispatch(Namespace(command="help")) == 0
        show_help.assert_called_once_with()

    @pytest.mark.parametrize(
        ("command", "target"),
        [
            ("create", "flutter_scaffold.commands.create.CreateCommand"),
            ("patch", "flutter_scaffold.commands.patch.PatchCommand"),
            ("verify", "flutter_scaffold.commands.verify.VerifyCommand"),
            ("doctor", "flutter_scaffold.commands.doctor.DoctorCommand"),
        ],
    )
    def test_command_classes(self, command, target):
        with patch(target) as command_class, patch.object(
            dispatcher.sys, "argv", ["fsc", command, "--flag"]
        ):
            command_class.return_value.run.return_value = 7
            assert dispatcher.dispatch(Namespace(command=command)) == 7
            command_class.return_value.run.assert_called_once_with(["--flag"])

    def test_unknown_command(self, capsys):
        assert dispatcher.dispatch(Namespace(command="unknown")) == 1
        assert "未知命令: unknown" in capsys.readouterr().out

    @patch("flutter_scaffold.commands.create.CreateCommand")
    def test_keyboard_interrupt(self, command_class):
        command_class.return_value.run.side_effect = KeyboardInterrupt
        assert dispatcher.dispatch(Namespace(command="create")) == 0

    @patch("flutter_scaffold.commands.create.CreateCommand")
    def test_exception_without_verbose(self, command_class):
        command_class.return_value.run.side_effect = RuntimeError("boom")
        with patch("flutter_scaffold.utils.console.console") as console, patch.object(
            dispatcher.sys, "argv", ["fsc", "create"]
        ):
            assert dispatcher.dispatch(Namespace(command="create")) == 1
        console.print.assert_called_with("[red]错误: boom[/red]")

    @patch("flutter_scaffold.commands.create.CreateCommand")
    @patch("traceback.print_exc")
    def test_exception_with_verbose(self, print_exc, command_class):
        command_class.return_value.run.side_effect = RuntimeError("boom")
        with patch.object(dispatcher.sys, "argv", ["fsc", "create", "--verbose"]):
            assert dispatcher.dispatch(Namespace(command="create")) == 1
        print_exc.assert_called_once_with()


class TestShowFullHelp:
    def test_prints_main_subcommand_and_examples(self, capsys):
        parser = argparse.ArgumentParser(prog="fsc")
        subparsers = parser.add_subparsers(dest="command")
        subparsers.add_parser("demo", description="demo description")

        with patch("flutter_scaffold.cli.parser.build_parser_v2", return_value=parser), patch(
            "flutter_scaffold.core.constants.get_current_language", return_value="zh"
        ), patch.object(dispatcher, "console") as console:
            dispatcher._show_full_help()

        output = capsys.readouterr().out
        assert "usage: fsc" in output
        assert "demo description" in output
        assert console.print.call_count >= 10


class TestClearScreen:
    @pytest.mark.parametrize(("platform", "command"), [("win32", "cls"), ("linux", "clear")])
    def test_clear_screen(self, platform, command):
        with patch.object(dispatcher.sys, "platform", platform), patch.object(
            dispatcher.os, "system"
        ) as system:
            dispatcher._clear_screen()
        system.assert_called_once_with(command)


class TestSafeSelectPrompt:
    def test_safe_select_success(self):
        with patch("InquirerPy.inquirer.select", return_value=_selection("chosen")) as select:
            assert dispatcher._safe_select("Choose:", ["a", "b"], default="a") == "chosen"
        select.assert_called_once_with(message="Choose:", choices=["a", "b"], default="a")

    def test_safe_select_keyboard_interrupt(self):
        with patch("InquirerPy.inquirer.select", side_effect=KeyboardInterrupt), patch.object(
            dispatcher, "console"
        ) as console:
            assert dispatcher._safe_select("Choose:", ["a"]) is None
        console.print.assert_called_with("\n[yellow]已取消[/yellow]")

    def test_safe_prompt_strips_whitespace(self):
        with patch.object(dispatcher.Prompt, "ask", return_value="  value  ") as ask:
            assert dispatcher._safe_prompt("Enter:", "default") == "value"
        ask.assert_called_once_with("Enter:", default="default")

    def test_safe_prompt_keyboard_interrupt(self):
        with patch.object(dispatcher.Prompt, "ask", side_effect=KeyboardInterrupt), patch.object(
            dispatcher, "console"
        ) as console:
            assert dispatcher._safe_prompt("Enter:") == ""
        console.print.assert_called_with("\n[yellow]已取消[/yellow]")


class TestCheckProjectEnv:
    def _run(self, action, prompt_answer=None, gui_path=None, console=None):
        with patch("InquirerPy.inquirer.select", return_value=_selection(action)), patch(
            "rich.prompt.Prompt.ask", return_value=prompt_answer
        ), patch("flutter_scaffold.utils.filesystem.pick_folder_gui", return_value=gui_path):
            return dispatcher._check_project_env(console or MagicMock())

    @pytest.mark.parametrize("action", [None, "back"])
    def test_back(self, action):
        assert self._run(action) == "doctor_menu"

    def test_main_menu(self):
        assert self._run("main") == "main_menu"

    def test_unknown_path_action(self):
        assert self._run("unknown") == "doctor_menu"

    def test_gui_cancel(self):
        assert self._run("gui", gui_path=None) == "doctor_menu"

    def test_manual_missing_pubspec(self, tmp_path):
        console = MagicMock()
        assert self._run("manual", str(tmp_path), console=console) == "doctor_menu"
        console.clear.assert_called_once_with()
        assert console.print.call_count == 3

    def test_manual_blank_uses_cwd(self, tmp_path):
        with patch.object(Path, "cwd", return_value=tmp_path):
            assert self._run("manual", "   ") == "doctor_menu"

    def test_gui_valid_project_with_ffigen_and_main(self, tmp_path):
        (tmp_path / "lib").mkdir()
        (tmp_path / "lib" / "main.dart").write_text("void main() {}", encoding="utf-8")
        (tmp_path / "pubspec.yaml").write_text(
            "dev_dependencies:\n  ffigen: ^1.0.0\n", encoding="utf-8"
        )
        console = MagicMock()
        assert self._run("gui", gui_path=str(tmp_path), console=console) == "doctor_menu"
        assert console.print.call_count == 2

    def test_yaml_fallback_finds_ffigen(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text(
            "dev_dependencies:\n  ffigen: ^1.0.0\n", encoding="utf-8"
        )
        with patch("yaml.safe_load", side_effect=ValueError("invalid yaml")):
            assert self._run("manual", str(tmp_path)) == "doctor_menu"

    def test_yaml_fallback_stops_at_next_top_level_key(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text(
            "dev_dependencies:\n  flutter_test:\n    sdk: flutter\n"
            "dependencies:\n  ffigen: ^1.0.0\n",
            encoding="utf-8",
        )
        with patch("yaml.safe_load", side_effect=ValueError("invalid yaml")):
            assert self._run("manual", str(tmp_path)) == "doctor_menu"

    def test_pubspec_read_error(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text("name: demo\n", encoding="utf-8")
        with patch.object(Path, "read_text", side_effect=OSError("denied")):
            assert self._run("manual", str(tmp_path)) == "doctor_menu"


class TestBuildParser:
    def test_build_parser(self):
        assert isinstance(dispatcher.build_parser(), argparse.ArgumentParser)

    def test_build_parser_v2(self):
        assert isinstance(dispatcher.build_parser_v2(), argparse.ArgumentParser)
