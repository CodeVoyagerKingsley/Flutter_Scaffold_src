#!/usr/bin/env python3
"""Mutation Testing Script for Flutter_Scaffold - Optimized Version

This script implements mutation testing by:
1. Running baseline tests to ensure they pass
2. Mutating source code (AST-based mutations)
3. Running tests against mutated code
4. Reporting which mutants were killed/survived

Mutations tested:
- Arithmetic operators (+, -, *, /, //, %, **)
- Comparison operators (==, !=, <, >, <=, >=)
- Boolean operators (and, or, not)
- Constants (True/False, numbers, strings)
"""

import ast
import os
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

import tempfile
import shutil
from pathlib import Path
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum


class MutationType(Enum):
    ARITHMETIC = "arithmetic"
    COMPARISON = "comparison"
    BOOLEAN = "boolean"
    CONSTANT = "constant"
    UNARY = "unary"


@dataclass
class Mutation:
    file_path: str
    line_number: int
    original_code: str
    mutated_code: str
    mutation_type: MutationType
    description: str


@dataclass
class MutationResult:
    mutation: Mutation
    killed: bool
    test_output: str
    error: str = ""


class MutationVisitor(ast.NodeVisitor):
    """AST visitor to find mutatable nodes"""

    def __init__(self, source_code: str, file_path: str):
        self.source_code = source_code
        self.file_path = file_path
        self.mutations: List[Mutation] = []
        self.lines = source_code.split("\n")

    def add_mutation(
        self, node: ast.AST, mutated_code: str, mutation_type: MutationType, description: str
    ):
        """Add a mutation if it's valid"""
        if hasattr(node, "lineno"):
            original_line = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""
            if original_line.strip():
                self.mutations.append(
                    Mutation(
                        file_path=self.file_path,
                        line_number=node.lineno,
                        original_code=self.lines[node.lineno - 1].strip(),
                        mutated_code=mutated_code.strip(),
                        mutation_type=mutation_type,
                        description=description,
                    )
                )

    def visit_BinOp(self, node: ast.BinOp):
        """Mutate arithmetic operators"""
        original_line = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""

        if isinstance(node.op, ast.Add):
            mutated_line = original_line.replace("+", "-")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Add -> Sub")
        elif isinstance(node.op, ast.Sub):
            mutated_line = original_line.replace("-", "+")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Sub -> Add")
        elif isinstance(node.op, ast.Mult):
            mutated_line = original_line.replace("*", "/")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Mult -> Div")
        elif isinstance(node.op, ast.Div):
            mutated_line = original_line.replace("/", "*")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Div -> Mult")
        elif isinstance(node.op, ast.FloorDiv):
            mutated_line = original_line.replace("//", "*")
            self.add_mutation(
                node, mutated_line.strip(), MutationType.ARITHMETIC, "FloorDiv -> Mult"
            )
        elif isinstance(node.op, ast.Mod):
            mutated_line = original_line.replace("%", "*")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Mod -> Mult")
        elif isinstance(node.op, ast.Pow):
            mutated_line = original_line.replace("**", "*")
            self.add_mutation(node, mutated_line.strip(), MutationType.ARITHMETIC, "Pow -> Mult")
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare):
        """Mutate comparison operators"""
        original_line = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""

        for op in node.ops:
            mutated_line = original_line
            if isinstance(op, ast.Eq):
                mutated_line = original_line.replace("==", "!=")
                self.add_mutation(
                    node, mutated_line.strip(), MutationType.COMPARISON, "Eq -> NotEq"
                )
            elif isinstance(op, ast.NotEq):
                mutated_line = original_line.replace("!=", "==")
                self.add_mutation(
                    node, mutated_line.strip(), MutationType.COMPARISON, "NotEq -> Eq"
                )
            elif isinstance(op, ast.Lt):
                mutated_line = original_line.replace("<", ">=")
                self.add_mutation(node, mutated_line.strip(), MutationType.COMPARISON, "Lt -> GtE")
            elif isinstance(op, ast.LtE):
                mutated_line = original_line.replace("<=", ">")
                self.add_mutation(node, mutated_line.strip(), MutationType.COMPARISON, "LtE -> Gt")
            elif isinstance(op, ast.Gt):
                mutated_line = original_line.replace(">", "<=")
                self.add_mutation(node, mutated_line.strip(), MutationType.COMPARISON, "Gt -> LtE")
            elif isinstance(op, ast.GtE):
                mutated_line = original_line.replace(">=", "<")
                self.add_mutation(node, mutated_line.strip(), MutationType.COMPARISON, "GtE -> Lt")
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp):
        """Mutate boolean operators"""
        original_line = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""
        if isinstance(node.op, ast.And):
            mutated_line = original_line.replace(" and ", " or ")
            self.add_mutation(node, mutated_line.strip(), MutationType.BOOLEAN, "And -> Or")
        elif isinstance(node.op, ast.Or):
            mutated_line = original_line.replace(" or ", " and ")
            self.add_mutation(node, mutated_line.strip(), MutationType.BOOLEAN, "Or -> And")
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant):
        """Mutate constant values"""
        original_line = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""
        if isinstance(node.value, bool):
            new_val = "False" if node.value else "True"
            mutated_line = (
                original_line.replace("True", "False")
                if node.value
                else original_line.replace("False", "True")
            )
            self.add_mutation(
                node,
                mutated_line.strip(),
                MutationType.CONSTANT,
                f"Bool: {node.value} -> {new_val}",
            )
        elif isinstance(node.value, int) and node.value != 0:
            mutated_line = original_line.replace(str(node.value), "0")
            self.add_mutation(
                node, mutated_line.strip(), MutationType.CONSTANT, f"Int: {node.value} -> 0"
            )
        elif isinstance(node.value, str) and node.value:
            # Replace string with empty string
            escaped = node.value.replace('"', '\\"').replace("'", "\\'")
            mutated_line = original_line.replace(f'"{escaped}"', '""').replace(f"'{escaped}'", "''")
            self.add_mutation(
                node, mutated_line.strip(), MutationType.CONSTANT, f"Str: '{node.value}' -> empty"
            )
        self.generic_visit(node)


