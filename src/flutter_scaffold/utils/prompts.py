# InquirerPy 交互封装

import os
import sys
from typing import List, Optional, Any, Callable
from pathlib import Path

from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from InquirerPy.validator import PathValidator

from .console import console
from .console import print_error, print_warning
from ..core.constants import L, PLATFORM_CHOICES, UAC_LEVELS, DEFAULT_PLATFORMS


def prompt_input(
    message: str,
    default: str = "",
    validator: Optional[Callable[[str], bool]] = None,
    transformer: Optional[Callable[[str], Any]] = None,
) -> str:
    """文本输入"""
    while True:
        value = inquirer.text(
            message=message,
            default=default,
            validate=validator,
            transformer=transformer,
        ).execute()
        if validator is None or validator(value):
            return value
        console.print("[red]输入无效，请重试[/red]")


def prompt_password(message: str, default: str = "") -> str:
    """密码输入"""
    return inquirer.secret(
        message=message,
        default=default,
    ).execute()


def prompt_select(
    message: str,
    choices: List[tuple],
    default: Optional[str] = None,
    instruction: Optional[str] = None,
) -> str:
    """单选菜单"""
    choices = [Choice(k, v) for k, v in choices]
    default_choice = default
    if default and default not in [c.value for c in choices]:
        default_choice = None

    return inquirer.select(
        message=message,
        choices=choices,
        default=default_choice,
        instruction=instruction or "(上下键选择，回车确认)",
        vi_mode=True,
    ).execute()


def prompt_checkbox(
    message: str,
    choices: List[tuple],
    default: Optional[List[str]] = None,
    instruction: Optional[str] = None,
) -> List[str]:
    """多选菜单"""
    choices = [Choice(k, v) for k, v in choices]
    default_choices = default or []

    return inquirer.checkbox(
        message=message,
        choices=choices,
        default=default_choices,
        instruction=instruction or "(空格选中，回车确认)",
        vi_mode=True,
    ).execute()


def prompt_confirm(message: str, default: bool = True) -> bool:
    """确认对话"""
    return inquirer.confirm(
        message=message,
        default=default,
    ).execute()


def prompt_path(message: str, default: str = "", only_directories: bool = True) -> str:
    """路径输入（支持 GUI 选择）"""
    from ..utils.filesystem import pick_folder_gui

    while True:
        value = inquirer.text(
            message=message,
            default=default,
        ).execute()

        if value == "g":
            # GUI 选择
            path = pick_folder_gui("选择文件夹")
            if path:
                return path
            continue

        path = Path(value).expanduser()
        if only_directories and not path.is_dir():
            console.print("[red]路径必须是目录[/red]")
            continue
        return str(path)


def prompt_file(message: str, filetypes: Optional[List[tuple]] = None) -> Optional[str]:
    """文件选择（支持 GUI）"""
    from .filesystem import pick_file_gui

    return pick_file_gui(message, filetypes)


def confirm_overwrite(path: str) -> bool:
    """确认覆盖"""
    from rich.prompt import Confirm

    return Confirm.ask(f"目标目录已存在: {path}，是否覆盖？", default=False)
