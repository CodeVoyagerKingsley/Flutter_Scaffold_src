# 补丁命令

import sys
from pathlib import Path
from argparse import ArgumentParser, Namespace
from typing import ClassVar, List

from .base import BaseCommand
from ..patchers.project import ProjectPatcher
from ..wizards.patch import PatchWizard
from ..core.exceptions import ScaffoldError


class PatchCommand(BaseCommand):
    """修改现有项目命令"""

    name = "patch"
    description = "修改现有项目"
    aliases: ClassVar[List[str]] = ["p", "modify"]

    def _create_parser(self) -> ArgumentParser:
        parser = ArgumentParser(prog=f"{self.name}", description=self.description, add_help=False)

        parser.add_argument("--project", type=str, required=True, help="项目路径")
        parser.add_argument("--org", type=str, help="新组织标识符")
        parser.add_argument("--display-name", type=str, help="新显示名称")
        parser.add_argument("--version", type=str, help="新版本号")
        parser.add_argument(
            "--uac-level",
            choices=["asInvoker", "highestAvailable", "requireAdministrator"],
            help="UAC 级别",
        )
        parser.add_argument("--windows-company-name", type=str, help="Windows 公司名")
        parser.add_argument("--windows-legal-copyright", type=str, help="Windows 版权声明")
        parser.add_argument("--icon", type=str, help="新图标路径")
        parser.add_argument("--add-deps", type=str, help="添加依赖 (逗号分隔)")
        parser.add_argument("--remove-deps", type=str, help="移除依赖 (逗号分隔)")
        parser.add_argument(
            "--verify-analyze", action="store_true", default=True, help="完成后 analyze"
        )
        parser.add_argument("--interactive", action="store_true", help="交互式修改")

        self.add_common_args(parser)
        return parser

    def execute(self, args) -> int:  # noqa: PLR0911,PLR0912
        project_path = Path(args.project)
        if not project_path.exists():
            self.print_error(f"项目不存在: {project_path}")
            return 1

        # 严格校验：必须是有效的 Flutter 项目，否则拒绝操作
        try:
            patcher_probe = ProjectPatcher(str(project_path), self.console)
            if not patcher_probe.is_flutter_project():
                self.print_error(
                    f"目录不是有效的 Flutter 项目: {project_path}\n"
                    f"  缺少 pubspec.yaml 或 pubspec.yaml 内容无效（无 name 字段）。\n"
                    f"  建议使用 --interactive 模式重新选择项目路径，或使用 `flutter_scaffold create` 创建新项目。"
                )
                return 1
        except ScaffoldError as e:
            self.print_error(f"{e}\n  建议使用 --interactive 模式重新选择项目路径。")
            return 1

        if args.interactive:
            from ..wizards.patch import PatchWizard

            wizard = PatchWizard(self.console)
            try:
                success = wizard.run(str(project_path))
            except ScaffoldError as e:
                self.print_error(str(e))
                return 1
            return 0 if success else 1

        # 非交互模式
        updates = {}
        if args.org:
            updates["organization"] = args.org
        if args.display_name:
            updates["display_name"] = args.display_name
        if args.version:
            updates["version"] = args.version
        if args.uac_level:
            updates["uac_level"] = args.uac_level
        if args.windows_company_name:
            updates["windows_company_name"] = args.windows_company_name
        if args.windows_legal_copyright:
            updates["windows_legal_copyright"] = args.windows_legal_copyright
        if args.icon:
            updates["icon_path"] = args.icon
        if args.add_deps:
            updates["add_deps"] = [d.strip() for d in args.add_deps.split(",")]
        if args.remove_deps:
            updates["remove_deps"] = [d.strip() for d in args.remove_deps.split(",")]

        if not updates:
            print("[yellow]未提供任何修改项[/yellow]")
            return 1

        try:
            patcher = ProjectPatcher(str(project_path), self.console)
        except ScaffoldError as e:
            self.print_error(str(e))
            return 1

        success = patcher.patch(updates)

        if success and args.verify_analyze:
            from ..commands.verify import run_verify

            verify_result = run_verify(str(project_path), strict=True)
            success = success and (verify_result == 0)

        return 0 if success else 1
