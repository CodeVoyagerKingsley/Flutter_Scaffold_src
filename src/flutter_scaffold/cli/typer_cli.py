# Typer CLI 实现 (替代 argparse)

import sys
from typing import Optional, List
from pathlib import Path

import typer
from rich.console import Console

from ..utils.console import console
from ..core.constants import __tool_name__, __version__, __author__
from ..commands.create import CreateCommand
from ..commands.patch import PatchCommand
from ..commands.verify import VerifyCommand
from ..commands.doctor import DoctorCommand
from ..cli.dispatcher import run_interactive_mode


app = typer.Typer(
    name="flutter_scaffold",
    help="Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
    add_completion=False,
    no_args_is_help=False,
    invoke_without_command=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


def version_callback(value: bool):
    if value:
        console.print(f"[bold]{__tool_name__}[/bold] [cyan]{__version__}[/cyan]")
        raise typer.Exit


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(  # noqa: ARG001
        False, "-v", "--version", callback=version_callback, help="显示版本并退出"
    ),
    no_color: bool = typer.Option(False, "--no-color", help="禁用彩色输出"),
    log_file: Optional[str] = typer.Option(None, "--log-file", help="记录完整日志到文件"),
    config: Optional[str] = typer.Option(None, "--config", help="指定模板配置文件"),
):
    """Flutter 专用脚手架生成器

    无参数运行将进入交互模式。
    """
    # 存储全局选项到 context
    ctx.ensure_object(dict)
    ctx.obj["no_color"] = no_color
    ctx.obj["log_file"] = log_file
    ctx.obj["config"] = config

    # 无子命令 -> 交互模式
    if ctx.invoked_subcommand is None:
        run_interactive_mode()
        raise typer.Exit


@app.command("create", help="创建新 Flutter 项目")
def create_cmd(  # noqa: PLR0913
    ctx: typer.Context,
    name: Optional[str] = typer.Option(None, "-n", "--name", help="项目名 (snake_case)"),
    path: Optional[str] = typer.Option(None, "-p", "--path", help="保存目录"),
    org: Optional[str] = typer.Option(None, "-o", "--org", help="组织标识符 (反向域名)"),
    display_name: Optional[str] = typer.Option(None, "--display-name", help="应用显示名"),
    version: str = typer.Option(__version__, "--version", help="版本号"),
    platforms: Optional[str] = typer.Option(None, "--platforms", help="目标平台 (逗号分隔)"),
    uac_level: str = typer.Option(
        "asInvoker", "--uac-level", help="Windows UAC 级别", case_sensitive=False
    ),
    template: str = typer.Option("base_mvvm", "--template", help="模板名或路径"),
    modules: Optional[str] = typer.Option(None, "--modules", help="启用模块 (逗号分隔)"),
    auto_deps: bool = typer.Option(True, "--auto-deps/--no-auto-deps", help="自动 pub add/get"),
    verify_analyze: bool = typer.Option(
        True, "--verify-analyze/--no-verify-analyze", help="创建后 analyze 零容忍"
    ),
    no_interaction: bool = typer.Option(False, "--no-interaction", help="非交互模式"),
    gui_path: bool = typer.Option(True, "--gui-path/--no-gui-path", help="启用 GUI 文件夹选择"),
    icon: Optional[str] = typer.Option(None, "--icon", help="应用图标源文件"),
    dry_run: bool = typer.Option(False, "--dry-run", help="仅预览，不落盘"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="详细输出"),
    no_network_probe: bool = typer.Option(
        False, "--no-network-probe", help="跳过网络探测（仅用于测试/离线环境）"
    ),
):
    """创建新 Flutter 项目"""
    cmd = CreateCommand()

    # 转换为类似 argparse.Namespace 的对象
    class Args:
        pass

    args = Args()
    args.name = name
    args.path = path
    args.org = org
    args.display_name = display_name
    args.version = version
    args.platforms = platforms
    args.uac_level = uac_level
    args.template = template
    args.modules = modules
    args.auto_deps = auto_deps
    args.verify_analyze = verify_analyze
    args.no_interaction = no_interaction
    args.gui_path = gui_path
    args.icon = icon
    args.dry_run = dry_run
    args.verbose = verbose
    args.no_network_probe = no_network_probe
    args.no_color = ctx.obj.get("no_color", False)
    args.log_file = ctx.obj.get("log_file")
    args.config = ctx.obj.get("config")
    return cmd.execute(args)


