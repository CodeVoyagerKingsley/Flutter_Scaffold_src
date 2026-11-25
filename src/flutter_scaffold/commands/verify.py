# 验收检查命令

import sys
from pathlib import Path
from argparse import ArgumentParser, Namespace

from ..commands.base import BaseCommand
from ..utils.console import console, print_success, print_error
from ..utils.subprocess import run_cmd


class VerifyCommand(BaseCommand):
    """验收检查命令"""
    
    name = "verify"
    description = "验收检查: flutter analyze + 完整性校验"
    aliases = ["v", "check"]
    
    def _create_parser(self) -> ArgumentParser:
        parser = ArgumentParser(prog=f"{self.name}", description=self.description, add_help=False)
        
        parser.add_argument("--project", type=str, required=True, help="项目路径")
        parser.add_argument("--strict", action="store_true", default=True, help="零容忍模式")
        
        self.add_common_args(parser)
        return parser
    
    def execute(self, args) -> int:
        project_path = Path(args.project)
        if not project_path.exists():
            self.print_error(f"项目不存在: {project_path}")
            return 1
        
        self.console.print(f"[bold]验收检查:[/bold] {project_path.name}")
        
        with self.console.status("[bold cyan]flutter analyze...[/bold cyan]") as status:
            result = run_cmd(["flutter", "analyze"], cwd=str(project_path))
        
        if result.returncode != 0:
            self.print_error("flutter analyze 发现问题")
            print(result.stdout)
            return 1
        
        print_success("验收通过 (0 issues)")
        
        # 额外检查
        checks = [
            ("pubspec.yaml", Path(args.project) / "pubspec.yaml"),
            ("lib/main.dart", Path(args.project) / "lib" / "main.dart"),
            ("windows/runner/Runner.rc", Path(args.project) / "windows/runner/Runner.rc"),
            ("windows/runner/runner.exe.manifest", Path(args.project) / "windows/runner/runner.exe.manifest"),
        ]
        
        from rich.table import Table
        table = Table(title="完整性检查", show_lines=True)
        table.add_column("文件", style="cyan")
        table.add_column("状态", style="magenta")
        
        for name, path in checks:
            status = "[green]✓ 存在[/green]" if path.exists() else "[red]✗ 缺失[/red]"
            table.add_row(name, status)
        
        console.print(table)
        return 0