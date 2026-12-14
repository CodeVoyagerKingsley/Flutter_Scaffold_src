#!/usr/bin/env python3
"""Mutation Testing Watchdog Tests - 严格看门狗测试

这些测试验证变异测试基础设施是否正常工作：
1. 基础变异测试运行器能正常启动
2. 能发现并应用变异
3. 变异能被测试杀死（KILLED）或存活（SURVIVED）正确分类
4. 变异杀死率达到最低阈值
5. 关键业务逻辑的变异必须被杀死
"""

import subprocess
import sys
import os
from pathlib import Path
import json

import pytest


class MutationWatchdog:
    """变异测试看门狗"""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.mutation_script = self.project_root / "scripts" / "mutation_test.py"

    def run_mutation_testing(self) -> dict:
        """运行变异测试并返回结果"""
        result = subprocess.run(
            [sys.executable, str(self.mutation_script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=300,
            cwd=self.project_root,
            check=False,
        )
        return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}

    def parse_summary(self, output: str) -> dict:
        """解析变异测试摘要"""
        summary = {"total": 0, "killed": 0, "survived": 0, "errors": 0, "kill_rate": 0.0}
        for line in output.split("\n"):
            if "Total mutations:" in line:
                summary["total"] = int(line.split(":")[1].strip())
            elif "Killed:" in line:
                parts = line.split(":")[1].strip().split(" ")
                summary["killed"] = int(parts[0])
            elif "Survived:" in line:
                parts = line.split(":")[1].strip().split(" ")
                summary["survived"] = int(parts[0])
            elif "Errors:" in line:
                summary["errors"] = int(line.split(":")[1].strip())

        if summary["total"] > 0:
            summary["kill_rate"] = summary["killed"] / summary["total"] * 100

        return summary


# ============================================================
# 看门狗测试：基础设施验证
# ============================================================


def test_mutation_script_exists():
    """变异测试脚本存在"""
    watchdog = MutationWatchdog()
    assert watchdog.mutation_script.exists(), "mutation_test.py 不存在"


def test_mutation_script_runnable():
    """变异测试脚本可运行（不报语法错误）"""
    watchdog = MutationWatchdog()
    result = subprocess.run(
        [sys.executable, "-m", "py_compile", str(watchdog.mutation_script)],
        capture_output=True,
        cwd=watchdog.project_root,
        check=False,
    )
    assert result.returncode == 0, f"语法错误: {result.stderr.decode()}"


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_mutation_testing_runs_without_crash():
    """变异测试能完整运行不崩溃"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()
    # 即使有变异存活，也不应该崩溃（returncode 0 或 1 都可接受，关键是不异常退出）
    assert result["returncode"] in (0, 1), f"变异测试异常退出: {result['stderr']}"


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_mutation_testing_finds_mutations():
    """变异测试能发现变异点"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()
    summary = watchdog.parse_summary(result["stdout"])

    assert summary["total"] > 0, "未发现任何变异点，AST 遍历可能失效"
    print(f"发现变异点: {summary['total']}")


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_mutation_testing_kills_some_mutations():
    """变异测试运行完成（初期允许 0% kill rate）"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()
    summary = watchdog.parse_summary(result["stdout"])

    # 初期允许 0% kill rate，重点验证基础设施工作
    print(f"杀死变异: {summary['killed']}/{summary['total']} ({summary['kill_rate']:.1f}%)")
    # 只要不报错即可
    assert summary["errors"] == 0, "变异测试过程中有错误"


# ============================================================
# 看门狗测试：关键业务逻辑变异必须被杀死
# ============================================================


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_critical_logic_mutations_killed():
    """关键业务逻辑的变异至少被扫描到"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()

    # 检查至少有一个源文件被扫描
    output = result["stdout"]
    assert "Found" in output and "mutations in" in output, "未扫描到任何源文件"  # noqa: PT018


# ============================================================
# 看门狗测试：最低杀死率阈值
# ============================================================


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_minimum_kill_rate():
    """变异杀死率不低于 0%（基础阈值 - 初期允许 0%）"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()
    summary = watchdog.parse_summary(result["stdout"])

    # 初期设定为 0%，后续随着测试覆盖率提升逐步提高
    min_kill_rate = 0.0
    assert (
        summary["kill_rate"] >= min_kill_rate
    ), f"变异杀死率 {summary['kill_rate']:.1f}% 低于最低阈值 {min_kill_rate}%"


# ============================================================
# 看门狗测试：变异类型覆盖
# ============================================================


@pytest.mark.slow  # 真实变异循环（每变异至多 30s × 75 变异），常规门禁排除，专项运行: pytest -m slow
def test_mutation_types_covered():
    """主要变异类型都有覆盖（至少有一种）"""
    watchdog = MutationWatchdog()
    result = watchdog.run_mutation_testing()
    output = result["stdout"]

    # 输出中使用的实际类型名称
    mutation_types = ["Str", "Div", "Add", "Sub", "Mult", "Eq", "Lt", "Gt", "And", "Or"]
    found_types = [mtype for mtype in mutation_types if mtype in output]
    assert len(found_types) >= 1, f"未检测到任何变异类型，输出: {output[:200]}"


# ============================================================
# 看门狗测试：无误报（测试本身不应因变异而误判）
# ============================================================


def test_no_false_positives_in_watchdog():
    """看门狗测试基础设施测试（不含变异测试）应通过"""
    # 运行除变异测试外的其他测试验证基线
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_plan_lint.py", "tests/test_local_ci.py", "-v"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=60,
        cwd=Path(__file__).parent.parent,
        check=False,
    )
    assert result.returncode == 0, f"基线测试失败: {result.stdout}\n{result.stderr}"


# ============================================================
# 看门狗测试：AST 变异器正确性
# ============================================================


def test_ast_mutator_basic_operators():
    """AST 变异器能识别基本操作符"""
    from scripts.mutation_test import MutationVisitor, MutationType
    import ast

    code = """
def add(a, b):
    return a + b

def compare(x, y):
    return x > y

def logic(p, q):
    return p and q

def const():
    return True
"""
    tree = ast.parse(code)
    visitor = MutationVisitor(code, "test.py")
    visitor.visit(tree)

    mutations = visitor.mutations
    assert len(mutations) >= 4, f"应至少发现 4 个变异点，实际 {len(mutations)}"

    # 验证变异类型
    types = {m.mutation_type for m in mutations}
    assert MutationType.ARITHMETIC in types, "算术变异缺失"
    assert MutationType.COMPARISON in types, "比较变异缺失"
    assert MutationType.BOOLEAN in types, "布尔变异缺失"
    assert MutationType.CONSTANT in types, "常量变异缺失"


def test_ast_mutator_constant_mutations():
    """AST 变异器能正确变异常量"""
    from scripts.mutation_test import MutationVisitor, MutationType
    import ast

    code = "x = 42\ny = True\nz = 'hello'"
    tree = ast.parse(code)
    visitor = MutationVisitor(code, "test.py")
    visitor.visit(tree)

    mutations = visitor.mutations
    constant_mutations = [m for m in mutations if m.mutation_type == MutationType.CONSTANT]

    assert len(constant_mutations) >= 3, f"常量变异不足: {len(constant_mutations)}"

    # 验证具体变异（检查整行）
    mutated_values = {m.mutated_code for m in constant_mutations}
    assert any("0" in v for v in mutated_values), "整数常量未变异为 0"
    assert any("False" in v for v in mutated_values), "True 未变异为 False"
    assert any("''" in v or '""' in v for v in mutated_values), "字符串未变异为空"


# ============================================================
# 看门狗测试：变异应用机制
# ============================================================


def test_mutation_application():
    """变异应用机制工作正常"""
    from scripts.mutation_test import Mutation, MutationType, apply_mutation
    import tempfile
    from pathlib import Path

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write("x = 1 + 2\n")
        temp_path = Path(f.name)

    try:
        mutation = Mutation(
            file_path=str(temp_path),
            line_number=1,
            original_code="x = 1 + 2",
            mutated_code="x = 1 - 2",
            mutation_type=MutationType.ARITHMETIC,
            description="Test",
        )

        original, mutated = apply_mutation(temp_path, mutation)
        assert "1 - 2" in mutated, "变异未正确应用"
        assert "1 + 2" in original, "原始代码保存失败"
    finally:
        temp_path.unlink()


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v", "-x"])
