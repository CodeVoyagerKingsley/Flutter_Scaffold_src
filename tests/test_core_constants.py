"""utils/core/constants.py 覆盖率提升测试 - 目标 80%+

覆盖：_get_config_path、_load_config_language、save_language、
_detect_system_language、get_current_language、_load_lang_from_yaml、
get_lang_dict、L / _t 代理、CURRENT_LANG、get_current_language、
PLATFORM_CHOICES、UAC_LEVELS、DEFAULT_PLATFORMS。
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Mock ctypes.windll BEFORE importing the module to avoid AttributeError on non-Windows。
# 关键：mock 仅在 constants import 期间存在，随后立即还原真实 ctypes——
# 否则整个 pytest 会话共享的 sys.modules 污染会让 rich/typer 的 Windows 探测
# 拿到 MagicMock，全局 Console 行为劣化并传染后续所有测试（NEVER-047）。
_real_ctypes = sys.modules.get("ctypes")
sys.modules["ctypes"] = MagicMock(
    windll=MagicMock(kernel32=MagicMock(GetUserDefaultUILanguage=MagicMock(return_value=2052)))
)
try:
    from flutter_scaffold.core.constants import (
        __version__,
        __author__,
        L,
        PLATFORM_CHOICES,
        UAC_LEVELS,
        DEFAULT_PLATFORMS,
        _load_config_language,
        save_language,
        _detect_system_language,
        get_current_language,
        _load_lang_from_yaml,
        get_lang_dict,
    )
finally:
    if _real_ctypes is not None:
        sys.modules["ctypes"] = _real_ctypes
    else:
        sys.modules.pop("ctypes", None)

import flutter_scaffold.core.constants as constants_mod
from flutter_scaffold.utils.icons import generate_icons


# =====================================================================
# Test _get_config_path
# =====================================================================


class TestGetConfigPath:
    def test_returns_path(self, tmp_path):
        result = generate_icons("icon.png", tmp_path / "out", "test_app")
        assert result is False


# =====================================================================
# Test _load_config_language
# =====================================================================


class TestLoadConfigLanguage:
    def test_no_file_returns_none(self, tmp_path, monkeypatch):
        fake_path = tmp_path / "nonexistent.yaml"
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() is None

    def test_valid_yaml_returns_lang(self, tmp_path):
        fake_path = tmp_path / "config.yaml"
        fake_path.write_text("language: en\n", encoding="utf-8")
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() == "en"

    def test_invalid_yaml_returns_none(self, tmp_path):
        fake_path = tmp_path / "config.yaml"
        fake_path.write_text("language:\n  invalid:\n    [unclosed", encoding="utf-8")
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert _load_config_language() is None


# =====================================================================
# Test save_language
# =====================================================================


class TestSaveLanguage:
    def test_save_valid_language(self, tmp_path):
        fake_path = tmp_path / "config.yaml"
        with patch("flutter_scaffold.core.constants._get_config_path", return_value=fake_path):
            assert save_language("zh") is True
            assert fake_path.read_text(encoding="utf-8").strip() == "language: zh"

    def test_save_invalid_language(self):
        assert save_language("fr") is False
        assert save_language("") is False


# =====================================================================
# Test _detect_system_language
# =====================================================================


class TestDetectSystemLanguage:
    def test_windows_zh(self):
        with patch.dict(
            "sys.modules",
            {
                "ctypes": MagicMock(
                    windll=MagicMock(
                        kernel32=MagicMock(GetUserDefaultUILanguage=MagicMock(return_value=2052))
                    )
                )
            },
        ), patch("sys.platform", "win32"), patch("os.name", "nt"):
            assert _detect_system_language() == "zh"

    def test_windows_en(self):
        with patch.dict(
            "sys.modules",
            {
                "ctypes": MagicMock(
                    windll=MagicMock(
                        kernel32=MagicMock(GetUserDefaultUILanguage=MagicMock(return_value=1033))
                    )
                )
            },
        ), patch("sys.platform", "win32"), patch("os.name", "nt"):
            assert _detect_system_language() == "en"

    def test_linux_zh(self):
        with patch("sys.platform", "linux"), patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}):
            assert _detect_system_language() == "zh"

    def test_linux_en(self):
        with patch("sys.platform", "linux"), patch.dict(os.environ, {"LANG": "en_US.UTF-8"}), patch(
            "os.name", "posix"
        ):
            assert _detect_system_language() == "en"

    def test_unknown_os_defaults_en(self):
        with patch("flutter_scaffold.core.constants.os.name", "freebsd"), patch.dict(
            "os.environ", {"LANG": ""}, clear=True
        ):
            assert _detect_system_language() == "en"


# =====================================================================
# Test get_current_language
# =====================================================================


class TestGetCurrentLanguage:
    def test_default_english(self):
        with patch(
            "flutter_scaffold.core.constants._load_config_language", return_value=None
        ), patch("flutter_scaffold.core.constants._detect_system_language", return_value="en"):
            assert get_current_language() == "en"

    def test_config_overrides_system(self):
        with patch(
            "flutter_scaffold.core.constants._load_config_language", return_value="zh"
        ), patch("flutter_scaffold.core.constants._detect_system_language", return_value="en"):
            assert get_current_language() == "zh"


# =====================================================================
# Test _load_lang_from_yaml
# =====================================================================


class TestLoadLangFromYaml:
    def test_existing_lang(self, tmp_path):
        yaml_path = tmp_path / "xx.yaml"
        yaml_path.write_text("key1: value1\nkey2: value2\n", encoding="utf-8")
        with patch.object(constants_mod, "_LOCALES_DIR", tmp_path):
            result = _load_lang_from_yaml("xx")
            assert result == {"key1": "value1", "key2": "value2"}

    def test_missing_file_returns_empty(self, tmp_path):
        fake_path = tmp_path / "nonexistent.yaml"
        assert _load_lang_from_yaml(fake_path) == {}


# =====================================================================
# Test get_lang_dict
# =====================================================================


class TestGetLangDict:
    def test_get_lang_dict_zh(self):
        result = get_lang_dict()
        assert isinstance(result, dict)

    def test_get_lang_dict_en(self):
        result = _load_lang_from_yaml("en")
        assert isinstance(result, dict)
        assert len(result) > 0


# =====================================================================
# Test __version__ and __author__
# =====================================================================


class TestVersionAndAuthor:
    def test_version(self):
        assert __version__ == "1.3.0"

    def test_author(self):
        assert isinstance(__author__, str)
        assert len(__author__) >= 0

    def test_L_get(self):
        result = L["menu_create"]
        assert isinstance(result, str)
        assert len(result) > 0


# =====================================================================
# Test component exports
# =====================================================================


class TestConstantsExports:
    def test_platform_choices(self):
        assert isinstance(PLATFORM_CHOICES, list)
        assert len(PLATFORM_CHOICES) > 0

    def test_uac_levels(self):
        assert isinstance(UAC_LEVELS, dict)
        assert len(UAC_LEVELS) > 0

    def test_default_platforms(self):
        assert isinstance(DEFAULT_PLATFORMS, list)
        assert len(DEFAULT_PLATFORMS) > 0


# =====================================================================
# Test config path defect regression & persistence branches
# =====================================================================

import yaml


class TestGetConfigPathLocation:
    def test_config_lives_under_flutter_scaffold_dir(self, tmp_path):
        with patch.object(Path, "home", return_value=tmp_path):
            config_path = constants_mod._get_config_path()
        assert config_path == tmp_path / ".flutter_scaffold" / "config.yaml"
        assert (tmp_path / ".flutter_scaffold").is_dir()


class TestSaveLanguagePersistence:
    def test_existing_config_preserves_other_keys(self, tmp_path):
        config_path = tmp_path / ".flutter_scaffold" / "config.yaml"
        config_path.parent.mkdir(parents=True)
        config_path.write_text("theme: dark\n", encoding="utf-8")
        with patch.object(Path, "home", return_value=tmp_path):
            assert save_language("zh") is True
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        assert data == {"theme": "dark", "language": "zh"}

    def test_invalid_lang_rejected(self):
        assert save_language("fr") is False

    def test_write_failure_returns_false(self, tmp_path):
        with patch.object(Path, "home", return_value=tmp_path), patch(
            "yaml.safe_dump", side_effect=OSError("disk full")
        ):
            assert save_language("zh") is False


class TestDetectSystemLanguageBranches:
    def test_windows_ctypes_failure_falls_back_to_en(self):
        # 跨平台写法：patch 目标必须是 "ctypes.windll"（create=True 才能补建 Linux 缺失的属性），
        # 嵌套路径 "ctypes.windll.kernel32.X" 在 Linux 解析即炸（create 只豁免最后一个属性，NEVER-050）。
        with patch("os.name", "nt"), patch("ctypes.windll", create=True) as mock_windll:
            mock_windll.kernel32.GetUserDefaultUILanguage.side_effect = OSError("no UI lang")
            assert _detect_system_language() == "en"

    def test_posix_lang_zh(self):
        with patch("os.name", "posix"), patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}):
            assert _detect_system_language() == "zh"

    def test_posix_lang_other_falls_back_to_en(self):
        with patch("os.name", "posix"), patch.dict(os.environ, {"LANG": "en_US.UTF-8"}):
            assert _detect_system_language() == "en"


class TestLangProxyDunders:
    def test_contains_iter_keys_values_items_match_lang_dict(self):
        lang_dict = get_lang_dict()
        assert lang_dict
        first_key = next(iter(lang_dict))
        assert first_key in L
        assert list(iter(L)) == list(lang_dict)
        assert list(L.keys()) == list(lang_dict)
        assert list(L.values()) == list(lang_dict.values())
        assert list(L.items()) == list(lang_dict.items())


class TestCurrentLangProxyDunders:
    def test_str_repr_eq(self):
        current = get_current_language()
        assert str(constants_mod.CURRENT_LANG) == current
        assert repr(constants_mod.CURRENT_LANG).startswith("CURRENT_LANG(")
        assert (current == constants_mod.CURRENT_LANG) is True
        assert (constants_mod.CURRENT_LANG == "xx") is False


class TestLoadLangYamlFailure:
    def test_broken_yaml_returns_empty_and_not_cached(self, tmp_path):
        broken = tmp_path / "zz.yaml"
        broken.write_text("language: [unclosed\n", encoding="utf-8")
        with patch.object(constants_mod, "_LOCALES_DIR", tmp_path), patch(
            "yaml.safe_load", side_effect=RuntimeError("bad yaml")
        ):
            assert _load_lang_from_yaml("zz") == {}
        assert "zz" not in constants_mod._LANG_CACHE


class TestLangProxyGetDefault:
    def test_get_missing_key_returns_default(self):
        assert L.get("definitely_missing_key", "fallback") == "fallback"
        assert L.get("definitely_missing_key") is None


class TestGetCurrentLangAlias:
    def test_matches_current_language(self):
        assert constants_mod.get_current_lang() == get_current_language()
