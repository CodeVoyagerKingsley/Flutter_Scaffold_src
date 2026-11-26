# 命令分发器

import os
import sys
from pathlib import Path
from typing import Any

from rich.prompt import Prompt

from ..utils.console import console
from ..core.exceptions import UserCancelledError, ScaffoldError


def _clear_screen():
    """跨平台真正清屏（不滚动，不闪烁）"""
    if sys.platform == "win32":
        os.system("cls")
    else:
        os.system("clear")


def dispatch(args) -> int:
    """分发命令执行"""
    # 惰性导入命令类，避免循环导入
    def get_command_class(name: str):
        if name == "create":
            from ..commands.create import CreateCommand
            return CreateCommand
        elif name == "patch":
            from ..commands.patch import PatchCommand
            return PatchCommand
        elif name == "verify":
            from ..commands.verify import VerifyCommand
            return VerifyCommand
        elif name == "doctor":
            from ..commands.doctor import DoctorCommand
            return DoctorCommand
        return None

    if not hasattr(args, 'command') or args.command is None:
        # 无子命令 -> 交互模式
        return run_interactive_mode()

    if args.command == "help":
        from .parser import build_parser_v2
        parser = build_parser_v2()
        parser.print_help()
        return 0

    cmd_class = None
    if args.command == "create":
        from ..commands.create import CreateCommand
        cmd_class = CreateCommand
    elif args.command == "patch":
        from ..commands.patch import PatchCommand
        cmd_class = PatchCommand
    elif args.command == "verify":
        from ..commands.verify import VerifyCommand
        cmd_class = VerifyCommand
    elif args.command == "doctor":
        from ..commands.doctor import DoctorCommand
        cmd_class = DoctorCommand

    if not cmd_class:
        print(f"未知命令: {args.command}")
        return 1

    try:
        cmd = cmd_class()
        return cmd.run(sys.argv[2:])
    except KeyboardInterrupt:
        print("\n[yellow]已取消[/yellow]")
        return 0
    except Exception as e:
        if "--verbose" in sys.argv or "-v" in sys.argv:
            import traceback
            traceback.print_exc()
        else:
            from ..utils.console import console
            console.print(f"[red]错误: {e}[/red]")
        return 1