@app.command("patch", help="修改现有项目")
def patch_cmd(  # noqa: PLR0913
    ctx: typer.Context,
    project: str = typer.Option(..., "--project", help="项目路径"),
    org: Optional[str] = typer.Option(None, "--org", help="新组织标识符"),
    display_name: Optional[str] = typer.Option(None, "--display-name", help="新显示名称"),
    version: Optional[str] = typer.Option(None, "--version", help="新版本号"),
    uac_level: Optional[str] = typer.Option(None, "--uac-level", help="UAC 级别"),
    windows_company_name: Optional[str] = typer.Option(
        None, "--windows-company-name", help="Windows 公司名"
    ),
    windows_legal_copyright: Optional[str] = typer.Option(
        None, "--windows-legal-copyright", help="Windows 版权声明"
    ),
    icon: Optional[str] = typer.Option(None, "--icon", help="新图标路径"),
    add_deps: Optional[str] = typer.Option(None, "--add-deps", help="添加依赖 (逗号分隔)"),
    remove_deps: Optional[str] = typer.Option(None, "--remove-deps", help="移除依赖 (逗号分隔)"),
    verify_analyze: bool = typer.Option(
        True, "--verify-analyze/--no-verify-analyze", help="完成后 analyze"
    ),
    interactive: bool = typer.Option(False, "--interactive", help="交互式修改"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="详细输出"),
):
    """修改现有项目"""
    cmd = PatchCommand()

    class Args:
        pass

    args = Args()
    args.project = project
    args.org = org
    args.display_name = display_name
    args.version = version
    args.uac_level = uac_level
    args.windows_company_name = windows_company_name
    args.windows_legal_copyright = windows_legal_copyright
    args.icon = icon
    args.add_deps = add_deps
    args.remove_deps = remove_deps
    args.verify_analyze = verify_analyze
    args.interactive = interactive
    args.verbose = verbose
    args.no_color = ctx.obj.get("no_color", False)
    args.log_file = ctx.obj.get("log_file")
    args.config = ctx.obj.get("config")
    return cmd.execute(args)


@app.command("verify", help="验收检查")
def verify_cmd(
    ctx: typer.Context,
    project: str = typer.Option(..., "--project", help="项目路径"),
    strict: bool = typer.Option(True, "--strict/--no-strict", help="零容忍模式"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="详细输出"),
):
    """验收检查: flutter analyze + 完整性校验"""
    cmd = VerifyCommand()

    class Args:
        pass

    args = Args()
    args.project = project
    args.strict = strict
    args.verbose = verbose
    args.no_color = ctx.obj.get("no_color", False)
    args.log_file = ctx.obj.get("log_file")
    args.config = ctx.obj.get("config")
    return cmd.execute(args)


@app.command("doctor", help="环境体检")
def doctor_cmd(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "-v", "--verbose", help="详细输出"),
    deep_scan: bool = typer.Option(False, "--deep-scan", help="深度扫描（需要管理员权限）"),
    network: bool = typer.Option(False, "--network", help="网络诊断模式：三层探测 + 归因 + 建议"),
):
    """环境体检: Flutter/Dart/Git/CMake/Ninja/Visual Studio/ADB 等"""
    cmd = DoctorCommand()

    class Args:
        pass

    args = Args()
    args.verbose = verbose
    args.deep_scan = deep_scan
    args.network = network
    args.no_color = ctx.obj.get("no_color", False)
    args.log_file = ctx.obj.get("log_file")
    args.config = ctx.obj.get("config")
    return cmd.execute(args)


@app.command("help", help="显示帮助")
def help_cmd(ctx: typer.Context):
    """显示完整帮助信息"""
    # Typer 自动处理 --help，这里仅作为显式命令入口
    console.print(ctx.get_help())
    raise typer.Exit


if __name__ == "__main__":
    app()
