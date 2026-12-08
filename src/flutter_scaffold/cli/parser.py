# 参数解析器构建

import argparse
from typing import List, Optional

from ..utils.console import console
from ..core.constants import (
    __tool_name__,
    __version__,
    __author__,
    get_current_language,
    L,
    get_lang_dict,
)


class DynamicHelpFormatter(argparse.HelpFormatter):
    """自定义 HelpFormatter：使用语言系统动态生成帮助文本"""

    def __init__(self, prog, lang: Optional[str] = None, **kwargs):
        self.lang = lang or get_current_language()
        super().__init__(prog, **kwargs)

    def _get_help_string(self, action):
        """重写帮助字符串获取，支持动态语言"""
        if action.help is argparse.SUPPRESS:
            return None

        # 如果 help 是字典，根据当前语言选择
        if isinstance(action.help, dict):
            return action.help.get(self.lang, action.help.get("en", ""))

        # 如果是字符串键，尝试从语言包获取
        if isinstance(action.help, str) and action.help.startswith("L:"):
            key = action.help[2:]
            try:
                from ..core.constants import get_lang_dict

                return get_lang_dict().get(key, key)
            except Exception:
                return key

        return action.help

    def _format_action(self, action):
        """重写动作格式化，确保 help 字符串已解析"""
        # 临时将 action.help 替换为解析后的字符串
        original_help = action.help
        if isinstance(original_help, dict):
            action.help = original_help.get(self.lang, original_help.get("en", ""))
        elif isinstance(original_help, str) and original_help.startswith("L:"):
            key = original_help[2:]
            try:
                from ..core.constants import get_lang_dict

                action.help = get_lang_dict().get(key, key)
            except Exception:
                action.help = key

        try:
            return super()._format_action(action)
        finally:
            # 恢复原始 help
            action.help = original_help


def _t(key: str) -> str:
    """标记为需翻译的键（用于 help 字符串）"""
    return f"L:{key}"


