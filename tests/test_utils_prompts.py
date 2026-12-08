#!/usr/bin/env python3
"""utils/prompts.py 覆盖率提升测试 - 目标 60%+

覆盖：prompt_input、prompt_password、prompt_select、prompt_checkbox、
prompt_confirm、prompt_path、prompt_file、confirm_overwrite。
"""

import sys
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

# 从 conftest 获取 mock
mock_inquirer = sys.modules["InquirerPy"].inquirer

import pytest

from flutter_scaffold.utils.prompts import (
    prompt_input,
    prompt_password,
    prompt_select,
    prompt_checkbox,
    prompt_confirm,
    prompt_path,
    prompt_file,
    confirm_overwrite,
)


def _make_mock_execute(return_value):
    """创建一个 mock execute 方法"""
    mock = MagicMock()
    mock.execute.return_value = return_value
    return mock


def _setup_text_mock(return_value):
    """设置 inquirer.text mock"""
    mock_inquirer.text.return_value = _make_mock_execute(return_value)


def _setup_text_side_effect(values):
    """设置 inquirer.text side_effect - 转换为循环迭代器"""
    mock_inquirer.text.side_effect = [_make_mock_execute(v) for v in values]


class TestPromptInput:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_input_basic(self):
        _setup_text_mock("test_value")
        result = prompt_input("Enter value:")
        assert result == "test_value"

    def test_prompt_input_with_default(self):
        _setup_text_mock("default_val")
        result = prompt_input("Enter value:", default="default_val")
        assert result == "default_val"

    def test_prompt_input_with_validator_pass(self):
        _setup_text_mock("valid")
        validator = lambda x: len(x) > 0
        result = prompt_input("Enter value:", validator=validator)
        assert result == "valid"

    def test_prompt_input_with_validator_fail_then_pass(self):
        _setup_text_side_effect(["", "valid"])
        with patch("flutter_scaffold.utils.prompts.console") as mock_console:
            validator = lambda x: len(x) > 0
            result = prompt_input("Enter value:", validator=validator)
            assert result == "valid"
            mock_console.print.assert_called()

    def test_prompt_input_with_transformer(self):
        _setup_text_side_effect(["test", "test"])
        transformer = lambda x: x.upper()
        result = prompt_input("Enter value:", transformer=transformer)
        assert result == "test"


class TestPromptPassword:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_password_basic(self):
        mock_inquirer.secret.return_value = _make_mock_execute("secret123")
        result = prompt_password("Enter password:")
        assert result == "secret123"


class TestPromptSelect:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_select_basic(self):
        mock_inquirer.select.return_value = _make_mock_execute("a")
        choices = [("a", "Option A"), ("b", "Option B")]
        result = prompt_select("Choose:", choices)
        assert result == "a"

    def test_prompt_select_with_default(self):
        mock_inquirer.select.return_value = _make_mock_execute("b")
        choices = [("a", "Option A"), ("b", "Option B")]
        result = prompt_select("Choose:", choices, default="b")
        assert result == "b"

    def test_prompt_select_invalid_default_fallback(self):
        mock_inquirer.select.return_value = _make_mock_execute("a")
        choices = [("a", "Option A")]
        result = prompt_select("Choose:", choices, default="invalid")
        assert result == "a"

    def test_prompt_select_with_instruction(self):
        mock_inquirer.select.return_value = _make_mock_execute("a")
        choices = [("a", "Option A")]
        result = prompt_select("Choose:", choices, instruction="Custom instruction")
        assert result == "a"


class TestPromptCheckbox:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_checkbox_basic(self):
        mock_inquirer.checkbox.return_value = _make_mock_execute(["a", "b"])
        choices = [("a", "Option A"), ("b", "Option B")]
        result = prompt_checkbox("Choose:", choices)
        assert result == ["a", "b"]

    def test_prompt_checkbox_with_default(self):
        mock_inquirer.checkbox.return_value = _make_mock_execute(["a"])
        choices = [("a", "Option A"), ("b", "Option B")]
        result = prompt_checkbox("Choose:", choices, default=["a"])
        assert result == ["a"]

    def test_prompt_checkbox_empty_default(self):
        mock_inquirer.checkbox.return_value = _make_mock_execute([])
        choices = [("a", "Option A")]
        result = prompt_checkbox("Choose:", choices, default=[])
        assert result == []


