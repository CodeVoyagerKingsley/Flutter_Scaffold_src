#!/usr/bin/env python3
"""plan_lint_v2.py -- 外部机械门禁（交叉验证用，不替代人工语义审查）。

相比 v1 新增的缝：
  C2  内容指纹查重：编号不同但正文(标题+风险+处置+来源)完全相同的条目
  C6  编号断号：编号必须连续，删除条目会留断号
  C7  小节号与所属章一致性：### x.y 的 x 必须等于所在 ## 第x章
  C8  悬空锚点：正文引用的 报告§X.Y 必须在主文档里有对应 ### X.Y 小节
  C4  处置栏值域：接受/缓解/规避 三选一

用法:
  py plan_lint_v2.py *.md
  py plan_lint_v2.py 03-RISKS-REVIEW.md --master 01-REVIEW-2026-11.md
      (不传 --master 时自动取含 '第..章' 的输入文件作为主文档做锚点核验)
退出码: 有 FAIL 返回 1，否则 0。
"""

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

# 强制当前进程 stdout/stderr 用 UTF-8（修复被 pre-commit/管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass

import re
import argparse
import collections
import os


def read(p):
    with open(p, encoding="utf-8") as f:  # noqa: PTH123
        return f.read()


# 通用编号前缀正则
PREFIX_PATTERNS = {
    "R": r"R-\d+",
    "ADR": r"ADR-\d+",
    "NEVER": r"NEVER-\d+",
    "BS": r"BS-\d+",
}


def rid_blocks(text, prefix="R-"):
    # 返回 [(编号, 标题, 正文)]，按 '## 编号 标题' 切块
    pattern = r"\n## (" + prefix + r"\d+)"
    parts = re.split(pattern, text)
    out = []
    for i in range(1, len(parts), 2):
        out.append((parts[i], parts[i + 1]))  # noqa: PERF401
    return out


def split_blocks(text, prefix):
    """通用块分割：支持 ADR、NEVER、BS 等任意前缀"""
    pattern = r"\n## (" + prefix + r"\d+)"
    parts = re.split(pattern, text)
    out = []
    for i in range(1, len(parts), 2):
        out.append((parts[i], parts[i + 1]))  # noqa: PERF401
    return out


def lint_risks(path):
    fails, warns = [], []
    text = read(path)
    blocks = rid_blocks(text, "R-")
    ids = [b[0] for b in blocks]
    # C1 重复编号
    c = collections.Counter(ids)
    for k, v in c.items():
        if v > 1:
            fails.append("C1 %s 重复定义 %d 次" % (k, v))
    # C6 断号
    nums = sorted(int(x.split("-")[1]) for x in set(ids))
    if nums:
        miss = [n for n in range(nums[0], nums[-1] + 1) if n not in nums]
        if miss:
            fails.append("C6 编号断号: {}".format(", ".join("R-%03d" % n for n in miss)))

    # C2 内容指纹
    def sig(body):
        def g(k):
            m = re.search(r"\*\*" + k + r"\*\*：(.*)", body)
            return re.sub(r"\s+", "", m.group(1)) if m else ""

        title = body.splitlines()[0].strip() if body else ""
        return (title, g("风险"), g("处置"), g("来源"))

    seen = collections.defaultdict(list)
    for rid, body in blocks:
        seen[sig(body)].append(rid)
    for key, rids in seen.items():
        if len(rids) > 1:
            fails.append(
                "C2 内容重复(编号不同正文相同): {} [{}]".format("=".join(rids), key[0][:20])
            )
    # C4 处置值域
    for rid, body in blocks:
        m = re.search(r"\*\*处置\*\*：(.*)", body)
        if m:
            head = re.split(r"[（(]", m.group(1))[0].strip()
            if head not in ("接受", "缓解", "规避"):
                fails.append(f"C4 {rid} 处置值非法: {head!r}")
    return fails, warns