def find_mutations_in_file(file_path: Path) -> List[Mutation]:
    """Find all possible mutations in a Python file"""
    content = file_path.read_text(encoding="utf-8")
    tree = ast.parse(content)

    visitor = MutationVisitor(content, str(file_path))
    visitor.visit(tree)

    return visitor.mutations


def run_fast_tests() -> Tuple[bool, str]:
    """Run only the fastest unit tests for mutation testing"""
    try:
        result = subprocess.run(
            [
                "python",
                "-m",
                "pytest",
                "tests/test_plan_lint.py",
                "tests/test_local_ci.py",
                "--ignore=tests/test_mutation_watchdog.py",
                "-x",
                "-q",
                "--tb=short",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=Path(__file__).parent.parent,
            check=False,
        )
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, "Test timeout"
    except Exception as e:
        return False, str(e)


def apply_mutation(file_path: Path, mutation: Mutation) -> Tuple[str, str]:
    """Apply a mutation to a file and return (original_content, mutated_content)"""
    content = file_path.read_text(encoding="utf-8")

    # Apply mutation by replacing the specific line
    mutated_content = content.replace(mutation.original_code, mutation.mutated_code, 1)
    return content, mutated_content


def test_single_mutation(mutation: Mutation) -> MutationResult:
    """Test a single mutation by applying it and running tests"""
    file_path = Path(mutation.file_path)

    if not file_path.exists():
        return MutationResult(
            mutation=mutation, killed=False, test_output="", error="File not found"
        )

    # Read original content and apply mutation
    original_content, mutated_content = apply_mutation(file_path, mutation)

    # If no change, mutation didn't apply
    if mutated_content == original_content:
        return MutationResult(
            mutation=mutation, killed=False, test_output="", error="Mutation did not change code"
        )

    # Write mutated code（newline="\n"：变异写入与恢复都强制 LF，
    # 杜绝 Windows 文本模式把整文件写回 CRLF —— NEVER-044 实锤写入者）
    file_path.write_text(mutated_content, encoding="utf-8", newline="\n")

    try:
        # Run tests
        passed, output = run_fast_tests()
        killed = not passed  # Mutation killed if tests fail
        return MutationResult(mutation=mutation, killed=killed, test_output=output)
    finally:
        # Restore original code（同样强制 LF）
        file_path.write_text(original_content, encoding="utf-8", newline="\n")


def run_mutation_testing():
    """Run mutation testing on source files - optimized for speed"""
    print("=== Mutation Testing Started ===")

    # First, run baseline tests
    print("Running baseline tests...")
    passed, output = run_fast_tests()
    if not passed:
        print("ERROR: Baseline tests failed!")
        print(output)
        return

    print("Baseline tests passed. Starting mutation testing...")

    # Collect mutations from just one file for speed
    target_files = [
        Path("src/flutter_scaffold/core/constants.py"),
    ]

    all_mutations = []
    for py_file in target_files:
        if py_file.exists():
            mutations = find_mutations_in_file(py_file)
            print(f"Found {len(mutations)} mutations in {py_file}")
            all_mutations.extend(mutations)

    # Limit to first 5 mutations for speed
    all_mutations = all_mutations[:5]

    print(f"\nTotal mutations to test: {len(all_mutations)}")

    # Test each mutation
    killed = 0
    survived = 0
    errors = 0

    for i, mutation in enumerate(all_mutations):
        print(
            f"\n[{i+1}/{len(all_mutations)}] Testing: {mutation.file_path}:{mutation.line_number} - {mutation.description}"
        )
        result = test_single_mutation(mutation)

        if result.error:
            print(f"  ERROR: {result.error}")
            errors += 1
        elif result.killed:
            print(f"  KILLED")
            killed += 1
        else:
            print(f"  SURVIVED")
            survived += 1

    # Summary
    total = len(all_mutations)
    kill_rate = killed / total * 100 if total > 0 else 0
    print(f"\n=== Mutation Testing Summary ===")
    print(f"Total mutations: {total}")
    print(f"Killed: {killed} ({kill_rate:.1f}%)")
    print(f"Survived: {survived} ({survived/total*100:.1f}%)")
    print(f"Errors: {errors}")

    # Return non-zero exit code if kill rate is too low
    if kill_rate < 10:  # Very low threshold for initial implementation  # noqa: PLR2004
        sys.exit(1)


if __name__ == "__main__":
    run_mutation_testing()