def run_interactive_mode() -> int:
    """运行交互式主菜单（循环，直至用户选择 exit 或按 Ctrl+C）

    每次回到主菜单时，先清除整个屏幕并重新打印 Banner，确保子命令
    输出的表格等内容不会残留。由于 Windows PowerShell 默认不处理 ANSI
    转义序列，\033[... 原地刷新指令不可靠，改用 console.clear() +
    重印 Banner 的方式，保证界面干净。
    """
    from pathlib import Path
    from ..templates.manager import TemplateManager
    from ..wizards.create import CreateWizard
    from ..wizards.patch import PatchWizard
    from ..utils.console import console, print_banner
    from InquirerPy import inquirer
    from InquirerPy.base.control import Choice

    # __file__ = src/flutter_scaffold/cli/dispatcher.py
    # Need 4 parents to reach project root: cli -> flutter_scaffold -> src -> project_root
    templates_root = Path(__file__).parent.parent.parent.parent / "templates"
    template_manager = TemplateManager(templates_root)

    def run_with_inquirer():
        """尝试使用 InquirerPy 运行交互菜单"""
        from InquirerPy import inquirer
        from InquirerPy.base.control import Choice
        
        while True:
            _clear_screen()
            print_banner()

            try:
                action = inquirer.select(
                    message="请选择操作",
                    choices=[
                        Choice("create", "1. 🚀 创建新项目 (create)"),
                        Choice("patch", "2. 🔧 修改现有项目 (patch)"),
                        Choice("verify", "3. ✅ 验收检查 (verify)"),
                        Choice("doctor", "4. 🩺 环境体检 (doctor)"),
                        Choice("help", "5. ❓ 查看帮助 (help)"),
                        Choice("exit", "6. 🚪 退出"),
                    ],
                    default="create",
                ).execute()
            except KeyboardInterrupt:
                console.print("\n[yellow]已取消[/yellow]")
                return 0

            if action == "create":
                wizard = CreateWizard(console, template_manager)
                try:
                    config = wizard.run()
                except KeyboardInterrupt:
                    console.print("\n[yellow]已取消[/yellow]")
                    continue

                if config:
                    from ..creators.project import ProjectCreator
                    creator = ProjectCreator(config, console)
                    success = creator.create()
                    continue
            elif action == "patch":
                wizard = PatchWizard(console)
                try:
                    success = wizard.run(str(Path.cwd()))
                except KeyboardInterrupt:
                    console.print("\n[yellow]已取消[/yellow]")
                    continue
                continue
            elif action == "verify":
                from ..commands.verify import VerifyCommand
                from ..utils.filesystem import pick_folder_gui

                while True:
                    path_action = inquirer.select(
                        message="请选择项目路径输入方式",
                        choices=[
                            Choice("manual", "1. 手动输入项目路径"),
                            Choice("gui", "2. GUI 选择项目路径"),
                            Choice("back", "3. 返回上一步"),
                        ],
                        default="manual",
                    ).execute()

                    if path_action is None or path_action == "back":
                        break

                    if path_action == "manual":
                        project_path = Prompt.ask("请输入 Flutter 项目路径", default=str(Path.cwd())).strip()
                        if not project_path:
                            project_path = str(Path.cwd())
                    elif path_action == "gui":
                        gui_path = pick_folder_gui("选择 Flutter 项目目录")
                        if not gui_path:
                            continue
                        project_path = gui_path
                    else:
                        continue

                    cmd = VerifyCommand(console)
                    try:
                        cmd.run([f"--project={project_path}", "--strict"])
                    except KeyboardInterrupt:
                        console.print("\n[yellow]已取消[/yellow]")
                        continue
                    continue
            elif action == "doctor":
                while True:
                    scan_action = inquirer.select(
                        message="请选择扫描模式：",
                        choices=[
                            Choice("normal", "1. 普通扫描"),
                            Choice("deep", "2. 深度扫描（需管理员权限）"),
                            Choice("back", "3. 返回上一步"),
                        ],
                        default="normal",
                    ).execute()

                    if scan_action is None or scan_action == "back":
                        break

                    if scan_action == "normal":
                        from ..commands.doctor import DoctorCommand

                        cmd = DoctorCommand(console)
                        try:
                            cmd.run([])
                        except KeyboardInterrupt:
                            console.print("\n[yellow]已取消[/yellow]")
                            continue

                        doctor_action = inquirer.select(
                            message="系统环境体检已完成，请选择后续操作：",
                            choices=[
                                Choice("exit", "1. 退出"),
                                Choice("back", "2. 返回上一步"),
                            ],
                            default="back",
                        ).execute()

                        if doctor_action is None or doctor_action == "exit":
                            console.print("[yellow]再见[/yellow]")
                            return 0
                        continue

                    elif scan_action == "deep":
                        from ..commands.doctor import DoctorCommand

                        cmd = DoctorCommand(console)
                        try:
                            cmd.run(["--deep-scan"])
                        except KeyboardInterrupt:
                            console.print("\n[yellow]已取消[/yellow]")
                            continue

                        doctor_action = inquirer.select(
                            message="深度扫描已完成，请选择后续操作：",
                            choices=[
                                Choice("exit", "1. 退出"),
                                Choice("back", "2. 返回上一步"),
                            ],
                            default="back",
                        ).execute()

                        if doctor_action is None or doctor_action == "exit":
                            console.print("[yellow]再见[/yellow]")
                            return 0
                        continue
            elif action == "help":
                from .parser import build_parser_v2
                parser = build_parser_v2()
                parser.print_help()
                continue
            elif action == "exit":
                console.print("[yellow]再见[/yellow]")
                return 0
    
    def run_simple_menu():
        """回退到简单的文本菜单（用于不支持 InquirerPy 的终端）"""
        from ..utils.console import console
        from rich.prompt import Prompt
        
        while True:
            _clear_screen()
            print_banner()
            
            console.print("\n[bold cyan]请选择操作:[/bold cyan]")
            console.print("  1. 🚀 创建新项目 (create)")
            console.print("  2. 🔧 修改现有项目 (patch)")
            console.print("  3. ✅ 验收检查 (verify)")
            console.print("  4. 🩺 环境体检 (doctor)")
            console.print("  5. ❓ 查看帮助 (help)")
            console.print("  6. 🚪 退出")
            
            try:
                choice = Prompt.ask("[bold cyan]请输入选项 (1-6)[/bold cyan]", 
                                  choices=["1", "2", "3", "4", "5", "6"], default="1")
            except (KeyboardInterrupt, EOFError):
                console.print("\n[yellow]已取消[/yellow]")
                return 0
            
            if choice == "1":
                wizard = CreateWizard(console, template_manager)
                try:
                    config = wizard.run()
                except KeyboardInterrupt:
                    console.print("\n[yellow]已取消[/yellow]")
                    continue

                if config:
                    from ..creators.project import ProjectCreator
                    creator = ProjectCreator(config, console)
                    success = creator.create()
                    continue
            elif choice == "2":
                wizard = PatchWizard(console)
                try:
                    success = wizard.run(str(Path.cwd()))
                except KeyboardInterrupt:
                    console.print("\n[yellow]已取消[/yellow]")
                    continue
                continue
            elif choice == "3":
                from ..commands.verify import VerifyCommand
                from ..utils.filesystem import pick_folder_gui

                while True:
                    console.print("\n[bold cyan]请选择项目路径输入方式:[/bold cyan]")
                    console.print("  1. 手动输入项目路径")
                    console.print("  2. GUI 选择项目路径")
                    console.print("  3. 返回上一步")
                    
                    try:
                        path_choice = Prompt.ask("[bold cyan]请输入选项 (1-3)[/bold cyan]", 
                                            choices=["1", "2", "3"], default="1")
                    except (KeyboardInterrupt, EOFError):
                        console.print("\n[yellow]已取消[/yellow]")
                        break
                    
                    if path_choice == "3":
                        break

                    if path_choice == "1":
                        project_path = Prompt.ask("请输入 Flutter 项目路径", default=str(Path.cwd())).strip()
                        if not project_path:
                            project_path = str(Path.cwd())
                    elif path_choice == "2":
                        from ..utils.filesystem import pick_folder_gui
                        gui_path = pick_folder_gui("选择 Flutter 项目目录")
                        if not gui_path:
                            continue
                        project_path = gui_path
                    else:
                        continue

                    cmd = VerifyCommand(console)
                    try:
                        cmd.run([f"--project={project_path}", "--strict"])
                    except KeyboardInterrupt:
                        console.print("\n[yellow]已取消[/yellow]")
                        continue
                    continue
            elif choice == "4":
                while True:
                    console.print("\n[bold cyan]请选择扫描模式:[/bold cyan]")
                    console.print("  1. 普通扫描")
                    console.print("  2. 深度扫描 (需要管理员权限)")
                    console.print("  3. 返回上一步")
                    
                    try:
                        scan_choice = Prompt.ask("[bold cyan]请输入选项 (1-3)[/bold cyan]", 
                                              choices=["1", "2", "3"], default="1")
                    except (KeyboardInterrupt, EOFError):
                        console.print("\n[yellow]已取消[/yellow]")
                        break
                    
                    if scan_choice == "3":
                        break

                    if scan_choice == "1":
                        from ..commands.doctor import DoctorCommand

                        cmd = DoctorCommand(console)
                        try:
                            cmd.run([])
                        except KeyboardInterrupt:
                            console.print("\n[yellow]已取消[/yellow]")
                            continue

                        console.print("\n[bold cyan]请选择后续操作:[/bold cyan]")
                        console.print("  1. 退出")
                        console.print("  2. 返回上一步")
                        try:
                            doctor_choice = Prompt.ask("[bold cyan]请输入选项 (1-2)[/bold cyan]", 
                                                      choices=["1", "2"], default="2")
                        except (KeyboardInterrupt, EOFError):
                            console.print("\n[yellow]已取消[/yellow]")
                            continue
                        
                        if doctor_choice == "1":
                            console.print("[yellow]再见[/yellow]")
                            return 0
                        continue

                    elif scan_choice == "2":
                        from ..commands.doctor import DoctorCommand

                        cmd = DoctorCommand(console)
                        try:
                            cmd.run(["--deep-scan"])
                        except KeyboardInterrupt:
                            console.print("\n[yellow]已取消[/yellow]")
                            continue

                        console.print("\n[bold cyan]请选择后续操作:[/bold cyan]")
                        console.print("  1. 退出")
                        console.print("  2. 返回上一步")
                        try:
                            doctor_choice = Prompt.ask("[bold cyan]请输入选项 (1-2)[/bold cyan]", 
                                                      choices=["1", "2"], default="2")
                        except (KeyboardInterrupt, EOFError):
                            console.print("\n[yellow]已取消[/yellow]")
                            continue
                        
                        if doctor_choice == "1":
                            console.print("[yellow]再见[/yellow]")
                            return 0
                        continue
            elif choice == "5":
                from .parser import build_parser_v2
                parser = build_parser_v2()
                parser.print_help()
                continue
            elif choice == "6":
                console.print("[yellow]再见[/yellow]")
                return 0
    
    # 尝试使用 InquirerPy，如果失败则回退到简单菜单
    try:
        return run_with_inquirer()
    except Exception as e:
        # 检查是否是 NoConsoleScreenBufferError (Git Bash 等环境)
        error_str = str(e)
        if "NoConsoleScreenBufferError" in str(type(e)) or "NoConsoleScreenBufferError" in str(e):
            console.print("[yellow]检测到当前终端不支持交互菜单，回退到简单文本菜单...[/yellow]")
            return run_simple_menu()
        elif "NoConsoleScreenBufferError" in str(e.__class__.__name__):
            console.print("[yellow]检测到当前终端不支持交互菜单，回退到简单文本菜单...[/yellow]")
            return run_simple_menu()
        else:
            # 其他错误重新抛出
            raise