class TestPromptConfirm:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_confirm_default_true(self):
        mock_inquirer.confirm.return_value = _make_mock_execute(True)
        result = prompt_confirm("Confirm?")
        assert result is True

    def test_prompt_confirm_default_false(self):
        mock_inquirer.confirm.return_value = _make_mock_execute(False)
        result = prompt_confirm("Confirm?", default=False)
        assert result is False


class TestPromptPath:
    def setup_method(self):
        mock_inquirer.reset_mock()

    def test_prompt_path_gui_selection(self):
        _setup_text_side_effect(["g", "/some/path"])
        with patch("flutter_scaffold.utils.filesystem.pick_folder_gui") as mock_pick, patch(
            "flutter_scaffold.utils.prompts.console"
        ) as mock_console:
            mock_pick.return_value = "/gui/selected/path"
            result = prompt_path("Enter path:")
            assert result == "/gui/selected/path"

    def test_prompt_path_gui_cancel_then_input(self):
        _setup_text_side_effect(["g", "\\manual\\path", "\\manual\\path"])
        with patch("flutter_scaffold.utils.filesystem.pick_folder_gui") as mock_pick, patch(
            "flutter_scaffold.utils.prompts.console"
        ) as mock_console, patch("pathlib.Path.is_dir", return_value=True):
            mock_pick.return_value = None
            result = prompt_path("Enter path:")
            assert os.path.normpath(result) == os.path.normpath("\\manual\\path")

    def test_prompt_path_direct_input(self):
        _setup_text_side_effect(["\\direct\\path", "\\direct\\path"])
        with patch("pathlib.Path.is_dir", return_value=True):
            result = prompt_path("Enter path:")
            assert os.path.normpath(result) == os.path.normpath("\\direct\\path")

    def test_prompt_path_invalid_then_valid(self):
        _setup_text_side_effect(["\\invalid", "/valid", "/valid"])
        with patch("flutter_scaffold.utils.prompts.console") as mock_console, patch(
            "pathlib.Path.is_dir", side_effect=[False, True]
        ):
            result = prompt_path("Enter path:")
            assert os.path.normpath(result) == os.path.normpath("/valid")
            mock_console.print.assert_called()

    def test_prompt_path_file_allowed(self):
        _setup_text_side_effect(["\\file.txt", "\\file.txt"])
        with patch("pathlib.Path.is_dir", return_value=False), patch(
            "pathlib.Path.is_file", return_value=True
        ):
            result = prompt_path("Enter path:", only_directories=False)
            assert os.path.normpath(result) == os.path.normpath("\\file.txt")


class TestPromptFile:
    def test_prompt_file_basic(self):
        with patch("flutter_scaffold.utils.filesystem.pick_file_gui") as mock_pick:
            mock_pick.return_value = "/selected/file.txt"
            result = prompt_file("Select file:")
            assert result == "/selected/file.txt"

    def test_prompt_file_with_filetypes(self):
        with patch("flutter_scaffold.utils.filesystem.pick_file_gui") as mock_pick:
            mock_pick.return_value = "/selected/image.png"
            filetypes = [("Images", "*.png")]
            result = prompt_file("Select file:", filetypes=filetypes)
            assert result == "/selected/image.png"


class TestConfirmOverwrite:
    def test_confirm_overwrite_yes(self):
        with patch("rich.prompt.Confirm.ask") as mock_ask:
            mock_ask.return_value = True
            result = confirm_overwrite("/some/path")
            assert result is True

    def test_confirm_overwrite_no(self):
        with patch("rich.prompt.Confirm.ask") as mock_ask:
            mock_ask.return_value = False
            result = confirm_overwrite("/some/path")
            assert result is False
