#!/usr/bin/env python3
"""cli/parser.py 覆盖率提升测试 - 补充测试

覆盖：build_parser_v2, DynamicHelpFormatter 完整测试,
build_parser 各子命令参数, help 文本多语言, 语言切换。
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.cli.parser import (
    DynamicHelpFormatter,
    build_parser,
    build_parser_v2,
    _t,
)


class TestDynamicHelpFormatterExtended:
    """DynamicHelpFormatter 扩展测试"""

    def test_init_with_explicit_lang(self):
        formatter = DynamicHelpFormatter("prog", lang="zh")
        assert formatter.lang == "zh"

    def test_get_help_string_plain_string(self):
        formatter = DynamicHelpFormatter("prog", lang="zh")
        action = MagicMock()
        action.help = "plain string"
        assert formatter._get_help_string(action) == "plain string"

    def test_get_help_string_L_key_with_value(self):
        with patch(
            "flutter_scaffold.core.constants.get_lang_dict",
            return_value={"test_key": "test_value"},
        ):
            formatter = DynamicHelpFormatter("prog", lang="zh")
            action = MagicMock()
            action.help = "L:test_key"
            assert formatter._get_help_string(action) == "test_value"

    def test_get_help_string_L_key_missing(self):
        with patch(
            "flutter_scaffold.core.constants.get_lang_dict",
            return_value={},
        ):
            formatter = DynamicHelpFormatter("prog", lang="zh")
            action = MagicMock()
            action.help = "L:missing_key"
            assert formatter._get_help_string(action) == "missing_key"

    def test_get_help_string_L_key_exception(self):
        with patch(
            "flutter_scaffold.core.constants.get_lang_dict",
            side_effect=Exception("error"),
        ):
            formatter = DynamicHelpFormatter("prog", lang="zh")
            action = MagicMock()
            action.help = "L:test_key"
            assert formatter._get_help_string(action) == "test_key"

    def test_format_action_with_dict_help(self):
        formatter = DynamicHelpFormatter("prog", lang="zh")
        action = MagicMock()
        action.help = {"zh": "中文帮助", "en": "English help"}
        with patch.object(DynamicHelpFormatter, "_get_help_string", return_value="中文帮助"):
            with patch.object(
                DynamicHelpFormatter.__bases__[0], "_format_action", return_value="formatted"
            ):
                result = formatter._format_action(MagicMock())
                # Just verify no exception

    def test_format_action_with_string_help(self):
        formatter = DynamicHelpFormatter("prog", lang="zh")
        action = MagicMock()
        action.help = "plain help"
        with patch.object(
            DynamicHelpFormatter.__bases__[0], "_format_action", return_value="formatted"
        ):
            result = formatter._format_action(MagicMock())
            # Should not raise


class TestBuildParserExtended:
    """build_parser 扩展测试"""

    def test_build_parser_with_lang_zh(self):
        parser = build_parser(lang="zh")
        assert "Flutter 专用脚手架生成器" in parser.description

    def test_build_parser_with_lang_en(self):
        parser = build_parser(lang="en")
        assert "Flutter scaffolding generator" in parser.description

    def test_build_parser_default_lang(self):
        with patch("flutter_scaffold.cli.parser.get_current_language", return_value="zh"):
            parser = build_parser()
            assert "Flutter 专用脚手架生成器" in parser.description

    def test_subcommands_exist(self):
        parser = build_parser()
        subparsers_actions = [
            a for a in parser._actions if isinstance(a, argparse._SubParsersAction)
        ]
        assert len(subparsers_actions) > 0
        subparsers = subparsers_actions[0].choices
        expected_commands = {"create", "patch", "verify", "doctor", "help"}
        for cmd in expected_commands:
            assert cmd in subparsers

    def test_create_subcommand_args(self):
        parser = build_parser()
        subparsers = parser._subparsers._group_actions[0].choices
        create_parser = subparsers["create"]
        arg_dests = [action.dest for action in create_parser._actions]
        expected_args = [
            "name",
            "path",
            "org",
            "display_name",
            "version",
            "platforms",
            "uac_level",
            "template",
            "modules",
            "auto_deps",
            "verify_analyze",
            "no_interaction",
            "gui_path",
            "icon",
            "dry_run",
        ]
        for arg in expected_args:
            assert arg in arg_dests

    def test_patch_subcommand_args(self):
        parser = build_parser()
        subparsers = parser._subparsers._group_actions[0].choices
        patch_parser = subparsers["patch"]
        arg_dests = [a.dest for a in patch_parser._actions]
        expected = [
            "project",
            "org",
            "display_name",
            "version",
            "uac_level",
            "windows_company_name",
            "windows_legal_copyright",
            "icon",
            "add_deps",
            "remove_deps",
            "verify_analyze",
            "interactive",
        ]
        for arg in expected:
            assert arg in arg_dests

    def test_verify_subcommand_args(self):
        parser = build_parser()
        subparsers = parser._subparsers._group_actions[0].choices
        verify_parser = subparsers["verify"]
        assert verify_parser is not None
        arg_names = [a.dest for a in verify_parser._actions]
        assert "project" in [a.dest for a in verify_parser._actions]
        assert "strict" in [a.dest for a in verify_parser._actions]

    def test_doctor_subcommand_args(self):
        parser = build_parser()
        subparsers = parser._subparsers._group_actions[0].choices
        doctor_parser = subparsers["doctor"]
        arg_names = [a.dest for a in doctor_parser._actions]
        assert "verbose" in arg_names
        assert "deep_scan" in arg_names
        assert "network" in arg_names

    def test_help_subcommand_exists(self):
        parser = build_parser()
        subparsers = parser._subparsers._group_actions[0].choices
        assert "help" in subparsers

    def test_version_argument(self):
        parser = build_parser()
        version_action = next(a for a in parser._actions if a.dest == "version")
        assert version_action is not None

    def test_no_color_flag(self):
        parser = build_parser()
        no_color_action = next(a for a in parser._actions if a.dest == "no_color")
        assert no_color_action is not None

    def test_log_file_arg(self):
        parser = build_parser()
        log_action = next(a for a in parser._actions if a.dest == "log_file")
        assert log_action is not None

    def test_config_arg(self):
        parser = build_parser()
        config_action = next(a for a in parser._actions if a.dest == "config")
        assert config_action is not None


class TestBuildParserV2:
    def test_build_parser_v2(self):
        parser = build_parser_v2(lang="zh")
        assert parser is not None
        assert "Flutter 专用脚手架生成器" in parser.description


class TestTFunction:
    def test_t_function(self):
        assert _t("test_key") == "L:test_key"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
