# 项目补丁修改器

import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from ..utils.console import console, print_error, print_success
from ..utils.subprocess import run_cmd
from ..core.exceptions import ScaffoldError


class ProjectPatcher:
    """项目补丁修改器"""
    
    def __init__(self, project_path: str, console_instance=None):
        self.project_path = Path(project_path)
        self.console = console
        self.meta = self._scan_metadata()
    
    def _scan_metadata(self) -> Dict:
        """扫描现有项目元数据"""
        meta = {
            "name": self.project_path.name,
            "organization": "com.example",
            "project_name": self.project_path.name,
            "display_name": self.project_path.name,
            "version": "1.0.0+1",
            "uac_level": "asInvoker",
            "has_icon": False,
        }
        
        # 读取 pubspec.yaml
        pubspec = self.project_path / "pubspec.yaml"
        if pubspec.exists():
            import yaml
            with open(pubspec, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f) or {}
                data.get("name", self.project_path.name)
                data.get("version", "1.0.0+1")
        
        # 读取 Android build.gradle
        gradle = self.project_path / "android/app/build.gradle"
        if gradle.exists():
            content = gradle.read_text(encoding="utf-8")
            import re
            m = re.search(r'namespace\s+[\'"]([^\'"]+)[\'"]', content)
            if m:
                m.group(1).rsplit('.', 1)[0]
        
        # 读取 Windows Runner.rc
        rc_file = self.project_path / "windows/runner/Runner.rc"
        if rc_file.exists():
            content = rc_file.read_text(encoding="utf-8")
            import re
            m = re.search(r'VALUE "CompanyName",\s*"([^"]+)"', content)
            if m:
                m.group(1)
            m = re.search(r'VALUE "LegalCopyright",\s*"([^"]+)"', content)
            if m:
                m.group(1)
        
        # 读取 manifest
        manifest = self.project_path / "windows/runner/runner.exe.manifest"
        if manifest.exists():
            content = manifest.read_text(encoding="utf-8")
            import re
            m = re.search(r'level="([^"]+)"', content)
            if m:
                m.group(1)
        
        # 检查图标
        icon_path = self.project_path / "windows/runner/resources/app_icon.ico"
        meta["has_icon"] = icon_path.exists()
        
        return meta
    
    def patch(self, updates: Dict) -> bool:
        """应用补丁"""
        success = True
        
        if "organization" in updates:
            success &= self._patch_organization(updates["organization"])
        if "display_name" in updates:
            success &= self._patch_display_name(updates["display_name"])
        if "version" in updates:
            success &= self._patch_version(updates["version"])
        if "uac_level" in updates:
            success &= self._patch_uac_level(updates["uac_level"])
        if "windows_company_name" in updates:
            success &= self._patch_windows_rc("CompanyName", updates["windows_company_name"])
        if "windows_legal_copyright" in updates:
            success &= self._patch_windows_rc("LegalCopyright", updates["windows_legal_copyright"])
        if "icon_path" in updates:
            success &= self._patch_icon(updates["icon_path"])
        if "add_deps" in updates:
            success &= self._patch_deps(updates["add_deps"], "add")
        if "remove_deps" in updates:
            success &= self._patch_deps(updates["remove_deps"], "remove")
        
        if success:
            print_success("补丁应用完成")
        else:
            print_error("部分补丁应用失败")
        
        return success
    
    def _patch_organization(self, new_org: str) -> bool:
        """修改组织标识符"""
        files = [
            ("android/app/build.gradle", r'namespace\s+[\'"]([^\'"]+)[\'"]', f'namespace "{new_org}.{self.meta["project_name"]}"'),
            ("android/app/build.gradle", r'applicationId\s+[\'"]([^\'"]+)[\'"]', f'applicationId "{new_org}.{self.meta["project_name"]}"'),
            ("android/app/src/main/AndroidManifest.xml", r'package="[^"]+"', f'package="{new_org}.{self.meta["project_name"]}"'),
            ("ios/Runner.xcodeproj/project.pbxproj", r'PRODUCT_BUNDLE_IDENTIFIER = [^;]+;', f'PRODUCT_BUNDLE_IDENTIFIER = {new_org}.{self.meta["project_name"]};'),
        ]
        return self._replace_in_files(files)
    
    def _patch_display_name(self, new_name: str) -> bool:
        files = [
            ("android/app/src/main/res/values/strings.xml", r'<string name="app_name">[^<]+</string>', f'<string name="app_name">{new_name}</string>'),
            ("ios/Runner/Info.plist", r'<key>CFBundleDisplayName</key>\s*<string>[^<]+</string>', f'<key>CFBundleDisplayName</key>\n\t<string>{new_name}</string>'),
            ("windows/runner/Runner.rc", r'VALUE "ProductName",\s*"[^"]*"', f'VALUE "ProductName", "{new_name}"'),
        ]
        return self._replace_in_files(files)
    
    def _patch_version(self, new_version: str) -> bool:
        files = [
            ("pubspec.yaml", r'version:\s*[\'"]?[^\'"]+[\'"]?', f'version: {new_version}'),
            ("android/app/build.gradle", r'versionName\s+[\'"]?[^\'"]+[\'"]?', f'versionName "{new_version.split("+")[0]}"'),
            ("android/app/build.gradle", r'versionCode\s+\d+', f'versionCode {new_version.split("+")[1] if "+" in new_version else "1"}'),
            ("ios/Runner/Info.plist", r'<key>CFBundleShortVersionString</key>\s*<string>[^<]+</string>', f'<key>CFBundleShortVersionString</key>\n\t<string>{new_version.split("+")[0]}</string>'),
            ("ios/Runner/Info.plist", r'<key>CFBundleVersion</key>\s*<string>[^<]+</string>', f'<key>CFBundleVersion</key>\n\t<string>{new_version.split("+")[1] if "+" in new_version else "1"}</string>'),
        ]
        return self._replace_in_files(files)
    
    def _patch_uac_level(self, uac_level: str) -> bool:
        cmake_file = self.project_path / "windows/runner/CMakeLists.txt"
        if not cmake_file.exists():
            return False
        try:
            content = cmake_file.read_text(encoding="utf-8")
            uac_value = f"level='{uac_level}' uiAccess='false'"
            link_flags = f'LINK_FLAGS "/MANIFESTUAC:\\"{uac_value}\\""'

            lines = content.splitlines(keepends=True)
            new_lines = []
            in_commented_block = False
            has_active_block = False

            for line in lines:
                stripped = line.strip()
                core = stripped.lstrip('#').strip()
                if core.startswith('set_target_properties(${BINARY_NAME} PROPERTIES'):
                    in_commented_block = True
                    new_lines.append(line.replace('#set_target_properties', 'set_target_properties', 1))
                    continue
                if in_commented_block and core.startswith('LINK_FLAGS'):
                    indent = line[:len(line) - len(line.lstrip())]
                    new_lines.append(f'{indent}{link_flags}\n')
                    in_commented_block = False
                    continue
                if in_commented_block and core.startswith(')'):
                    in_commented_block = False
                    continue
                if stripped.startswith('set_target_properties(${BINARY_NAME} PROPERTIES'):
                    has_active_block = True
                new_lines.append(line)

            if not has_active_block and not any(l.strip().startswith('set_target_properties(${BINARY_NAME} PROPERTIES') for l in new_lines):
                if new_lines and not new_lines[-1].endswith('\n'):
                    new_lines[-1] += '\n'
                new_lines.append(f'\nset_target_properties(${{BINARY_NAME}} PROPERTIES\n        {link_flags})\n')

            cmake_file.write_text(''.join(new_lines), encoding="utf-8")
            return True
        except Exception:
            return False
    
    def _patch_windows_rc(self, key: str, value: str) -> bool:
        rc_file = self.project_path / "windows/runner/Runner.rc"
        if not rc_file.exists():
            return False
        content = rc_file.read_text(encoding="utf-8")
        pattern = rf'VALUE "{key}",\s*"[^"]*"'
        new_content = re.sub(pattern, f'VALUE "{key}", "{value}"', content)
        rc_file.write_text(new_content, encoding="utf-8")
        return True
    
    def _patch_icon(self, icon_path: str) -> bool:
        from ..utils.icons import IconGenerator
        gen = IconGenerator()
        return gen.generate(icon_path, self.project_path, self.meta["project_name"])
    
    def _patch_deps(self, deps: List[str], action: str) -> bool:
        for dep in deps:
            cmd = ["flutter", "pub", "add" if action == "add" else "remove", dep]
            result = run_cmd(cmd, cwd=str(self.project_path))
            if result.returncode != 0:
                print(f"[red]错误: {action} {dep} 失败[/red]")
                return False
        # pub get
        result = run_cmd(["flutter", "pub", "get"], cwd=str(self.project_path))
        return result.returncode == 0
    
    def _replace_in_files(self, files: List[tuple]) -> bool:
        for rel_path, pattern, replacement in files:
            file_path = self.project_path / rel_path
            if not file_path.exists():
                print(f"[yellow]警告: 文件不存在: {rel_path}[/yellow]")
                continue
            content = file_path.read_text(encoding="utf-8")
            new_content = re.sub(pattern, replacement, content)
            if new_content != content:
                file_path.write_text(new_content, encoding="utf-8")
        return True