def build_parser(lang: Optional[str] = None) -> argparse.ArgumentParser:  # noqa: PLR0915
    """构建主参数解析器 (支持动态语言)

    Args:
    ----
        lang: 语言代码 (zh/en)，默认使用当前语言设置

    """
    if lang is None:
        lang = get_current_language()

    # 动态描述文本
    descriptions = {
        "zh": "Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
        "en": "Flutter scaffolding generator - from zero to runnable MVVM project in one go",
    }

    formatter_factory = lambda prog: DynamicHelpFormatter(prog, lang=lang, max_help_position=30)

    parser = argparse.ArgumentParser(
        prog="flutter_scaffold",
        description=descriptions.get(lang, descriptions["en"]),
        add_help=False,
        formatter_class=formatter_factory,
    )

    # 全局参数
    parser.add_argument(
        "-h", "--help", action="help", help={"zh": "显示帮助并退出", "en": "Show help and exit"}
    )
    parser.add_argument(
        "-v", "--version", action="version", version=f"{__tool_name__} {__version__}"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help={"zh": "禁用彩色输出", "en": "Disable colored output"},
    )
    parser.add_argument(
        "--log-file", type=str, help={"zh": "记录完整日志到文件", "en": "Log full output to file"}
    )
    parser.add_argument(
        "--config", type=str, help={"zh": "指定模板配置文件", "en": "Specify template config file"}
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    def add_subparser(name: str, help_dict: dict) -> argparse.ArgumentParser:
        """添加子命令解析器，自动应用动态格式化器"""
        return subparsers.add_parser(
            name,
            help=help_dict,
            add_help=False,
            formatter_class=formatter_factory,
        )

    # create 子命令
    create_parser = add_subparser(
        "create", {"zh": "创建新 Flutter 项目", "en": "Create new Flutter project"}
    )
    create_parser.add_argument(
        "-h", "--help", action="help", help={"zh": "显示帮助并退出", "en": "Show help and exit"}
    )
    create_parser.add_argument(
        "-n",
        "--name",
        type=str,
        help={"zh": "项目名 (snake_case)", "en": "Project name (snake_case)"},
    )
    create_parser.add_argument(
        "-p", "--path", type=str, help={"zh": "保存目录", "en": "Save directory"}
    )
    create_parser.add_argument(
        "-o",
        "--org",
        type=str,
        help={"zh": "组织标识符 (反向域名)", "en": "Organization (reverse domain)"},
    )
    create_parser.add_argument(
        "--display-name", type=str, help={"zh": "应用显示名", "en": "Application display name"}
    )
    create_parser.add_argument(
        "--version", type=str, default="1.0.0+1", help={"zh": "版本号", "en": "Version"}
    )
    create_parser.add_argument(
        "--platforms",
        type=str,
        help={"zh": "目标平台 (逗号分隔)", "en": "Target platforms (comma separated)"},
    )
    create_parser.add_argument(
        "--uac-level",
        choices=["asInvoker", "highestAvailable", "requireAdministrator"],
        default="asInvoker",
        help={"zh": "Windows UAC 级别", "en": "Windows UAC level"},
    )
    create_parser.add_argument(
        "--template",
        type=str,
        default="base_mvvm",
        help={"zh": "模板名或路径", "en": "Template name or path"},
    )
    create_parser.add_argument(
        "--modules",
        type=str,
        help={"zh": "启用模块 (逗号分隔)", "en": "Enable modules (comma separated)"},
    )
    create_parser.add_argument(
        "--auto-deps",
        action="store_true",
        default=True,
        help={"zh": "自动 pub add/get", "en": "Auto pub add/get"},
    )
    create_parser.add_argument(
        "--no-auto-deps",
        dest="auto_deps",
        action="store_false",
        help={"zh": "禁用自动 pub add/get", "en": "Disable auto pub add/get"},
    )
    create_parser.add_argument(
        "--verify-analyze",
        action="store_true",
        default=True,
        help={"zh": "创建后 analyze 零容忍", "en": "Run analyze after create (zero tolerance)"},
    )
    create_parser.add_argument(
        "--no-verify-analyze",
        dest="verify_analyze",
        action="store_false",
        help={"zh": "禁用创建后 analyze", "en": "Disable analyze after create"},
    )
    create_parser.add_argument(
        "--no-interaction",
        action="store_true",
        help={"zh": "非交互模式", "en": "Non-interactive mode"},
    )
    create_parser.add_argument(
        "--gui-path",
        action="store_true",
        default=True,
        help={"zh": "启用 GUI 文件夹选择", "en": "Enable GUI folder picker"},
    )
    create_parser.add_argument(
        "--no-gui-path",
        dest="gui_path",
        action="store_false",
        help={"zh": "禁用 GUI 文件夹选择", "en": "Disable GUI folder picker"},
    )
    create_parser.add_argument(
        "--icon", type=str, help={"zh": "应用图标源文件", "en": "App icon source file"}
    )
    create_parser.add_argument(
        "--dry-run",
        action="store_true",
        help={"zh": "仅预览，不落盘", "en": "Preview only, no write"},
    )

    # patch 子命令
    patch_parser = add_subparser("patch", {"zh": "修改现有项目", "en": "Patch existing project"})
    patch_parser.add_argument(
        "-h", "--help", action="help", help={"zh": "显示帮助并退出", "en": "Show help and exit"}
    )
    patch_parser.add_argument(
        "--project", type=str, required=True, help={"zh": "项目路径", "en": "Project path"}
    )
    patch_parser.add_argument(
        "--org", type=str, help={"zh": "新组织标识符", "en": "New organization"}
    )
    patch_parser.add_argument(
        "--display-name", type=str, help={"zh": "新显示名称", "en": "New display name"}
    )
    patch_parser.add_argument("--version", type=str, help={"zh": "新版本号", "en": "New version"})
    patch_parser.add_argument(
        "--uac-level",
        choices=["asInvoker", "highestAvailable", "requireAdministrator"],
        help={"zh": "UAC 级别", "en": "UAC level"},
    )
    patch_parser.add_argument(
        "--windows-company-name",
        type=str,
        help={"zh": "Windows 公司名", "en": "Windows company name"},
    )
    patch_parser.add_argument(
        "--windows-legal-copyright",
        type=str,
        help={"zh": "Windows 版权声明", "en": "Windows legal copyright"},
    )
    patch_parser.add_argument("--icon", type=str, help={"zh": "新图标路径", "en": "New icon path"})
    patch_parser.add_argument(
        "--add-deps",
        type=str,
        help={"zh": "添加依赖 (逗号分隔)", "en": "Add dependencies (comma separated)"},
    )
    patch_parser.add_argument(
        "--remove-deps",
        type=str,
        help={"zh": "移除依赖 (逗号分隔)", "en": "Remove dependencies (comma separated)"},
    )
    patch_parser.add_argument(
        "--verify-analyze",
        action="store_true",
        default=True,
        help={"zh": "完成后 analyze", "en": "Run analyze after patch"},
    )
    patch_parser.add_argument(
        "--interactive", action="store_true", help={"zh": "交互式修改", "en": "Interactive patch"}
    )

    # verify 子命令
    verify_parser = add_subparser("verify", {"zh": "验收检查", "en": "Verify (Analyze)"})
    verify_parser.add_argument(
        "-h", "--help", action="help", help={"zh": "显示帮助并退出", "en": "Show help and exit"}
    )
    verify_parser.add_argument(
        "--project", type=str, required=True, help={"zh": "项目路径", "en": "Project path"}
    )
    verify_parser.add_argument(
        "--strict",
        action="store_true",
        default=True,
        help={"zh": "零容忍模式", "en": "Zero tolerance mode"},
    )

    # doctor 子命令
    doctor_parser = add_subparser("doctor", {"zh": "环境体检", "en": "Environment Doctor"})
    doctor_parser.add_argument(
        "-h", "--help", action="help", help={"zh": "显示帮助并退出", "en": "Show help and exit"}
    )
    doctor_parser.add_argument(
        "--verbose", action="store_true", help={"zh": "详细输出", "en": "Verbose output"}
    )
    doctor_parser.add_argument(
        "--deep-scan",
        action="store_true",
        help={
            "zh": "深度扫描（需要管理员权限，读取系统环境变量 HKLM、扫描系统级工具）",
            "en": "Deep scan (requires admin, reads HKLM system env, scans system tools)",
        },
    )
    doctor_parser.add_argument(
        "--network",
        action="store_true",
        help={
            "zh": "网络诊断模式：三层探测 + 归因 + 建议",
            "en": "Network diagnosis mode: three-layer probe + attribution + suggestions",
        },
    )

    # help 子命令
    add_subparser("help", {"zh": "显示帮助", "en": "Show help"})

    return parser


def build_parser_v2(lang: Optional[str] = None) -> argparse.ArgumentParser:
    """构建参数解析器 (v2 - 手动构建子命令，支持动态语言)

    Args:
    ----
        lang: 语言代码 (zh/en)，默认使用当前语言设置

    """
    return build_parser(lang=lang)


# 模块级别不直接构建解析器，避免静态帮助文本
# 使用时调用 build_parser(lang) 或 build_parser_v2(lang)
