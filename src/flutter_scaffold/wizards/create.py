# 创建向导

import sys
import re
from typing import Optional, List, Callable, Any
from pathlib import Path
from enum import Enum

from rich.prompt import Prompt, Confirm
from rich.console import Console

from InquirerPy import inquirer
from InquirerPy.base.control import Choice

from ..utils.console import console, print_banner
from ..utils.prompts import (
    prompt_input, prompt_select, prompt_checkbox, prompt_confirm,
    prompt_path, prompt_file, confirm_overwrite
)
from ..templates.manager import TemplateManager
from ..core.config import ProjectConfig
from ..core.constants import L, DEFAULT_PLATFORMS, PLATFORM_CHOICES, UAC_LEVELS


class WizardAction(Enum):
    """向导动作"""
    CONTINUE = "continue"
    BACK = "back"
    MAIN_MENU = "main_menu"
    QUIT = "quit"
    FINISH = "finish"


class CreateWizard:
    """交互式创建向导"""
    
    def __init__(self, console_instance: Console, template_manager: TemplateManager):
        self.console = console_instance
        self.template_manager = template_manager
        self._banner_printed = False
        self._data = {}
        self._current_step = 0
        self._steps = [
            "basic_info",      # 项目名称、保存位置、组织标识符、显示名称、版本
            "platforms",       # 目标平台
            "template",        # 选择模板
            "modules",         # 启用模块
            "uac",             # UAC 级别
            "icon",            # 图标
            "deps",            # 依赖策略
            "summary",         # 确认摘要
        ]
        self._max_step = len(self._steps) - 1
        self._collected = {}
    
    def _clear_content_area(self):
        """把光标移到 banner 下方，并清除从当前位置到屏幕底部的所有内容。

        banner 占据屏幕顶部约 12 行，从第 13 行开始才是步骤内容区。
        使用 raw ANSI 序列直接写 stdout，绕过 rich 的文本转义，避免
        \033[12;1H\033[J 被当成普通字符打印出来。
        """
        sys.stdout.write("\033[12;1H\033[J")
        sys.stdout.flush()

    def _show_header(self, step_title: str):
        """在 banner 下方原地刷新步骤标题，不重复打印 banner。"""
        self._clear_content_area()
        self.console.print(f"\n[bold cyan]步骤 {self._current_step + 1}/{len(self._steps)}: {step_title}[/bold cyan]\n")
        self.console.print("[dim]输入 b/back 返回上一步, m/menu 返回主菜单, q 退出[/dim]\n")
    
    def _prompt_with_navigation(self, prompt_func, *args, **kwargs):
        """
        带导航的提示函数
        返回 (value, action) 元组
        action 可以是: WizardAction.CONTINUE, WizardAction.BACK, WizardAction.MAIN_MENU, WizardAction.QUIT
        """
        while True:
            try:
                value = Prompt.ask(
                    f"{kwargs.get('message', '')} [↑返回/↓继续/q退出]",
                    default=kwargs.get('default', ''),
                    show_default=True,
                ).strip()
                
                # 处理导航命令
                if value.lower() in ('q', 'quit', 'exit'):
                    if Confirm.ask("确定要退出吗？", default=False):
                        return None, WizardAction.QUIT
                    continue
                elif value.lower() in ('b', 'back'):
                    return None, WizardAction.BACK
                elif value.lower() in ('m', 'menu', 'main'):
                    return None, WizardAction.MAIN_MENU
                elif value == '' and 'default' not in kwargs:
                    console.print("[red]不能为空[/red]")
                    continue
                    
                return value, WizardAction.CONTINUE
                
            except KeyboardInterrupt:
                if Confirm.ask("\n确定要退出吗？", default=False):
                    return None, WizardAction.QUIT
                continue
            except EOFError:
                return None, WizardAction.QUIT

    def run(self) -> Optional['ProjectConfig']:
        """运行向导：进入时清屏并打印一次 banner，之后每个步骤在 banner 下方原地刷新。"""
        self.console.clear()
        print_banner()  # banner 仅在进入向导时打印 1 次

        # 步骤列表
        steps = [
            ("basic_info", "项目基础信息", self._step_basic_info),
            ("platforms", "目标平台", self._step_platforms),
            ("template", "选择模板", self._step_template),
            ("modules", "启用模块", self._step_modules),
            ("uac", "UAC 权限级别", self._step_uac),
            ("icon", "应用图标", self._step_icon),
            ("deps", "依赖策略", self._step_deps),
            ("network", "网络探测", self._step_network),
            ("summary", "确认摘要", self._step_summary),
        ]

        while self._current_step < len(steps):
            step_name, step_title, step_func = steps[self._current_step]

            # 不再 console.clear()，也不再 print_banner()。
            # 只在 banner 下方原地刷新步骤标题与内容。
            self._show_header(step_title)
            
            try:
                result = step_func()
                
                if result is None:  # 用户退出
                    return None
                elif result == WizardAction.BACK:
                    if self._current_step > 0:
                        self._current_step -= 1
                    continue
                elif result == WizardAction.MAIN_MENU:
                    return None  # 返回主菜单由外层处理
                elif result == WizardAction.QUIT:
                    return None
                elif result == WizardAction.FINISH:
                    break
                
                self._collected.update(result)
                self._current_step += 1
                
            except KeyboardInterrupt:
                if Confirm.ask("\n确定要退出吗？", default=False):
                    return None
                continue
            except EOFError:
                return None
        
        # 所有步骤完成，返回配置（映射 org -> organization）
        config_data = dict(self._collected)
        if "org" in config_data:
            config_data["organization"] = config_data.pop("org")
        return ProjectConfig(**config_data)

    def _step_basic_info(self):
        """步骤 1: 项目基础信息"""
        self._show_header("步骤 1/8: 项目基础信息")
        
        # 项目名称
        while True:
            name, action = self._prompt_with_navigation(
                message="项目名称",
                validator=lambda x: x and re.match(r'^[a-z_][a-z0-9_]*$', x),
                error_msg="项目名称必须是 snake_case (小写字母、数字、下划线，不能以数字开头)"
            )
            if name is None:
                return None
            if self._validate_project_name(name):
                break
            console.print("[red]项目名称必须是 snake_case (小写字母、数字、下划线，不能以数字开头)[/red]")
        
        # 保存位置选择方式（增加返回上一步、退出）
        save_mode = inquirer.select(
            message="保存位置选择方式",
            choices=[
                Choice("input", "手动输入路径"),
                Choice("gui", "图形界面选择文件夹"),
                Choice("back", "↩ 返回上一步"),
                Choice("quit", "✕ 退出向导"),
            ],
            default="gui",
        ).execute()
        if save_mode == "back":
            return WizardAction.BACK
        if save_mode == "quit":
            return WizardAction.QUIT
        
        if save_mode == "input":
            path = Prompt.ask("保存位置", default=str(Path.cwd())).strip()
            if not path:
                path = str(Path.cwd())
        else:
            from ..utils.filesystem import pick_folder_gui
            gui_path = pick_folder_gui("选择项目保存位置", str(Path.cwd()))
            path = gui_path if gui_path else str(Path.cwd())
        
        # 组织标识符
        while True:
            org = Prompt.ask("组织标识符 (反向域名，如 com.kingsley)", default="com.example").strip()
            if self._validate_reverse_domain(org):
                break
            console.print("[yellow]提示: 建议使用标准反向域名格式 (如 com.example)，当前输入可能不符合标准[/yellow]")
            if Confirm.ask("是否继续使用该标识符？", default=True):
                break
        
        # 显示名称
        display_name = Prompt.ask("应用显示名称", default="").strip()
        if not display_name:
            display_name = name.replace('_', ' ').title().replace(' ', '')
        
        # 版本
        version = Prompt.ask("版本号", default="1.0.0+1").strip()
        
        return {
            'name': name,
            'path': path,
            'org': org,
            'display_name': display_name,
            'version': version,
        }
    
    def _step_platforms(self):
        """步骤 2: 目标平台"""
        self._show_header("步骤 2/8: 目标平台")
        
        platform_choices = [
            Choice(k, v) for k, v in {
                "windows": "Windows",
                "linux": "Linux",
                "macos": "macOS",
                "ios": "iOS",
                "android": "Android",
                "web": "Web",
            }.items()
        ]
        
        platforms = inquirer.checkbox(
            message="目标平台（选中“返回上一步”可回到上一步，选中“退出”可退出向导）",
            choices=[Choice(k, v) for k, v in {
                "windows": "Windows",
                "linux": "Linux",
                "macos": "macOS",
                "ios": "iOS",
                "android": "Android",
                "web": "Web",
            }.items()] + [
                Choice("back", "↩ 返回上一步"),
                Choice("quit", "✕ 退出向导"),
            ],
            default=["windows", "linux", "macos", "web"],
        ).execute()
        
        if "back" in platforms:
            return WizardAction.BACK
        if "quit" in platforms:
            return WizardAction.QUIT
        
        if not platforms:
            platforms = ["windows", "linux", "macos", "web"]
        
        return {'platforms': platforms}
    
    def _step_template(self):
        """步骤 3: 选择模板"""
        self._show_header("步骤 3/8: 选择模板")
        
        templates = self.template_manager.list_templates()
        template_choices = [Choice(t["name"], f"{t['name']} - {t['description']} (v{t['version']})") for t in templates]
        template = inquirer.select(
            message="选择模板",
            choices=template_choices + [
                Choice("back", "↩ 返回上一步"),
                Choice("quit", "✕ 退出向导"),
            ],
        ).execute()
        
        if template == "back":
            return WizardAction.BACK
        if template == "quit":
            return WizardAction.QUIT
        
        return {'template': template}
    
    def _step_modules(self):
        """步骤 4: 启用模块"""
        self._show_header("步骤 4/8: 启用模块")
        
        module_choices = [
            Choice("core", "核心架构 (必选)"),
            Choice("windows_cpp", "Windows 原生层"),
        ]
        modules = inquirer.checkbox(
            message="启用模块 (空格选中，回车确认；核心架构必选；选中“返回上一步”可回到上一步，选中“退出”可退出向导)",
            choices=[
                Choice("core", "核心架构 (必选)"),
                Choice("windows_cpp", "Windows 原生层"),
                Choice("back", "↩ 返回上一步"),
                Choice("quit", "✕ 退出向导"),
            ],
            default=["core"],
        ).execute()
        
        if "back" in modules:
            return WizardAction.BACK
        if "quit" in modules:
            return WizardAction.QUIT
        
        if "core" not in modules:
            modules.insert(0, "core")
        
        return {'modules': modules}
    
    def _step_uac(self):
        """步骤 5: UAC 级别"""
        self._show_header("步骤 5/8: Windows UAC 权限级别")
        
        uac_choices = [
            Choice("asInvoker", "asInvoker (默认, 不弹 UAC, 普通权限)"),
            Choice("highestAvailable", "highestAvailable (管理员则提权, 普通则不提)"),
            Choice("requireAdministrator", "requireAdministrator (强制管理员, 启动弹 UAC)"),
        ]
        uac_level = inquirer.select(
            message="Windows UAC 权限级别",
            choices=[
                Choice("asInvoker", "asInvoker (默认, 不弹 UAC, 普通权限)"),
                Choice("highestAvailable", "highestAvailable (管理员则提权, 普通则不提)"),
                Choice("requireAdministrator", "requireAdministrator (强制管理员, 启动弹 UAC)"),
                Choice("back", "↩ 返回上一步"),
                Choice("quit", "✕ 退出向导"),
            ],
            default="asInvoker",
        ).execute()
        
        if uac_level == "back":
            return WizardAction.BACK
        if uac_level == "quit":
            return WizardAction.QUIT
        
        return {'uac_level': uac_level}
    
    def _step_icon(self):
        """步骤 6: 应用图标"""
        self._show_header("步骤 6/8: 应用图标")
        
        icon_path = ""
        if Confirm.ask("是否设置应用图标？", default=True):
            icon_path = prompt_file("选择应用图标源文件 (PNG/ICO/SVG)")
        
        return {'icon_path': icon_path or ""}
    
    def _step_deps(self):
        """步骤 7/9: 依赖策略"""
        self._show_header("步骤 7/9: 依赖策略")
        
        auto_deps = Confirm.ask("自动安装依赖 (flutter pub add/get)?", default=True)
        verify_analyze = Confirm.ask("创建后自动 flutter analyze 零容忍?", default=True)
        
        return {'auto_deps': auto_deps, 'verify_analyze': verify_analyze}
    
    def _step_network(self):
        """步骤 8/9: 网络探测设置"""
        self._show_header("步骤 8/9: 网络探测设置")
        
        self.console.print("[dim]网络探测会在创建前检测网络连通性，自动选择最优镜像源。[/dim]")
        self.console.print("[dim]国内环境建议开启，会自动降级到国内镜像源（flutter-io.cn、清华、阿里）。[/dim]\n")
        
        network_probe = Confirm.ask("是否启用网络探测？", default=True)
        
        return {'network_probe': network_probe}
    
    def _step_summary(self):
        """步骤 8: 确认摘要"""
        self._show_header("步骤 8/8: 确认摘要")
        
        from rich.table import Table
        from rich.box import ASCII as BOX_ASCII
        
        table = Table(title="创建配置摘要", show_lines=True, border_style="cyan", box=BOX_ASCII)
        table.add_column("项目", style="cyan")
        table.add_column("值", style="white")
        
        rows = [
            ("项目名称", self._collected.get('name', '')),
            ("保存路径", str(Path(self._collected.get('path', '')) / self._collected.get('name', ''))),
            ("组织标识", self._collected.get('org', '')),
            ("显示名称", self._collected.get('display_name', '')),
            ("版本", self._collected.get('version', '')),
            ("目标平台", ", ".join(self._collected.get('platforms', []))),
            ("UAC 级别", self._collected.get('uac_level', '')),
            ("模板", self._collected.get('template', '')),
            ("启用模块", ", ".join(self._collected.get('modules', []))),
            ("网络探测", "启用" if self._collected.get('network_probe', True) else "跳过"),
        ]
        for k, v in rows:
            table.add_row(k, v)
        
        console.print(table)
        
        if not Confirm.ask("确认创建？", default=True):
            return WizardAction.BACK
        
        return WizardAction.FINISH

    def _prompt_with_navigation(self, message: str, default: str = "", 
                                validator: Callable[[str], bool] = None,
                                error_msg: str = "输入无效",
                                transformer: Callable[[str], Any] = None) -> tuple:
        """带导航的输入提示
        返回: (value, action) 元组
        """
        while True:
            try:
                value = Prompt.ask(
                    f"{message} [b返回/m菜单/q退出]",
                    default="",
                ).strip()
                
                # 处理导航命令
                if value.lower() in ('q', 'quit', 'exit'):
                    if Confirm.ask("确定要退出吗？", default=False):
                        return None, WizardAction.QUIT
                    continue
                elif value.lower() in ('b', 'back'):
                    return None, WizardAction.BACK
                elif value.lower() in ('m', 'menu', 'main'):
                    return None, WizardAction.MAIN_MENU
                elif value == '' and not default:
                    console.print("[red]不能为空[/red]")
                    continue
                
                # 验证
                if validator and not validator(value):
                    console.print(f"[red]{error_msg}[/red]")
                    continue
                
                return value, WizardAction.CONTINUE
                
            except KeyboardInterrupt:
                if Confirm.ask("\n确定要退出吗？", default=False):
                    return None, WizardAction.QUIT
                continue
            except EOFError:
                return None, WizardAction.QUIT
    
    def _validate_project_name(self, name: str) -> bool:
        import re
        return bool(re.match(r'^[a-z_][a-z0-9_]*$', name))

    def _validate_reverse_domain(self, domain: str) -> bool:
        import re
        return bool(re.match(r'^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+$', domain))

    # ... 省略其他步骤方法，结构同上