# 补丁向导

from typing import Dict, List, Optional
from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.panel import Panel
from InquirerPy import inquirer
from InquirerPy.base.control import Choice

from ..utils.console import console, print_banner
from ..patchers.project import ProjectPatcher
from ..core.constants import L, UAC_LEVELS


class PatchWizard:
    """补丁交互向导"""
    
    def __init__(self, console_instance: Console):
        self.console = console_instance
    
    def run(self, project_path: str) -> bool:
        self.console.clear()
        from ..utils.console import print_banner
        print_banner()
        
        from ..patchers.project import ProjectPatcher
        patcher = ProjectPatcher(project_path, self.console)
        
        self.console.print(Panel(f"[bold]当前项目:[/bold] {patcher.meta['display_name']} ({patcher.meta['organization']}.{patcher.meta['project_name']})", border_style="cyan"))
        
        # 选择要修改的类别
        categories = inquirer.checkbox(
            message="选择要修改的配置类别（空格选中，回车确认）：",
            choices=[
                Choice("identity", f"身份标识 (当前: {patcher.meta['organization']}.{patcher.meta['project_name']})"),
                Choice("display", f"显示名称 (当前: {patcher.meta['display_name']})"),
                Choice("version", f"版本号 (当前: {patcher.meta['version']})"),
                Choice("uac", f"Windows UAC 级别 (当前: {patcher.meta['uac_level']})"),
                Choice("win_rc", f"Windows 版本资源 (公司名/版权/描述)"),
                Choice("icon", f"应用图标 (当前: {'已设置' if patcher.meta['has_icon'] else '未设置'})"),
                Choice("deps", "依赖增删 (pub add/remove)"),
            ],
        ).execute()
        
        if not categories:
            return True
        
        updates = {}
        
        if "identity" in categories:
            updates["organization"] = Prompt.ask(
                "新组织标识符 (反向域名)", 
                default=patcher.meta["organization"]
            )
        
        if "display" in categories:
            updates["display_name"] = Prompt.ask(
                "新显示名称:", 
                default=patcher.meta["display_name"]
            )
        
        if "version" in categories:
            updates["version"] = Prompt.ask(
                "新版本号:", 
                default=patcher.meta["version"]
            )
        
        if "uac" in categories:
            uac_choices = [Choice(k, v) for k, v in {
                "asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
                "highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
                "requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
            }.items()]
            updates["uac_level"] = inquirer.select(
                message="Windows UAC 权限级别",
                choices=uac_choices,
                default=patcher.meta["uac_level"],
            ).execute()
        
        if "win_rc" in categories:
            updates["windows_company_name"] = Prompt.ask(
                "公司名:", 
                default=patcher.meta.get("windows_company_name", "Company")
            )
            updates["windows_legal_copyright"] = Prompt.ask(
                "版权声明:", 
                default=patcher.meta.get("windows_legal_copyright", f"Copyright © 2026 Company. All rights reserved.")
            )
        
        if "icon" in categories:
            from ..utils.filesystem import pick_file_gui
            icon_path = pick_file_gui("选择新应用图标")
            if icon_path:
                updates["icon_path"] = icon_path
        
        if "deps" in categories:
            action = inquirer.select(
                message="操作类型:",
                choices=[Choice("add", "添加依赖"), Choice("remove", "移除依赖")],
            ).execute()
            deps = Prompt.ask("依赖包名 (逗号分隔)").strip()
            if deps:
                dep_list = [d.strip() for d in deps.split(",")]
                if action == "add":
                    updates["add_deps"] = dep_list
                else:
                    updates["remove_deps"] = dep_list
        
        if not updates:
            return True
        
        # 确认摘要
        self._show_patch_summary(updates)
        
        if not Confirm.ask("确认应用以上变更？", default=True):
            console.print("[yellow]已取消[/yellow]")
            return False
        
        # 执行
        patcher = ProjectPatcher(project_path, self.console)
        success = patcher.patch(updates)
        
        if success and Confirm.ask("完成后跑 flutter analyze 验收？", default=True):
            from ..commands.verify import run_verify
            run_verify(project_path, strict=True)
        
        return success
    
    def _show_patch_summary(self, updates: Dict):
        self.console.clear()
        from ..utils.console import print_banner
        print_banner()
        
        from rich.table import Table
        table = Table(title="即将应用的变更", show_lines=True, border_style="yellow")
        table.add_column("类别", style="cyan")
        table.add_column("新值", style="white")
        
        for key, value in updates.items():
            if isinstance(value, list):
                value = ", ".join(value)
            table.add_row(key, str(value))
        
        console.print(table)