def _safe_select(message: str, choices, default=None):
    """安全的选择器，捕获 KeyboardInterrupt"""
    from InquirerPy import inquirer
    from InquirerPy.base.control import Choice
    
    try:
        return inquirer.select(
            message=message,
            choices=choices,
            default=default,
        ).execute()
    except KeyboardInterrupt:
        console.print("\n[yellow]已取消[/yellow]")
        return None


def _safe_prompt(message: str, default: str = "") -> str:
    """统一安全输入，捕获 KeyboardInterrupt 避免程序崩溃。

    所有通过 Prompt.ask 获取用户输入的入口统一走此函数，
    避免在每个菜单逐一编写 try/except KeyboardInterrupt。
    """
    try:
        return Prompt.ask(message, default=default).strip()
    except KeyboardInterrupt:
        console.print("\n[yellow]已取消[/yellow]")
        return ""


def _safe_select(message: str, choices, default=None):
    """统一安全选择，捕获 KeyboardInterrupt 避免程序崩溃。

    所有通过 inquirer.select 获取用户选择的入口统一走此函数，
    避免在每个菜单逐一编写 try/except KeyboardInterrupt。
    """
    from InquirerPy import inquirer
    try:
        return inquirer.select(message=message, choices=choices, default=default).execute()
    except KeyboardInterrupt:
        console.print("\n[yellow]已取消[/yellow]")
        return None


