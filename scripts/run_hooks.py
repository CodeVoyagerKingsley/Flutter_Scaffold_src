#!/usr/bin/env python3
"""本地门禁编排器：提交前检查 -> 本地验证 -> 自动修复 -> 清晰提示

分层设计（CI 只做最终确认，不是第一次发现问题的地方）：
  L0 前置检查：必要文件存在、语法可编译 —— 缺失即刻给提示，不进钩子
  L1 钩子全量：pre-commit run --all-files
  L2 自动修复：格式/行尾/生成物过期 —— 兜底修复 + 只重跑失败钩子一次
  L3 人工指引：不可自愈的失败 —— 指明看什么、跑什么、改哪里
  L4 完整性：untracked 新文件提醒（CI 上不存在，必挂）

退出码：任何未治愈的失败 -> 1
"""

import subprocess
import sys
from pathlib import Path

# Windows: 进程级强制 UTF-8 控制台代码页，子进程自动继承
if sys.platform == "win32":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # 输出代码页
        kernel32.SetConsoleCP(65001)  # 输入代码页
    except Exception:  # noqa: S110
        pass  # 失败不影响主流程

# 强制当前进程 stdout/stderr 用 UTF-8（修复被 pre-commit/管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass


ROOT = Path(__file__).parent.parent

sys.path.insert(0, str(ROOT))
from tests.result_collector import print_summary, write_results

# 必要文件：缺失则仓库状态根本不完整，提前拦截
REQUIRED_FILES = [
    "version.txt",
    "pyproject.toml",
    "spec/docs/api_index.json",
    "tests/conftest.py",
    "tests/result_collector.py",
]

# 钩子目录：输出解析得到的是「名称」（可能带中文后缀），复检重跑需要「ID」。
# 顺序敏感：ruff-format 必须排在 ruff 之前，避免前缀误匹配。
HOOK_CATALOG = [
    # (名称前缀, hook_id, 类别)  类别: autofix=改文件后首轮必Failed / artifact=产物再生成 / none
    ("trim trailing whitespace", "trailing-whitespace", "autofix"),
    ("fix end of files", "end-of-file-fixer", "autofix"),
    ("mixed line ending", "mixed-line-ending", "autofix"),
    ("ruff-format", "ruff-format", "autofix"),
    ("ruff", "ruff", "autofix"),
    ("gen_api_docs", "gen-api-docs", "artifact"),
    ("sync_version", "sync-version", "none"),
    ("ci_guards", "ci-guards", "none"),
]


def classify_hook(name: str) -> tuple[str | None, str]:
    """按名称前缀分类钩子，返回 (hook_id, 类别)；未知钩子返回 (None, 'unknown')"""
    for prefix, hook_id, category in HOOK_CATALOG:
        if name == prefix or name.startswith(prefix):
            return hook_id, category
    return None, "unknown"


# L3 人工指引：不可自愈失败 -> 指明下一步
GUIDANCE = {
    "ci_guards": (
        "ci_guards 失败 = pytest 或守门检查真实失败（非格式问题）。\n"
        "    查看: python scripts/ci_guards.py --skip-tests   (快速定位哪项守门挂了)\n"
        "    查看: python -m pytest tests/ -x -q              (定位第一个失败测试)\n"
        "    禁止: --no-verify / --skip-tests 绕过 (NEVER-041)"
    ),
    "check yaml": "YAML 语法错误，查看上述文件行号修复",
    "check toml": "TOML 语法错误，查看上述文件行号修复",
    "check json": "JSON 语法错误，查看上述文件行号修复",
    "check for merge conflicts": "存在未解决的合并冲突标记，搜索 <<<<<<< 处理",
}


def preflight() -> bool:
    """L0 前置检查：必要文件 + 语法。返回 False 表示不进钩子直接失败"""
    ok = True
    for f in REQUIRED_FILES:
        if not (ROOT / f).is_file():
            print(f"[L0-FAIL] 必要文件缺失: {f}")
            ok = False
    for f in sorted((ROOT / "scripts").glob("*.py")) + sorted((ROOT / "tests").glob("*.py")):
        r = subprocess.run(
            [sys.executable, "-m", "py_compile", str(f)],
            capture_output=True,
            check=False,
        )
        if r.returncode != 0:
            print(f"[L0-FAIL] 语法错误: {f}")
            ok = False
    return ok


