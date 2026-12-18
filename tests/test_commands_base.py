#!/usr/bin/env python3
"""commands/base.py coverage tests: run(), print helpers, common args."""

from argparse import ArgumentParser, Namespace
from unittest.mock import patch

from flutter_scaffold.commands.base import BaseCommand


class DummyCommand(BaseCommand):
    name = "dummy"
    description = "dummy command"

    def _create_parser(self):
        parser = ArgumentParser(prog="dummy")
        self.add_common_args(parser)
        return parser

    def execute(self, args: Namespace) -> int:
        return 0


def _command():
    return DummyCommand()


class TestRun:
    def test_run_success_passes_parsed_args(self):
        cmd = _command()
        with patch.object(cmd, "execute", return_value=7) as execute:
            assert cmd.run(["--verbose"]) == 7
        args = execute.call_args[0][0]
        assert isinstance(args, Namespace)
        assert args.verbose is True
        assert args.no_color is False

    def test_run_exception_returns_one_and_prints_ascii_safe_error(self):
        cmd = _command()
        with patch.object(cmd, "execute", side_effect=RuntimeError("boom 中文")), patch(
            "flutter_scaffold.utils.console.console"
        ) as console:
            assert cmd.run([]) == 1
        printed = console.print.call_args[0][0]
        assert "[red]错误:" in printed
        assert "boom" in printed
        assert "中文" not in printed


class TestPrintHelpers:
    def test_print_error_ascii_safe(self):
        with patch("flutter_scaffold.utils.console.console") as console:
            _command().print_error("failed 中文")
        printed = console.print.call_args[0][0]
        assert "[red]错误:[/red]" in printed
        assert "中文" not in printed

    def test_print_success(self):
        with patch("flutter_scaffold.utils.console.console") as console:
            _command().print_success("done")
        console.print.assert_called_once_with("[green]成功:[/green] done")

    def test_print_warning(self):
        with patch("flutter_scaffold.utils.console.console") as console:
            _command().print_warning("careful")
        console.print.assert_called_once_with("[yellow]警告:[/yellow] careful")
