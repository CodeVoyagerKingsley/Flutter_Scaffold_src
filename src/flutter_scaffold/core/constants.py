# 常量、语言包、默认值

import os
import sys
from pathlib import Path

import yaml

# 工具元信息
from .._version import __version__, __version_tuple__, __version_info__

__tool_name__ = "flutter_scaffold"
__short_name__ = ""
__author__ = ""


# 配置文件路径：~/.flutter_scaffold/config.yaml
def _get_config_path() -> Path:
    home = Path.home()
    config_dir = home / ".flutter_scaffold"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.yaml"


# 读取配置文件中的语言设置
def _load_config_language() -> str | None:
    try:
        import yaml

        config_path = _get_config_path()
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:  # noqa: PTH123
                data = yaml.safe_load(f)
                if data and "language" in data:
                    lang = data["language"]
                    if lang in ("zh", "en"):
                        return lang
    except Exception:  # noqa: S110
        pass
    return None


# 保存语言设置到配置文件
def save_language(lang: str) -> bool:
    """持久化语言设置到 ~/.flutter_scaffold/config.yaml"""
    if lang not in ("zh", "en"):
        return False
    try:
        import yaml

        config_path = _get_config_path()
        data = {}
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:  # noqa: PTH123
                loaded = yaml.safe_load(f)
                if loaded:
                    data = loaded
        data["language"] = lang
        with open(config_path, "w", encoding="utf-8") as f:  # noqa: PTH123
            yaml.safe_dump(data, f, allow_unicode=True)
        return True  # noqa: TRY300
    except Exception:
        return False


# 自动检测语言（系统级兜底）
def _detect_system_language() -> str:
    if os.name == "nt":
        try:
            import ctypes

            if ctypes.windll.kernel32.GetUserDefaultUILanguage() == 2052:  # noqa: PLR2004
                return "zh"
        except Exception:  # noqa: S110
            pass
    elif os.environ.get("LANG", "").startswith("zh"):
        return "zh"
    return "en"


# 获取当前语言：配置文件 > 系统检测 > 英文
def get_current_language() -> str:
    # 优先级：配置文件 > 系统检测 > 英文
    config_lang = _load_config_language()
    if config_lang:
        return config_lang
    return _detect_system_language()


# 语言包加载器 - 从 YAML 文件加载
_LOCALES_DIR = Path(__file__).parent.parent / "locales"
_LANG_CACHE: dict[str, dict] = {}

# 导入时预加载语言包：语言包为静态资源，预热后运行时切换只查缓存；
# 同时避免测试环境 mock os.path.join 时 Path 拼接被劫持导致语言包加载失败
for _pre_lang in ("zh", "en"):
    _pre_path = _LOCALES_DIR / f"{_pre_lang}.yaml"
    if _pre_path.exists():
        _LANG_CACHE[_pre_lang] = yaml.safe_load(_pre_path.read_text(encoding="utf-8")) or {}


def _load_lang_from_yaml(lang: str) -> dict:
    """从 YAML 文件加载语言包"""
    if lang in _LANG_CACHE:
        return _LANG_CACHE[lang]

    yaml_path = _LOCALES_DIR / f"{lang}.yaml"
    if not yaml_path.exists():
        # 兜底：返回空字典，避免崩溃
        return {}

    try:
        import yaml

        with open(yaml_path, encoding="utf-8") as f:  # noqa: PTH123
            data = yaml.safe_load(f)
            _LANG_CACHE[lang] = data or {}
            return _LANG_CACHE[lang]
    except Exception:
        return {}


def get_lang_dict() -> dict:
    """获取当前语言的完整语言包字典"""
    return _load_lang_from_yaml(get_current_language())


# 兼容旧代码：L 支持 L[key] 和 L.get(key) 访问
class _LangProxy:
    def __getitem__(self, key):
        return get_lang_dict()[key]

    def get(self, key, default=None):
        return get_lang_dict().get(key, default)

    def __contains__(self, key):
        return key in get_lang_dict()

    def __iter__(self):
        return iter(get_lang_dict())

    def keys(self):
        return get_lang_dict().keys()

    def values(self):
        return get_lang_dict().values()

    def items(self):
        return get_lang_dict().items()


L = _LangProxy()


# CURRENT_LANG 作为只读属性访问（兼容旧代码 import CURRENT_LANG）
# 实际使用时应调用 get_current_lang()
class _CurrentLangProxy:
    def __str__(self):
        return get_current_language()

    def __repr__(self):
        return f"CURRENT_LANG({get_current_language()})"

    def __eq__(self, other):
        return get_current_language() == other


CURRENT_LANG = _CurrentLangProxy()


# 向后兼容：提供函数获取当前语言
def get_current_lang() -> str:
    """获取当前语言代码 (zh/en)"""
    return get_current_language()


# 平台选择选项
PLATFORM_CHOICES = [
    ("windows", "Windows"),
    ("linux", "Linux"),
    ("macos", "macOS"),
    ("ios", "iOS"),
    ("android", "Android"),
    ("web", "Web"),
]

# UAC 级别选项
UAC_LEVELS = {
    "asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
    "highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
    "requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
}

# UAC 级别选项（英文）
UAC_LEVELS_EN = {
    "asInvoker": "asInvoker (default, no UAC prompt, standard user)",
    "highestAvailable": "highestAvailable (elevate if admin, standard if user)",
    "requireAdministrator": "requireAdministrator (force admin, UAC prompt on launch)",
}

# 默认平台
DEFAULT_PLATFORMS = ["windows", "linux", "macos", "web"]
