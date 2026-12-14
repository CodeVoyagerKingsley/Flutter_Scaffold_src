#!/usr/bin/env python3
"""CHANGELOG 自动生成脚本

从 git log 解析 Conventional Commits，生成符合 Keep a Changelog 格式的变更日志。

用法:
    python scripts/changelog_gen.py --unreleased   # 仅生成 [Unreleased] 部分
    python scripts/changelog_gen.py --full         # 生成完整 CHANGELOG
    python scripts/changelog_gen.py --since v1.1.0 # 从指定版本生成
"""

import re
import shutil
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

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional


_REPO_ROOT = Path(__file__).parent.parent


def _run_git(cmd_args: list[str]) -> subprocess.CompletedProcess:
    """在 bash 中运行 git 命令（解决 Windows/MSYS2 环境下的路径问题）"""
    # 使用单引号包裹整个命令防止 bash 解释特殊字符
    # 但需要处理参数中的单引号
    quoted_args = []
    for arg in cmd_args:
        if "'" in arg:
            # 包含单引号的参数，用双引号包裹并转义内部双引号
            quoted_args.append('"' + arg.replace('"', '\\"') + '"')
        else:
            quoted_args.append("'" + arg + "'")
    cmd_str = "git " + " ".join(quoted_args)
    cmd = ["bash", "-c", cmd_str]
    return subprocess.run(
        cmd,
        capture_output=True,
        encoding="utf-8",
        errors="ignore",
        cwd=_REPO_ROOT,
        check=False,
    )


class CommitType(Enum):
    FEAT = "feat"
    FIX = "fix"
    DOCS = "docs"
    CHORE = "chore"
    REFACTOR = "refactor"
    PERF = "perf"
    TEST = "test"
    STYLE = "style"
    CI = "ci"
    BUILD = "build"
    REVERT = "revert"


# Conventional Commit 类型 -> Keep a Changelog 分类映射
TYPE_TO_CATEGORY = {
    CommitType.FEAT: "Added",
    CommitType.FIX: "Fixed",
    CommitType.DOCS: "Changed",
    CommitType.CHORE: "Changed",
    CommitType.REFACTOR: "Changed",
    CommitType.PERF: "Changed",
    CommitType.TEST: None,  # 不显示
    CommitType.STYLE: None,  # 不显示
    CommitType.CI: None,  # 不显示
    CommitType.BUILD: None,  # 不显示
    CommitType.REVERT: "Fixed",
}


@dataclass
class Commit:
    hash: str
    type: Optional[CommitType]
    scope: Optional[str]
    description: str
    body: str
    footer: str
    date: str
    raw_message: str


def parse_commit_message(message: str) -> Optional[Commit]:
    """解析 Conventional Commit 消息"""
    # 格式: <type>(<scope>): <description>
    # 例如: feat(cli): add --dry-run flag
    pattern = r"^(?P<type>feat|fix|docs|chore|refactor|perf|test|style|ci|build|revert)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?: (?P<description>.+)$"

    lines = message.strip().split("\n")
    if not lines:
        return None

    first_line = lines[0].strip()
    match = re.match(pattern, first_line)
    if not match:
        return None

    commit_type = CommitType(match.group("type"))
    scope = match.group("scope")
    description = match.group("description").strip()
    breaking = bool(match.group("breaking"))

    # 合并 body 和 footer
    body_lines = []
    footer_lines = []
    in_footer = False
    for line in lines[1:]:
        stripped = line.strip()
        if not in_footer and re.match(r"^[A-Za-z-]+:", stripped):
            in_footer = True
        if in_footer:
            footer_lines.append(line)
        else:
            body_lines.append(line)

    body = "\n".join(body_lines).strip()
    footer = "\n".join(footer_lines).strip()

    return Commit(
        hash="",
        type=commit_type,
        scope=scope,
        description=description,
        body=body,
        footer=footer,
        date="",
        raw_message=message,
    )


def get_git_log(since: Optional[str] = None, until: Optional[str] = None) -> List[Commit]:
    """获取 git log 并解析为 Commit 对象列表"""
    cmd_args = [
        "log",
        "--pretty=format:%H|%ad|%s|%b",
        "--date=short",
        "--no-merges",
    ]
    if since:
        cmd_args.append(f"{since}..HEAD")
    if until:
        cmd_args[-1] = f"{since}..{until}" if since else f"HEAD..{until}"

    result = _run_git(cmd_args)
    if result.returncode != 0:
        raise RuntimeError(f"git log 失败: {result.stderr}")  # noqa: TRY003

    stdout = result.stdout or ""
    commits = []
    for line in stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|", 3)
        if len(parts) < 3:  # noqa: PLR2004
            continue
        hash_, date, subject, body = (
            parts[0],
            parts[1],
            parts[2],
            parts[3] if len(parts) > 3 else "",  # noqa: PLR2004
        )
        message = subject + ("\n" + body if body else "")
        commit = parse_commit_message(message)
        if commit:
            commit.hash = hash_
            commit.date = date
            commits.append(commit)

    return commits


def get_version_tags() -> List[tuple]:
    """获取版本标签及其日期"""
    result = _run_git(["tag", "-l", "v*", "--sort=-v:refname"])
    if result.returncode != 0:
        return []

    stdout = result.stdout or ""
    tags = []
    for tag in stdout.strip().split("\n"):
        if not tag:
            continue
        # 获取标签日期
        date_result = _run_git(["log", "-1", "--format=%ad", "--date=short", tag])
        date = (date_result.stdout or "").strip() if date_result.returncode == 0 else ""
        tags.append((tag, date))
    return tags


