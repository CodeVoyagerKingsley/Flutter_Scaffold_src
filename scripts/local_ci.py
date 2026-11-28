#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地 CI/CD 脚本（Gitee 兼容）
用法：
  python scripts/local_ci.py [--stage STAGE]

阶段：
  lint       仅跑 plan_lint_v2 门禁（默认）
  test       跑 pytest（tests/ 目录）
  smoke      端到端冒烟：create --no-interaction --no-auto-deps --no-verify-analyze
  all        依次执行 lint → test → smoke
"""
import argparse, subprocess, sys, os
from pathlib import Path

ROOT = Path(__file__).parent.parent
PLANS = ROOT / "Spec" / "plans"
CHECK = ROOT / "Spec" / "plans" / "checkfiles" / "plan_lint_v2.py"
TESTS = ROOT / "tests"
PY = sys.executable  # 当前解释器，跨平台安全


def run(argv, cwd=None, env=None):
    """argv: list[str] —— 无 shell=True，避免空格/引号坑"""
    print(f"\n==> {' '.join(map(str, argv))}")
    res = subprocess.run(argv, cwd=cwd or ROOT, env=env or os.environ)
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
    run([PY, "-m", "pytest", "tests/", "-q", "--tb=short"])


def stage_smoke():
    import tempfile
    with tempfile.TemporaryDirectory(prefix="fs_smoke_") as tmp:
        out = Path(tmp) / "smoke_app"
        argv = [
            PY, str(ROOT / "src" / "flutter_scaffold" / "main.py"),
            "create",
            "--name", "smoke_app",
            "--org", "com.example",
            "--path", str(out.parent),
            "--no-interaction", "--no-auto-deps", "--no-verify-analyze",
        ]
        run(argv)
        pubspec = out / "pubspec.yaml"
        if not pubspec.exists():
            sys.exit(f"[FAIL] smoke failed: {pubspec} not created")
        print(f"[OK] smoke passed: {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["lint", "test", "smoke", "all"], default="lint")
    args = ap.parse_args()

    if args.stage in ("lint", "all"):
        stage_lint()
    if args.stage in ("test", "all"):
        stage_test()
    if args.stage in ("smoke", "all"):
        stage_smoke()

    print("\n[OK] Local CI all stages passed")


if __name__ == "__main__":
    main()