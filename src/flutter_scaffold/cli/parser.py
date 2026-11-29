# 参数解析器构建

import argparse
from typing import List

from ..utils.console import console
from ..core.constants import __tool_name__, __version__, __author__

# 注意：argparse 在模块导入时静态生成帮助文本，无法随运行时语言动态切换。
# 当前方案：接受此限制，仅交互菜单支持语言切换；CLI --help 固定为构建时语言。
# 进阶方案（未实施）：延迟构建解析器（build_parser 接受 lang 参数）。
# 相关：NEVER-015, NEVER-020


def build_parser() -> argparse.ArgumentParser:
    """构建主参数解析器 (v2 - 手动构建子命令)"""
    parser = argparse.ArgumentParser(
        prog="flutter_scaffold",
        description="Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
        add_help=False,
    )
    
    # 全局参数
    parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    parser.add_argument("-v", "--version", action="version", version="flutter_scaffold 1.0.0")
    parser.add_argument("--no-color", action="store_true", help="禁用彩色输出")
    parser.add_argument("--log-file", type=str, help="记录完整日志到文件")
    parser.add_argument("--config", type=str, help="指定模板配置文件")
    
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    
    # create 子命令
    create_parser = subparsers.add_parser("create", help="创建新 Flutter 项目", add_help=False)
    create_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    create_parser.add_argument("-n", "--name", type=str, help="项目名 (snake_case)")
    create_parser.add_argument("-p", "--path", type=str, help="保存目录")
    create_parser.add_argument("-o", "--org", type=str, help="组织标识符 (反向域名)")
    create_parser.add_argument("--display-name", type=str, help="应用显示名")
    create_parser.add_argument("--version", type=str, default="1.0.0+1", help="版本号")
    create_parser.add_argument("--platforms", type=str, help="目标平台 (逗号分隔)")
    create_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], default="asInvoker")
    create_parser.add_argument("--template", type=str, default="base_mvvm", help="模板名或路径")
    create_parser.add_argument("--modules", type=str, help="启用模块 (逗号分隔)")
    create_parser.add_argument("--auto-deps", action="store_true", default=True, help="自动 pub add/get")
    create_parser.add_argument("--no-auto-deps", dest="auto_deps", action="store_false")
    create_parser.add_argument("--verify-analyze", action="store_true", default=True, help="创建后 analyze 零容忍")
    create_parser.add_argument("--no-verify-analyze", dest="verify_analyze", action="store_false")
    create_parser.add_argument("--no-interaction", action="store_true", help="非交互模式")
    create_parser.add_argument("--gui-path", action="store_true", default=True, help="启用 GUI 文件夹选择")
    create_parser.add_argument("--no-gui-path", dest="gui_path", action="store_false")
    create_parser.add_argument("--icon", type=str, help="应用图标源文件")
    create_parser.add_argument("--dry-run", action="store_true", help="仅预览，不落盘")
    
    # patch 子命令
    patch_parser = subparsers.add_parser("patch", help="修改现有项目", add_help=False)
    patch_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    patch_parser.add_argument("--project", type=str, required=True, help="项目路径")
    patch_parser.add_argument("--org", type=str, help="新组织标识符")
    patch_parser.add_argument("--display-name", type=str, help="新显示名称")
    patch_parser.add_argument("--version", type=str, help="新版本号")
    patch_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], help="UAC 级别")
    patch_parser.add_argument("--windows-company-name", type=str, help="Windows 公司名")
    patch_parser.add_argument("--windows-legal-copyright", type=str, help="Windows 版权声明")
    patch_parser.add_argument("--icon", type=str, help="新图标路径")
    patch_parser.add_argument("--add-deps", type=str, help="添加依赖 (逗号分隔)")
    patch_parser.add_argument("--remove-deps", type=str, help="移除依赖 (逗号分隔)")
    patch_parser.add_argument("--verify-analyze", action="store_true", default=True, help="完成后 analyze")
    patch_parser.add_argument("--interactive", action="store_true", help="交互式修改")
    
    # verify 子命令
    verify_parser = subparsers.add_parser("verify", help="验收检查", add_help=False)
    verify_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    verify_parser.add_argument("--project", type=str, required=True, help="项目路径")
    verify_parser.add_argument("--strict", action="store_true", default=True, help="零容忍模式")
    
    # doctor 子命令
    doctor_parser = subparsers.add_parser("doctor", help="环境体检", add_help=False)
    doctor_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    doctor_parser.add_argument("--verbose", action="store_true", help="详细输出")
    doctor_parser.add_argument("--deep-scan", action="store_true", help="深度扫描（需要管理员权限，读取系统环境变量 HKLM、扫描系统级工具）")
    
    # help 子命令
    subparsers.add_parser("help", help="显示帮助", add_help=False)
    
    return parser


