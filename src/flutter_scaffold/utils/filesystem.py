# 文件系统操作

import os
import sys
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Union

from .console import console, print_error, print_warning


def ensure_dir(path: Union[str, Path]) -> Path:
    """确保目录存在"""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_dir(
    src: Union[str, Path], dst: Union[str, Path], ignore_patterns: Optional[List[str]] = None
) -> None:
    """复制目录"""
    src = Path(src)
    dst = Path(dst)
    if not src.exists():
        raise FileNotFoundError(f"源目录不存在: {src}")  # noqa: TRY003

    def ignore_func(dir_path, names):  # noqa: ARG001
        ignored = []
        if ignore_patterns:
            import fnmatch

            for pattern in ignore_patterns:
                ignored.extend([n for n in names if fnmatch.fnmatch(n, pattern)])
        return set(ignored)

    shutil.copytree(src, dst, ignore=ignore_func, dirs_exist_ok=True)


def write_file(path: Union[str, Path], content: str, encoding: str = "utf-8") -> None:
    """写入文件"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)


def read_file(path: Union[str, Path], encoding: str = "utf-8") -> str:
    """读取文件"""
    return Path(path).read_text(encoding=encoding)


def find_files(root: Union[str, Path], pattern: str = "*", recursive: bool = True) -> List[Path]:
    """查找文件"""
    root = Path(root)
    if recursive:
        return list(root.rglob(pattern))
    return list(root.glob(pattern))


def pick_folder_gui(title: str, initial_dir: str = "") -> Optional[str]:
    """跨平台 GUI 文件夹选择"""
    # 1. tkinter (最通用)
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askdirectory(
            title=title,
            initialdir=initial_dir or os.path.expanduser("~"),  # noqa: PTH111
        )
        root.destroy()
        if path:
            return path
    except Exception:  # noqa: S110
        pass
    # 2. zenity (Linux GNOME)
    if shutil.which("zenity"):
        try:
            return subprocess.check_output(
                ["zenity", "--file-selection", "--directory", f"--title={title}"], text=True
            ).strip()
        except Exception:  # noqa: S110
            pass
    # 3. osascript (macOS 原生)
    if sys.platform == "darwin" and shutil.which("osascript"):
        try:
            script = f'POSIX path of (choose folder with prompt "{title}" default location "{initial_dir or os.path.expanduser("~")}")'  # noqa: PTH111
            return subprocess.check_output(["osascript", "-e", script], text=True).strip()
        except Exception:  # noqa: S110
            pass
    return None


def pick_file_gui(title: str, filetypes: Optional[List[tuple]] = None) -> Optional[str]:
    """跨平台 GUI 文件选择"""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        ft = filetypes or [("Image Files", "*.png *.ico *.svg"), ("All Files", "*.*")]
        path = filedialog.askopenfilename(title=title, filetypes=ft)
        root.destroy()
        if path:
            return path
    except Exception:  # noqa: S110
        pass
    return None
