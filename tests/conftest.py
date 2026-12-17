"""统一测试配置与 fixtures

提供统一的 mock_console fixture，解决 rich.console 单例 mock side_effect 耗尽导致的 StopIteration 问题。
提供版本检查与同步 fixture，确保测试前版本号一致。
统一收集所有检查结果（pytest、pre-commit hooks、CI guards），输出统一汇总。
"""

import contextlib
import os
import subprocess
import pytest
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

# 确保 src 目录与项目根目录在 Python 路径中
# 在 mutmut 沙箱中，conftest.py 可能被复制到 mutants/tests/ 下，
# 此时 Path(__file__).parent.parent 是 mutants/ 而不是项目根目录。
# 向上查找直到找到包含 version.txt 和 pyproject.toml 的目录。
ROOT = Path(__file__).parent.parent
_search_root = ROOT
while _search_root != _search_root.parent:
    if (_search_root / "version.txt").exists() and (_search_root / "pyproject.toml").exists():
        ROOT = _search_root
        break
    _search_root = _search_root.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# 会话级 UTF-8 强制：所有测试派生的子进程无论自身代码如何，stdio 均为 UTF-8，
# 杜绝 GBK 字节混入 pytest 捕获流导致 snap() 解码崩溃（编码统一纪律的最后一环）
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
# 子进程 coverage：pytest-cov 的 .pth 钩子在子进程启动时读取此变量，
# 使 typer_cli/main/create 等走子进程的 CLI 测试也计入覆盖率
os.environ.setdefault("COVERAGE_PROCESS_START", str(ROOT / ".coveragerc"))

# 父进程自身的 stdio 也必须 UTF-8：pytest fd 捕获只重定向文件描述符，
# sys.stdout 对象仍是 cp936 包装器——SafeConsole 写中文会产生 GBK 字节进捕获文件，
# 之后的每次 snap() 按 UTF-8 读取即崩，引发全量 1501+ 连环 error（NEVER-048）
for _stream in (sys.stdout, sys.stderr, sys.__stdout__, sys.__stderr__):
    if hasattr(_stream, "reconfigure"):
        with contextlib.suppress(Exception):
            _stream.reconfigure(encoding="utf-8")