def _check_project_env(console) -> str:
    """项目环境体检：检查指定 Flutter 项目的 pubspec.yaml 及关键文件。

    返回：
        "main_menu"  - 用户选择返回主菜单
        "doctor_menu" - 用户选择返回上一步（回到环境体检子菜单）
    """
    from pathlib import Path
    from rich.table import Table
    from rich.panel import Panel
    from rich.box import ASCII as BOX_ASCII

    from ..utils.filesystem import pick_folder_gui
    from InquirerPy import inquirer
    from InquirerPy.base.control import Choice
    from rich.prompt import Prompt

    # 1. 选择项目路径
    path_action = inquirer.select(
        message="请选择项目路径输入方式",
        choices=[
            Choice("manual", "1. 手动输入项目路径"),
            Choice("gui", "2. GUI 打开项目路径"),
            Choice("back", "3. 返回上一步"),
            Choice("main", "4. 返回主菜单"),
        ],
        default="manual",
    ).execute()

    if path_action is None or path_action == "back":
        return "doctor_menu"
    elif path_action == "main":
        return "main_menu"

    if path_action == "manual":
        project_path = Prompt.ask("请输入 Flutter 项目路径", default=str(Path.cwd())).strip()
        if not project_path:
            project_path = str(Path.cwd())
    elif path_action == "gui":
        gui_path = pick_folder_gui("选择 Flutter 项目目录")
        if not gui_path:
            return "doctor_menu"
        project_path = gui_path
    else:
        return "doctor_menu"

    project = Path(project_path)
    pubspec = project / "pubspec.yaml"

    console.clear()
    console.print(Panel(f"[bold]项目环境体检:[/bold] {project}", border_style="cyan"))

    # 2. 检查 pubspec.yaml
    table = Table(title="项目环境检查", show_lines=True, box=BOX_ASCII)
    table.add_column("检查项", style="cyan")
    table.add_column("状态", style="magenta")
    table.add_column("详情", style="dim")

    if not pubspec.exists():
        table.add_row("pubspec.yaml", "[red][-] 缺失[/red]", f"{pubspec} 不存在")
        console.print(table)
        console.print("[red]不是有效的 Flutter 项目，缺少 pubspec.yaml[/red]")
        return "doctor_menu"

    table.add_row("pubspec.yaml", "[green][+] 存在[/green]", str(pubspec))

    # 3. 解析 pubspec.yaml，检查 ffigen 是否在 dev_dependencies
    ffigen_declared = False
    try:
        content = pubspec.read_text(encoding="utf-8")
        # 尝试 yaml 解析
        try:
            import yaml
            data = yaml.safe_load(content) or {}
            dev_deps = data.get("dev_dependencies", {}) or {}
            ffigen_declared = "ffigen" in dev_deps
        except Exception:
            # 回退：纯文本匹配 dev_dependencies 块下是否有 ffigen
            lines = content.splitlines()
            in_dev = False
            for line in lines:
                stripped = line.strip()
                if stripped == "dev_dependencies:":
                    in_dev = True
                    continue
                if in_dev:
                    # 遇到新的顶层 key（无缩进或缩进更少）则结束 dev_dependencies 块
                    if line and not line.startswith(" ") and not line.startswith("\t"):
                        break
                    if stripped.startswith("ffigen:"):
                        ffigen_declared = True
                        break
    except Exception:
        ffigen_declared = False

    if ffigen_declared:
        table.add_row("ffigen (dev_dependency)", "[green][+] 已声明[/green]", "pubspec.yaml 中已配置")
    else:
        table.add_row("ffigen (dev_dependency)", "[yellow][!] 未声明[/yellow]", "建议在 dev_dependencies 中添加 ffigen")

    # 4. 检查关键项目文件
    key_files = [
        ("lib/main.dart", project / "lib" / "main.dart"),
    ]
    for name, path in key_files:
        if path.exists():
            table.add_row(name, "[green][+] 存在[/green]", str(path))
        else:
            table.add_row(name, "[red][-] 缺失[/red]", str(path))

    console.print(table)
    return "doctor_menu"


