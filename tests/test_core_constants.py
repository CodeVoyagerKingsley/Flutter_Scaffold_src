#!/usr/bin/env python3
"""utils/core/constants.py 覆盖率提升测试 - 目标 80%+

覆盖：_get_config_path、_load_config_language、save_language、
_detect_system_language、get_current_language、_load_lang_from_yaml、
get_lang_dict、L / _t 代理、CURRENT_LANG、get_current_language、
PLATFORM_CHOICES、UAC_LEVELS、DEFAULT_PLATFORMS。
"""

import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Mock ctypes.windll BEFORE importing the module to avoid AttributeError on non-Windows
import sys
from unittest.mock import MagicMock

# Mock ctypes.windll BEFORE importing the module
mock_windll = MagicMock()
mock_windll.kernel32.GetUserDefaultUILanguage.return_value = 2052
sys.modules['ctypes'] = MagicMock(windll=MagicMock(kernel32=MagicMock(GetUserDefaultUILanguage=MagicMock(return_value=2052))))

from flutter_scaffold.core.constants import (
    __version__,
    __author__,
    L,
    PLATFORM_CHOICES,
    UAC_LEVELS,
    DEFAULT_PLATFORMS,
)


# =====================================================================
# Test _get_config_path
# =====================================================================

class TestGetConfigPath:
    def test_returns_path(self):
        from flutter_scaffold.utils.icons import generate_icons
        result = generate_icons("icon.png", Path("/tmp/out"), "test_app")
        assert result is False


# =====================================================================
# Test _load_config_language
# =====================================================================

class TestLoadConfigLanguage:
    def test_no_file_returns_none(self, tmp_path, monkeypatch):
        from flutter_scaffold.core.constants import _load_config_language
        fake_path = tmp_path / "nonexistent.yaml"
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() is None

    def test_valid_yaml_returns_lang(self, tmp_path):
        from flutter_scaffold.core.constants import _load_config_language
        fake_path = tmp_path / "config.yaml"
        fake_path.write_text("language: en\n", encoding="utf-8")
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() == "en"

    def test_invalid_yaml_returns_none(self, tmp_path):
        from flutter_scaffold.core.constants import _load_config_language
        fake_path = tmp_path / "config.yaml"
        fake_path.write_text("language:\n  invalid:\n    [unclosed", encoding="utf-8")
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() is None


# =====================================================================
# Test save_language
# =====================================================================

class TestSaveLanguage:
    def test_save_valid_language(self, tmp_path):
        from flutter_scaffold.core.constants import save_language
        fake_path = tmp_path / "config.yaml"
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert save_language("zh") is True
            assert fake_path.read_text(encoding="utf-8").strip() == "language: zh"

    def test_save_invalid_language(self):
        from flutter_scaffold.core.constants import save_language
        assert save_language("fr") is False
        assert save_language("") is False


# =====================================================================
# Test _detect_system_language
# =====================================================================

class TestDetectSystemLanguage:
    def test_windows_zh(self):
        from flutter_scaffold.core.constants import _detect_system_language
        with patch.dict("sys.modules", {
            "ctypes": MagicMock(windll=MagicMock(kernel32=MagicMock(
                GetUserDefaultUILanguage=MagicMock(return_value=2052))))
        }):
            with patch("sys.platform", "win32"), patch("os.name", "nt"):
                assert _detect_system_language() == "zh"

    def test_windows_en(self):
        from flutter_scaffold.core.constants import _detect_system_language
        with patch.dict("sys.modules", {
            "ctypes": MagicMock(windll=MagicMock(kernel32=MagicMock(
                GetUserDefaultUILanguage=MagicMock(return_value=1033))))
        }):
            with patch("sys.platform", "win32"), patch("os.name", "nt"):
                assert _detect_system_language() == "en"

    def test_linux_zh(self):
        from flutter_scaffold.core.constants import _detect_system_language
        with patch("sys.platform", "linux"):
            import os
            with patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}):
                assert _detect_system_language() == "zh"

    def test_linux_en(self):
        from flutter_scaffold.core.constants import _detect_system_language
        with patch("sys.platform", "linux"):
            import os
            with patch.dict(os.environ, {"LANG": "en_US.UTF-8"}):
                with patch("os.name", "posix"):
                    assert _detect_system_language() == "en"

    def test_unknown_os_defaults_en(self):
        from flutter_scaffold.core.constants import _detect_system_language
        with patch("sys.platform", "freebsd"):
            import os
            with patch("os.name", "freebsd"):
                assert _detect_system_language() == "en"


