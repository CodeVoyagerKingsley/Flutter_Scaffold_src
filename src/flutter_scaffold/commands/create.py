# 创建命令

import sys
from argparse import ArgumentParser, Namespace
from typing import ClassVar, List, Optional

from .base import BaseCommand
from ..core import ProjectConfig  # noqa: TCH001
from ..utils.console import console
from ..creators.project import ProjectCreator
from ..wizards.create import CreateWizard
from ..templates.manager import TemplateManager


class CreateCommand(BaseCommand):
    """创建新项目命令"""

    name = "create"
    description = "创建新 Flutter 项目"
    aliases: ClassVar[List[str]] = ["c", "new"]

    def _create_parser(self) -> ArgumentParser:
        parser = ArgumentParser(prog=f"{self.name}", description=self.description, add_help=False)

        parser.add_argument("-n", "--name", type=str, help="项目名 (snake_case)")
        parser.add_argument("-p", "--path", type=str, help="保存目录")
        parser.add_argument("-o", "--org", type=str, help="组织标识符 (反向域名)")
        parser.add_argument("--display-name", type=str, help="应用显示名")
        parser.add_argument("--version", type=str, default="1.0.0+1", help="版本号")
        parser.add_argument("--platforms", type=str, help="目标平台 (逗号分隔)")
        parser.add_argument(
            "--uac-level",
            choices=["asInvoker", "highestAvailable", "requireAdministrator"],
            default="asInvoker",
        )
        parser.add_argument("--template", type=str, default="base_mvvm", help="模板名或路径")
        parser.add_argument("--modules", type=str, help="启用模块 (逗号分隔)")
        parser.add_argument(
            "--auto-deps", action="store_true", default=True, help="自动 pub add/get"
        )
        parser.add_argument("--no-auto-deps", dest="auto_deps", action="store_false")
        parser.add_argument(
            "--verify-analyze", action="store_true", default=True, help="创建后 analyze 零容忍"
        )
        parser.add_argument("--no-verify-analyze", dest="verify_analyze", action="store_false")
        parser.add_argument(
            "--no-network-probe", action="store_true", help="跳过网络探测（仅用于测试/离线环境）"
        )
        parser.add_argument("--no-interaction", action="store_true", help="非交互模式")
        parser.add_argument(
            "--gui-path", action="store_true", default=True, help="启用 GUI 文件夹选择"
        )
        parser.add_argument("--no-gui-path", dest="gui_path", action="store_false")
        parser.add_argument("--icon", type=str, help="应用图标源文件")
        parser.add_argument("--dry-run", action="store_true", help="仅预览，不落盘")

        self.add_common_args(parser)
        return parser

    def execute(self, args: Namespace) -> int:
        # 非交互模式检查
        if args.no_interaction:
            if not args.name or not args.org:
                console.print("[red]错误: 非交互模式下必须提供 --name 和 --org[/red]")
                return 1

            config = self._build_config(args)
        else:
            # 交互模式：启动向导
            from ..templates.manager import TemplateManager
            from pathlib import Path

            # templates 目录在项目根目录下，不是 src/templates
            templates_root = Path(__file__).parent.parent.parent.parent / "templates"
            template_manager = TemplateManager(Path(templates_root))

            wizard = CreateWizard(console, template_manager)
            config = wizard.run()

            if not config:
                return 1

        creator = ProjectCreator(config, console)
        success = creator.create()
        return 0 if success else 1

    def _build_config(self, args) -> "ProjectConfig":
        from ..core.config import ProjectConfig
        from ..core.constants import DEFAULT_PLATFORMS
        from pathlib import Path

        return ProjectConfig(
            name=args.name,
            path=args.path or str(Path.cwd()),
            organization=args.org,
            display_name=args.display_name or args.name.replace("_", " ").title().replace(" ", ""),
            version=args.version,
            platforms=args.platforms.split(",")
            if args.platforms
            else ["windows", "linux", "macos", "web"],
            uac_level=args.uac_level,
            template=args.template,
            modules=args.modules.split(",") if args.modules else [],
            auto_deps=args.auto_deps,
            verify_analyze=args.verify_analyze,
            network_probe=not args.no_network_probe,
            icon_path=args.icon or "",
            dry_run=args.dry_run,
            no_interaction=True,
            gui_path=args.gui_path,
        )
