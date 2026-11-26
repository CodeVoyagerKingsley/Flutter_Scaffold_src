# 子进程封装

import subprocess
import shutil
import os
from typing import List, Optional, Tuple
from pathlib import Path

from .console import console, print_error


def run_cmd(cmd: List[str], cwd: Optional[str] = None, capture: bool = True, 
            check: bool = False, env: dict = None) -> subprocess.CompletedProcess:
    """运行命令，返回 CompletedProcess"""
    try:
        env_vars = os.environ.copy()
        if env:
            env_vars.update(env)
        
        result = subprocess.run(
            cmd, 
            cwd=cwd, 
            capture_output=capture, 
            text=True, 
            check=check,
            encoding='utf-8',
            errors='ignore',
            env=env_vars,
        )
        return result
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, -1, "", f"Command not found: {cmd[0]}")
    except Exception as e:
        return subprocess.CompletedProcess(cmd, -1, "", str(e))


def run_cmd_stream(cmd: List[str], cwd: Optional[str] = None, 
                   env: dict = None) -> subprocess.Popen:
    """流式运行命令（实时输出）"""
    env_vars = os.environ.copy()
    if env:
        env_vars.update(env)
    
    return subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='ignore',
        bufsize=1,
        env=env_vars,
    )


def check_tool_installed(tool: str) -> bool:
    """检查工具是否安装"""
    try:
        subprocess.run([tool, "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True,
                       encoding='utf-8', errors='ignore')
        return True
    except FileNotFoundError:
        return False


def check_flutter_version(min_version: str = "3.50.0") -> bool:
    """检查 Flutter 版本"""
    try:
        result = subprocess.run(["flutter", "--version"], capture_output=True, text=True, check=True,
                                encoding='utf-8', errors='ignore')
        # 解析版本号
        import re
        match = re.search(r'Flutter (\d+\.\d+\.\d+)', result.stdout)
        if match:
            version = match.group(1)
            return _compare_versions(version, min_version) >= 0
    except Exception:
        pass
    return False


def _compare_versions(v1: str, v2: str) -> int:
    """比较版本号，返回 1(v1>v2), 0(v1==v2), -1(v1<v2)"""
    v1_parts = [int(x) for x in v1.split('.')]
    v2_parts = [int(x) for x in v2.split('.')]
    
    for i in range(max(len(v1_parts), len(v2_parts))):
        v1_part = v1_parts[i] if i < len(v1_parts) else 0
        v2_part = v2_parts[i] if i < len(v2_parts) else 0
        if v1_part > v2_part:
            return 1
        elif v1_part < v2_part:
            return -1
    return 0