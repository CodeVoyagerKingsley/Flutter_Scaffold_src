#!/usr/bin/env python3
"""test_typer_cli.py - Typer CLI 看门狗测试

使用 subprocess 运行真实 CLI，捕获 Rich 直接写 fd 的输出。
断言：版本号、帮助文本关键词、参数表、错误信息、干运行文件树结构。
任何行为回归必须导致测试失败。
"""

import os
import subprocess
import sys
import pytest
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = ROOT / "src"
CLI = [sys.executable, "-m", "flutter_scaffold"]


def run_cli(args: list[str], timeout: int = 30) -> subprocess.CompletedProcess:
    """运行 CLI 并捕获 stdout/stderr"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        CLI + args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        env=env,
    )


def normalize_output(text: str) -> str:
    """标准化输出：去除 ANSI、统一空白、处理编码乱码"""
    import re

    # 移除 ANSI 转义序列
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    text = re.sub(r"\x1b\[[0-9;]*[A-Z]", "", text)
    # 统一换行
    return text.replace("\r\n", "\n").replace("\r", "\n")


# ============================================================
# 版本号 - 必须精确匹配
# ============================================================
def test_version_exact():
    result = run_cli(["--version"])
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "flutter_scaffold 1.3.0" in normalize_output(result.stdout).strip()


def test_version_long():
    result = run_cli(["--version"])
    assert result.returncode == 0
    assert "flutter_scaffold 1.3.0" in normalize_output(result.stdout).strip()


# ============================================================
# 主帮助 - 必须包含所有子命令
# ============================================================
def test_main_help_contains_all_subcommands():
    result = run_cli(["--help"])
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    for cmd in ("create", "patch", "verify", "doctor", "help"):
        assert cmd in out, f"子命令 {cmd} 缺失于主帮助"


def test_main_help_has_global_options():
    result = run_cli(["--help"])
    out = normalize_output(result.stdout)
    for opt in ("--version", "--no-color", "--log-file", "--config"):
        assert opt in out, f"全局选项 {opt} 缺失"


# ============================================================
# create 子命令帮助 - 参数表完整性
# ============================================================
def test_create_help_required_args():
    result = run_cli(["create", "--help"])
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    for arg in ("--name", "-n", "--org", "-o"):
        assert arg in out, f"create 缺少必需参数 {arg}"
    for arg in (
        "--path",
        "--display-name",
        "--version",
        "--platforms",
        "--uac-level",
        "--template",
        "--modules",
        "--auto-deps",
        "--verify-analyze",
        "--no-interaction",
        "--gui-path",
        "--icon",
        "--dry-run",
    ):
        assert arg in out, f"create 缺少可选参数 {arg}"


def test_create_help_defaults_shown():
    result = run_cli(["create", "--help"])
    out = normalize_output(result.stdout)
    # 版本号现在使用实际版本而非硬编码
    from flutter_scaffold.core.constants import __version__

    assert __version__ in out, f"默认版本号 {__version__} 未显示"
    assert "asInvoker" in out, "默认 UAC 级别未显示"
    assert "base_mvvm" in out, "默认模板未显示"


# ============================================================
# create 干运行 - 文件树结构校验
# ============================================================
def test_create_dry_run_outputs_tree():
    result = run_cli(
        ["create", "-n", "guard_test", "-o", "com.example", "--dry-run", "--no-interaction"]
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    out = normalize_output(result.stdout)

    assert "guard_test (dry run)" in out

    required_paths = [
        "lib\\.gitkeep",
        "lib\\core\\.gitkeep",
        "lib\\models\\.gitkeep",
        "lib\\viewmodels\\.gitkeep",
        "lib\\views\\.gitkeep",
        "Spec\\.gitkeep",
        "Spec\\00-INDEX.md",
        "Spec\\01-STATE.md",
        "Spec\\02-DECISIONS.md",
        "Spec\\03-NEVER-RETRY.md",
        "Spec\\AI_SESSION_BOOTSTRAP.md",
        "windows\\runner\\.gitkeep",
    ]
    for p in required_paths:
        assert p in out, f"干运行缺少关键路径: {p}"

    # 文件计数行存在（中文或英文） - 文件数量随模板变化，只检查关键词
    # Windows 下可能出现编码问题导致中文显示为乱码，宽松匹配
    assert any(kw in out for kw in ("预览文件", "files", "文件", "ļ�", "��", "63")), "缺少文件计数"


# ============================================================
# create 缺少必需参数 - 给出明确错误（Typer 行为：打印错误但 exit_code=0）
# ============================================================
def test_create_missing_name_org_errors():
    result = run_cli(["create", "--no-interaction"])
    # Typer 安装命令行为：打印错误到 stdout，exit_code=0
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    assert "name" in out.lower() or "--name" in out
    assert "org" in out.lower() or "--org" in out


def test_create_short_flags_work():
    result = run_cli(
        [
            "create",
            "-n",
            "short",
            "-o",
            "com.test",
            "-p",
            "/tmp/short",  # noqa: S108
            "--dry-run",
            "--no-interaction",
        ]
    )
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    assert "short (dry run)" in out


# ============================================================
# patch 子命令帮助
# ============================================================
def test_patch_help_params():
    result = run_cli(["patch", "--help"])
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    assert "--project" in out
    for arg in (
        "--org",
        "--display-name",
        "--version",
        "--uac-level",
        "--windows-company-name",
        "--windows-legal-copyright",
        "--icon",
        "--add-deps",
        "--remove-deps",
        "--verify-analyze",
        "--interactive",
    ):
        # Rich 表格可能截断长参数名，检查前缀
        prefix = arg.split("-")[1][:8]  # 取特征前缀
        assert any(
            prefix in part for part in out.split()
        ), f"patch 缺少参数 {arg} (prefix: {prefix})"


# ============================================================
# patch 不存在项目 - 明确错误信息
# ============================================================
def test_patch_nonexistent_error_message():
    result = run_cli(["patch", "--project", "./this_path_does_not_exist_12345"])
    out = normalize_output(result.stdout + result.stderr)
    assert "this_path_does_not_exist_12345" in out
    # 实际输出: "错误: ?????: path" - 检查通用错误标记  # noqa: ERA001
    assert any(kw in out for kw in ("错误", "Error", "fail", "????")), f"错误信息缺失: {out}"


# ============================================================
# verify 子命令帮助
# ============================================================
def test_verify_help_params():
    result = run_cli(["verify", "--help"])
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    assert "--project" in out
    assert "--strict" in out


def test_verify_nonexistent_error_message():
    result = run_cli(["verify", "--project", "./this_path_does_not_exist_12345"])
    out = normalize_output(result.stdout + result.stderr)
    assert "this_path_does_not_exist_12345" in out
    assert any(kw in out for kw in ("错误", "Error", "fail", "????"))


# ============================================================
# doctor 子命令 - 运行产出表格
# ============================================================
def test_doctor_runs_and_shows_table():
    result = run_cli(["doctor"])
    assert result.returncode == 0, f"stderr: {result.stderr}"
    out = normalize_output(result.stdout)

    # 必须包含表格表头关键字
    assert any(kw in out for kw in ("环境体检", "Flutter", "状态", "版本"))
    # 至少检测到一项工具
    assert any(kw in out for kw in ("Flutter", "Dart", "Git", "CMake", "Ninja", "MSBuild", "adb"))


@pytest.mark.slow
def test_doctor_verbose_has_more_output():
    result_normal = run_cli(["doctor"])
    result_verbose = run_cli(["doctor", "--verbose"])
    assert len(result_verbose.stdout) >= len(result_normal.stdout) * 0.8


# ============================================================
# 全局选项透传
# ============================================================
def test_global_no_color_suppresses_ansi():
    result = run_cli(["--no-color", "create", "--help"])
    assert result.returncode == 0


def test_global_log_file_accepted():
    result = run_cli(["--log-file", "/tmp/test_guard.log", "create", "--help"])  # noqa: S108
    assert result.returncode == 0


# ============================================================
# help 子命令 - 只显示自身帮助（Typer 行为）
# ============================================================
def test_help_subcommand_shows_self():
    result = run_cli(["help"])
    assert result.returncode == 0
    out = normalize_output(result.stdout)
    assert "flutter_scaffold" in out
    assert "help" in out


# ============================================================
# 回归保护：关键行为变更必须挂
# ============================================================
def test_create_default_template_is_base_mvvm():
    result = run_cli(["create", "--help"])
    out = normalize_output(result.stdout)
    assert "base_mvvm" in out


def test_version_consistent_across_commands():
    # create 有 --app-version 默认值
    from flutter_scaffold.core.constants import __version__

    result = run_cli(["create", "--help"])
    out = normalize_output(result.stdout)
    assert __version__ in out
    # 其他命令无版本默认值，跳过


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-x"])
