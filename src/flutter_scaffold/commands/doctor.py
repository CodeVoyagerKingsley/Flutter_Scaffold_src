# 环境体检命令

import os
import shutil
import sys
import subprocess
from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import ClassVar, List, Optional

from .base import BaseCommand
from ..utils.console import console, print_success, print_error
from ..utils.subprocess import run_cmd
from ..core.constants import L
from rich.panel import Panel
from rich.table import Table
from rich.box import ASCII as BOX_ASCII


def _find_tool_path(tool: str) -> Optional[str]:
    """跨平台查找工具完整路径。

    优先用系统命令定位（where/which），回退到 shutil.which。
    """
    # 1. shutil.which 跨平台通用
    path = shutil.which(tool)
    if path:
        return path

    # 2. Windows: where 命令
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["where", tool],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().splitlines()[0].strip()
        except Exception:  # noqa: S110
            pass

    # 3. Unix: which 命令
    else:
        try:
            result = subprocess.run(
                ["which", tool],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().splitlines()[0].strip()
        except Exception:  # noqa: S110
            pass

    return None


def _find_vswhere() -> Optional[str]:
    """查找 vswhere.exe 路径"""
    # 1. 标准安装位置
    vswhere_path = os.path.join(  # noqa: PTH118
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),  # noqa: SIM112
        r"Microsoft Visual Studio\Installer\vswhere.exe",
    )
    if os.path.exists(vswhere_path):  # noqa: PTH110
        return vswhere_path

    # 2. 从 PATH 查找
    return shutil.which("vswhere")


