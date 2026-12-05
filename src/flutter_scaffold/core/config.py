# 项目配置数据类

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Any, Dict
from datetime import datetime
from pathlib import Path

from .constants import DEFAULT_PLATFORMS


@dataclass
class ProjectConfig:
    """项目配置数据类"""

    name: str = ""
    path: str = ""
    organization: str = ""
    display_name: str = ""
    version: str = "1.0.0+1"
    platforms: List[str] = field(default_factory=lambda: DEFAULT_PLATFORMS.copy())
    uac_level: str = "asInvoker"
    template: str = "base_mvvm"
    modules: List[str] = field(default_factory=list)
    auto_deps: bool = True
    verify_analyze: bool = True
    network_probe: bool = True
    icon_path: str = ""
    dry_run: bool = False
    no_interaction: bool = False
    gui_path: bool = True

    # 派生字段（运行时计算）
    project_root: str = field(default="", init=False)
    project_name_pascal: str = field(default="", init=False)
    version_name: str = field(default="1.0.0", init=False)
    version_code: int = field(default=1, init=False)
    version_major: int = field(default=1, init=False)
    version_minor: int = field(default=0, init=False)
    version_patch: int = field(default=0, init=False)
    version_build: int = field(default=1, init=False)

    # Windows 专用字段（运行时计算）
    windows_company_name: str = field(default="", init=False)
    windows_product_name: str = field(default="", init=False)
    windows_legal_copyright: str = field(default="", init=False)
    windows_file_description: str = field(default="", init=False)

    def __post_init__(self):
        # PascalCase 项目名
        self.project_name_pascal = "".join(word.capitalize() for word in self.name.split("_"))

        # 解析版本
        if "+" in self.version:
            ver_name, ver_build = self.version.split("+")
            self.version_name = ver_name
            try:
                self.version_build = int(ver_build)
            except ValueError:
                self.version_build = 1
        else:
            self.version_name = self.version
            self.version_build = 1

        parts = self.version_name.split(".")
        self.version_major = int(parts[0]) if len(parts) > 0 else 1
        self.version_minor = int(parts[1]) if len(parts) > 1 else 0
        self.version_patch = int(parts[2]) if len(parts) > 2 else 0  # noqa: PLR2004

        # 项目根目录
        self.project_root = str(Path(self.path) / self.name)

        # Windows RC 字段默认值
        if not self.windows_company_name:
            org_parts = self.organization.split(".")
            self.windows_company_name = org_parts[-1] if org_parts else "Company"

        if not self.windows_product_name:
            self.windows_product_name = self.display_name

        if not self.windows_legal_copyright:
            year = datetime.now().year  # noqa: DTZ005
            self.windows_legal_copyright = (
                f"Copyright © {year} {self.windows_company_name}. All rights reserved."
            )

        if not self.windows_file_description:
            self.windows_file_description = self.display_name

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于元数据序列化）"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectConfig":
        """从字典创建配置"""
        # 过滤掉 init=False 的字段
        init_fields = {
            k: v
            for k, v in data.items()
            if k
            not in {
                "project_root",
                "project_name_pascal",
                "version_name",
                "version_code",
                "version_major",
                "version_minor",
                "version_patch",
                "version_build",
                "windows_company_name",
                "windows_product_name",
                "windows_legal_copyright",
                "windows_file_description",
            }
        }
        return cls(**init_fields)
