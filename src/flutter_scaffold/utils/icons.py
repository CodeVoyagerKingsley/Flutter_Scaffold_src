# 应用图标生成器

import json
import shutil
from pathlib import Path
from typing import Optional

from .console import console
from ..core.exceptions import DependencyError

try:
    from PIL import Image

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


class IconGenerator:
    """应用图标生成器"""

    def __init__(self, console_instance=None):  # noqa: ARG002
        self.console = console

    def generate(self, source_path: str, output_root: Path, project_name: str) -> bool:  # noqa: ARG002
        if not HAS_PILLOW:
            console.print(
                "[yellow]警告: Pillow 未安装，跳过图标自动生成。请手动替换图标文件。[/yellow]"
            )
            return False

        try:
            from PIL import Image

            img = Image.open(source_path).convert("RGBA")
            output_root = Path(output_root)

            from rich.progress import (
                Progress,
                TextColumn,
                BarColumn,
                TextColumn as ProgressTextColumn,
                TimeElapsedColumn,
            )

            with Progress(
                TextColumn("[bold cyan]生成图标: {task.description}[/bold cyan]"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                TimeElapsedColumn(),
                console=self.console,
            ) as progress:
                # Android mipmap
                android_sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
                task_android = progress.add_task("Android mipmap", total=len(android_sizes))
                for folder, size in android_sizes.items():
                    out = Path(output_root) / f"android/app/src/main/res/mipmap-{folder}"
                    out.mkdir(parents=True, exist_ok=True)
                    img.resize((size, size), Image.LANCZOS).save(out / "ic_launcher.png")
                    progress.update(task_android, advance=1, description=f"Android {folder}")

                # iOS AppIcon
                ios_sizes = [20, 29, 40, 58, 60, 76, 80, 87, 120, 152, 167, 180, 1024]
                task_ios = progress.add_task("iOS AppIcon", total=len(ios_sizes))
                ios_dir = Path(output_root) / "ios/Runner/Assets.xcassets/AppIcon.appiconset"
                ios_dir.mkdir(parents=True, exist_ok=True)
                contents = {"images": [], "info": {"version": 1, "author": "xcode"}}
                for size in ios_sizes:
                    fname = f"icon_{size}.png"
                    img.resize((size, size), Image.LANCZOS).save(ios_dir / fname)
                    contents["images"].append(
                        {
                            "size": f"{size}x{size}",
                            "idiom": "iphone",
                            "filename": fname,
                            "scale": "1x",
                        }
                    )
                (ios_dir / "Contents.json").write_text(json.dumps(contents, indent=2))
                progress.update(task_ios, advance=len(ios_sizes))

                # Windows .ico
                # 只生成一个尺寸条目，不再枚举 16/32/48/256/512：
                #   - 源图最大边 > 512：按比例缩放到最长边 512（512×512 的源图得到 512×512）
                #   - 源图最大边 <= 512：保持 1:1 原图尺寸，不放大
                # Windows 会按需自行递减显示，不需要预先生成多个尺寸。
                src_w, src_h = img.size
                max_edge = max(src_w, src_h)
                if max_edge > 512:  # noqa: PLR2004
                    scale = 512.0 / max_edge
                    target_w = max(1, round(src_w * scale))
                    target_h = max(1, round(src_h * scale))
                else:
                    target_w, target_h = src_w, src_h

                task_windows = progress.add_task("Windows .ico", total=1)
                ico_img = img.resize((target_w, target_h), Image.LANCZOS)
                ico_path = Path(output_root) / "windows/runner/resources/app_icon.ico"
                ico_path.parent.mkdir(parents=True, exist_ok=True)
                ico_img.save(ico_path, format="ICO")
                progress.update(task_windows, advance=1)

            console.print("[green]成功: 图标生成完成[/green]")
            return True  # noqa: TRY300
        except Exception as e:
            console.print(f"[red]错误: 图标生成失败: {e}[/red]")
            return False


def generate_icons(source_path: str, output_root: Path, project_name: str) -> bool:
    """生成应用图标（便捷函数）"""
    generator = IconGenerator()
    return generator.generate(source_path, Path(output_root), project_name)
