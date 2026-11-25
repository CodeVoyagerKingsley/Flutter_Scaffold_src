# 模板管理器

import yaml
from pathlib import Path
from typing import Dict, Optional, List

from ..core.exceptions import TemplateNotFoundError


class TemplateManager:
    """模板管理器"""
    
    def __init__(self, templates_root: Path):
        self.templates_root = templates_root
        self.templates: Dict[str, Dict] = {}
        self._scan_templates()
    
    def _scan_templates(self):
        for tmpl_dir in self.templates_root.iterdir():
            if tmpl_dir.is_dir():
                manifest_file = tmpl_dir / "manifest.yaml"
                if manifest_file.exists():
                    with open(manifest_file, 'r', encoding='utf-8') as f:
                        manifest = yaml.safe_load(f)
                    self.templates[tmpl_dir.name] = {
                        "manifest": manifest,
                        "path": tmpl_dir,
                        "structure": tmpl_dir / "structure.yaml",
                        "skel": tmpl_dir / "skel",
                        "modules": tmpl_dir / "modules.yaml",
                        "pubspec_deps": tmpl_dir / "pubspec_deps.yaml",
                    }
    
    def get_template(self, name: str) -> Optional[Dict]:
        return self.templates.get(name)
    
    def list_templates(self) -> List[Dict]:
        return [
            {
                "name": name,
                "description": info["manifest"].get("description", ""),
                "version": info["manifest"].get("version", "1.0.0"),
            }
            for name, info in self.templates.items()
        ]
    
    def get_template(self, name: str) -> Optional[Dict]:
        if name not in self.templates:
            raise TemplateNotFoundError(name)
        return self.templates[name]