def build_parser():
    """构建兼容性解析器（向后兼容）"""
    from .parser import build_parser_v2
    return build_parser_v2()


def build_parser_v2():
    """构建参数解析器 (v2 - 手动构建子命令)"""
    import argparse
    
    parser = argparse.ArgumentParser(
        prog="flutter_scaffold",
        description="Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        add_help=False,
    )
    
    # 全局参数
    parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    parser.add_argument("-v", "--version", action="version", version="flutter_scaffold 1.0.0")
    parser.add_argument("--no-color", action="store_true", help="禁用彩色输出")
    parser.add_argument("--log-file", type=str, help="记录完整日志到文件")
    parser.add_argument("--config", type=str, help="指定模板配置文件")
    
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    
    # create 子命令
    create_parser = subparsers.add_parser("create", help="创建新 Flutter 项目", add_help=False)
    create_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    create_parser.add_argument("-n", "--name", type=str, help="项目名 (snake_case)")
    create_parser.add_argument("-p", "--path", type=str, help="保存目录")
    create_parser.add_argument("-o", "--org", type=str, help="组织标识符 (反向域名)")
    create_parser.add_argument("--display-name", type=str, help="应用显示名")
    create_parser.add_argument("--version", type=str, default="1.0.0+1", help="版本号")
    create_parser.add_argument("--platforms", type=str, help="目标平台 (逗号分隔)")
    create_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], default="asInvoker")
    create_parser.add_argument("--template", type=str, default="base_mvvm", help="模板名或路径")
    create_parser.add_argument("--modules", type=str, help="启用模块 (逗号分隔)")
    create_parser.add_argument("--auto-deps", action="store_true", default=True, help="自动 pub add/get")
    create_parser.add_argument("--no-auto-deps", dest="auto_deps", action="store_false")
    create_parser.add_argument("--verify-analyze", action="store_true", default=True, help="创建后 analyze 零容忍")
    create_parser.add_argument("--no-verify-analyze", dest="verify_analyze", action="store_false")
    create_parser.add_argument("--no-interaction", action="store_true", help="非交互模式")
    create_parser.add_argument("--gui-path", action="store_true", default=True, help="启用 GUI 文件夹选择")
    create_parser.add_argument("--no-gui-path", dest="gui_path", action="store_false")
    create_parser.add_argument("--icon", type=str, help="应用图标源文件")
    create_parser.add_argument("--dry-run", action="store_true", help="仅预览，不落盘")
    
    # patch 子命令
    patch_parser = subparsers.add_parser("patch", help="修改现有项目", add_help=False)
    patch_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    patch_parser.add_argument("--project", type=str, required=True, help="项目路径")
    patch_parser.add_argument("--org", type=str, help="新组织标识符")
    patch_parser.add_argument("--display-name", type=str, help="新显示名称")
    patch_parser.add_argument("--version", type=str, help="新版本号")
    patch_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], help="UAC 级别")
    patch_parser.add_argument("--windows-company-name", type=str, help="Windows 公司名")
    patch_parser.add_argument("--windows-legal-copyright", type=str, help="Windows 版权声明")
    patch_parser.add_argument("--icon", type=str, help="新图标路径")
    patch_parser.add_argument("--add-deps", type=str, help="添加依赖 (逗号分隔)")
    patch_parser.add_argument("--remove-deps", type=str, help="移除依赖 (逗号分隔)")
    patch_parser.add_argument("--verify-analyze", action="store_true", default=True, help="完成后 analyze")
    patch_parser.add_argument("--interactive", action="store_true", help="交互式修改")
    
    # verify 子命令
    verify_parser = subparsers.add_parser("verify", help="验收检查", add_help=False)
    verify_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    verify_parser.add_argument("--project", type=str, required=True, help="项目路径")
    verify_parser.add_argument("--strict", action="store_true", default=True, help="零容忍模式")
    
    # doctor 子命令
    doctor_parser = subparsers.add_parser("doctor", help="环境体检", add_help=False)
    doctor_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    doctor_parser.add_argument("--verbose", action="store_true", help="详细输出")
    doctor_parser.add_argument("--deep-scan", action="store_true", help="深度扫描（需要管理员权限，读取系统环境变量 HKLM、扫描系统级工具）")
    
    # help 子命令
    subparsers.add_parser("help", help="显示帮助", add_help=False)
    
    return parser