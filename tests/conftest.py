"""统一测试配置与 fixtures

提供统一的 mock_console fixture，解决 rich.console 单例 mock side_effect 耗尽导致的 StopIteration 问题。
"""

import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_console():
    """统一的 console mock fixture

    提供一个无限调用的 MagicMock，替代手写的 side_effect 列表。
    自动 patch 全局 console 单例，测试结束后自动恢复。

    用法：
        def test_something(self, mock_console):
            mock_console.print.assert_called()

    所有 console.print、console.print_error 等调用都会被 mock 捕获，
    且不会因为 side_effect 耗尽抛出 StopIteration。
    """
    # 创建一个默认无限调用的 MagicMock
    mock = MagicMock()
    # 配置常用属性和方法
    mock.width = 80
    mock.height = 24

    # patch 全局 console 单例
    with patch("flutter_scaffold.utils.console.console", mock), patch(
        "flutter_scaffold.commands.doctor.console", mock
    ), patch("flutter_scaffold.commands.patch.console", mock), patch(
        "flutter_scaffold.commands.verify.console", mock
    ), patch("flutter_scaffold.cli.dispatcher.console", mock), patch(
        "flutter_scaffold.utils.icons.console", mock
    ), patch("flutter_scaffold.creators.project.console", mock), patch(
        "flutter_scaffold.patchers.project.console", mock
    ), patch("flutter_scaffold.wizards.create.console", mock), patch(
        "flutter_scaffold.wizards.patch.console", mock
    ):
        yield mock


@pytest.fixture
def mock_console_with_side_effect():
    """允许自定义 side_effect 的 console mock（兼容旧测试）

    用法：
        def test_something(self, mock_console_with_side_effect):
            mock_console_with_side_effect.side_effect = [None, None, Exception("error"])
    """
    mock = MagicMock()
    mock.width = 80
    mock.height = 24

    with patch("flutter_scaffold.utils.console.console", mock), patch(
        "flutter_scaffold.commands.doctor.console", mock
    ), patch("flutter_scaffold.commands.patch.console", mock), patch(
        "flutter_scaffold.commands.verify.console", mock
    ), patch("flutter_scaffold.cli.dispatcher.console", mock), patch(
        "flutter_scaffold.utils.icons.console", mock
    ), patch("flutter_scaffold.creators.project.console", mock), patch(
        "flutter_scaffold.patchers.project.console", mock
    ), patch("flutter_scaffold.wizards.create.console", mock), patch(
        "flutter_scaffold.wizards.patch.console", mock
    ):
        yield mock


@pytest.fixture
def mock_exists_always_false():
    """永远返回 False 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: False
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_always_true():
    """永远返回 True 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: True
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_infinite(default: bool = False):
    """永不耗尽的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: default
    with patch("os.path.exists", mock):
        yield mock
