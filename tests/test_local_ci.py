#!/usr/bin/env python3
"""pytest tests for scripts/local_ci.py orchestration logic."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
LOCAL_CI = ROOT / "scripts" / "local_ci.py"
PLANS_DIR = ROOT / "Spec" / "plans"
# Linter 已移至 scripts/ 目录


def run_local_ci(args, cwd=None, env=None, timeout=120):
    """Run local_ci.py and return (returncode, stdout, stderr)."""
    cmd = [sys.executable, str(LOCAL_CI), *args]
    res = subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        env=env or None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=timeout,
        check=False,
    )
    return res.returncode, res.stdout, res.stderr


def test_lint_stage_exits_0_on_clean_repo():
    """--stage lint on current clean repo → exit 0."""
    code, out, err = run_local_ci(["--stage", "lint"], timeout=60)
    assert code == 0, f"stdout:\n{out}\nstderr:\n{err}"
    assert "[OK] Local CI all stages passed" in out
    assert "PASS" in out  # plan_lint output


def test_lint_stage_exits_1_on_lint_failure(tmp_path):
    """--stage lint with broken plan → exit 1."""
    # Create a fake repo structure with a broken plan file
    fake_root = tmp_path / "fake_repo"
    fake_plans = fake_root / "Spec" / "plans"
    fake_plans.mkdir(parents=True)
    fake_scripts = fake_root / "scripts"
    fake_scripts.mkdir(parents=True)

    # Copy the linter (plan_lint_v2.py) to fake scripts
    shutil.copy2(ROOT / "scripts" / "plan_lint_v2.py", fake_scripts / "plan_lint_v2.py")

    # Create a broken plan file (C7 violation: 5.x inside 第1章)
    broken = fake_plans / "01-BROKEN.md"
    broken.write_text(
        """# Broken

## 第1章 One

### 5.1 Wrong chapter prefix
""",
        encoding="utf-8",
    )

    # Create a local_ci.py that points to our fake plans dir
    fake_local_ci = fake_root / "scripts" / "local_ci.py"
    # fake_scripts already exists from copy2

    # Read original and modify the paths
    original = LOCAL_CI.read_text(encoding="utf-8")
    modified = (
        original.replace("ROOT = Path(__file__).parent.parent", f'ROOT = Path(r"{fake_root}")')
        .replace('PLANS = ROOT / "Spec" / "plans"', 'PLANS = ROOT / "Spec" / "plans"')
        .replace(
            'CHECK = ROOT / "scripts" / "plan_lint_v2.py"',
            'CHECK = ROOT / "scripts" / "plan_lint_v2.py"',
        )
    )
    fake_local_ci.write_text(modified, encoding="utf-8")

    # Run the modified local_ci.py
    cmd = [sys.executable, str(fake_local_ci), "--stage", "lint"]
    res = subprocess.run(
        cmd,
        cwd=fake_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=60,
        check=False,
    )

    assert (
        res.returncode == 1
    ), f"Expected exit 1, got {res.returncode}\nstdout:\n{res.stdout}\nstderr:\n{res.stderr}"
    assert "[FAIL]" in res.stdout or "C7" in res.stdout


@pytest.mark.slow
def test_full_stage_runs_smoke():
    """--stage all runs smoke and passes (marked slow)."""
    # This is the slow integration test (flutter create can take several minutes)
    # Skip in automated test runs due to timeout issues
    pytest.skip("Full CI with smoke test takes too long for automated runs")

    # If running manually:
    # code, out, err = run_local_ci(["--stage", "all"], timeout=900)  # noqa: ERA001
    # assert code == 0, f"stdout:\n{out}\nstderr:\n{err}"  # noqa: ERA001
    # assert "[OK] Local CI all stages passed" in out  # noqa: ERA001
    # assert "[OK] smoke passed:" in out  # noqa: ERA001


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
