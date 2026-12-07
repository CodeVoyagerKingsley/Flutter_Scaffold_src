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
from ..core.exceptions import ScaffoldError
from ..utils.filesystem import pick_file_gui, pick_folder_gui


class PatchWizard:
    """补丁交互向导"""

    def __init__(self, console_instance: Console):
        self.console = console_instance

    def run(self, project_path: str) -> bool:  # noqa: PLR0911,PLR0912,PLR0915
        self.console.clear()
        print_banner()

        # 降级处理：若初始路径不是有效 Flutter 项目，进入路径选择循环
        project_path = self._ensure_flutter_project(project_path)
        if project_path is None:
            # 用户选择了返回/退出
            console.print("[yellow]已取消[/yellow]")
            return False

        # 严格校验：必须是有效的 Flutter 项目
        try:
            patcher = ProjectPatcher(project_path, self.console)
        except ScaffoldError as e:
            self.console.print(f"[red]{e}[/red]")
            return False

        self.console.print(
            Panel(
                f"[bold]当前项目:[/bold] {patcher.meta['display_name']} ({patcher.meta['organization']}.{patcher.meta['project_name']})",
                border_style="cyan",
            )
        )

        # 选择要修改的类别（增加显式“返回上一步”选项）
        categories = inquirer.checkbox(
            message="选择要修改的配置类别（空格选中，回车确认；选中“返回上一步”可回到主菜单）：",
            choices=[
                Choice(
                    "identity",
                    f"身份标识 (当前: {patcher.meta['organization']}.{patcher.meta['project_name']})",
                ),
                Choice("display", f"显示名称 (当前: {patcher.meta['display_name']})"),
                Choice("version", f"版本号 (当前: {patcher.meta['version']})"),
                Choice("uac", f"Windows UAC 级别 (当前: {patcher.meta['uac_level']})"),
                Choice("win_rc", f"Windows 版本资源 (公司名/版权/描述)"),
                Choice(
                    "icon", f"应用图标 (当前: {'已设置' if patcher.meta['has_icon'] else '未设置'})"
                ),
                Choice("deps", "依赖增删 (pub add/remove)"),
                Choice("back", "↩ 返回上一步"),
            ],
        ).execute()

        # 用户选中了“返回上一步”，回到主菜单
        if "back" in categories:
            return False

        if not categories:
            return True

        updates = {}

        if "identity" in categories:
            updates["organization"] = Prompt.ask(
                "新组织标识符 (反向域名)", default=patcher.meta["organization"]
            )

        if "display" in categories:
            updates["display_name"] = Prompt.ask(
                "新显示名称:", default=patcher.meta["display_name"]
            )

        if "version" in categories:
            updates["version"] = Prompt.ask("新版本号:", default=patcher.meta["version"])

        if "uac" in categories:
            uac_choices = [
                Choice(k, v)
                for k, v in {
                    "asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
                    "highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
                    "requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
                }.items()
            ]
            uac_choices_with_back = [*list(uac_choices), Choice("back", "↩ 返回上一步")]
            uac_result = inquirer.select(
                message="Windows UAC 权限级别",
                choices=uac_choices_with_back,
                default=patcher.meta["uac_level"],
            ).execute()
            if uac_result == "back":
                return False
            updates["uac_level"] = uac_result

        if "win_rc" in categories:
            updates["windows_company_name"] = Prompt.ask(
                "公司名:", default=patcher.meta.get("windows_company_name", "Company")
            )
            updates["windows_legal_copyright"] = Prompt.ask(
                "版权声明:",
                default=patcher.meta.get(
                    "windows_legal_copyright", f"Copyright © 2026 Company. All rights reserved."
                ),
            )

        if "icon" in categories:
            icon_path = pick_file_gui("选择新应用图标")
            if icon_path:
                updates["icon_path"] = icon_path

        if "deps" in categories:
            deps_action_choices = [
                Choice("add", "添加依赖"),
                Choice("remove", "移除依赖"),
                Choice("back", "↩ 返回上一步"),
            ]
            action = inquirer.select(
                message="操作类型:",
                choices=deps_action_choices,
            ).execute()
            if action == "back":
                return False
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

        # 执行（再次实例化，确保拿到最新元数据）
        patcher = ProjectPatcher(project_path, self.console)
        success = patcher.patch(updates)

        if success and Confirm.ask("完成后跑 flutter analyze 验收？", default=True):
            from ..commands.verify import run_verify

            verify_result = run_verify(project_path, strict=True)
            success = success and (verify_result == 0)

        return success

    def _ensure_flutter_project(self, project_path: str) -> Optional[str]:
        """确保给定路径是有效的 Flutter 项目。

        降级处理：若不是，提示用户并提供选项：
        1. 手动输入项目路径
        2. GUI 选择项目路径
        3. 返回上一步（取消）

        返回有效的项目路径字符串，或 None 表示用户取消。
        """
        from ..core.exceptions import ScaffoldError

        while True:
            try:
                patcher = ProjectPatcher(project_path, self.console)
                if patcher.is_flutter_project():
                    return project_path
            except ScaffoldError:
                pass

            # 不是有效 Flutter 项目，进入降级选项
            self.console.print(f"\n[red]目录不是有效的 Flutter 项目:[/red] {project_path}")
            self.console.print(
                "[yellow]缺少 pubspec.yaml 或 pubspec.yaml 内容无效（无 name 字段）。[/yellow]\n"
            )

            action = inquirer.select(
                message="请选择操作",
                choices=[
                    Choice("manual", "1. 手动输入项目路径"),
                    Choice("gui", "2. GUI 选择项目路径"),
                    Choice("back", "3. 返回上一步"),
                ],
                default="manual",
            ).execute()

            if action == "manual":
                new_path = Prompt.ask("请输入 Flutter 项目路径").strip()
                if new_path:
                    project_path = new_path
                    continue
                # 用户输入为空，继续循环重新提示
                continue
            if action == "gui":
                gui_path = pick_folder_gui("选择 Flutter 项目目录")
                if gui_path:
                    project_path = gui_path
                    continue
                # 用户取消 GUI，继续循环
                continue
            if action == "back":
                return None
            # 意外选项，继续循环
            continue

    def _show_patch_summary(self, updates: Dict) -> None:
        """打印即将应用的变更摘要（确认前调用）。"""
        self.console.clear()
        print_banner()

        from rich.box import ASCII as BOX_ASCII

        table = Table(title="即将应用的变更", show_lines=True, border_style="yellow", box=BOX_ASCII)
        table.add_column("类别", style="cyan")
        table.add_column("新值", style="white")

        for key, raw_value in updates.items():
            value = ", ".join(raw_value) if isinstance(raw_value, list) else raw_value
            table.add_row(key, str(value))

        console.print(table)
