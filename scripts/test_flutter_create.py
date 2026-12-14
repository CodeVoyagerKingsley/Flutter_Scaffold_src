#!/usr/bin/env python3
"""Test script to see what flutter create --empty generates"""

import subprocess
import tempfile
import os
import shutil
import sys

# Windows: 进程级强制 UTF-8 控制台代码页，子进程自动继承
if sys.platform == "win32":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # 输出代码页
        kernel32.SetConsoleCP(65001)  # 输入代码页
    except Exception:  # noqa: S110
        pass  # 失败不影响主流程

# 强制当前进程 stdout/stderr 用 UTF-8（修复被管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass


# Find flutter
flutter_path = shutil.which("flutter")
if not flutter_path:
    # Try common paths
    for path in [
        r"I:\FlutterProjects\flutter\bin\flutter.bat",
        r"C:\flutter\bin\flutter.bat",
        os.path.expanduser(r"~\flutter\bin\flutter.bat"),  # noqa: PTH111
    ]:
        if os.path.exists(path):  # noqa: PTH110
            flutter_path = path
            break

if not flutter_path:
    print("Flutter not found")
    sys.exit(1)

# Create temp dir
with tempfile.TemporaryDirectory() as tmpdir:
    project_name = "test_i18n"
    project_path = os.path.join(tmpdir, project_name)  # noqa: PTH118

    cmd = [
        flutter_path,
        "create",
        "--project-name",
        project_name,
        "--org",
        "com.example",
        "--platforms",
        "windows,android,ios",
        "--empty",
        project_name,
    ]

    env = os.environ.copy()
    flutter_bin = os.path.dirname(flutter_path)  # noqa: PTH120
    if flutter_bin and flutter_bin not in env.get("PATH", ""):
        env["PATH"] = flutter_bin + os.pathsep + env.get("PATH", "")

    result = subprocess.run(
        cmd,
        cwd=tmpdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        env=env,
        check=False,
    )

    if result.returncode != 0:
        print(f"Error: {result.stderr}")
    else:
        # Read generated files
        main_dart = os.path.join(project_path, "lib", "main.dart")  # noqa: PTH118
        if os.path.exists(main_dart):  # noqa: PTH110
            with open(main_dart, encoding="utf-8") as f:  # noqa: PTH123
                print("=== main.dart ===")
                print(f.read())

        pubspec = os.path.join(project_path, "pubspec.yaml")  # noqa: PTH118
        if os.path.exists(pubspec):  # noqa: PTH110
            with open(pubspec, encoding="utf-8") as f:  # noqa: PTH123
                print("=== pubspec.yaml ===")
                print(f.read())