def _run_pre_commit(hooks: list[str] | None = None) -> tuple[dict[str, str], int]:
    """运行 pre-commit，返回 ({hook名: 状态}, 退出码)

    注意：pre-commit CLI 一次只接受一个 hook-id 位置参数，
    多钩子复检必须逐个调用（NEVER-045 的教训）。
    """
    if not hooks:
        cmd_runs: list[list[str]] = [["pre-commit", "run", "--all-files"]]
    else:
        cmd_runs = [["pre-commit", "run", h, "--all-files"] for h in hooks]

    hook_results: dict[str, str] = {}
    returncode = 0
    for cmd in cmd_runs:
        result = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=900,
            check=False,
        )
        returncode = max(returncode, result.returncode)
        output = (result.stdout or "") + (result.stderr or "")

        # 状态行格式：钩子名 + 点线 + 状态词；状态词紧跟点线（无空格），必须 endswith（NEVER-042）
        for raw_line in output.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                continue
            for status in ("Passed", "Failed", "Skipped"):
                if stripped.endswith(status):
                    hook_name = stripped[: -len(status)].rstrip(". ").strip()
                    if hook_name:
                        hook_results[hook_name] = status
                    break
    return hook_results, returncode


def _remind_untracked() -> None:
    """L4 完整性：untracked 新源码/测试文件在 CI 上不存在，必挂——提前提醒"""
    out = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    ).stdout
    untracked = [
        line[3:].strip()
        for line in out.splitlines()
        if line.startswith("??") and line[3:].strip().endswith(".py")
    ]
    if untracked:
        print("[L4-提醒] 以下新文件尚未 git add，远端 CI 将不存在这些文件（必挂）:")
        for f in untracked:
            print(f"  ?? {f}")


def _guidance(failed_hooks: list[str]) -> None:
    """L3 人工指引：不可自愈的失败，给出清晰的下一步（按名称前缀匹配指引）"""
    if not failed_hooks:
        return
    print("\n[L3-指引] 以下失败无法自动修复，需要人工处理:")
    for h in failed_hooks:
        tip = None
        for prefix, text in GUIDANCE.items():
            if h == prefix or h.startswith(prefix):
                tip = text
                break
        print(f"  - {h}:\n    {tip or '查看 pre-commit 输出中的文件与行号'}")
    print("  参考: Spec/03-NEVER-RETRY.md（禁忌清单）与 Spec/log/ 最新流水账")


def main() -> int:
    # L0 前置
    if not preflight():
        return 1

    # L1 钩子全量
    hook_results, _ = _run_pre_commit()

    # L2a 自动修复：格式/行尾失败 -> fix_crlf 兜底 -> 按钩子 ID 逐个复检一次
    failed_auto = sorted(
        h for h, s in hook_results.items() if s == "Failed" and classify_hook(h)[1] == "autofix"
    )
    if failed_auto:
        print(f"[L2-自愈] {', '.join(failed_auto)} 修改了文件，兜底纠正后复检...")
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "fix_crlf.py")],
            cwd=ROOT,
            check=False,
        )
        rerun_ids = [classify_hook(h)[0] for h in failed_auto]
        rerun, _ = _run_pre_commit(hooks=[i for i in rerun_ids if i])
        hook_results.update(rerun)

    # L2b 产物再生成：gen_api_docs 过期 -> 重新生成 + git add + 按 ID 复检一次
    failed_artifact = sorted(
        h for h, s in hook_results.items() if s == "Failed" and classify_hook(h)[1] == "artifact"
    )
    if failed_artifact:
        print(f"[L2-自愈] {', '.join(failed_artifact)} 产物过期，重新生成后复检...")
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "gen_api_docs.py")],
            cwd=ROOT,
            check=False,
        )
        subprocess.run(["git", "add", "spec/docs/api_index.json"], cwd=ROOT, check=False)
        rerun_ids = [classify_hook(h)[0] for h in failed_artifact]
        rerun, _ = _run_pre_commit(hooks=[i for i in rerun_ids if i])
        hook_results.update(rerun)

    # L2c 终检兜底：管线运行期间外部进程（如 IDE 自动保存）可能写入 CRLF，
    # mixed-line-ending 钩子在早段已跑完、管不到这里——收尾强制再归一一次
    final_fix = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "fix_crlf.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    )
    if final_fix.stdout and "0 file(s) fixed" not in final_fix.stdout:
        print("[L2-终检] 运行期间检测到外部 CRLF 写入，已自动归一:")
        print(final_fix.stdout.rstrip())
        rerun, _ = _run_pre_commit(hooks=["mixed-line-ending"])
        hook_results.update(rerun)

    # 注入 hooks 结果（治愈后的最终态）
    passed = sum(1 for s in hook_results.values() if s == "Passed")
    failed = sum(1 for s in hook_results.values() if s == "Failed")
    skipped = sum(1 for s in hook_results.values() if s == "Skipped")
    write_results(
        "hooks",
        passed=passed,
        failed=failed,
        skipped=skipped,
        details=[f"  {s:<7} {n}" for n, s in hook_results.items()],
    )

    # L4 完整性提醒
    _remind_untracked()

    # L3 人工指引（不可自愈的失败）
    still_failed = sorted(h for h, s in hook_results.items() if s == "Failed")
    _guidance(still_failed)

    # 统一汇总（pytest/hooks/ci_guards 三段，读取本会话内的新鲜 JSON）
    total_failed = print_summary()
    return 1 if (failed > 0 or total_failed > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
