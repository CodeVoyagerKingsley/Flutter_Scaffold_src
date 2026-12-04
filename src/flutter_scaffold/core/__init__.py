# Core module

from .config import ProjectConfig
from .constants import (
    CURRENT_LANG,
    L,
    __tool_name__,
    __version__,
    __author__,
    DEFAULT_PLATFORMS,
    PLATFORM_CHOICES,
    UAC_LEVELS,
    UAC_LEVELS_EN,
    get_current_language,
    get_lang_dict,
    save_language,
)
from .template_engine import TemplateEngine
from .exceptions import (
    ScaffoldError,
    TemplateError,
    ValidationError,
    TemplateNotFoundError,
    TemplateRenderError,
    CommandError,
    DependencyError,
    FilesystemError,
    UserCancelledError,
)

__all__ = [
    "ProjectConfig",
    "TemplateEngine",
    "ScaffoldError",
    "TemplateError",
    "ValidationError",
    "TemplateNotFoundError",
    "TemplateRenderError",
    "CommandError",
    "DependencyError",
    "FilesystemError",
    "UserCancelledError",
    "CURRENT_LANG",
    "L",
    "__tool_name__",
    "__version__",
    "__author__",
    "DEFAULT_PLATFORMS",
    "PLATFORM_CHOICES",
    "UAC_LEVELS",
    "UAC_LEVELS_EN",
    "get_current_language",
    "get_lang_dict",
    "save_language",
]