def _find_msbuild() -> Optional[str]:
    """查找 msbuild 完整路径（Visual Studio Build Tools / Community / Professional / Enterprise）

    策略：
    1. 优先用 vswhere.exe 定位完整版 VS (Community/Professional/Enterprise) -> 优先使用自带 MSBuild
    2. 找不到完整版 VS，再找独立 Build Tools
    3. 最后兜底 PATH 查找
    """
    vswhere = _find_vswhere()
    if not vswhere:
        # 没有 vswhere，回退到 PATH 查找
        return shutil.which("msbuild")

    # 1. 先找完整版 VS (Community/Professional/Enterprise) - 优先级最高
    # -products * 包含所有产品，-requires Microsoft.Component.MSBuild 只选含 MSBuild 的
    # -property installationPath 返回安装路径
    try:
        result = subprocess.run(
            [
                vswhere,
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.Component.MSBuild",
                "-property",
                "installationPath",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=10,
            check=False,
        )
        if result.returncode == 0:
            install_path = result.stdout.strip()
            if install_path:
                msbuild = os.path.join(install_path, "MSBuild", "Current", "Bin", "msbuild.exe")  # noqa: PTH118
                if os.path.exists(msbuild):  # noqa: PTH110
                    return msbuild
    except Exception:  # noqa: S110
        pass

    # 2. 找不到完整版 VS，尝试找独立 Build Tools
    try:
        result = subprocess.run(
            [
                vswhere,
                "-latest",
                "-products",
                "Microsoft.VisualStudio.Product.BuildTools",
                "-requires",
                "Microsoft.Component.MSBuild",
                "-property",
                "installationPath",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=10,
            check=False,
        )
        if result.returncode == 0:
            install_path = result.stdout.strip()
            if install_path:
                msbuild = os.path.join(install_path, "MSBuild", "Current", "Bin", "msbuild.exe")  # noqa: PTH118
                if os.path.exists(msbuild):  # noqa: PTH110
                    return msbuild
    except Exception:  # noqa: S110
        pass

    # 3. 兜底：直接让 vswhere 找 msbuild.exe 文件位置
    try:
        result = subprocess.run(
            [
                vswhere,
                "-all",
                "-products",
                "*",
                "-requires",
                "Microsoft.Component.MSBuild",
                "-find",
                "MSBuild\\**\\Bin\\msbuild.exe",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=10,
            check=False,
        )
        if result.returncode == 0:
            msbuild_path = result.stdout.strip().splitlines()[0].strip()
            if msbuild_path and os.path.exists(msbuild_path):  # noqa: PTH110
                return msbuild_path
    except Exception:  # noqa: S110
        pass

    # 4. 最后兜底 PATH
    return shutil.which("msbuild")


def _find_ninja(msbuild_path: Optional[str]) -> Optional[str]:
    """查找 ninja 完整路径（通常在 VS Build Tools 或 MSBuild 同目录）"""
    # 1. 尝试从 PATH 查找
    ninja_path = shutil.which("ninja")
    if ninja_path:
        return ninja_path

    # 2. 如果找到 msbuild，在同目录查找 ninja
    if msbuild_path:
        msbuild_dir = os.path.dirname(msbuild_path)  # noqa: PTH120
        ninja_candidate = os.path.join(msbuild_dir, "ninja.exe")  # noqa: PTH118
        if os.path.exists(ninja_candidate):  # noqa: PTH110
            return ninja_candidate
        # 也可能在上级目录的 bin 下
        parent_dir = os.path.dirname(msbuild_dir)  # noqa: PTH120
        ninja_candidate = os.path.join(parent_dir, "bin", "ninja.exe")  # noqa: PTH118
        if os.path.exists(ninja_candidate):  # noqa: PTH110
            return ninja_candidate

        # 3. 进一步降级：递归搜索 VS 安装根目录下的 ninja.exe
        # msbuild_path 通常在: ...\MSBuild\Current\Bin\msbuild.exe
        # VS 安装根目录通常是 msbuild_path 的 4 级父目录
        try:
            vs_root = Path(msbuild_path).parents[3]  # MSBuild -> Current -> MSBuild -> VS根目录
            for ninja_file in vs_root.rglob("ninja.exe"):
                if ninja_file.is_file():
                    return str(ninja_file)
        except Exception:  # noqa: S110
            pass

    # 3. 常见安装路径
    common_paths = [
        os.path.join(  # noqa: PTH118
            os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "ninja.exe"
        ),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "ninja", "ninja.exe"),  # noqa: PTH118
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "ninja", "ninja.exe"),  # noqa: PTH118
        r"C:\Program Files\ninja\ninja.exe",
        r"C:\Program Files (x86)\ninja\ninja.exe",
    ]
    for path in common_paths:
        if os.path.exists(path):  # noqa: PTH110
            return path

    return None


def _find_adb() -> Optional[str]:  # noqa: PLR0911
    """查找 adb 完整路径（Android SDK platform-tools）"""
    # 1. 尝试从 PATH 查找
    adb_path = shutil.which("adb")
    if adb_path:
        console.print(f"[dim]DEBUG: shutil.which {L['doctor_found_adb'].format(adb_path)}[/dim]")
        return adb_path
    console.print(f"[dim]{L['doctor_debug_adb_not_found']}[/dim]")

    # 2. 从 ANDROID_HOME 推断
    android_home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if android_home:
        candidate = os.path.join(  # noqa: PTH118
            android_home, "platform-tools", "adb.exe" if sys.platform == "win32" else "adb"
        )
        console.print(
            f"[dim]DEBUG: ANDROID_HOME 推断路径: {candidate} 存在={os.path.exists(candidate)}[/dim]"  # noqa: PTH110
        )
        if os.path.exists(candidate):  # noqa: PTH110
            return candidate
    else:
        console.print(f"[dim]{L['doctor_debug_no_android_home']}[/dim]")

    # 3. 常见 Android SDK 安装路径
    common_paths = [
        os.path.join(  # noqa: PTH118
            os.path.expanduser("~"),  # noqa: PTH111
            "AppData",
            "Local",
            "Android",
            "Sdk",
            "platform-tools",
            "adb.exe",
        ),
        os.path.join(  # noqa: PTH118
            os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe"
        ),
        os.path.join(  # noqa: PTH118
            os.environ.get("USERPROFILE", ""), "Android", "Sdk", "platform-tools", "adb.exe"
        ),
        r"C:\Android\Sdk\platform-tools\adb.exe",
    ]

    for path in common_paths:
        exists = os.path.exists(path)  # noqa: PTH110
        console.print(f"[dim]{L['doctor_debug_common_path'].format(path, exists)}[/dim]")
        if exists:
            return path

    # 4. 从 PATH 查找（含降级：检测到 SDK 根目录自动尝试 platform-tools）
    console.print(f"[dim]{L['doctor_debug_scan_path']}[/dim]")
    path_count = 0
    for path_dir in os.environ.get("PATH", "").split(os.pathsep):
        path_count += 1
        if path_count <= 10:  # 只打印前10个避免刷屏  # noqa: PLR2004
            console.print(f"[dim]{L['doctor_debug_path_item'].format(path_count, path_dir)}[/dim]")

        # 直接找 path_dir/adb.exe
        candidate = os.path.join(path_dir, "adb.exe")  # noqa: PTH118
        if os.path.exists(candidate):  # noqa: PTH110
            console.print(f"[dim]{L['doctor_debug_direct_hit'].format(candidate)}[/dim]")
            return candidate

        # 降级：检测 path_dir 是否为 Android SDK 根目录
        platform_tools = os.path.join(path_dir, "platform-tools", "adb.exe")  # noqa: PTH118
        if os.path.exists(platform_tools):  # noqa: PTH110
            console.print(
                f"[dim]{L['doctor_debug_platform_tools_hit'].format(platform_tools)}[/dim]"
            )
            return platform_tools

        # 进一步降级：目录名看起来像 SDK 根目录，尝试拼接 platform-tools
        dir_name = os.path.basename(path_dir).lower()  # noqa: PTH119
        if any(keyword in dir_name for keyword in ("android", "sdk")):
            platform_tools = os.path.join(path_dir, "platform-tools", "adb.exe")  # noqa: PTH118
            if os.path.exists(platform_tools):  # noqa: PTH110
                console.print(f"[dim]{L['doctor_debug_dir_name_hit'].format(platform_tools)}[/dim]")
                return platform_tools

    console.print(f"[dim]{L['doctor_debug_path_done'].format(path_count)}[/dim]")
    return None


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


class DoctorCommand(BaseCommand):
    """环境体检命令"""

    name = "doctor"
    description = "环境体检: 检查 Flutter/Pillow/CMake/NDK 等系统工具链"
    aliases: ClassVar[List[str]] = ["d", "doctor"]

    def _create_parser(self) -> ArgumentParser:
        parser = ArgumentParser(prog=f"{self.name}", description=self.description, add_help=False)

        parser.add_argument("--deep-scan", action="store_true", help=L["doctor_arg_deep_scan"])
        parser.add_argument("--network", action="store_true", help=L["doctor_arg_network"])

        self.add_common_args(parser)
        return parser

    def _run_deep_scan(self) -> Optional[dict]:
        """启动高权限子进程进行深度扫描"""
        import subprocess
        import sys
        from pathlib import Path

        # 使用脚本文件路径而不是模块路径，避免模块导入问题
        elevated_script = Path(__file__).parent / "doctor_elevated.py"

        try:
            result = subprocess.run(
                [sys.executable, str(elevated_script)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=60,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                import json

                return json.loads(result.stdout.strip())
            if result.stderr:
                console.print(
                    f"[red]{L['doctor_deep_scan_error'].format(result.stderr.strip())}[/red]"
                )
            return None  # noqa: TRY300
        except subprocess.TimeoutExpired:
            console.print(f"[red]{L['doctor_deep_scan_timeout']}[/red]")
            return None
        except Exception as e:
            console.print(f"[red]{L['doctor_deep_scan_fail'].format(e)}[/red]")
            return None

    def _display_deep_scan_results(self, results: dict) -> None:
        """显示深度扫描结果"""
        from rich.table import Table

        console.print(f"\n[bold cyan]{L['doctor_deep_results_title']}[/bold cyan]")

        # 系统 PATH
        if results.get("system_path"):
            path = results["system_path"]
            if len(path) > 100:  # noqa: PLR2004
                console.print(f"[dim]{L['doctor_system_path']}: {path[:100]}...[/dim]")
            else:
                console.print(f"[dim]{L['doctor_system_path']}: {path}[/dim]")

        # 系统工具
        if results.get("system_tools"):
            table = Table(title=L["doctor_system_tools_title"], show_lines=True, box=BOX_ASCII)
            table.add_column(L["doctor_system_tools_cols"][0], style="cyan")
            table.add_column(L["doctor_system_tools_cols"][1], style="magenta")
            table.add_column(L["doctor_system_tools_cols"][2], style="dim")

            for name, info in results["system_tools"].items():
                status = info.get("status", "unknown")
                if status == "found":
                    status_str = f"[green]{L['doctor_system_tool_installed']}[/green]"
                    version = info.get("version", "未知")
                elif status == "not_found":
                    status_str = f"[red]{L['doctor_system_tool_not_found']}[/red]"
                    version = ""
                else:
                    status_str = f"[red]{L['doctor_system_tool_error']}[/red]"
                    version = info.get("error", "未知错误")
                table.add_row(name, status_str, version)
            console.print(table)

        # VS 安装
        if results.get("vs_installations"):
            table = Table(title=L["doctor_vs_installations_title"], show_lines=True, box=BOX_ASCII)
            table.add_column(L["doctor_vs_cols"][0], style="cyan")
            table.add_column(L["doctor_vs_cols"][1], style="dim")
            table.add_column(L["doctor_vs_cols"][2], style="magenta")

            for vs in results["vs_installations"]:
                version = vs.get("installationVersion", L["doctor_vs_cols"][0])
                path = vs.get("installationPath", L["doctor_vs_cols"][1])
                product = vs.get("productName", L["doctor_vs_cols"][2])
                table.add_row(version, path, product)
            console.print(table)

        # 错误
        if results.get("errors"):
            for err in results["errors"]:
                console.print(f"[red]{L['doctor_errors_title']}: {err}[/red]")

    def _run_network_diagnosis(self) -> int:
        """网络诊断模式：三层探测 + 归因 + 建议"""
        import asyncio
        from ..utils.network import probe_network, setup_network_env, Region
        from rich.table import Table

        console.print(Panel(f"[bold]{L['doctor_network_title']}[/bold]", border_style="cyan"))
        console.print(f"[cyan]{L['doctor_network_probing']}[/cyan]")

        # 执行网络探测
        probe_result = asyncio.run(probe_network())

        # 显示结果表格
        table = Table(title=L["doctor_network_results_title"], show_lines=True, box=BOX_ASCII)
        table.add_column(L["doctor_network_cols"][0], style="cyan")
        table.add_column(L["doctor_network_cols"][1], style="magenta")
        table.add_column(L["doctor_network_cols"][2], style="dim")
        table.add_column(L["doctor_network_cols"][3], style="yellow")

        # 添加探测结果行
        for attempt in probe_result.attempts:
            status = (
                f"[green]{L['doctor_network_ok']}[/green]"
                if attempt.success
                else f"[red]{L['doctor_network_fail']}[/red]"
            )
            latency = f"{attempt.latency_ms}ms" if attempt.success else "-"
            error = attempt.error_detail if attempt.error_type else "-"
            table.add_row(
                f"{attempt.source_name} ({attempt.source_type.value})", status, latency, error
            )

        console.print(table)

        # 显示汇总
        if probe_result.success:
            console.print(
                f"\n[green]{L['doctor_network_success'].format(probe_result.source_used, probe_result.latency_ms)}[/green]"
            )
            console.print(
                f"[dim]{L['doctor_network_region'].format(probe_result.region.value)}[/dim]"
            )

            # 设置环境变量
            network_env = setup_network_env(probe_result)
            if network_env:
                console.print(f"\n[dim]{L['doctor_network_env_set']}[/dim]")
                for k, v in network_env.items():
                    console.print(f"  [dim]{k}={v}[/dim]")

            return 0
        console.print(f"\n[red]{L['doctor_network_fail']}[/red]")
        console.print(
            f"[red]{L['doctor_network_fail_reason'].format(probe_result.error_reason)}[/red]"
        )
        console.print(f"\n[yellow]{L['doctor_network_suggestions']}[/yellow]")
        for suggestion in [
            L["doctor_network_suggest_proxy"],
            L["doctor_network_suggest_vpn"],
            L["doctor_network_suggest_region"],
            L["doctor_network_suggest_official"],
        ]:
            console.print(f"  [dim]• {suggestion}[/dim]")

        return 1

    def execute(self, args) -> int:  # noqa: PLR0912,PLR0915
        # 网络诊断模式：优先处理，完成即返回
        # 注意：Typer 0.9.0 + Click 8.1+ 可能将布尔标志解析为字符串 "True"/"False"
        network_flag = getattr(args, "network", False)
        if isinstance(network_flag, str):
            network_flag = network_flag.lower() == "true"

        if network_flag:
            return self._run_network_diagnosis()

        # 初始化深度扫描结果
        deep_scan_results = None

        # 查找 flutter.bat 全路径，并构造包含 Flutter SDK bin 的环境变量
        flutter_path = _find_flutter()
        flutter_env = os.environ.copy()
        if flutter_path:
            flutter_dir = os.path.dirname(flutter_path)  # noqa: PTH120
            flutter_env["PATH"] = flutter_dir + os.pathsep + flutter_env.get("PATH", "")

        # 查找 msbuild（Visual Studio Build Tools）
        msbuild_path = _find_msbuild()

        # 如果找到 VS Build Tools，则 Ninja 降级为可选（VS 自带 ninja）
        vs_installed = msbuild_path is not None

        # 查找 adb（Android SDK）
        adb_path = _find_adb()

        # 查找 ninja（通常在 VS Build Tools 或 MSBuild 同目录）
        ninja_path = _find_ninja(msbuild_path)

        # 深度扫描模式
        deep_scan_results = None
        if getattr(args, "deep_scan", False):
            deep_scan_results = self._run_deep_scan()

        # 调试：打印关键路径
        if flutter_path:
            console.print(f"[dim]{L['doctor_found_flutter'].format(flutter_path)}[/dim]")
        if msbuild_path:
            console.print(f"[dim]{L['doctor_found_msbuild'].format(msbuild_path)}[/dim]")
        if adb_path:
            console.print(f"[dim]{L['doctor_found_adb'].format(adb_path)}[/dim]")
        if ninja_path:
            console.print(f"[dim]{L['doctor_found_ninja'].format(ninja_path)}[/dim]")

        # 使用通用查找器定位 dart（where/which/shutil.which）
        dart_path = _find_tool_path("dart")
        # 降级：如果通用查找器没找到，尝试在 Flutter SDK bin 目录下找 dart.bat
        if not dart_path and flutter_path:
            dart_candidate = os.path.join(  # noqa: PTH118
                os.path.dirname(flutter_path),  # noqa: PTH120
                "dart.bat" if sys.platform == "win32" else "dart",
            )
            if os.path.exists(dart_candidate):  # noqa: PTH110
                dart_path = dart_candidate
                console.print(f"[dim]{L['doctor_found_dart_flutter'].format(dart_path)}[/dim]")
        if dart_path:
            console.print(f"[dim]{L['doctor_found_dart'].format(dart_path)}[/dim]")
        else:
            console.print(f"[yellow]{L['doctor_dart_not_found']}[/yellow]")

        # 合并深度扫描结果到检查项
        deep_tools = {}
        if deep_scan_results:
            # 如果深度扫描找到了 ninja，使用它
            if "Ninja (系统)" in deep_scan_results.get("system_tools", {}):
                ninja_info = deep_scan_results["system_tools"]["Ninja (系统)"]
                if ninja_info.get("status") == "found":
                    ninja_path = (
                        ninja_info.get("version", "").split()[0]
                        if ninja_info.get("version")
                        else "ninja"
                    )

            # 如果深度扫描找到了 MSBuild，更新 msbuild_path
            if "Visual Studio Build Tools (系统)" in deep_scan_results.get("system_tools", {}):
                msbuild_info = deep_scan_results["system_tools"]["Visual Studio Build Tools (系统)"]
                if msbuild_info.get("status") == "found":
                    msbuild_path = (
                        msbuild_info.get("version", "").split()[0]
                        if msbuild_info.get("version")
                        else "msbuild"
                    )

        # adb (platform-tools) 检查：明确标识为 adb 而非完整 Android SDK
        # adb 可独立安装 (sdkmanager "platform-tools")，不代表完整 Android SDK 已安装
        checks = [
            (
                L["doctor_tool_flutter"],
                flutter_path or "flutter",
                "--version",
                True,
                os.environ.copy(),
            ),
            (L["doctor_tool_dart"], dart_path or "dart", "--version", True, os.environ.copy()),
            (L["doctor_tool_git"], "git", "--version", True, os.environ.copy()),
            (L["doctor_tool_pillow"], "python", '-c "import PIL"', False, os.environ.copy()),
            (L["doctor_tool_cmake"], "cmake", "--version", True, os.environ.copy()),
            (
                L["doctor_tool_ninja"],
                ninja_path or "ninja",
                "--version",
                not vs_installed,
                os.environ.copy(),
            ),  # VS 自带则可选
            (
                L["doctor_tool_vs_build"],
                msbuild_path or "msbuild",
                "/version",
                True,
                os.environ.copy(),
            ),
            (L["doctor_tool_adb"], adb_path or "adb", "--version", True, os.environ.copy()),
        ]

        # macOS 才检查 Xcode
        if sys.platform == "darwin":
            checks.append(
                (L["doctor_tool_xcode"], "xcodebuild", "-version", True, os.environ.copy())
            )

        table = Table(title=L["doctor_checks_title"], show_lines=True, box=BOX_ASCII)
        table.add_column(L["doctor_checks_cols"][0], style="cyan")
        table.add_column(L["doctor_checks_cols"][1], style="magenta")
        table.add_column(L["doctor_checks_cols"][2], style="dim")
        table.add_column(L["doctor_checks_cols"][3], style="yellow")

        all_ok = True
        for name, cmd, cmd_args, required, env in checks:
            try:
                result = run_cmd([cmd, cmd_args] if cmd_args else [cmd], env=env)
                # 版本优先：只要能获取到版本输出（stdout 或 stderr），即标记已安装
                output = (result.stdout or result.stderr or "").strip()
                if output:
                    version = output.split("\n")[0]
                    status = f"[green]{L['doctor_status_installed']}[/green]"
                else:
                    raise FileNotFoundError  # noqa: TRY301
            except Exception:
                status = (
                    f"[red]{L['doctor_status_missing']}[/red]"
                    if required
                    else f"[yellow]{L['doctor_status_optional']}[/yellow]"
                )
                version = ""
                if required:
                    all_ok = False

            req_str = L["doctor_req_yes"] if required else L["doctor_req_no"]
            table.add_row(name, status, version, req_str)

        console.print(table)

        # 显示深度扫描结果
        if deep_scan_results:
            self._display_deep_scan_results(deep_scan_results)

        if all_ok:
            print_success(L["doctor_all_ok"])
        else:
            print_error(L["doctor_missing_tools"])

        return 0 if all_ok else 1
