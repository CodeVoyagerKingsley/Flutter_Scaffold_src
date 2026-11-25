# Rich Console 封装

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.columns import Columns
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.status import Status
from rich.tree import Tree
from rich.prompt import Prompt, Confirm
from rich.padding import Padding

from ..core.constants import L, CURRENT_LANG, __tool_name__, __version__, __author__

# 全局 Console 实例（支持记录）
console = Console(record=True)


def print_banner():
    """打印渐变 ASCII Banner"""
    banner_text = r"""
  ███████╗███████╗██████╗ ██╗   ██╗███████╗██████╗  ██████╗ ██╗  ██╗ ██████╗ ███████╗ 
  ██╔════╝██╔════╝██══██╗██║   ██║██╔════╝██╔══██╗██╔═══██╗╚██╗██╔╝╚██╗ ██╔╝ ██╔════╝ 
  ███████╗███████╗██████╔╝██║   ██║███████╗██████╔╝██║   ██║ ╚███╔╝  ╚████╔╝  ███████╗ 
  ██╔════╝██╔════╝██══██╗██║   ██║██╔════╝██══██╗██╔═══██╗╚██╗██╔╝╚██╗ ██╔╝   ╚════██║ 
  ██║     ██║     ██║  ██║╚██████╔╝███████╗██║  ██║╚██████╔╝██╔╝ ██╗  ██║    ███████║ 
  ╚═╝     ╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝ ╚══════╝ 
"""
    gradient_colors = ["bold cyan", "bold bright_cyan", "bold blue", "bold bright_blue"]
    lines = banner_text.strip("\n").split("\n")
    styled_text = Text()
    for i, line in enumerate(lines):
        color = gradient_colors[i % len(gradient_colors)]
        styled_text.append(line + "\n", style=color)

    info_line = Text()
    info_line.append(f" {__tool_name__} v{__version__}", style="bold green")
    info_line.append(" | ", style="dim")
    info_line.append("by Kingsley|Kaixin9611", style="bold yellow")
    info_line.append(" | ", style="dim")
    info_line.append(f"Python {__import__('sys').version.split()[0]}", style="dim")

    panel = Panel(Align.center(styled_text + info_line), border_style="bright_blue", padding=(1, 2))
    console.print(panel)


def print_error(message: str):
    """打印错误信息"""
    console.print(f"[red]错误:[/red] {message}")


def print_success(message: str):
    """打印成功信息"""
    console.print(f"[green]成功:[/green] {message}")


def print_warning(message: str):
    """打印警告信息"""
    console.print(f"[yellow]警告:[/yellow] {message}")


def print_info(message: str):
    """打印信息"""
    console.print(f"[cyan]信息:[/cyan] {message}")