# 基础命令类

from abc import ABC, abstractmethod
from argparse import ArgumentParser, Namespace
from typing import Any, Dict, List, Optional

from ..utils.console import console
from ..core.exceptions import CommandError


class BaseCommand(ABC):
    """命令基类"""
    
    name: str = ""
    description: str = ""
    aliases: List[str] = []
    
    def __init__(self, console_instance=None):
        self.console = console
        self.parser = self._create_parser()
    
    @abstractmethod
    def _create_parser(self) -> ArgumentParser:
        """创建参数解析器"""
        pass
    
    @abstractmethod
    def execute(self, args: Namespace) -> int:
        """执行命令，返回退出码"""
        pass
    
    def add_common_args(self, parser: ArgumentParser):
        """添加通用参数"""
        parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
        parser.add_argument("--no-color", action="store_true", help="禁用彩色输出")
    
    def run(self, args: List[str]) -> int:
        """运行命令"""
        try:
            args = self.parser.parse_args(args)
            return self.execute(args)
        except Exception as e:
            from ..utils.console import console
            # 避免 Unicode 编码问题，使用 ASCII 安全的错误消息
            error_msg = str(e).encode('ascii', 'replace').decode('ascii')
            console.print(f"[red]错误: {error_msg}[/red]")
            return 1
    
    def print_error(self, message: str):
        from ..utils.console import console
        # 避免 Unicode 编码问题
        safe_msg = message.encode('ascii', 'replace').decode('ascii')
        console.print(f"[red]错误:[/red] {safe_msg}")
    
    def print_success(self, message: str):
        from ..utils.console import console
        safe_msg = message.encode('ascii', 'replace').decode('ascii')
        console.print(f"[green]成功:[/green] {safe_msg}")
    
    def print_warning(self, message: str):
        from ..utils.console import console
        safe_msg = message.encode('ascii', 'replace').decode('ascii')
        console.print(f"[yellow]警告:[/yellow] {safe_msg}")