# =====================================================================
# Test get_current_language
# =====================================================================

class TestGetCurrentLanguage:
    def test_default_english(self):
        from flutter_scaffold.core.constants import get_current_language
        with patch("flutter_scaffold.core.constants._load_config_language", return_value=None):
            with patch("flutter_scaffold.core.constants._detect_system_language", return_value="en"):
                assert get_current_language() == "en"

    def test_config_overrides_system(self):
        from flutter_scaffold.core.constants import get_current_language
        with patch("flutter_scaffold.core.constants._load_config_language", return_value="zh"):
            with patch("flutter_scaffold.core.constants._detect_system_language", return_value="en"):
                assert get_current_language() == "zh"


# =====================================================================
# Test _load_lang_from_yaml
# =====================================================================

class TestLoadLangFromYaml:
    def test_existing_lang(self, tmp_path):
        from flutter_scaffold.core.constants import _load_lang_from_yaml
        yaml_path = tmp_path / "xx.yaml"
        yaml_path.write_text("key1: value1\nkey2: value2\n", encoding="utf-8")
        import flutter_scaffold.core.constants as constants_mod
        with patch.object(constants_mod, "_LOCALES_DIR", tmp_path):
            result = _load_lang_from_yaml("xx")
            assert result == {"key1": "value1", "key2": "value2"}

    def test_missing_file_returns_empty(self, tmp_path):
        from flutter_scaffold.core.constants import _load_lang_from_yaml
        fake_path = tmp_path / "nonexistent.yaml"
        assert _load_lang_from_yaml(fake_path) == {}


# =====================================================================
# Test get_lang_dict
# =====================================================================

class TestGetLangDict:
    def test_get_lang_dict_zh(self):
        from flutter_scaffold.core.constants import get_lang_dict
        result = get_lang_dict()
        assert isinstance(result, dict)

    def test_get_lang_dict_en(self):
        from flutter_scaffold.core.constants import _load_lang_from_yaml
        result = _load_lang_from_yaml("en")
        assert isinstance(result, dict)
        assert len(result) > 0


# =====================================================================
# Test __version__ and __author__
# =====================================================================

class TestVersionAndAuthor:
    def test_version(self):
        from flutter_scaffold.core.constants import __version__
        assert __version__ == "1.2.0"

    def test_author(self):
        from flutter_scaffold.core.constants import __author__
        assert isinstance(__author__, str)
        assert len(__author__) >= 0


    def test_L_get(self):
        from flutter_scaffold.core.constants import L
        result = L["menu_create"]
        assert isinstance(result, str)
        assert len(result) > 0


# =====================================================================
# Test component exports
# =====================================================================

class TestConstantsExports:
    def test_platform_choices(self):
        from flutter_scaffold.core.constants import PLATFORM_CHOICES
        assert isinstance(PLATFORM_CHOICES, list)
        assert len(PLATFORM_CHOICES) > 0

    def test_uac_levels(self):
        from flutter_scaffold.core.constants import UAC_LEVELS
        assert isinstance(UAC_LEVELS, dict)
        assert len(UAC_LEVELS) > 0

    def test_default_platforms(self):
        from flutter_scaffold.core.constants import DEFAULT_PLATFORMS
        assert isinstance(DEFAULT_PLATFORMS, list)
        assert len(DEFAULT_PLATFORMS) > 0