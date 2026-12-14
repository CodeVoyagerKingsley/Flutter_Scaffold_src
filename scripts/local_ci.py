#!/usr/bin/env python3
"""本地 CI/CD 脚本（Gitee 兼容）
用法：
  python scripts/local_ci.py [--stage STAGE]

阶段：
  lint       仅跑 plan_lint_v2 门禁（默认）
  test       跑 pytest（tests/ 目录）
  smoke      端到端冒烟：create --no-interaction --no-auto-deps --no-verify-analyze
  all        依次执行 lint → test → smoke
"""

import argparse
import subprocess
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

import os
from pathlib import Path

ROOT = Path(__file__).parent.parent
PLANS = ROOT / "Spec" / "plans"
# linter 路径: scripts / "plan_lint_v2.py"
CHECK = ROOT / "scripts" / "plan_lint_v2.py"
TESTS = ROOT / "tests"
PY = sys.executable  # 当前解释器，跨平台安全


def run(argv, cwd=None, env=None):
    """argv: list[str] —— 无 shell=True，避免空格/引号坑"""
    print(f"\n==> {' '.join(map(str, argv))}")
    res = subprocess.run(argv, cwd=cwd or ROOT, env=env or os.environ, check=False)
    if res.returncode != 0:
        print(f"[FAIL] {' '.join(map(str, argv))}", file=sys.stderr)
        sys.exit(res.returncode)
    return res


def stage_lint():
    plan_files = sorted(PLANS.glob("*.md"))
    if not plan_files:
        sys.exit("[FAIL] no .md matched in Spec/plans/")
    argv = [PY, str(CHECK)] + [str(p) for p in plan_files]
    run(argv)


def stage_test():
    if not TESTS.exists() or not any(TESTS.glob("test_*.py")):
        print("[WARN] tests/ empty or no test_*.py, skipping")
        return
    # 使用 pyproject.toml 的 addopts，不硬编码参数
    # 命令等价于: python -m pytest tests/ -m "not slow"
    run([PY, "-m", "pytest", "tests/", "-m", "not slow"])


# MVVM 模板的标准结构（可配置，默认 base_mvvm）
MVVM_REQUIRED_DIRS = ["lib/views", "lib/viewmodels", "lib/models"]
MVVM_REQUIRED_FILES = ["lib/main.dart"]
MVVM_REQUIRED_DEPS = ["provider"]  # 或 riverpod


def assert_mvvm_structure(app_dir: Path, template: str = "base_mvvm") -> list[str]:  # noqa: ARG001
    """验证生成的 Flutter 项目符合 MVVM 结构。
    返回失败原因列表，空列表表示通过。
    """
    fails = []
    # 1. 必需目录
    for d in MVVM_REQUIRED_DIRS:
        if not (app_dir / d).is_dir():
            fails.append(f"缺少 MVVM 目录: {d}")  # noqa: PERF401
    # 2. 必需文件
    for f in MVVM_REQUIRED_FILES:
        if not (app_dir / f).is_file():
            fails.append(f"缺少 MVVM 文件: {f}")  # noqa: PERF401
    # 3. pubspec.yaml 依赖检查
    pubspec = app_dir / "pubspec.yaml"
    if pubspec.is_file():
        content = pubspec.read_text(encoding="utf-8")
        has_dep = any(dep in content for dep in MVVM_REQUIRED_DEPS)
        if not has_dep:
            fails.append(f"pubspec.yaml 缺少 MVVM 依赖 (需 provider 或 riverpod)")
    else:
        fails.append("缺少 pubspec.yaml")
    return fails


def stage_smoke():
    import tempfile
    import shutil

    tmpdir = tempfile.mkdtemp(prefix="fs_smoke_")
    try:
        out = Path(tmpdir) / "smoke_app"
        argv = [
            PY,
            str(ROOT / "src" / "flutter_scaffold" / "main.py"),
            "create",
            "--name",
            "smoke_app",
            "--org",
            "com.example",
            "--path",
            str(out.parent),
            "--no-interaction",
            "--no-auto-deps",
            "--no-verify-analyze",
        ]
        run(argv)
        pubspec = out / "pubspec.yaml"
        if not pubspec.exists():
            sys.exit(f"[FAIL] smoke failed: {pubspec} not created")
        # 验证 MVVM 结构
        fails = assert_mvvm_structure(out)
        if fails:
            for f in fails:
                print(f"[FAIL] {f}", file=sys.stderr)
            sys.exit(1)
        print(f"[OK] smoke passed: {out}")
    finally:
        # 确保清理临时目录
        shutil.rmtree(tmpdir, ignore_errors=True)


def stage_guards():
    PY = sys.executable
    ROOT = Path(__file__).parent.parent
    argv = [PY, str(ROOT / "scripts" / "ci_guards.py")]
    run(argv)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["lint", "test", "smoke", "guards", "all"], default="lint")
    args = ap.parse_args()

    if args.stage in ("lint", "all"):
        stage_lint()
    if args.stage in ("test", "all"):
        stage_test()
    if args.stage in ("smoke", "all"):
        stage_smoke()
    if args.stage in ("guards", "all"):
        stage_guards()

    print("\n[OK] Local CI all stages passed")


if __name__ == "__main__":
    main()