def build_parser_v2() -> argparse.ArgumentParser:
    """构建参数解析器 (v2 - 手动构建子命令)"""
    parser = argparse.ArgumentParser(
        prog="flutter_scaffold",
        description="Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
        add_help=False,
    )
    
    # 全局参数
    parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    parser.add_argument("-v", "--version", action="version", version="flutter_scaffold 1.0.0")
    parser.add_argument("--no-color", action="store_true", help="禁用彩色输出")
    parser.add_argument("--log-file", type=str, help="记录完整日志到文件")
    parser.add_argument("--config", type=str, help="指定模板配置文件")
    
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    
    # create 子命令
    create_parser = subparsers.add_parser("create", help="创建新 Flutter 项目", add_help=False)
    create_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    create_parser.add_argument("-n", "--name", type=str, help="项目名 (snake_case)")
    create_parser.add_argument("-p", "--path", type=str, help="保存目录")
    create_parser.add_argument("-o", "--org", type=str, help="组织标识符 (反向域名)")
    create_parser.add_argument("--display-name", type=str, help="应用显示名")
    create_parser.add_argument("--version", type=str, default="1.0.0+1", help="版本号")
    create_parser.add_argument("--platforms", type=str, help="目标平台 (逗号分隔)")
    create_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], default="asInvoker")
    create_parser.add_argument("--template", type=str, default="base_mvvm", help="模板名或路径")
    create_parser.add_argument("--modules", type=str, help="启用模块 (逗号分隔)")
    create_parser.add_argument("--auto-deps", action="store_true", default=True, help="自动 pub add/get")
    create_parser.add_argument("--no-auto-deps", dest="auto_deps", action="store_false")
    create_parser.add_argument("--verify-analyze", action="store_true", default=True, help="创建后 analyze 零容忍")
    create_parser.add_argument("--no-verify-analyze", dest="verify_analyze", action="store_false")
    create_parser.add_argument("--no-interaction", action="store_true", help="非交互模式")
    create_parser.add_argument("--gui-path", action="store_true", default=True, help="启用 GUI 文件夹选择")
    create_parser.add_argument("--no-gui-path", dest="gui_path", action="store_false")
    create_parser.add_argument("--icon", type=str, help="应用图标源文件")
    create_parser.add_argument("--dry-run", action="store_true", help="仅预览，不落盘")
    
    # patch 子命令
    patch_parser = subparsers.add_parser("patch", help="修改现有项目", add_help=False)
    patch_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    patch_parser.add_argument("--project", type=str, required=True, help="项目路径")
    patch_parser.add_argument("--org", type=str, help="新组织标识符")
    patch_parser.add_argument("--display-name", type=str, help="新显示名称")
    patch_parser.add_argument("--version", type=str, help="新版本号")
    patch_parser.add_argument("--uac-level", choices=["asInvoker", "highestAvailable", "requireAdministrator"], help="UAC 级别")
    patch_parser.add_argument("--windows-company-name", type=str, help="Windows 公司名")
    patch_parser.add_argument("--windows-legal-copyright", type=str, help="Windows 版权声明")
    patch_parser.add_argument("--icon", type=str, help="新图标路径")
    patch_parser.add_argument("--add-deps", type=str, help="添加依赖 (逗号分隔)")
    patch_parser.add_argument("--remove-deps", type=str, help="移除依赖 (逗号分隔)")
    patch_parser.add_argument("--verify-analyze", action="store_true", default=True, help="完成后 analyze")
    patch_parser.add_argument("--interactive", action="store_true", help="交互式修改")
    
    # verify 子命令
    verify_parser = subparsers.add_parser("verify", help="验收检查", add_help=False)
    verify_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    verify_parser.add_argument("--project", type=str, required=True, help="项目路径")
    verify_parser.add_argument("--strict", action="store_true", default=True, help="零容忍模式")
    
    # doctor 子命令
    doctor_parser = subparsers.add_parser("doctor", help="环境体检", add_help=False)
    doctor_parser.add_argument("-h", "--help", action="help", help="显示帮助并退出")
    doctor_parser.add_argument("--verbose", action="store_true", help="详细输出")
    
    # help 子命令
    subparsers.add_parser("help", help="显示帮助", add_help=False)
    
    return parser