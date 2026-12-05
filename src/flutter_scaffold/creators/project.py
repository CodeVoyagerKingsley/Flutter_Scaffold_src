# 项目创建器

import os
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

try:
    # Python 3.9+
    import importlib.resources as pkg_resources
except ImportError:
    # Python 3.7-3.8
    import importlib_resources as pkg_resources

from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.tree import Tree

from ..core import ProjectConfig, TemplateEngine
from ..utils.console import console, print_success, print_error, print_warning
from ..utils.filesystem import ensure_dir, pick_folder_gui
from ..utils.icons import IconGenerator
from ..templates.manager import TemplateManager
from ..utils.network import probe_network, setup_network_env, Region
from ..utils.pubget_parser import parse_pubget_output, map_to_failure_reason


class ProjectCreator:
    """项目创建核心类"""

    def __init__(self, config: "ProjectConfig", console_instance=None):
        self.config = config
        # 支持注入自定义 console 实例（默认使用全局 console）
        self.console = console_instance if console_instance is not None else console
        self.template_engine = TemplateEngine(config)
        self.icon_generator = IconGenerator(console)
        self.stats = {"dirs": 0, "files": 0, "bytes": 0, "time": 0}
        self._flutter_path = None

    def _find_flutter(self) -> Optional[str]:
        """查找 flutter 命令的完整路径"""
        # 1. 尝试从 PATH 中查找
        flutter_path = shutil.which("flutter")
        if flutter_path:
            return flutter_path

        # 2. 常见安装路径
        common_paths = [
            r"I:\FlutterProjects\flutter\bin\flutter.bat",
            r"C:\flutter\bin\flutter.bat",
            r"C:\flutter\bin\flutter",
            # 保留 os.path.expanduser：看门狗测试 patch 其返回值，且它失败时返回原样
            # （Path.expanduser 在 HOME 不可用时抛 RuntimeError，Linux 行为不同，ADR-022）
            os.path.expanduser(r"~\flutter\bin\flutter.bat"),  # noqa: PTH111
            os.path.expanduser(r"~\flutter\bin\flutter"),  # noqa: PTH111
            Path(os.environ.get("LOCALAPPDATA", "")) / r"Flutter\bin\flutter.bat",
            Path(os.environ.get("USERPROFILE", "")) / r"flutter\bin\flutter.bat",
        ]

        for path in common_paths:
            # 看门狗测试依赖 os.path.exists 的 mock 契约，保留该检查点（豁免理由记录于 ADR-022）
            if os.path.exists(path):  # noqa: PTH110
                return str(path)

        # 3. 从环境变量查找
        for path_dir in os.environ.get("PATH", "").split(os.pathsep):
            flutter_path = Path(path_dir) / "flutter.bat"
            if os.path.exists(flutter_path):  # noqa: PTH110
                return str(flutter_path)
            flutter_path = Path(path_dir) / "flutter"
            if os.path.exists(flutter_path):  # noqa: PTH110
                return str(flutter_path)

        return None

    # 创建主流程按步骤顺序提前返回，拆分反而破坏可读性（豁免理由记录于 ADR-022）
    def create(self) -> bool:  # noqa: PLR0911, PLR0912
        """执行创建流程"""
        start_time = datetime.now()  # noqa: DTZ005 -- 本地时间仅用于计算耗时

        if self.config.dry_run:
            self._show_dry_run_tree()
            return True

        # 0. 网络探测（在 flutter create 之前），可通过 config.network_probe=False 跳过
        if self.config.network_probe:
            self.console.print("[cyan]正在探测网络连通性...[/cyan]")
            import asyncio

            # 清理探测缓存，避免旧的失败缓存影响当前探测
            from ..utils.network import ProbeCache

            cache = ProbeCache(ttl_seconds=0)
            # ProbeCache 未提供公开清理接口，此处需清空共享缓存文件（豁免理由记录于 ADR-022）
            cache._cache = {}  # noqa: SLF001
            cache._save()  # noqa: SLF001
            probe_result = asyncio.run(probe_network())
            if not probe_result.success:
                # 使用用户友好的错误信息
                if probe_result.user_friendly_error:
                    print_error(probe_result.user_friendly_error)
                else:
                    print_error(f"网络探测失败: {probe_result.error_reason}")
                    print_error("请检查网络连接、代理设置或 VPN 分流规则")
                    print_error("可通过 FLUTTER_SCAFFOLD_REGION=china|oversea 强制指定地域")
                return False

            # 设置网络环境变量（优先级：用户环境变量 > 探测成功源 > 默认官方源）
            network_env = setup_network_env(probe_result)
            for key, value in network_env.items():
                if key not in os.environ:
                    os.environ[key] = value

            self.console.print(
                f"[green]网络探测通过[/green] (源: {probe_result.source_used}, 延迟: {probe_result.latency_ms}ms)"
            )
        else:
            self.console.print("[yellow]跳过网络探测[/yellow]")

        # 1. 检查目标目录
        target_dir = Path(self.config.project_root)
        if target_dir.exists():
            from ..utils.prompts import confirm_overwrite

            if not confirm_overwrite(str(target_dir)):
                self.console.print("[yellow]已取消[/yellow]")
                return False
            shutil.rmtree(target_dir)

        target_dir.mkdir(parents=True, exist_ok=True)

        # 2. 执行 flutter create --empty
        if not self._run_flutter_create():
            return False

        # 3. 渲染模板文件
        if not self._render_templates():
            return False

        # 3.5. 应用 UAC 级别到 windows/runner/runner.exe.manifest
        if not self._apply_uac_level():
            return False

        # 4. 生成图标
        if self.config.icon_path:
            self.icon_generator.generate(
                self.config.icon_path, Path(self.config.project_root), self.config.name
            )

        # 5. 写入 pubspec.yaml 依赖
        self._write_pubspec()

        # 6. flutter pub get
        if self.config.auto_deps and not self._flutter_pub_get():
            return False

        # 7. flutter analyze 验收
        if self.config.verify_analyze and not self._flutter_analyze():
            return False

        # 8. 写入元数据
        self._write_metadata()

        self.stats["time"] = (datetime.now() - start_time).total_seconds()  # noqa: DTZ005 -- 同上，仅算耗时
        self._show_summary()
        return True

    # 步骤式子流程，提前返回表达分支语义（豁免理由记录于 ADR-022）
    def _run_flutter_create(self) -> bool:  # noqa: PLR0911
        """执行 flutter create --empty"""
        c = self.config
        platforms_arg = ",".join(c.platforms)

        # 尝试查找 flutter 命令的完整路径
        flutter_path = self._find_flutter()
        if not flutter_path:
            print_error("未找到 flutter 命令，请确保 Flutter SDK 已安装并添加到 PATH")
            return False

        # 统一设置环境变量
        env = os.environ.copy()
        flutter_bin = str(Path(flutter_path).parent)
        if flutter_bin and flutter_bin not in os.environ.get("PATH", ""):
            env["PATH"] = flutter_bin + os.pathsep + os.environ.get("PATH", "")

        # 使用 flutter 的完整路径，避免 PATH 查找问题
        cmd = [
            flutter_path,
            "create",
            "--project-name",
            c.name,
            "--org",
            c.organization,
            "--platforms",
            platforms_arg,
            "--empty",
            c.name,
        ]

        import sys

        is_windows = sys.platform == "win32"

        if is_windows:
            # Windows 下直接运行 .bat 文件完整路径，不需要 shell=True
            self.console.print("[cyan]flutter create 正在生成项目...[/cyan]")

            try:
                result = subprocess.run(
                    cmd,
                    cwd=c.path,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    check=False,
                    env=env,
                )
            except FileNotFoundError:
                print_error("未找到 flutter 命令，请确保 Flutter SDK 已安装并添加到 PATH")
                return False

            if result.returncode != 0:
                print_error("flutter create 失败")
                console.print(result.stderr)
                return False

            print_success("flutter create 完成")
            return True

        # 非 Windows 系统使用 Progress 显示进度
        with Progress(
            SpinnerColumn("dots12"),
            TextColumn("[bold cyan]flutter create 正在生成项目...[/bold cyan]"),
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("flutter create", total=None)

            try:
                result = subprocess.run(
                    cmd,
                    cwd=c.path,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    check=False,
                    env=env,
                )
            except FileNotFoundError:
                print_error("未找到 flutter 命令，请确保 Flutter SDK 已安装并添加到 PATH")
                return False

            if result.returncode != 0:
                print_error("flutter create 失败")
                console.print(result.stderr)
                return False

            print_success("flutter create 完成")
            return True

    def _render_templates(self) -> bool:
        """渲染模板文件"""
        # 获取模板路径 - 优先使用 TemplateManager，回退到动态查找
        template_name = self.config.template

        # 计算模板根目录：项目根目录的 templates/（兼容 editable install）
        # 源码位置：src/flutter_scaffold/creators/project.py
        # 项目根目录：../../../ (向上4级)
        # 模板目录：../../../templates/
        src_file = Path(__file__)
        project_root_templates = src_file.parent.parent.parent.parent / "templates"

        # 尝试使用 TemplateManager 获取模板路径
        template_dir = None
        try:
            template_manager = TemplateManager(project_root_templates)
            template = template_manager.get_template(template_name)
            if template:
                template_dir = Path(template["skel"]).parent
        except Exception:
            template_dir = None

        if template_dir is None:
            # 回退：直接使用计算出的项目根模板目录
            template_dir = project_root_templates / template_name

        if not template_dir.exists():
            print_error(f"模板不存在: {self.config.template}")
            return False

        skel_dir = template_dir / "skel"
        if not skel_dir.exists():
            print_warning(f"模板 {template_name} 无 skel 目录，跳过渲染")
            return True

        # 收集所有骨架文件
        skel_files = list(skel_dir.rglob("*"))
        skel_files = [f for f in skel_files if f.is_file()]

        if not skel_files:
            print_warning(f"模板 {template_name} skel 目录为空，跳过渲染")
            return True

        template_engine = TemplateEngine(self.config)

        with Progress(
            TextColumn("[bold cyan]渲染模板: {task.description}[/bold cyan]"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("render", total=len(skel_files))

            for src in skel_files:
                rel = src.relative_to(skel_dir)
                # 渲染目标路径
                dst_rel_str = self.template_engine.render_string(str(rel))
                dst = Path(self.config.project_root) / dst_rel_str

                # 移除 .skel 后缀
                if dst.suffix == ".skel":
                    dst = dst.with_suffix("")

                # 读取源文件内容并渲染
                src_content = src.read_text(encoding="utf-8")
                rendered_content = self.template_engine.render_string(src_content)

                # 确保目标目录存在
                dst.parent.mkdir(parents=True, exist_ok=True)

                # 写入渲染后的内容
                dst.write_text(rendered_content, encoding="utf-8")

                self.stats["files"] += 1
                self.stats["bytes"] += dst.stat().st_size
                progress.update(task, advance=1, description=rel.name)

        print_success(f"模板渲染完成 ({self.stats['files']} 文件)")
        return True

    def _apply_uac_level(self) -> bool:
        """将配置的 UAC 级别写入 windows/runner/CMakeLists.txt"""
        cmake_file = Path(self.config.project_root) / "windows" / "runner" / "CMakeLists.txt"
        if not cmake_file.exists():
            print_warning(f"未找到 CMakeLists.txt 文件，跳过 UAC 级别设置: {cmake_file}")
            return True
        try:
            content = cmake_file.read_text(encoding="utf-8")
            uac_value = f"level='{self.config.uac_level}' uiAccess='false'"
            link_flags = f'LINK_FLAGS "/MANIFESTUAC:\\"{uac_value}\\""'

            lines = content.splitlines(keepends=True)
            new_lines = []
            in_commented_block = False
            has_active_block = False

            for line in lines:
                stripped = line.strip()
                # 去掉行首的 # 和空白，用于判断被注释的行
                core = stripped.lstrip("#").strip()
                # 检测被注释的 set_target_properties 开始行
                if core.startswith("set_target_properties(${BINARY_NAME} PROPERTIES"):
                    in_commented_block = True
                    new_lines.append(
                        line.replace("#set_target_properties", "set_target_properties", 1)
                    )
                    continue
                # 检测被注释的 LINK_FLAGS 行，替换为新的（不带注释）
                if in_commented_block and core.startswith("LINK_FLAGS"):
                    indent = line[: len(line) - len(line.lstrip())]
                    new_lines.append(f"{indent}{link_flags}\n")
                    in_commented_block = False
                    continue
                # 检测被注释的结束括号行，跳过（新块已包含右括号）
                if in_commented_block and core.startswith(")"):
                    in_commented_block = False
                    continue
                # 检测已激活的 set_target_properties 块
                if stripped.startswith("set_target_properties(${BINARY_NAME} PROPERTIES"):
                    has_active_block = True
                new_lines.append(line)

            # 如果既没有激活块也没有被注释块，在文件末尾添加新块
            if not has_active_block and not any(
                l.strip().startswith("set_target_properties(${BINARY_NAME} PROPERTIES")
                for l in new_lines
            ):
                if new_lines and not new_lines[-1].endswith("\n"):
                    new_lines[-1] += "\n"
                new_lines.append(
                    f"\nset_target_properties(${{BINARY_NAME}} PROPERTIES\n        {link_flags})\n"
                )

            cmake_file.write_text("".join(new_lines), encoding="utf-8")
        except Exception as e:
            print_error(f"设置 UAC 级别失败: {e}")
            return False
        else:
            print_success(f"UAC 级别已设置为: {self.config.uac_level}")
            return True

    def _write_pubspec(self):
        """写入 pubspec.yaml 依赖，动态注入兼容版本"""
        from ..utils import get_flutter_dependency_versions

        template_dir = (
            Path(__file__).parent.parent.parent.parent / "templates" / self.config.template
        )
        pubspec_deps_file = template_dir / "pubspec_deps.yaml"

        if not pubspec_deps_file.exists():
            return

        import yaml

        with pubspec_deps_file.open(encoding="utf-8") as f:
            deps = yaml.safe_load(f)

        pubspec_path = Path(self.config.project_root) / "pubspec.yaml"
        existing = {}
        if pubspec_path.exists():
            with pubspec_path.open(encoding="utf-8") as f:
                existing = yaml.safe_load(f) or {}

        # 移除 flutter create --empty 生成的无效 material_ui 依赖
        if "dependencies" in existing and "material_ui" in existing["dependencies"]:
            del existing["dependencies"]["material_ui"]

        # 动态解析当前 Flutter 环境对应的依赖版本
        dynamic_versions = get_flutter_dependency_versions()

        # 合并依赖：模板中的包名 + 动态版本
        if "dependencies" in deps:
            for pkg, version in deps["dependencies"].items():
                # 如果模板中只写了包名（值为空或None），注入动态版本
                if version is None or version in ("", "auto"):
                    existing.setdefault("dependencies", {})[pkg] = deps["dependencies"][pkg] = (
                        dynamic_versions.get(pkg, "")
                    )
                else:
                    existing.setdefault("dependencies", {})[pkg] = version

        # 强制注入核心依赖的动态版本（覆盖模板中的版本）
        core_packages = [
            "intl",
            "flutter_svg",
            "provider",
            "dio",
            "go_router",
            "get_it",
            "flutter_animate",
            "animated_text_kit",
        ]
        for pkg in core_packages:
            if pkg in dynamic_versions:
                existing.setdefault("dependencies", {})[pkg] = dynamic_versions[pkg]

        if "dependencies" in deps:
            existing.setdefault("dependencies", {}).update(deps["dependencies"])
        if "dev_dependencies" in deps:
            existing.setdefault("dev_dependencies", {}).update(deps["dev_dependencies"])

        # 写入
        with pubspec_path.open("w", encoding="utf-8") as f:
            yaml.dump(existing, f, allow_unicode=True, sort_keys=False)

    def _flutter_pub_get(self) -> bool:
        flutter_path = self._find_flutter()
        if not flutter_path:
            print_error("未找到 flutter 命令")
            return False

        env = os.environ.copy()
        flutter_bin = str(Path(flutter_path).parent)
        if flutter_bin and flutter_bin not in os.environ.get("PATH", ""):
            env["PATH"] = flutter_bin + os.pathsep + os.environ.get("PATH", "")

        with Progress(
            SpinnerColumn("dots12"),
            TextColumn("[bold cyan]安装依赖...[/bold cyan]"),
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("pub get", total=None)
            result = subprocess.run(
                [flutter_path, "pub", "get"],
                cwd=self.config.project_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                env=env,
                check=False,
            )
            progress.update(task, completed=1)

            if result.returncode != 0:
                # 解析 pub get 输出，提取错误详情
                errors = parse_pubget_output(result.stdout, result.stderr)
                if errors:
                    print_error("flutter pub get 失败")
                    for error in errors:
                        pkg = f" [{error['package']}]" if error.get("package") else ""
                        src = f" @ {error['source_url']}" if error.get("source_url") else ""
                        reason = error.get("failure_reason", "unknown")
                        print_error(
                            f"  {error['error_type']}{pkg}{src}: {reason} - {error['raw_output']}"
                        )
                else:
                    print_error("flutter pub get 失败")
                    console.print(result.stderr)
                return False
            print_success("依赖安装完成")
            return True

    def _flutter_analyze(self) -> bool:
        flutter_path = self._find_flutter()
        if not flutter_path:
            print_error("未找到 flutter 命令")
            return False

        env = os.environ.copy()
        flutter_bin = str(Path(flutter_path).parent)
        if flutter_bin and flutter_bin not in os.environ.get("PATH", ""):
            env["PATH"] = flutter_bin + os.pathsep + os.environ.get("PATH", "")

        with Progress(
            SpinnerColumn("dots12"),
            TextColumn("[bold cyan]flutter analyze...[/bold cyan]"),
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("analyze", total=None)
            result = subprocess.run(
                [flutter_path, "analyze"],
                cwd=self.config.project_root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                env=env,
                check=False,
            )
            progress.update(task, completed=1)

            if result.returncode != 0:
                print_error("flutter analyze 发现问题")
                console.print(result.stdout)
                return False
            print_success("验收通过 (0 issues)")
            return True

    def _write_metadata(self):
        """写入创建元数据"""
        meta = {
            "tool": "flutter_scaffold",
            "tool_version": "1.0.0",
            "author": "Kingsley|Kaixin9611",
            "created_at": datetime.now().isoformat(),  # noqa: DTZ005 -- 元数据记录本地墙钟时间，保持格式稳定
            "config": self.config.to_dict(),
            "stats": self.stats,
        }
        meta_file = Path(self.config.project_root) / "create_metadata.json"
        with meta_file.open("w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

    def _show_dry_run_tree(self):
        """显示干运行树"""
        script_dir = Path(__file__).parent.parent.parent.parent
        template_dir = (
            Path(__file__).parent.parent.parent.parent / "templates" / self.config.template
        )
        skel_dir = template_dir / "skel"

        tree = Tree(f"[bold]{self.config.name}[/bold] (dry run)")
        if skel_dir.exists():
            for src in sorted(skel_dir.rglob("*")):
                if src.is_file():
                    # 固定用 Windows 风格分隔符显示，保证跨平台输出一致
                    # （test_create_dry_run_outputs_tree 看门狗按此格式断言）
                    rel = src.relative_to(skel_dir).as_posix().replace("/", "\\")
                    tree.add(f"[dim]{rel}[/dim]")
        console.print(tree)
        console.print(
            f"\n[yellow]预计生成文件: {len(list(skel_dir.rglob('*'))) if skel_dir.exists() else 0}[/yellow]"
        )

    def _show_summary(self):
        """显示创建摘要"""
        from rich.table import Table
        from rich.box import ASCII as BOX_ASCII

        table = Table(title="创建完成", show_lines=True, border_style="green", box=BOX_ASCII)
        table.add_column("指标", style="cyan")
        table.add_column("值", style="magenta")

        table.add_row("项目名称", self.config.name)
        table.add_row("项目路径", self.config.project_root)
        table.add_row("组织标识", self.config.organization)
        table.add_row("显示名称", self.config.display_name)
        table.add_row("版本", self.config.version)
        table.add_row("平台", ", ".join(self.config.platforms))
        table.add_row("UAC 级别", self.config.uac_level)
        table.add_row("模板", self.config.template)
        table.add_row("模块", ", ".join(self.config.modules) if self.config.modules else "无")
        table.add_row("文件数", str(self.stats["files"]))
        table.add_row("耗时", f"{self.stats['time']:.1f}s")

        console.print(table)

        # 显示下一步提示
        from rich.panel import Panel

        console.print(
            Panel(
                f"[bold]下一步:[/bold]\n"
                f"  cd {self.config.name}\n"
                f"  flutter run\n\n"
                f"[dim]Generated by flutter_scaffold v1.0.0 (template: {self.config.template})[/dim]",
                border_style="green",
                title="[*] 准备就绪",
            )
        )


# 为了向后兼容，保留原有导入
from ..utils.console import print_banner
from ..utils.filesystem import pick_file_gui
