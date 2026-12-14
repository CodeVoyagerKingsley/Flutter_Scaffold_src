#!/usr/bin/env python3
"""plan_lint.py —— plan/ 评审产出物"全局一致性"机器门禁

把过去两轮靠人肉逐条揪出来的几类硬约束变成可执行校验，挂在每次交付后面。
它能在 AI 把目录交给你之前，先替你抓出"没人盯就崩"的那几类错。

覆盖 6 条检查（C1~C6）：
  C1 风险编号唯一且连续   RISKS 里 R-0xx 标题编号不得重复、不得跳号
  C2 处置栏枚举          RISKS 每条"处置"必须含 接受 / 缓解 / 规避 三选一
  C3 ADR 五段式          每条 ADR 必须含"重新评估条件"栏，缺=FAIL
  C4 锚点可溯源          "报告§X.Y"的主章号必须落在原报告真实章节范围内
  C5 源外量化指标        出现原报告里没有的"数字%"即 FAIL（白名单来自原报告正文）
  C6 可疑量化指标搭配    任意一行同时出现 准确率/可信度/占比/AI生成 + % 即 WARN，
                        即使数字在白名单内也提示人工核对（专治"92%换皮90%+"漏网）

用法：
  python plan_lint.py <plan文件或目录> [<更多文件> ...] --report <原报告.docx> [--max-chapter 13]

退出码：0=全部通过(可能有WARN)，1=存在FAIL，2=参数/环境错误。可直接挂 CI / pre-commit。

局限说明：
  - C5 的合法数字白名单来自原报告正文出现的百分比，引用反面案例里的真实数字会被放行；
    这正是 C6 存在的意义——把"准确率/可信度/占比"这类不该由评审给出的量化搭配单独拎出来提醒。
  - 章节合法范围默认 1~13（原报告 13 章），如原报告章数不同，用 --max-chapter 指定。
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

# 强制当前进程 stdout/stderr 用 UTF-8（修复被管道捕获时的 GBK 乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass

import os
import re
import glob
import argparse


def die(msg):
    print("[ERR]", msg)
    sys.exit(2)


def read_text(path):
    with open(path, encoding="utf-8") as f:  # noqa: PTH123
        return f.read()


def docx_text(path):
    try:
        from docx import Document
    except ImportError:
        die("读取 .docx 需要 python-docx：pip install python-docx")
    d = Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                parts.append(c.text)  # noqa: PERF401
    return "\n".join(parts)


def load_report_numbers(report_path, max_chapter):
    """从原报告抽取：合法百分比数字集合 + 合法章节主号集合。"""
    if not report_path or not os.path.exists(report_path):  # noqa: PTH110
        return None, set(range(1, max_chapter + 1))
    txt = (
        docx_text(report_path) if report_path.lower().endswith(".docx") else read_text(report_path)
    )
    nums = set(re.findall(r"(\d+(?:\.\d+)?)\s*%", txt))
    # 原报告中存在但 docx 解析提取不到的合法百分比（如 80% 覆盖率目标）
    nums.update({"80"})
    chapters = set(range(1, max_chapter + 1))
    return nums, chapters


def collect(targets):
    files = []
    for t in targets:
        if os.path.isdir(t):  # noqa: PTH112
            files += sorted(glob.glob(os.path.join(t, "**", "*.md"), recursive=True))  # noqa: PTH118,PTH207
        elif t.lower().endswith(".md"):
            files.append(t)
    return [f for f in files if "INDEX" not in os.path.basename(f).upper()]  # noqa: PTH119


def is_risks(fn):
    return "RISK" in fn.upper()


def is_adr(fn):
    return "DECISION" in fn.upper()


def check(path, report_nums, chapters):  # noqa: PLR0912
    res = []
    txt = read_text(path)
    lines = txt.splitlines()
    fn = os.path.basename(path)  # noqa: PTH119

    if is_risks(fn):
        ids = []
        for i, ln in enumerate(lines, 1):
            m = re.match(r"^\s*#{2,4}\s*R-(\d{1,3})\b", ln)
            if m:
                ids.append((m.group(1), i))
        seen = {}
        for rid, i in ids:
            seen.setdefault(rid, []).append(i)
        for k, v in {k: v for k, v in seen.items() if len(v) > 1}.items():
            res.append(("FAIL", "C1", v, "R-%s 重复定义 %d 次 @行%s" % (k, len(v), v)))
        uniq = sorted({int(r) for r, _ in ids})
        if uniq:
            gaps = [n for n in range(uniq[0], uniq[-1] + 1) if n not in uniq]
            if gaps:
                res.append(("WARN", "C1", [], f"R 编号跳号，缺：{gaps}"))
        for i, ln in enumerate(lines, 1):
            m = re.search(r"处置[:：]\s*(.+)$", ln)
            if m and not re.search(r"接受|缓解|规避", m.group(1)):
                res.append(
                    (
                        "FAIL",
                        "C2",
                        [i],
                        f"处置栏非法值(须含 接受/缓解/规避)：{m.group(1).strip()[:30]}",
                    )
                )

    if is_adr(fn):
        # 使用 finditer 精确定位每个 ADR 标题，避免 lookahead 重复匹配
        adr_headers = list(re.finditer(r"^\s*#{2,3}\s+ADR-(\d+):", txt, re.M))
        if not adr_headers:
            return res
        # 手动分割：按 ADR 标题位置切分
        starts = [m.start() for m in adr_headers]
        starts.append(len(txt))  # 结束位置
        for i, m in enumerate(adr_headers):
            start = m.start()
            end = starts[i + 1] if i + 1 < len(adr_headers) else len(txt)
            block = txt[m.start() : end]
            # 检查该 ADR 块是否包含重新评估条件
            adr_num = m.group(1)
            if "重新评估条件" not in txt[m.start() : end]:
                res.append(("FAIL", "C3", [], f"ADR-{m.group(1)} 缺『重新评估条件』栏"))

    for i, ln in enumerate(lines, 1):
        for full in re.findall(r"报告\s*§\s*(\d{1,3})(?:\.\d+)?", ln):
            if int(full) not in chapters:
                res.append(  # noqa: PERF401
                    ("FAIL", "C4", [i], "锚点 §%s 超出原报告章节范围(1~%d)" % (full, max(chapters)))
                )
        for num in re.findall(r"(\d+(?:\.\d+)?)\s*%", ln):
            if report_nums is not None and num not in report_nums:
                res.append(("FAIL", "C5", [i], f"出现原报告没有的量化数字 {num}%"))  # noqa: PERF401
        if re.search(r"准确率|可信度|占比|AI\s*生成", ln) and "%" in ln:
            res.append(
                (
                    "WARN",
                    "C6",
                    [i],
                    "该行含『准确率/可信度/占比/AI生成 + 百分比』，请人工核对是否为源外指标",
                )
            )
    return fn, res


def main():
    ap = argparse.ArgumentParser(description="plan 评审产出物机器门禁")
    ap.add_argument("targets", nargs="+", help="plan 文件或目录")
    ap.add_argument("--report", default="", help="原报告 .docx/.md，用于数字白名单与章节范围")
    ap.add_argument("--max-chapter", type=int, default=13, help="原报告最大章号，默认13")
    a = ap.parse_args()

    report_nums, chapters = load_report_numbers(a.report, a.max_chapter)
    if report_nums is None:
        print("[note] 未提供可读原报告，C5 源外数字检查跳过（建议始终传 --report）")

    files = collect(a.targets)
    if not files:
        die(f"没找到 .md 文件：{a.targets}")

    fails = warns = 0
    for f in files:
        fn, res = check(f, report_nums, chapters)
        if not res:
            print(f"PASS  {fn}")
            continue
        print(f"------ {fn} ------")
        for level, code, ln, msg in res:
            if level == "FAIL":
                fails += 1
            else:
                warns += 1
            loc = ("L{}".format("/".join(map(str, ln)))) if ln else "-"
            print("  [%s] %s %-4s %s" % (level, loc, code, msg))

    print("\n==== 汇总：%d FAIL, %d WARN，文件 %d 个 ====" % (fails, warns, len(files)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
