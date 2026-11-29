#!/usr/bin/env python3
"""
test_never_011.py - NEVER-011 看门狗测试

NEVER-011: 不要在 `plans/` 中留空计划文件

现象：创建 `plans/xxx.md` 但长期不填写内容。
后果：索引中出现大量空壳计划，造成干扰。
正确做法：有明确内容时再新建计划文件。
"""

from pathlib import Path


ROOT = Path(__file__).parent.parent
PLANS_DIR = Path(__file__).parent.parent / "Spec" / "plans"


def test_plans_dir_exists():
    """plans/ 目录应存在"""
    assert PLANS_DIR.exists(), "Spec/plans/ 目录不存在"
    assert PLANS_DIR.is_dir(), "Spec/plans/ 应为目录"


def test_no_empty_plan_files():
    """plans/ 目录下不应有空的计划文件"""
    plan_files = list(Path(__file__).parent.parent.glob("Spec/plans/*.md"))
    assert plan_files, "plans/ 目录下应有计划文件"
    
    empty_files = []
    minimal_content_files = []
    
    for plan_file in Path(__file__).parent.parent.glob("Spec/plans/*.md"):
        if plan_file.name == "README.md":
            continue
            
        content = plan_file.read_text(encoding="utf-8").strip()
        
        # 完全为空
        if not content:
            empty_files.append(plan_file.name)
            continue
        
        # 仅有标题，无实质内容
        lines = [l.strip() for l in content.split('\n') if l.strip()]
        if len(lines) <= 2:  # 只有标题和可能的一行
            minimal_content_files.append(plan_file.name)
    
    assert not empty_files, f"发现空计划文件: {empty_files}"
    assert not minimal_content_files, \
        f"发现内容极少的计划文件 (仅标题): {minimal_content_files}"


def test_plan_files_have_substantive_content():
    """计划文件应有实质性内容（不仅仅是标题）"""
    for plan_file in Path(__file__).parent.parent.glob("Spec/plans/*.md"):
        if plan_file.name == "README.md":
            continue
            
        content = plan_file.read_text(encoding="utf-8").strip()
        lines = [l.strip() for l in content.split('\n') if l.strip()]
        
        # 至少应有标题 + 3 行实质内容
        assert len(lines) >= 4, \
            f"{plan_file.name} 内容过少，应有标题+实质内容 (当前 {len(lines)} 行非空行)"


def test_plans_index_references_valid_files():
    """00-INDEX.md 中的 plans 引用应对应实际文件"""
    index_file = Path(__file__).parent.parent / "Spec" / "00-INDEX.md"
    if not index_file.exists():
        import pytest
        pytest.skip("00-INDEX.md 不存在")
    
    content = index_file.read_text(encoding="utf-8")
    
    # 提取 plans/ 引用
    import re
    plan_refs = re.findall(r'plans/([\w\-]+\.md)', content)
    
    for ref in plan_refs:
        plan_path = Path(__file__).parent.parent / "Spec" / "plans" / ref
        assert plan_path.exists(), f"00-INDEX.md 引用的计划文件不存在: {ref}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])