# 验收检查命令

import os
import shutil
import sys
import json
import re
from pathlib import Path
from argparse import ArgumentParser, Namespace
from typing import ClassVar, Dict, List, Optional

from ..commands.base import BaseCommand
from ..utils.console import console, print_success, print_error
from ..utils.subprocess import run_cmd
from rich.box import ASCII as BOX_ASCII
from rich.table import Table


def _find_flutter() -> Optional[str]:
    """查找 flutter 命令的完整路径（flutter.bat 全路径）"""
    flutter_path = shutil.which("flutter")
    if flutter_path:
        return flutter_path

    common_paths = [
        r"I:\FlutterProjects\flutter\bin\flutter.bat",
        r"C:\flutter\bin\flutter.bat",
        r"C:\flutter\bin\flutter",
        os.path.expanduser(r"~\flutter\bin\flutter.bat"),  # noqa: PTH111
        os.path.expanduser(r"~\flutter\bin\flutter"),  # noqa: PTH111
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Flutter\bin\flutter.bat"),  # noqa: PTH118
        os.path.join(os.environ.get("USERPROFILE", ""), r"flutter\bin\flutter.bat"),  # noqa: PTH118
    ]

    for path in common_paths:
        if os.path.exists(path):  # noqa: PTH110
            return path

    for path_dir in os.environ.get("PATH", "").split(os.pathsep):
        for name in ("flutter.bat", "flutter"):
            flutter_path = os.path.join(path_dir, name)  # noqa: PTH118
            if os.path.exists(flutter_path):  # noqa: PTH110
                return flutter_path

    return None


def _parse_analyze_issues(output: str) -> List[Dict[str, str]]:
    """解析 flutter analyze 的问题输出。

    优先尝试 JSON (--machine) 格式，每行一个 JSON 对象；
    回退到正则解析文本格式：
        lib/foo.dart:10:5: Error: message
        [error] lib/foo.dart:10:5: message
    """
    issues: List[Dict[str, str]] = []

    # 1. 优先尝试 JSONL 格式（flutter analyze --machine 输出）
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("type") == "issue":
                issues.append(
                    {
                        "file": obj.get("file", ""),
                        "line": str(obj.get("line", "")),
                        "column": str(obj.get("column", "")),
                        "level": obj.get("level", "").upper(),
                        "message": obj.get("message", ""),
                    }
                )
                continue
        except json.JSONDecodeError:
            pass

    # 2. 回退：正则解析文本格式
    if not issues:
        patterns = [
            # [level] file:line:col: message
            re.compile(
                r"^(?P<level>\[?(?:error|warning|info|severe)\]?)\s+(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+):\s+(?P<message>.+)$",
                re.IGNORECASE,
            ),
            # file:line:col: level: message
            re.compile(
                r"^(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+):\s+(?P<level>error|warning|info|severe):\s+(?P<message>.+)$",
                re.IGNORECASE,
            ),
            # file:line:col: message
            re.compile(
                r"^(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+):\s+(?P<message>.+)$", re.IGNORECASE
            ),
        ]
        for raw_line in output.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            for pattern in patterns:
                m = pattern.match(line)
                if m:
                    # 第三个正则无 level 组：用 groupdict 避免取不存在的命名组
                    level_raw = m.groupdict().get("level")
                    level = (
                        level_raw.replace("[", "").replace("]", "").upper() if level_raw else "INFO"
                    )
                    issues.append(
                        {
                            "file": m.group("file"),
                            "line": m.group("line"),
                            "column": m.group("col"),
                            "level": level,
                            "message": m.group("message"),
                        }
                    )
                    break

    return issues


def _level_style(level: str) -> str:
    """根据级别返回 Rich 样式"""
    level = level.upper()
    if level in ("ERROR", "SEVERE"):
        return "red"
    if level == "WARNING":
        return "yellow"
    if level == "INFO":
        return "cyan"
    return "white"


class VerifyCommand(BaseCommand):
    """验收检查命令"""

    name = "verify"
    description = "验收检查: flutter analyze + 完整性校验"
    aliases: ClassVar[List[str]] = ["v", "check"]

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

        # 查找 flutter.bat 全路径，并构造包含 Flutter SDK bin 的环境变量
        flutter_path = _find_flutter()
        flutter_env = os.environ.copy()
        if flutter_path:
            flutter_dir = os.path.dirname(flutter_path)  # noqa: PTH120
            flutter_env["PATH"] = flutter_dir + os.pathsep + flutter_env.get("PATH", "")

        # 优先使用 --machine 获取结构化 JSON 输出，便于解析详细问题
        flutter_cmd = (
            [flutter_path, "analyze", "--machine"]
            if flutter_path
            else ["flutter", "analyze", "--machine"]
        )

        with self.console.status("[bold cyan]flutter analyze...[/bold cyan]") as status:
            result = run_cmd(flutter_cmd, cwd=str(project_path), env=flutter_env)

        output = result.stdout.strip()
        issues = _parse_analyze_issues(output)

        if issues:
            # 显示详细问题表格
            table = Table(title=f"flutter analyze 问题 ({len(issues)} 个)", show_lines=True)
            table.add_column("文件", style="cyan", no_wrap=False)
            table.add_column("位置", style="magenta", no_wrap=True)
            table.add_column("级别", style="bold", no_wrap=True)
            table.add_column("消息", style="white", no_wrap=False)

            for issue in issues:
                location = f"{issue['file']}:{issue['line']}:{issue['column']}"
                level_style = _level_style(issue["level"])
                table.add_row(
                    issue["file"],
                    location,
                    f"[{level_style}]{issue['level']}[/{level_style}]",
                    issue["message"],
                )

            console.print(table)

            # 统计各级别数量
            error_count = sum(1 for i in issues if i["level"] in ("ERROR", "SEVERE"))
            warning_count = sum(1 for i in issues if i["level"] == "WARNING")
            info_count = sum(1 for i in issues if i["level"] == "INFO")

            summary_parts = []
            if error_count:
                summary_parts.append(f"[red]{error_count} 个错误[/red]")
            if warning_count:
                summary_parts.append(f"[yellow]{warning_count} 个警告[/yellow]")
            if info_count:
                summary_parts.append(f"[cyan]{info_count} 条提示[/cyan]")

            self.console.print(
                f"\n[bold]分析完成，共 {len(issues)} 个问题："
                + " | ".join(summary_parts)
                + "[/bold]"
            )
            return 1

        # 没有问题
        print_success("验收通过 (0 issues)")

        # 额外检查
        checks = [
            ("pubspec.yaml", Path(args.project) / "pubspec.yaml"),
            ("lib/main.dart", Path(args.project) / "lib" / "main.dart"),
            ("windows/runner/Runner.rc", Path(args.project) / "windows/runner" / "Runner.rc"),
            (
                "windows/runner/runner.exe.manifest",
                Path(args.project) / "windows/runner" / "runner.exe.manifest",
            ),
        ]

        table = Table(title="完整性检查", show_lines=True, box=BOX_ASCII)
        table.add_column("文件", style="cyan")
        table.add_column("状态", style="magenta")

        for name, path in checks:
            status_str = "[green][+] 存在[/green]" if path.exists() else "[red][-] 缺失[/red]"
            table.add_row(name, status_str)

        console.print(table)
        return 0


def run_verify(project_path: str, strict: bool = True) -> int:
    """运行验收检查（供其他命令调用）"""
    from .verify import VerifyCommand

    cmd = VerifyCommand()
    args = Namespace(project=project_path, strict=strict)
    return cmd.execute(args)
