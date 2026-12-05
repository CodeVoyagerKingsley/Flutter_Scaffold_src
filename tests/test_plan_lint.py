#!/usr/bin/env python3
"""pytest tests for plan_lint_v2.py lint rules C1-C9."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from plan_lint_v2 import (
    read,
    rid_blocks,
    lint_risks,
    lint_master,
    lint_backlog,
)

# ============================================================
# Helpers
# ============================================================


def write_tmp(content: str, suffix: str = ".md") -> str:
    """Write content to temp file, return path."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False, encoding="utf-8") as f:
        f.write(content)
    return f.name


# ============================================================
# C1: 重复编号 (lint_risks)  # noqa: ERA001
# ============================================================


def test_c1_passes_on_unique_ids():
    """C1: unique R-IDs → no fail."""
    content = """# 风险表

## R-001 Test Risk One
- **风险**：A
- **影响**：Impact A
- **处置**：接受
- **来源**：报告§1.1

## R-002 Test Risk Two
- **风险**：B
- **影响**：Impact B
- **处置**：缓解
- **来源**：报告§1.2
"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c1_fails = [f for f in fails if f.startswith("C1 ")]
    assert c1_fails == []


def test_c1_fails_on_duplicate_id():
    """C1: duplicate R-ID → fail with count."""
    content = """# 风险表

## R-001 Test Risk One
- **风险**：A
- **影响**：Impact A
- **处置**：接受
- **来源**：报告§1.1

## R-001 Test Risk One Again
- **风险**：A
- **影响**：Impact A
- **处置**：接受
- **来源**：报告§1.1
"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c1_fails = [f for f in fails if f.startswith("C1 ")]
    assert len(c1_fails) == 1
    assert "R-001 重复定义 2 次" in c1_fails[0]


# ============================================================
# C6: 编号断号 (lint_risks)  # noqa: ERA001
# ============================================================


def test_c6_passes_on_continuous_ids():
    """C6: continuous R-001..R-005 → no fail."""
    content = "\n".join(
        f"""## R-{i:03d} Risk {i}
- **风险**：X
- **影响**：Impact
- **处置**：接受
- **来源**：报告§1.1
"""
        for i in range(1, 6)
    )
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c6_fails = [f for f in fails if f.startswith("C6 ")]
    assert c6_fails == []


def test_c6_fails_on_gap():
    """C6: missing R-003 → fail lists gap."""
    content = """## R-001 Risk One
- **风险**：A
- **影响**：Impact A
- **处置**：接受
- **来源**：报告§1.1

## R-002 Risk Two
- **风险**：B
- **影响**：Impact B
- **处置**：缓解
- **来源**：报告§1.2

## R-004 Risk Four
- **风险**：D
- **影响**：Impact D
- **处置**：规避
- **来源**：报告§1.4
"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c6_fails = [f for f in fails if f.startswith("C6 ")]
    assert len(c6_fails) == 1
    assert "R-003" in c6_fails[0]


# ============================================================
# C2: 内容指纹查重 (lint_risks)  # noqa: ERA001
# ============================================================


def test_c2_passes_on_different_bodies():
    """C2: same title but different body → no fail."""
    content = """## R-001 Risk Alpha
- **风险**：Risk A
- **影响**：Impact A
- **处置**：接受
- **来源**：报告§1.1

## R-002 Risk Alpha
- **风险**：Risk B
- **影响**：Impact B
- **处置**：缓解
- **来源**：报告§1.2
"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c2_fails = [f for f in fails if f.startswith("C2 ")]
    assert c2_fails == []


def test_c2_fails_on_identical_body():
    """C2: identical (title,风险,处置,来源) → fail."""
    # Title must be same (part after ID on same line), and body fields identical
    content = """\n## R-001 Same Title
- **风险**：Same Risk
- **影响**：Same Impact
- **处置**：接受
- **来源**：报告§1.1

## R-002 Same Title
- **风险**：Same Risk
- **影响**：Same Impact
- **处置**：接受
- **来源**：报告§1.1
"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c2_fails = [f for f in fails if f.startswith("C2 ")]
    assert len(c2_fails) == 1
    assert "R-001=R-002" in c2_fails[0]


# ============================================================
# C4: 处置值域 (lint_risks)  # noqa: ERA001
# ============================================================


def test_c4_passes_on_valid_dispositions():
    """C4: 接受/缓解/规避 → no fail."""
    for disp in ("接受", "缓解", "规避"):
        content = f"""## R-001 Test
- **风险**：X
- **影响**：Y
- **处置**：{disp}
- **来源**：报告§1.1"""
        path = write_tmp(content)
        fails, _ = lint_risks(path)
        c4_fails = [f for f in fails if f.startswith("C4 ")]
        assert c4_fails == [], f"disposition {disp!r} should pass"


def test_c4_fails_on_invalid_disposition():
    """C4: 非法值 → fail."""
    content = """\n## R-001 Test
