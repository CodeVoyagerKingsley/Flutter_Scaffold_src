# 子进程封装

import subprocess
import shutil
import os
from typing import List, Optional, Tuple
from pathlib import Path

from .console import console, print_error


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


def run_cmd(  # noqa: D417,PLR0913
    cmd: List[str],
    cwd: Optional[str] = None,
    capture: bool = True,
    check: bool = False,
    env: Optional[dict] = None,
    encoding: str = "utf-8",  # noqa: ARG001
    errors: str = "ignore",  # noqa: ARG001
) -> subprocess.CompletedProcess:
    """运行命令，返回 CompletedProcess

    Args:
    ----
        encoding: 子进程 stdout/stderr 解码编码（现代工具用 utf-8，老牌 Windows 工具可用 gbk/mbcs）
        errors: 解码错误策略（ignore/replace）

    """
    try:
        env_vars = os.environ.copy()
        if env:
            env_vars.update(env)

        return subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=capture,
            text=True,
            check=check,
            encoding="utf-8",
            errors="ignore",
            env=env_vars,
        )
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, -1, "", f"Command not found: {cmd[0]}")
    except Exception as e:
        return subprocess.CompletedProcess(cmd, -1, "", str(e))


def run_cmd_stream(  # noqa: D417
    cmd: List[str],
    cwd: Optional[str] = None,
    env: Optional[dict] = None,
    encoding: str = "utf-8",  # noqa: ARG001
    errors: str = "ignore",  # noqa: ARG001
) -> subprocess.Popen:
    """流式运行命令（实时输出）

    Args:
    ----
        encoding: 子进程 stdout/stderr 解码编码
        errors: 解码错误策略

    """
    env_vars = os.environ.copy()
    if env:
        env_vars.update(env)

    return subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="ignore",
        bufsize=1,
        env=env_vars,
    )


def check_tool_installed(tool: str, encoding: str = "utf-8") -> bool:  # noqa: ARG001
    """检查工具是否安装"""
    try:
        subprocess.run(  # noqa: S602
            [tool, "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=True,
            encoding="utf-8",
            errors="ignore",
            check=False,
        )
        return True  # noqa: TRY300
    except FileNotFoundError:
        return False


def check_flutter_version(min_version: str = "3.50.0", encoding: str = "utf-8") -> bool:  # noqa: ARG001
    """检查 Flutter 版本（使用 _find_flutter 定位全路径）"""
    flutter_path = _find_flutter()
    if not flutter_path:
        return False

    try:
        result = subprocess.run(
            [flutter_path, "--version"],
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8",
            errors="ignore",
        )
        # 解析版本号
        import re

        match = re.search(r"Flutter (\d+\.\d+\.\d+)", result.stdout)
        if match:
            version = match.group(1)
            return _compare_versions(version, min_version) >= 0
    except Exception:  # noqa: S110
        pass
    return False


def _compare_versions(v1: str, v2: str) -> int:
    """比较版本号，返回 1(v1>v2), 0(v1==v2), -1(v1<v2)"""
    v1_parts = [int(x) for x in v1.split(".")]
    v2_parts = [int(x) for x in v2.split(".")]

    for i in range(max(len(v1_parts), len(v2_parts))):
        v1_part = v1_parts[i] if i < len(v1_parts) else 0
        v2_part = v2_parts[i] if i < len(v2_parts) else 0
        if v1_part > v2_part:
            return 1
        if v1_part < v2_part:
            return -1
    return 0
