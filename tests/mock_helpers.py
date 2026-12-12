"""测试辅助工具：提供健壮的 mock 工具函数"""

from unittest.mock import MagicMock
from typing import Callable, Dict, Optional
import os


def make_exists_mock_infinite(default: bool = False):
    """创建一个永不耗尽的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: default
    return mock


def make_exists_mock_always_true():
    """创建一个永远返回 True 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: True
    return mock


def make_exists_mock_always_false():
    """创建一个永远返回 False 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: False
    return mock


def make_join_mock(return_value: str = "/mock/path") -> MagicMock:
    """创建一个固定返回值的 os.path.join mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: return_value
    return mock


def make_join_mock_with_logic(logic: Callable[..., str]) -> MagicMock:
    """创建一个基于逻辑函数的 os.path.join mock"""
    mock = MagicMock()
    mock.side_effect = logic
    return mock


def make_exists_mock_for_path(target_path: str):
    """创建一个只对特定路径返回 True 的 os.path.exists mock

    Args:
    ----
        target_path: 应该返回 True 的目标路径

    """
    mock = MagicMock()
    mock.side_effect = lambda p, *args, **kwargs: p == target_path
    return mock


def make_exists_mock_for_paths(paths: Dict[str, bool], default: bool = False):
    """创建一个为多个指定路径返回指定值的 os.path.exists mock

    Args:
    ----
        paths: 路径 -> 返回值 的映射
        default: 未指定路径时的默认值

    """
    mock = MagicMock()
    mock.side_effect = lambda p, *args, **kwargs: paths.get(p, default)
    return mock


# 常用的预设 mock
EXISTS_ALWAYS_TRUE = MagicMock(side_effect=lambda *args, **kwargs: True)
EXISTS_ALWAYS_FALSE = MagicMock(side_effect=lambda *args, **kwargs: False)
EXISTS_ALWAYS_FALSE_INFINITE = MagicMock(side_effect=lambda *args, **kwargs: False)
EXISTS_ALWAYS_TRUE_INFINITE = MagicMock(side_effect=lambda *args, **kwargs: True)
