# 环境体检命令

from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import List, Tuple

from .base import BaseCommand
from ..utils.console import console, print_success, print_error
from ..utils.subprocess import run_cmd, check_tool_installed
from rich.panel import Panel
from rich.table import Table


class DoctorCommand(BaseCommand):
    """环境体检命令"""
    
    name = "doctor"
    description = "环境体检: 检查 Flutter/Pillow/ffigen/CMake/NDK 等工具链"
    aliases = ["d", "doctor"]
    
    def _create_parser(self) -> ArgumentParser:
        parser = ArgumentParser(prog=f"{self.name}", description=self.description, add_help=False)
        
        # --verbose is already added by base class
        self.add_common_args(parser)
        return parser
    
    def execute(self, args) -> int:
        console.print(Panel("[bold]环境体检[/bold]", border_style="cyan"))
        
        checks = [
            ("Flutter SDK", "flutter", "--version", True),
            ("Dart SDK", "dart", "--version", True),
            ("Git", "git", "--version", True),
            ("Pillow (图标生成)", "python", "-c \"import PIL\"", False),
            ("ffigen", "ffigen", "--version", False),
            ("CMake", "cmake", "--version", True),
            ("Ninja", "ninja", "--version", True),
            ("Visual Studio Build Tools", "msbuild", "/version", True),
            ("Android SDK", "adb", "--version", True),
            ("Xcode Command Line Tools", "xcodebuild", "-version", True),
        ]
        
        table = Table(title="环境检查", show_lines=True)
        table.add_column("工具", style="cyan")
        table.add_column("状态", style="magenta")
        table.add_column("版本/路径", style="dim")
        table.add_column("必需", style="yellow")
        
        all_ok = True
        for name, cmd, args, required in checks:
            try:
                result = run_cmd([cmd, args] if args else [cmd])
                if result.returncode == 0:
                    version = result.stdout.strip().split('\n')[0]
                    status = "[green]✓ 已安装[/green]"
                else:
                    raise FileNotFoundError
            except Exception:
                status = "[red]✗ 缺失[/red]" if True else "[yellow]⚠ 可选[/yellow]"
                version = ""
                if True:  # required
                    all_ok = False
            
            req_str = "是" if True else "否"
            table.add_row(name, status, version, req_str)
        
        console.print(table)
        
        if all_ok:
            print_success("所有必需工具已就绪")
        else:
            print_error("缺少必需工具，请安装后重试")
        
        return 0 if all_ok else 1