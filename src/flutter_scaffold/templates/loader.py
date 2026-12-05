# 模板加载器

from pathlib import Path
from typing import Optional, Dict, Any

from ..core.config import ProjectConfig  # noqa: TCH001
from ..core.template_engine import TemplateEngine
from .manager import TemplateManager


def load_template(
    template_name: str, config: "ProjectConfig", templates_root: Optional[str] = None
) -> Optional["TemplateEngine"]:
    """加载模板并返回渲染引擎"""
    if templates_root is None:
        import os

        templates_root = os.path.join(os.path.dirname(__file__), "..", "templates")  # noqa: PTH118,PTH120

    template_manager = TemplateManager(Path(templates_root))
    template_info = template_manager.get_template(template_name)

    if not template_info:
        return None

    config.template = template_name
    return TemplateEngine(config)