- **风险**：X
- **影响**：Y
- **处置**：忽略
- **来源**：报告§1.1"""
    path = write_tmp(content)
    fails, _ = lint_risks(path)
    c4_fails = [f for f in fails if f.startswith("C4 ")]
    assert len(c4_fails) == 1
    assert "处置值非法" in c4_fails[0]


# ============================================================
# C1 (master): 章节断号 (lint_master)
# ============================================================


def test_c1_master_passes_on_continuous_chapters():
    """C1 master: continuous chapters 1..5 → no fail."""
    content = "\n".join(f"## 第{i}章 Chapter {i}\n\n### {i}.1 Section" for i in range(1, 6))
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c1_fails = [f for f in fails if f.startswith("C1 ")]
    assert c1_fails == []


def test_c1_master_fails_on_chapter_gap():
    """C1 master: missing chapter 3 → fail."""
    content = """## 第1章 One
### 1.1 Sec

## 第2章 Two
### 2.1 Sec

## 第4章 Four
### 4.1 Sec
"""
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c1_fails = [f for f in fails if f.startswith("C1 ")]
    assert len(c1_fails) == 1
    assert "3" in c1_fails[0]


# ============================================================
# C7: 小节号与所属章一致性 (lint_master)  # noqa: ERA001
# ============================================================


def test_c7_passes_on_matching_prefix():
    """C7: ### 3.x inside 第3章 → no fail."""
    content = """## 第3章 Three
### 3.1 Sec A
### 3.2 Sec B
"""
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c7_fails = [f for f in fails if f.startswith("C7 ")]
    assert c7_fails == []


def test_c7_fails_on_mismatched_prefix():
    """C7: ### 4.x inside 第3章 → fail."""
    content = """## 第3章 Three
### 4.1 Wrong Prefix
"""
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c7_fails = [f for f in fails if f.startswith("C7 ")]
    assert len(c7_fails) == 1
    # 单独断言避免 pytest assert 重写短路显示问题
    assert "4.x" in c7_fails[0]
    assert "第3 章" in c7_fails[0]


# ============================================================
# C9: NEVER 声明数 vs 实际 (lint_master)
# ============================================================


def test_c9_passes_on_matching_count():
    """C9: 声明 3 条，实际列出 NEVER-001..003 → no fail."""
    content = """NEVER-RETRY 共 3 条

### 1.1 NEVER-001 First
### 1.2 NEVER-002 Second
### 1.3 NEVER-003 Third
"""
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c9_fails = [f for f in fails if f.startswith("C9 ")]
    assert c9_fails == []


def test_c9_fails_on_mismatched_count():
    """C9: 声明 3 条，实际列出 5 条 → fail."""
    content = """NEVER-RETRY 共 3 条

### 1.1 NEVER-001 First
### 1.2 NEVER-002 Second
### 1.3 NEVER-003 Third
### 1.4 NEVER-004 Fourth
### 1.5 NEVER-005 Fifth
"""
    path = write_tmp(content)
    fails, _ = lint_master(path)
    c9_fails = [f for f in fails if f.startswith("C9 ")]
    assert len(c9_fails) == 1
    assert "声明 3 条" in c9_fails[0]
    assert "实际列出 5 条" in c9_fails[0]


# ============================================================
# C8: 悬空锚点 (lint_backlog)  # noqa: ERA001
# ============================================================


def test_c8_passes_on_valid_anchor():
    """C8: anchor exists in master sections → no fail."""
    backlog = """- [ ] P0 Task | 报告§3.1 | 1d"""
    master = """## 第3章 Three
### 3.1 Sec Exists
"""
    bpath = write_tmp(backlog)
    mpath = write_tmp(master)
    _, real_sec = lint_master(mpath)
    fails, _ = lint_backlog(bpath, real_sec)
    c8_fails = [f for f in fails if f.startswith("C8 ")]
    assert c8_fails == []


def test_c8_fails_on_dangling_anchor():
    """C8: anchor missing in master → fail."""
    backlog = """- [ ] P0 Task | 报告§9.9 | 1d"""
    master = """## 第3章 Three
### 3.1 Sec Exists
"""
    bpath = write_tmp(backlog)
    mpath = write_tmp(master)
    _, real_sec = lint_master(mpath)
    fails, _ = lint_backlog(bpath, real_sec)
    c8_fails = [f for f in fails if f.startswith("C8 ")]
    assert len(c8_fails) == 1
    assert "9.9" in c8_fails[0]


# ============================================================
# rid_blocks helper
# ============================================================


def test_rid_blocks_splits_correctly():
    """rid_blocks returns (id, body) pairs."""
    # rid_blocks splits on '\n## (R-\d+)' so need leading newline
    content = """\n## R-001 First
Body one

## R-002 Second
Body two
"""
    path = write_tmp(content)
    blocks = rid_blocks(read(path), "R-")
    assert len(blocks) == 2
    assert blocks[0][0] == "R-001"
    assert "Body one" in blocks[0][1]
    assert blocks[1][0] == "R-002"
    assert "Body two" in blocks[1][1]
