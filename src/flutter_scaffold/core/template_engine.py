# 模板渲染引擎 (基于 Jinja2)

from datetime import datetime
from typing import Dict, Any
from pathlib import Path
from jinja2 import Environment, BaseLoader, select_autoescape

from .config import ProjectConfig
from .exceptions import TemplateRenderError


class TemplateEngine:
    """模板渲染引擎 (基于 Jinja2)"""

    def __init__(self, config: ProjectConfig):
        self.config = config
        self.context = self._build_context()
        self.env = Environment(
            loader=BaseLoader(),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def _build_context(self) -> Dict[str, Any]:
        c = self.config
        return {
            "project_name": c.name,
            "ProjectName": c.project_name_pascal,
            "organization": c.organization,
            "display_name": c.display_name,
            "version": c.version,
            "version_name": c.version_name,
            "version_code": c.version_code,
            "version_major": c.version_major,
            "version_minor": c.version_minor,
            "version_patch": c.version_patch,
            "version_build": c.version_build,
            "uac_level": c.uac_level,
            "windows_company_name": getattr(c, "windows_company_name", "Company"),
            "windows_product_name": getattr(c, "windows_product_name", c.display_name),
            "windows_legal_copyright": getattr(
                c,
                "windows_legal_copyright",
                f"Copyright © {datetime.now().year} Company. All rights reserved.",  # noqa: DTZ005
            ),
            "windows_file_description": getattr(c, "windows_file_description", c.display_name),
        }

    def render_string(self, content: str) -> str:
        """渲染字符串模板 (Jinja2 语法: {{ variable }})"""
        try:
            template = self.env.from_string(content)
            return template.render(**self.context)
        except Exception as e:
            raise TemplateRenderError(f"模板渲染失败: {e}") from e  # noqa: TRY003

    def render_file(self, src: Path, dst: Path) -> None:
        """渲染文件"""
        try:
            content = src.read_text(encoding="utf-8")
            rendered = self.render_string(content)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(rendered, encoding="utf-8")
        except Exception as e:
            raise TemplateRenderError(f"文件渲染失败 {src}: {e}") from e  # noqa: TRY003
