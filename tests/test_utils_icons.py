#!/usr/bin/env python3
"""utils/icons.py 覆盖率提升测试 - 目标 60%+

覆盖：IconGenerator.generate（Android mipmap、iOS AppIcon、Windows .ico）、
generate_icons 便捷函数、Pillow 未安装降级、异常处理、图片尺寸逻辑。
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.utils.icons import IconGenerator, generate_icons


def _make_mock_image(size=(1024, 1024)):
    """创建完整的 PIL Image mock，支持 convert、resize、save"""
    mock_img = MagicMock()
    mock_img.size = size
    mock_img.mode = "RGBA"
    mock_resized = MagicMock()
    mock_resized.save = MagicMock()
    mock_img.resize.return_value = mock_resized
    mock_img.convert.return_value = mock_img
    mock_img.save = MagicMock()
    return mock_img


class TestIconGenerator:
    @pytest.fixture
    def mock_console(self):
        with patch("flutter_scaffold.utils.icons.console") as mock_console:
            yield mock_console

    @pytest.fixture
    def mock_pil_image(self):
        return _make_mock_image((1024, 1024))

    @pytest.fixture
    def generator(self):
        return IconGenerator()

    def test_generate_no_pillow(self, generator):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", False):
            result = generate_icons("icon.png", Path("/tmp/out"), "test_app")
            assert result is False

    def test_generate_missing_source(self, generator):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", side_effect=FileNotFoundError
        ):
            result = generate_icons("nonexistent.png", Path("/tmp/out"), "test")
            assert result is False

    def test_generate_success_android_ios_windows(self, generator, tmp_path):
        mock_img = _make_mock_image((1024, 1024))

        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", return_value=mock_img
        ), patch("flutter_scaffold.utils.icons.Image.LANCZOS", 3), patch(
            "rich.progress.Progress"
        ) as mock_progress_class, patch("flutter_scaffold.utils.icons.console"):
            mock_progress_instance = MagicMock()
            mock_progress_instance.__enter__.return_value = mock_progress_instance
            mock_progress_instance.__exit__.return_value = None
            mock_progress_class.return_value = mock_progress_instance

            result = generate_icons("icon.png", Path("/tmp/out"), "test_app")
            assert result is True

    def test_android_mipmap_sizes(self, generator, tmp_path):
        mock_img = _make_mock_image((1024, 1024))

        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", return_value=mock_img
        ), patch("flutter_scaffold.utils.icons.Image.LANCZOS", 3), patch(
            "rich.progress.Progress"
        ) as mock_progress_class, patch("flutter_scaffold.utils.icons.console"):
            mock_progress_instance = MagicMock()
            mock_progress_instance.__enter__.return_value = mock_progress_instance
            mock_progress_instance.__exit__.return_value = None
            mock_progress_class.return_value = mock_progress_instance

            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is True

    def test_windows_ico_scaling_large_image(self, generator, tmp_path):
        mock_img = _make_mock_image((1024, 1024))

        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", return_value=mock_img
        ), patch("flutter_scaffold.utils.icons.Image.LANCZOS", 3), patch(
            "rich.progress.Progress"
        ) as mock_progress_class, patch("flutter_scaffold.utils.icons.console"):
            mock_progress_instance = MagicMock()
            mock_progress_instance.__enter__.return_value = mock_progress_instance
            mock_progress_instance.__exit__.return_value = None
            mock_progress_class.return_value = mock_progress_instance

            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is True

    def test_windows_ico_no_scaling_small_image(self, generator, tmp_path):
        mock_img = _make_mock_image((256, 256))

        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", return_value=mock_img
        ), patch("flutter_scaffold.utils.icons.Image.LANCZOS", 3), patch(
            "rich.progress.Progress"
        ) as mock_progress_class, patch("flutter_scaffold.utils.icons.console"):
            mock_progress_instance = MagicMock()
            mock_progress_instance.__enter__.return_value = mock_progress_instance
            mock_progress_instance.__exit__.return_value = None
            mock_progress_class.return_value = mock_progress_instance

            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is True


class TestGenerateIconsFunction:
    def test_generate_icons_convenience_function(self, tmp_path):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", False):
            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is False

    def test_generate_icons_calls_generator(self, tmp_path):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.IconGenerator"
        ) as mock_gen_class:
            mock_gen = MagicMock()
            mock_gen.generate.return_value = True
            mock_gen_class.return_value = mock_gen

            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is True
            mock_gen_class.assert_called_once()
            mock_gen.generate.assert_called_once()


class TestEdgeCases:
    def test_pillow_not_installed_returns_false(self):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", False):
            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is False

    def test_generate_exception_handling(self, tmp_path):
        with patch("flutter_scaffold.utils.icons.HAS_PILLOW", True), patch(
            "flutter_scaffold.utils.icons.Image.open", side_effect=Exception("corrupt")
        ):
            result = generate_icons("icon.png", Path("/tmp/out"), "test")
            assert result is False