def lint_master(path):
    fails = []
    text = read(path)
    # 章断号：支持 中文数字章节、BS-XXX、ADR-XXX 等格式
    # 先尝试匹配 "## 第N章"
    chaps = [int(c) for c in re.findall(r"^## 第(\d+)章", text, re.M)]
    # 尝试匹配 "## BS-XXX" 格式
    bs_chaps = [int(c) for c in re.findall(r"^## BS-(\d+)", text, re.M)]
    # 尝试匹配 "## ADR-XXX" 格式
    adr_chaps = [int(c) for c in re.findall(r"^## ADR-(\d+)", text, re.M)]

    all_chaps = chaps + bs_chaps + adr_chaps
    if all_chaps:
        miss = [n for n in range(min(all_chaps), max(all_chaps) + 1) if n not in all_chaps]
        if miss:
            fails.append(f"C1 章节断号: {miss}")

    # C7 小节号 vs 所属章 - 支持多种章节格式
    cur = None
    cur_prefix = None
    for line in text.splitlines():
        # 匹配 "## 第N章"
        m = re.match(r"^## 第(\d+)章", line)
        if m:
            cur = int(m.group(1))
            cur_prefix = "第"
            continue
        # 匹配 "## BS-XXX"
        m = re.match(r"^## BS-(\d+)", line)
        if m:
            cur = int(m.group(1))
            cur_prefix = "BS"
            continue
        # 匹配 "## ADR-XXX"
        m = re.match(r"^## ADR-(\d+)", line)
        if m:
            cur = int(m.group(1))
            cur_prefix = "ADR"
            continue
        # 匹配小节 "### N.M"
        m = re.match(r"^### (\d+)\.(\d+)", line)
        if m and cur is not None and int(m.group(1)) != cur:
            fails.append(
                "C7 小节 %s.x 位于 %s%d 章 (前缀与章号不符): %s"
                % (m.group(1), cur_prefix, cur, line.strip())
            )
    # NEVER 声明数 vs 实际
    for claim in set(re.findall(r"NEVER-RETRY[^。\n]*?(\d+)\s*条", text)):
        listed = sorted({int(x) for x in re.findall(r"NEVER-(\d+)", text)})
        if int(claim) != len(listed):
            fails.append(
                "C9 NEVER 声明 %s 条, 实际列出 %d 条 (NEVER-001..%03d)"
                % (claim, len(listed), max(listed))
            )
            break
    return fails, set(re.findall(r"### (\d+\.\d+)", text))


def lint_backlog(path, real_sec):
    fails, warns = [], []
    text = read(path)
    tasks = re.findall(r"^- \[[ x]\] (P\d)", text, re.M)
    warns.append("INFO 任务计数: 总 %d, %s" % (len(tasks), dict(collections.Counter(tasks))))
    for a in sorted(set(re.findall(r"报告§(\d+\.\d+)", text))):
        if a not in real_sec:
            fails.append(f"C8 悬空锚点: 引用 报告§{a}，但主文档无此小节")  # noqa: PERF401
    return fails, warns


def main():  # noqa: PLR0912
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+")
    ap.add_argument("--master", help="主文档(含章节)，用于锚点核验；缺省自动探测")
    args = ap.parse_args()

    files = []
    for t in args.targets:
        if os.path.isdir(t):  # noqa: PTH112
            files += sorted(os.path.join(t, f) for f in os.listdir(t) if f.endswith(".md"))  # noqa: PTH118
        else:
            files.append(t)

    # 探测主文档
    master = args.master
    if not master:
        for f in files:
            text = read(f)
            if (
                re.search(r"^## 第\d+章", text, re.M)
                or re.search(r"^## BS-\d+", text, re.M)
                or re.search(r"^## ADR-\d+", text, re.M)
            ):
                master = f
                break
    real_sec = set()
    mfail = []
    if master:
        mfail, real_sec = lint_master(master)

    total_fail = 0
    for f in files:
        name = os.path.basename(f)  # noqa: PTH119
        fl, wl = [], []
        text = read(f)
        if re.search(r"^## R-\d+", text, re.M):
            fl, wl = lint_risks(f)
        elif (
            re.search(r"^## 第\d+章", text, re.M)
            or re.search(r"^## BS-\d+", text, re.M)
            or re.search(r"^## ADR-\d+", text, re.M)
        ):
            fl, wl = mfail, []
        elif re.search(r"^- \[[ x]\] P\d", text, re.M):
            fl, wl = lint_backlog(f, real_sec)
        elif re.search(r"ADR-\d+", text):
            # ADR 重新评估条件条目数一致性(仅提示)
            for m in re.finditer(r"(## ADR-\d+:.*?)(?=\n## ADR-|\Z)", text, re.S):
                rid = re.search(r"ADR-\d+", m.group(1)).group(0)
                cond = re.search(r"### 重新评估条件(.*?)(?=\n## |\Z)", m.group(1), re.S)
                n = len(re.findall(r"^- ", cond.group(1), re.M)) if cond else 0
                if n < 4:  # noqa: PLR2004
                    wl.append("C3 %s 重新评估条件仅 %d 条(<4)" % (rid, n))
        status = "FAIL" if fl else "PASS"
        total_fail += len(fl)
        print(f"------ {name} ------")
        for w in wl:
            print(f"  [warn] {w}")
        for x in fl:
            print(f"  [FAIL] {x}")
        if not fl and not wl:
            print("  PASS")
    print("\n==== 合计 FAIL: %d ====" % total_fail)
    sys.exit(1 if total_fail else 0)


if __name__ == "__main__":
    main()
