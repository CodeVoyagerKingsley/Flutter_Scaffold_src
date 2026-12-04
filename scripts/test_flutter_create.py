#!/usr/bin/env python3
"""Test script to see what flutter create --empty generates"""

import subprocess
import tempfile
import os
import shutil

# Find flutter
flutter_path = shutil.which("flutter")
if not flutter_path:
    # Try common paths
    for path in [
        r"I:\FlutterProjects\flutter\bin\flutter.bat",
        r"C:\flutter\bin\flutter.bat",
        os.path.expanduser(r"~\flutter\bin\flutter.bat"),
    ]:
        if os.path.exists(path):
            flutter_path = path
            break

if not flutter_path:
    print("Flutter not found")
    exit(1)

# Create temp dir
with tempfile.TemporaryDirectory() as tmpdir:
    project_name = "test_i18n"
    project_path = os.path.join(tmpdir, project_name)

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
    flutter_bin = os.path.dirname(flutter_path)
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
        main_dart = os.path.join(project_path, "lib", "main.dart")
        if os.path.exists(main_dart):
            with open(main_dart, encoding="utf-8") as f:
                print("=== main.dart ===")
                print(f.read())

        pubspec = os.path.join(project_path, "pubspec.yaml")
        if os.path.exists(pubspec):
            with open(pubspec, encoding="utf-8") as f:
                print("=== pubspec.yaml ===")
                print(f.read())
