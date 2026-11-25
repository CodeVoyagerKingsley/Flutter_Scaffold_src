# 命令分发器

import sys
from pathlib import Path
from typing import Any

from ..utils.console import console
from ..core.exceptions import UserCancelledError, ScaffoldError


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
    """运行交互式主菜单"""
    from pathlib import Path
    from ..templates.manager import TemplateManager
    from ..wizards.create import CreateWizard
    from ..wizards.patch import PatchWizard
    from ..utils.console import console, print_banner
    from InquirerPy import inquirer
    from InquirerPy.base.control import Choice
    
    console.clear()
    print_banner()
    
    try:
        # 主菜单选择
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
    
    # __file__ = src/flutter_scaffold/cli/dispatcher.py
    # Need 4 parents to reach project root: cli -> flutter_scaffold -> src -> project_root
    templates_root = Path(__file__).parent.parent.parent.parent / "templates"
    template_manager = TemplateManager(templates_root)
    
    if action == "create":
        from ..wizards.create import CreateWizard
        wizard = CreateWizard(console, template_manager)
        try:
            config = wizard.run()
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
            return 0
        
        if config:
            from ..creators.project import ProjectCreator
            creator = ProjectCreator(config, console)
            success = creator.create()
            return 0 if success else 1
    elif action == "patch":
        wizard = PatchWizard(console)
        try:
            success = wizard.run(str(Path.cwd()))
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
            return 0
        return 0 if success else 1
    elif action == "verify":
        from ..commands.verify import VerifyCommand
        try:
            project_path = inquirer.text(
                message="请输入项目路径:",
                default=str(Path.cwd()),
            ).execute()
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
            return 0
        
        cmd = VerifyCommand(console)
        try:
            return cmd.run([f"--project={project_path}", "--strict"])
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
            return 0
    elif action == "doctor":
        from ..commands.doctor import DoctorCommand
        cmd = DoctorCommand(console)
        try:
            return cmd.run([])
        except KeyboardInterrupt:
            console.print("\n[yellow]已取消[/yellow]")
            return 0
    elif action == "help":
        from .parser import build_parser_v2
        parser = build_parser_v2()
        parser.print_help()
        return 0
    elif action == "exit":
        console.print("[yellow]再见[/yellow]")
        return 0
    
    return 0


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
    patch_parser.add_argument("--template", type=str, default="base_mvvm", help="模板名或路径")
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
    
    # help 子命令
    subparsers.add_parser("help", help="显示帮助", add_help=False)
    
    return parser