def run_version_check() -> tuple[bool, str]:
    """运行版本一致性检查（cwd 锚定子进程，不依赖 sys.path 找到 scripts 包）

    直接以子进程跑 scripts/version_check.py（cwd=ROOT），在 CI/mutmut 沙箱等
    任何环境下都能工作（此前 from scripts.version_check import main 在 Linux CI /
    mutants/ 沙箱中因 scripts 包不存在报 No module named 'scripts'）。
    返回 (是否通过, 输出尾部文本，供诊断)。
    """
    try:
        result = subprocess.run(
            [sys.executable, "scripts/version_check.py"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=120,
            check=False,
        )
        tail = (result.stdout + result.stderr).strip()[-1500:]
    except Exception as e:
        return False, f"[EXC] {type(e).__name__}: {e}"
    else:
        return result.returncode == 0, tail


def run_sync_version() -> tuple[bool, str]:
    """运行版本同步（cwd 锚定子进程，语义同 run_version_check）"""
    try:
        result = subprocess.run(
            [sys.executable, "scripts/sync_version.py"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=120,
            check=False,
        )
        tail = (result.stdout + result.stderr).strip()[-1500:]
    except Exception as e:
        return False, f"[EXC] {type(e).__name__}: {e}"
    else:
        return result.returncode == 0, tail


@pytest.fixture(scope="session", autouse=True)
def _version_sync():
    """会话级 fixture：确保测试前版本号一致

    流程：
    1. 运行 version_check.py 检查版本一致性
    2. 如果不一致，运行 sync_version.py 同步
    3. 再次运行 version_check.py 验证
    4. 通过后继续测试

    自诊断：检查/同步的完整输出（[OK]/[MISMATCH]/[FAIL] 行与异常）在失败时
    原样带入 pytest.exit 消息——CI 上失败原因一目了然，无需二次翻日志。
    """
    # run_version_check / run_sync_version 已是 cwd 锚定子进程，返回 (ok, 输出尾部)。
    # 自诊断：失败时把输出尾部（含 [OK]/[MISMATCH]/[FAIL] 行与异常）带入 pytest.exit 消息。
    ok, out_check = run_version_check()
    print(f"[INFO] version check: {'passed' if ok else 'failed'}")
    if ok:
        print("[INFO] Version check passed, proceeding with tests...")
        yield
        return

    print("[INFO] Version mismatch detected, running sync_version.py...")
    ok_sync, out_sync = run_sync_version()
    if not ok_sync:
        detail = (out_check + "\n" + out_sync).strip()[-2000:]
        pytest.exit(
            f"Version sync failed\n--- version_check / sync 输出（诊断） ---\n{detail}",
            returncode=1,
        )

    print("[INFO] Re-checking version consistency after sync...")
    ok_recheck, out_recheck = run_version_check()
    if not ok_recheck:
        detail = (out_sync + "\n" + out_recheck).strip()[-2000:]
        pytest.exit(
            f"Version still inconsistent after sync\n--- 输出（诊断） ---\n{detail}", returncode=1
        )
    print("[INFO] Version sync successful")


# ============================================================
# Mock fixtures
# ============================================================


@pytest.fixture
def mock_console():
    """统一的 console mock fixture

    提供一个无限调用的 MagicMock，替代手写的 side_effect 列表。
    自动 patch 全局 console 单例，测试结束后自动恢复。

    用法：
        def test_something(self, mock_console):
            mock_console.print.assert_called()

    所有 console.print、console.print_error 等调用都会被 mock 捕获，
    且不会因为 side_effect 耗尽抛出 StopIteration。
    """
    # 创建一个默认无限调用的 MagicMock
    mock = MagicMock()
    # 配置常用属性和方法
    mock.width = 80
    mock.height = 24

    # patch 全局 console 单例
    with patch("flutter_scaffold.utils.console.console", mock), patch(
        "flutter_scaffold.commands.doctor.console", mock
    ), patch("flutter_scaffold.commands.patch.console", mock), patch(
        "flutter_scaffold.commands.verify.console", mock
    ), patch("flutter_scaffold.cli.dispatcher.console", mock), patch(
        "flutter_scaffold.utils.icons.console", mock
    ), patch("flutter_scaffold.creators.project.console", mock), patch(
        "flutter_scaffold.patchers.project.console", mock
    ), patch("flutter_scaffold.wizards.create.console", mock), patch(
        "flutter_scaffold.wizards.patch.console", mock
    ):
        yield mock


@pytest.fixture
def mock_console_with_side_effect():
    """允许自定义 side_effect 的 console mock（兼容旧测试）

    用法：
        def test_something(self, mock_console_with_side_effect):
            mock_console_with_side_effect.side_effect = [None, None, Exception("error")]
    """
    mock = MagicMock()
    mock.width = 80
    mock.height = 24

    with patch("flutter_scaffold.utils.console.console", mock), patch(
        "flutter_scaffold.commands.doctor.console", mock
    ), patch("flutter_scaffold.commands.patch.console", mock), patch(
        "flutter_scaffold.commands.verify.console", mock
    ), patch("flutter_scaffold.cli.dispatcher.console", mock), patch(
        "flutter_scaffold.utils.icons.console", mock
    ), patch("flutter_scaffold.creators.project.console", mock), patch(
        "flutter_scaffold.patchers.project.console", mock
    ), patch("flutter_scaffold.wizards.create.console", mock), patch(
        "flutter_scaffold.wizards.patch.console", mock
    ):
        yield mock


@pytest.fixture
def mock_exists_always_false():
    """永远返回 False 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: False
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_always_true():
    """永远返回 True 的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: True
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_infinite(default: bool = False):
    """永不耗尽的 os.path.exists mock"""
    mock = MagicMock()
    mock.side_effect = lambda *args, **kwargs: default
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_for_path(target_path: str):
    """创建一个只对特定路径返回 True 的 os.path.exists mock

    Args:
    ----
        target_path: 应该返回 True 的目标路径

    """
    mock = MagicMock()
    mock.side_effect = lambda p, *args, **kwargs: p == target_path
    with patch("os.path.exists", mock):
        yield mock


@pytest.fixture
def mock_exists_for_paths(paths: dict[str, bool], default: bool = False):
    """创建一个为多个指定路径返回指定值的 os.path.exists mock

    Args:
    ----
        paths: 路径 -> 返回值 的映射
        default: 未指定路径时的默认值

    """
    mock = MagicMock()
    mock.side_effect = lambda p, *args, **kwargs: paths.get(p, default)
    with patch("os.path.exists", mock):
        yield mock


# ============================================================
# pytest 结果收集（写入临时 JSON，供统一汇总读取）
# hooks 结果由 scripts/run_hooks.py 注入，ci_guards 结果由 scripts/ci_guards.py 注入
# ============================================================

from tests.result_collector import write_results


def pytest_terminal_summary(terminalreporter, exitstatus, config):  # noqa: ARG001  # pluggy 钩子参数名必须与 hookspec 一致
    """Pytest 结束时把测试统计写入临时 JSON 文件（含规模 collected，防子集运行冒充全量）"""
    stats = terminalreporter.stats
    passed = len(stats.get("passed", []))
    failed = len(stats.get("failed", []))
    skipped = len(stats.get("skipped", []))
    errors = len(stats.get("error", []))
    write_results(
        "pytest",
        passed=passed,
        failed=failed + errors,
        skipped=skipped,
        collected=passed + failed + skipped + errors,
    )
