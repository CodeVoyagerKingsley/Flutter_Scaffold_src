"""ResultCollector — 跨进程检查结果收集（临时 JSON 文件交换）

pytest、pre-commit hooks、CI guards 是三个独立进程，内存单例无法共享状态。
所以用临时目录下的 JSON 文件作为交换介质：

- conftest.py (pytest 进程):   write_results("pytest", ...) + write_results("hooks", ...)
- scripts/ci_guards.py (CI):   write_results("ci_guards", ...)
- 最后任一入口调用 print_summary()，读取全部 JSON，聚合并打印统一汇总行。

跨平台：路径基于 tempfile.gettempdir()，读写统一 encoding="utf-8"。
"""

import json
import sys
import tempfile
import time
from pathlib import Path

# 稳定的结果目录：同一台机器上跨进程可见（不用 TemporaryDirectory，它退出即删）
RESULTS_DIR = Path(tempfile.gettempdir()) / "flutter_scaffold_ci_results"

# 本进程会话起点：import 时刻。汇总时早于它的结果视为陈旧数据，不冒充本次结果
SESSION_START = time.time()

# 汇总显示顺序与标签
_SECTIONS = (
    ("pytest", ""),
    ("hooks", "hooks "),
    ("ci_guards", "ci_guards "),
)


def _results_path(section: str) -> Path:
    return RESULTS_DIR / f"{section}_results.json"


def _details_path(section: str) -> Path:
    return RESULTS_DIR / f"{section}_details.json"


def write_results(  # noqa: PLR0913  # 参数即各段语义字段，拆成配置对象反而降低可读性（ADR-022 记录式豁免）
    section: str,
    passed: int = 0,
    failed: int = 0,
    skipped: int = 0,
    details: list[str] | None = None,
    collected: int | None = None,
) -> None:
    """把某类检查结果写入临时 JSON 文件；details 为可选明细行；collected 为可选运行规模"""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "passed": int(passed),
        "failed": int(failed),
        "skipped": int(skipped),
        "ts": time.time(),
    }
    if collected is not None:
        payload["collected"] = int(collected)
    _results_path(section).write_text(json.dumps(payload), encoding="utf-8")
    if details is not None:
        _details_path(section).write_text(json.dumps(details, ensure_ascii=False), encoding="utf-8")


def read_results(section: str) -> dict:
    """读取某类检查结果，文件缺失或损坏时返回全 0"""
    try:
        data = json.loads(_results_path(section).read_text(encoding="utf-8"))
        return {
            "passed": int(data.get("passed", 0)),
            "failed": int(data.get("failed", 0)),
            "skipped": int(data.get("skipped", 0)),
            "ts": float(data.get("ts", 0)),
            "collected": int(data["collected"]) if "collected" in data else None,
        }
    except Exception:
        return {"passed": 0, "failed": 0, "skipped": 0, "ts": 0, "collected": None}


def read_details(section: str) -> list[str]:
    """读取某类检查的明细行，文件缺失或损坏时返回空列表"""
    try:
        data = json.loads(_details_path(section).read_text(encoding="utf-8"))
        return [str(line) for line in data]
    except Exception:
        return []


def summarize() -> tuple[str, int]:
    """读取所有结果文件，聚合为统一汇总行；返回 (汇总行, 总失败数)

    诚实原则：
    - 结果文件不存在 -> 显示 "X not run"，不伪装成通过
    - 结果时间戳早于本进程会话起点 -> 视为陈旧数据，同样显示 "X not run"，
      绝不让上一轮的结果冒充本轮结果（历史教训：NEVER-042 系列）
    - 计数为 0 也如实显示 "0 X passed"
    """
    parts: list[str] = []
    total_failed = 0
    for section, label in _SECTIONS:
        name = (label or section).strip()
        d = read_results(section)
        stale = d["ts"] < SESSION_START
        if not _results_path(section).exists() or stale:
            parts.append(f"{name}: not collected")
            continue
        scale = f" (of {d['collected']})" if d.get("collected") else ""
        parts.append(f"{d['passed']} {label}passed{scale}")
        if d["failed"]:
            parts.append(f"{d['failed']} {label}failed")
        if d["skipped"]:
            parts.append(f"{d['skipped']} {label}skipped")
        total_failed += d["failed"]
    return ", ".join(parts), total_failed


def print_summary(stream=sys.stdout) -> int:
    """打印统一汇总，返回总失败数（供调用方决定退出码）

    默认写 stdout：与钩子自身的日志同缓冲区，保证汇总出现在输出末尾
    （此前写 stderr 因无缓冲在被捕获时交错到中间）。
    """
    line, total_failed = summarize()
    out = stream if stream is not None else sys.stdout
    out.write(f"\n{'=' * 60}\nUNIFIED SUMMARY\n{line}\n")
    for section, _label in _SECTIONS:
        d = read_results(section)
        # 明细与计数同源同保鲜：陈旧 section 的明细一并跳过
        if not _results_path(section).exists() or d["ts"] < SESSION_START:
            continue
        for line_ in read_details(section):
            out.write(line_ + "\n")

    # 结论三态：OK 仅当所有段都已采集且零失败；有段未采集一律 PARTIAL，
    # 绝不让"不完整"伪装成"全部通过"（not collected 的段可能存在未计入的失败）
    not_collected = []
    for section, label in _SECTIONS:
        d = read_results(section)
        if not _results_path(section).exists() or d["ts"] < SESSION_START:
            not_collected.append((label or section).strip())
    if total_failed > 0:
        out.write(f"FAILED - {total_failed} failed item(s)\n")
    elif not_collected:
        out.write(
            f"PARTIAL - not collected: {', '.join(not_collected)}（其状态见对应来源，如上方 pre-commit 钩子表）\n"
        )
    else:
        out.write("OK - all passed\n")
    out.write("=" * 60 + "\n")
    return total_failed