def categorize_commits(commits: List[Commit]) -> dict:
    """将提交按分类分组"""
    categories = {
        "Added": [],
        "Changed": [],
        "Fixed": [],
        "Removed": [],
        "Deprecated": [],
        "Security": [],
    }

    for commit in commits:
        if commit.type is None:
            continue
        category = TYPE_TO_CATEGORY.get(commit.type)
        if category:
            categories[category].append(commit)

    # 移除空分类
    return {k: v for k, v in categories.items() if v}


def format_commit(commit: Commit) -> str:
    """格式化单个提交为 CHANGELOG 条目"""
    scope = f"({commit.scope})" if commit.scope else ""
    type_prefix = f"{commit.type.value}: " if commit.type else ""
    desc = f"{type_prefix}{commit.description}"
    if commit.body:
        desc += f" - {commit.body.split(chr(10))[0]}"  # 只取第一行 body
    return f"- {desc}"


def generate_unreleased(commits: List[Commit]) -> str:
    """生成 [Unreleased] 部分"""
    categorized = categorize_commits(commits)
    if not any(categorized.values()):
        return "## [Unreleased]\n\n无变更\n"

    lines = ["## [Unreleased]", ""]
    for category in ["Added", "Changed", "Fixed", "Removed", "Deprecated", "Security"]:
        items = categorized.get(category, [])
        if items:
            lines.append(f"### {category}")
            for commit in items:
                lines.append(format_commit(commit))  # noqa: PERF401
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def generate_version_section(tag: str, date: str, commits: List[Commit]) -> str:
    """生成版本发布部分"""
    # 移除 v 前缀以符合语义化版本格式
    version = tag[1:] if tag.startswith("v") else tag
    categorized = categorize_commits(commits)
    if not any(categorized.values()):
        return f"## [{version}] - {date}\n\n无变更\n"

    lines = [f"## [{version}] - {date}", ""]
    for category in ["Added", "Changed", "Fixed", "Removed", "Deprecated", "Security"]:
        items = categorized.get(category, [])
        if items:
            lines.append(f"### {category}")
            for commit in items:
                lines.append(format_commit(commit))  # noqa: PERF401
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def generate_full_changelog() -> str:
    """生成完整 CHANGELOG"""
    lines = [
        "# 变更日志",
        "",
        "本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 格式，",
        "并遵循 [语义化版本](https://semver.org/lang/zh-CN/) 规范。",
        "",
        "---",
        "",
    ]

    # 获取所有提交
    all_commits = get_git_log()

    # 获取版本标签
    tags = get_version_tags()

    # [Unreleased] 部分：最新标签之后的提交
    if tags:
        latest_tag = tags[0][0]
        unreleased_commits = get_git_log(since=latest_tag)
    else:
        unreleased_commits = all_commits

    lines.append(generate_unreleased(unreleased_commits))
    lines.append("---")
    lines.append("")

    # 历史版本
    for i, (tag, date) in enumerate(tags):
        if i == 0:
            # 最新版本：从该标签到上一个标签（或 HEAD）
            since = tags[i + 1][0] if i + 1 < len(tags) else None
        else:
            since = tags[i + 1][0] if i + 1 < len(tags) else None

        version_commits = get_git_log(since=since, until=tag)
        lines.append(generate_version_section(tag, date, version_commits))
        lines.append("---")
        lines.append("")

    # 版本对比链接
    lines.append("## 版本对比链接")
    lines.append("")
    for tag, _ in tags:
        prev_tag = (
            tags[tags.index((tag, _)) + 1][0] if tags.index((tag, _)) + 1 < len(tags) else None
        )
        if prev_tag:
            lines.append(
                f"[{tag}]: https://github.com/Kingsley/Flutter_Scaffold/compare/{prev_tag}...{tag}"
            )
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main():
    import argparse

    parser = argparse.ArgumentParser(description="CHANGELOG 自动生成")
    parser.add_argument("--unreleased", action="store_true", help="仅生成 [Unreleased] 部分")
    parser.add_argument("--full", action="store_true", help="生成完整 CHANGELOG")
    parser.add_argument("--since", help="从指定版本/标签生成")
    parser.add_argument("--output", "-o", help="输出文件路径")

    args = parser.parse_args()

    if args.unreleased:
        if args.since:
            commits = get_git_log(since=args.since)
        else:
            tags = get_version_tags()
            commits = get_git_log(since=tags[0][0]) if tags else get_git_log()
        output = generate_unreleased(commits)
    elif args.full:
        output = generate_full_changelog()
    elif args.since:
        commits = get_git_log(since=args.since)
        output = generate_unreleased(commits)
    else:
        parser.print_help()
        return 1

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        safe_print(f"已写入 {args.output}")
    else:
        safe_print(output)

    return 0


def safe_print(text: str):
    """安全打印，处理 Windows GBK 编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Windows 控制台默认 GBK，尝试编码后输出
        encoded = text.encode("gbk", errors="replace")
        sys.stdout.buffer.write(encoded + b"\n")


if __name__ == "__main__":
    sys.exit(main())
