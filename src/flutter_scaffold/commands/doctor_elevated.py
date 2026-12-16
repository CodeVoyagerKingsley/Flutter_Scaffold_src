"""高权限环境扫描子进程

以管理员权限运行，读取 HKLM 系统环境变量、扫描系统级安装。

平台行为说明：
- Windows（win32）：`import winreg as _winreg` 提供注册表访问。
- POSIX（Linux/macOS）：winreg 不存在，`_winreg = None`，
  `get_system_path_from_registry()` 返回 `"ERROR: winreg 仅在 Windows 上可用"`，
  不会抛异常（本模块只作为高权限子进程在 Windows 上启动，其他平台仅做
  安全导入（测试/CI 需要），扫描逻辑不会被实际执行）。
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

if sys.platform == "win32":
    import winreg as _winreg
else:
    _winreg = None  # POSIX 无 winreg；统一命名，测试 patch 目标一致

# 添加项目根目录到 sys.path，确保能导入 flutter_scaffold 模块
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from flutter_scaffold.utils.subprocess import run_cmd
except ImportError:
    # 直接运行时的回退
    import subprocess

    def run_cmd(cmd, **kwargs):
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            **kwargs,
            check=False,
        )


def get_system_path_from_registry() -> str:
    """从 HKLM 读取系统 PATH（需要管理员权限）"""
    if _winreg is None:
        return "ERROR: winreg 仅在 Windows 上可用"
    try:
        with _winreg.OpenKey(
            _winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
            0,
            _winreg.KEY_READ,
        ) as key:
            path_value, _ = _winreg.QueryValueEx(key, "Path")
            return path_value
    except Exception as e:
        return f"ERROR: {e}"


def scan_system_tools(system_path: str) -> Dict:
    """在系统 PATH 中扫描系统级工具"""
    tools = {}

    # 定义要扫描的系统级工具
    system_tools = [
        ("Visual Studio Build Tools (系统)", "msbuild", ["/version"]),
        ("CMake (系统)", "cmake", ["--version"]),
        ("Ninja (系统)", "ninja", ["--version"]),
        ("Git (系统)", "git", ["--version"]),
        ("Python (系统)", "python", ["-c", "import sys; print(sys.version.split()[0])"]),
    ]

    env = os.environ.copy()
    env["PATH"] = system_path

    for name, cmd, args in system_tools:
        try:
            result = run_cmd([cmd, *args], env=env)
            output = (result.stdout or result.stderr or "").strip()
            if output:
                version = output.split("\n")[0]
                tools[name] = {"status": "found", "version": version}
            else:
                tools[name] = {"status": "not_found"}
        except Exception as e:  # noqa: PERF203
            tools[name] = {"status": "error", "error": str(e)}

    return tools


def scan_vs_installations() -> List[Dict]:
    """扫描 VS 安装（需要管理员权限访问某些注册表键）"""
    installations = []
    try:
        import subprocess

        vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
        if not os.path.exists(vswhere):  # noqa: PTH110
            return installations

        result = subprocess.run(
            ["vswhere", "-all", "-format", "json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=15,
            check=False,
        )
        if result.returncode == 0:
            import json

            installations = json.loads(result.stdout)
    except Exception:  # noqa: S110
        pass
    return installations


def main():
    """主入口：执行高权限扫描，输出 JSON"""
    result = {"system_path": "", "system_tools": {}, "vs_installations": [], "errors": []}

    # 1. 读取系统 PATH
    try:
        result["system_path"] = get_system_path_from_registry()
    except Exception as e:
        result["errors"].append(f"读取系统 PATH 失败: {e}")

    # 2. 扫描系统级工具
    if result["system_path"] and not result["system_path"].startswith("ERROR"):
        try:
            result["system_tools"] = scan_system_tools(result["system_path"])
        except Exception as e:
            result["errors"].append(f"扫描系统工具失败: {e}")

    # 3. 扫描 VS 安装
    try:
        result["vs_installations"] = scan_vs_installations()
    except Exception as e:
        result["errors"].append(f"扫描 VS 安装失败: {e}")

    # 输出 JSON
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    # Windows 上请求管理员权限
    if sys.platform == "win32":
        try:
            import ctypes

            if not ctypes.windll.shell32.IsUserAnAdmin():
                # 以管理员权限重新运行
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, f'"{__file__}"', None, 1
                )
                sys.exit(0)
        except Exception:  # noqa: S110
            pass

    sys.exit(main())
