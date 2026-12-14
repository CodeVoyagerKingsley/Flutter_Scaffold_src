# Rich Console 封装

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.status import Status
from rich.tree import Tree
from rich.prompt import Prompt, Confirm

from cfonts import render as render_font

from ..core.constants import L, CURRENT_LANG, __tool_name__, __version__, __author__

# Rich Console 封装


# 全局 Console 实例（支持记录）
# Windows 上强制使用 UTF-8 输出，避免 GBK/UTF-8 混编导致的解码错误
import sys
import io

if sys.platform == "win32":
    # Windows 上包装 stdout/stderr 以处理编码错误
    class GBKSafeWriter:
        def __init__(self, stream):
            self.stream = stream

        def write(self, text):
            if isinstance(text, str):
                try:
                    self.stream.write(text)
                except UnicodeEncodeError:
                    # 统一 UTF-8：入口脚本已设 CP65001，pytest/CI 捕获流亦为 UTF-8，
                    # 写 GBK 字节会让按 UTF-8 解码的读取方崩溃（UnicodeDecodeError）
                    try:
                        encoded = text.encode("utf-8", errors="replace")
                        if hasattr(self.stream, "buffer"):
                            self.stream.buffer.write(encoded)
                        else:
                            self.stream.write(encoded.decode("utf-8", errors="replace"))
                    except Exception:
                        # 最后兜底：替换为 ASCII 安全字符
                        safe_text = text.encode("ascii", errors="replace").decode("ascii")
                        self.stream.write(safe_text)
            else:
                self.stream.write(text)

        def flush(self):
            self.stream.flush()

        def __getattr__(self, name):
            return getattr(self.stream, name)

    safe_stdout = GBKSafeWriter(sys.__stdout__)
    safe_stderr = GBKSafeWriter(sys.__stderr__)
    console = Console(
        record=True, force_terminal=True, legacy_windows=True, safe_box=True, file=safe_stdout
    )
else:
    console = Console(record=True)

# 可选：启动时记录控制台编码（仅诊断，不影响写入路径）
try:
    from .encoding import get_console_encoding

    _console_encoding = get_console_encoding()
    # 仅在 verbose/debug 模式下可见，避免污染正常输出
    # console.print(f"[dim]Console encoding: {_console_encoding}[/dim]")  # noqa: ERA001
except Exception:  # noqa: S110
    pass

# Banner 渲染参数
BANNER_TEXT = "FSC"
BANNER_FONT = "block"  # cfonts 内置字体，输出 ANSIShadow 风格块状字
BANNER_COLORS = ("bold cyan", "bold bright_cyan", "bold blue", "bold bright_blue")
# 视觉微调：正数整体右移、负数左移（单位：字符格），0 = 严格几何居中
BANNER_SHIFT = 0

# ASCII 安全字符映射（避免 Windows GBK 编码问题）
CHECK_MARK = "[+]"
CROSS_MARK = "[-]"
WARNING_MARK = "[!]"
INFO_MARK = "[i]"


def print_banner():
    """打印渐变 ASCII Banner（cfonts 出字形，rich 上色并加边框）"""
    art = render_font(BANNER_TEXT, font=BANNER_FONT, align="left", space=False)
    lines = art.rstrip("\n").split("\n")
    block_width = max((len(line) for line in lines), default=0)

    # Panel 内容区宽度 = 终端宽度 - 左右边框 2 - 左右 padding 4
    content_width = max(0, console.width - 6)
    left = max(0, (content_width - block_width) // 2 + BANNER_SHIFT)

    styled_text = Text()
    for i, line in enumerate(lines):
        color = BANNER_COLORS[i % len(BANNER_COLORS)]
        styled_text.append(" " * left + line.rstrip() + "\n", style=color)

    info_line = Text()
    info_line.append("flutter_scaffold v1.0.0", style="bold green")
    info_line.append(" | ", style="dim")
    info_line.append("by Kingsley|Kaixin9611", style="bold yellow")
    info_line.append(" | ", style="dim")
    info_line.append(f"Python {__import__('sys').version.split()[0]}", style="dim")

    info_free = content_width - len(info_line.plain)
    if info_free > 0:
        info_line.pad_left(max(0, info_free // 2 + BANNER_SHIFT))

    styled_text.append_text(info_line)
    panel = Panel(styled_text, border_style="bright_blue", padding=(1, 2))
    console.print(panel)


def print_error(message: str):
    """打印错误信息"""
    console.print(f"[red]{L.get('error_prefix', '错误')}:[/red] {message}")


def print_success(message: str):
    """打印成功信息"""
    console.print(f"[green]{CHECK_MARK} {L.get('success_prefix', '成功')}:[/green] {message}")


def print_warning(message: str):
    """打印警告信息"""
    console.print(f"[yellow]{WARNING_MARK} {L.get('warning_prefix', '警告')}:[/yellow] {message}")


def print_info(message: str):
    """打印信息"""
    console.print(f"[cyan]{INFO_MARK} {L.get('info_prefix', '信息')}:[/cyan] {message}")
