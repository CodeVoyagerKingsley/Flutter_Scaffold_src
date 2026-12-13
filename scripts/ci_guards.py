#!/usr/bin/env python3
"""CI 守门统一入口 - 严格模式
零容忍：任何不通过直接退出码非零，CI 失败
"""

import argparse
import subprocess
import sys
import os
import json
import ast
import pathlib
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional

# Windows: 进程级强制 UTF-8 控制台代码页，子进程自动继承
if sys.platform == "win32":
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # 输出代码页
        kernel32.SetConsoleCP(65001)  # 输入代码页
    except Exception:  # noqa: S110
        pass  # 失败不影响主流程

# 强制当前进程 stdout/stderr 用 UTF-8（修复 CI 脚本自身打印乱码）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: S110
        pass

ROOT = pathlib.Path(__file__).parent.parent
SRC_ROOT = ROOT / "src" / "flutter_scaffold"
SPEC_DIR = ROOT / "Spec"
PLANS_DIR = ROOT / "Spec" / "plans"

# 统一结果收集：各检查结果写入临时 JSON；全局汇总只由最外层入口（run_hooks.py）打印，
# 内层进程打印汇总必然读到陈旧的 hooks 数据（commit 场景无人写入），故此处只写不读
sys.path.insert(0, str(ROOT))
from tests.result_collector import print_summary, write_results

# ===================== 严格配置：零容忍 =====================
STRICT_MODE = True  # 零容忍模式：任何违规直接退出码 1

# 白名单：允许导出的公共 API（模块路径 -> 允许的符号集合）
ALLOWED_EXPORTS = {
    "flutter_scaffold.cli.dispatcher": {
        "_clear_screen",
        "dispatch",
        "_show_full_help",
        "run_interactive_mode",
        "build_parser",
        "build_parser_v2",
    },
    "flutter_scaffold.cli.parser": {"build_parser", "build_parser_v2", "DynamicHelpFormatter"},
    "flutter_scaffold.commands.base": {
        "BaseCommand",
        "BaseCommand.execute",
        "BaseCommand.add_common_args",
        "BaseCommand.run",
        "BaseCommand.print_error",
        "BaseCommand.print_success",
        "BaseCommand.print_warning",
        "BaseCommand.print_info",
    },
    "flutter_scaffold.commands.create": {"CreateCommand", "CreateCommand.execute"},
    "flutter_scaffold.commands.doctor": {"DoctorCommand", "DoctorCommand.execute"},
    "flutter_scaffold.commands.doctor_elevated": {
        "get_system_path_from_registry",
        "scan_system_tools",
        "scan_vs_installations",
        "main",
    },
    "flutter_scaffold.commands.patch": {"PatchCommand", "PatchCommand.execute"},
    "flutter_scaffold.commands.verify": {"VerifyCommand", "VerifyCommand.execute", "run_verify"},
    "flutter_scaffold.core.config": {
        "ProjectConfig",
        "ProjectConfig.to_dict",
        "ProjectConfig.from_dict",
    },
    "flutter_scaffold.core.template_engine": {
        "TemplateEngine",
        "TemplateEngine.render_string",
        "TemplateEngine.render_file",
    },
    "flutter_scaffold.templates.manager": {
        "TemplateManager",
        "TemplateManager.get_template",
        "TemplateManager.list_templates",
    },
    "flutter_scaffold.utils.console": {
        "console",
        "print_banner",
        "print_error",
        "print_success",
        "print_warning",
        "print_info",
        "BANNER_TEXT",
        "BANNER_FONT",
        "BANNER_COLORS",
        "BANNER_SHIFT",
        "CHECK_MARK",
        "CROSS_MARK",
        "WARNING_MARK",
        "INFO_MARK",
        "safe_stdout",
        "safe_stderr",
        "GBKSafeWriter",
        "GBKSafeWriter.write",
        "GBKSafeWriter.flush",
    },
    "flutter_scaffold.utils.filesystem": {
        "ensure_dir",
        "copy_dir",
        "write_file",
        "read_file",
        "find_files",
        "pick_folder_gui",
        "pick_file_gui",
    },
    "flutter_scaffold.utils.icons": {"IconGenerator", "IconGenerator.generate", "generate_icons"},
    "flutter_scaffold.utils.prompts": {
        "prompt_input",
        "prompt_password",
        "prompt_select",
        "prompt_checkbox",
        "prompt_confirm",
        "prompt_path",
        "prompt_file",
        "confirm_overwrite",
    },
    "flutter_scaffold.utils.subprocess": {
        "run_cmd",
        "run_cmd_stream",
        "check_tool_installed",
        "check_flutter_version",
        "find_flutter",
    },
    "flutter_scaffold.utils.validation": {
        "validate_project_name",
        "validate_reverse_domain",
        "validate_version",
        "validate_path",
        "validate_url",
        "to_pascal_case",
        "to_snake_case",
        "validate_version_string",
    },
    "flutter_scaffold.wizards.create": {"WizardAction", "CreateWizard", "CreateWizard.run"},
    "flutter_scaffold.wizards.patch": {"PatchWizard", "PatchWizard.run"},
    "flutter_scaffold.utils.network": {
        "NetworkProbe",
        "HTTPProbe",
        "ProbeCache",
        "ProbeResult",
        "ProbeAttempt",
        "Source",
        "SourceType",
        "FailureReason",
        "Region",
        "RegionDetector",
        "probe_network",
        "setup_network_env",
        "MIRRORS",
        "CHINA_SOURCES",
        "OVERSEA_SOURCES",
        "NetworkProbe.probe_all",
        "NetworkProbe.get_sources",
        "NetworkProbe.probe_single",
        "NetworkProbe.probe_source",
        "HTTPProbe.probe_url",
        "HTTPProbe.probe_storage_url",
        "HTTPProbe.probe_tls_handshake",
        "ProbeCache.set",
        "ProbeCache.get",
        "RegionDetector.detect",
        "test",
    },
    "flutter_scaffold.utils.pubget_parser": {
        "parse_pubget_output",
        "map_to_failure_reason",
        "PubGetError",
        "PubGetErrorType",
        "TLS_ERROR_PATTERN",
        "NETWORK_UNREACHABLE_PATTERN",
        "VERSION_SOLVING_PATTERN",
        "DEPENDENCY_CONFLICT_PATTERN",
        "errors",
        "DNS_FAILURE_PATTERN",
        "SOCKET_ERROR_PATTERN",
        "test_output",
        "CONNECTION_TIMEOUT_PATTERN",
        "HTTP_ERROR_PATTERN",
    },
}

# 黑名单：禁止导出/使用的符号（内部实现细节、已废弃、危险操作）
FORBIDDEN_EXPORTS = {
    # 内部实现细节
    "_check_google_reachable",
    "_generate_user_friendly_error",
    "_classify_urllib_error",
    "_is_storage_url",
    "_get_method",
    "_load_lang_from_yaml",
    "_load_config_language",
    "_detect_system_language",
    "_get_config_path",
    "_LANG_CACHE",
    # 私有方法
    "_load",
    "_save",
    "_make_key",
    "_get_help_string",
    "_format_action",
    "_build_context",
    # 测试/调试相关
    "test_",
    "Test",
    "mock",
    "Mock",
    "fixture",
    # 危险操作
    "eval",
    "exec",
    "compile",
    "__import__",
    "getattr",
    "setattr",
    "delattr",
    "subprocess.run",
    "subprocess.Popen",
    "os.system",
    "os.popen",
    "shutil.rmtree",
    "os.remove",
    "os.unlink",
    "pathlib.Path.unlink",
}

# 必须存在的导出（缺失即报错）
REQUIRED_EXPORTS = {
    "flutter_scaffold.cli.dispatcher": {
        "dispatch",
        "run_interactive_mode",
        "build_parser",
        "build_parser_v2",
    },
    "flutter_scaffold.cli.parser": {"build_parser", "build_parser_v2", "DynamicHelpFormatter"},
    "flutter_scaffold.commands.create": {"CreateCommand"},
    "flutter_scaffold.commands.doctor": {"DoctorCommand"},
    "flutter_scaffold.commands.patch": {"PatchCommand"},
    "flutter_scaffold.commands.verify": {"VerifyCommand"},
    "flutter_scaffold.core.config": {"ProjectConfig"},
    "flutter_scaffold.core.template_engine": {"TemplateEngine"},
    "flutter_scaffold.templates.manager": {"TemplateManager"},
    "flutter_scaffold.utils.console": {
        "console",
        "print_error",
        "print_success",
        "print_warning",
        "print_info",
    },
    "flutter_scaffold.utils.filesystem": {
        "ensure_dir",
        "copy_dir",
        "write_file",
        "read_file",
        "find_files",
    },
    "flutter_scaffold.utils.network": {
        "NetworkProbe",
        "HTTPProbe",
        "ProbeCache",
        "ProbeResult",
        "ProbeAttempt",
        "Source",
        "SourceType",
        "FailureReason",
        "Region",
        "RegionDetector",
        "probe_network",
        "setup_network_env",
        "MIRRORS",
    },
    "flutter_scaffold.utils.pubget_parser": {
        "parse_pubget_output",
        "map_to_failure_reason",
        "PubGetError",
        "PubGetErrorType",
    },
}


def run_cmd(
    cmd: List[str], cwd: Optional[Path] = None, capture: bool = True
) -> Tuple[int, str, str]:
    """运行命令，返回 (exit_code, stdout, stderr)"""
    print(f"[RUN] {' '.join(cmd)}")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    # 确保 pytest 能找到 flutter_scaffold 包
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

    # Python 子进程：插入 -X utf8 强制 UTF-8 模式
    if cmd and ("python" in cmd[0].lower() or cmd[0].endswith(".py")):
        python_idx = 0
        for i, arg in enumerate(cmd):
            if "python" in arg.lower() or arg.endswith(".py"):
                python_idx = i
                break
        cmd = cmd[: python_idx + 1] + ["-X", "utf8"] + cmd[python_idx + 1 :]

    # 不用 encoding 参数，读 bytes 再手动按 UTF-8 解码（避免子进程输出 GBK 导致乱码）
    result = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=capture, env=env, check=False)

    stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
    stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""

    # 打印时按当前终端实际编码，不可编码字符 replace
    term_enc = sys.stdout.encoding or "utf-8"
    for text in (stdout, stderr):
        if text:
            try:
                sys.stdout.write(text)
            except UnicodeEncodeError:
                safe = text.encode(term_enc, errors="replace").decode(term_enc)
                sys.stdout.write(safe)
            sys.stdout.flush()

    return result.returncode, stdout, stderr


def check_gen_api_docs() -> bool:
    """运行 gen_api_docs.py 并检查 api_index.json 是否有变更"""
    print("\n=== [1/4] 检查 api_index.json 是否最新 ===")

    # 运行生成脚本（不捕获输出，直接跑在控制台，避免编码问题）
    code, out, err = run_cmd(
        [sys.executable, str(ROOT / "scripts" / "gen_api_docs.py")], capture=False
    )
    if code != 0:
        print(f"[FAIL] gen_api_docs.py 执行失败: {err}")
        return False

    # 检查 git diff
    code, out, err = run_cmd(["git", "diff", "--exit-code", "spec/docs/api_index.json"])
    if code == 0:
        print("[OK] api_index.json 无变更，已是最新")
        return True
    if code == 1:
        print("[FAIL] api_index.json 与代码不一致，需运行 gen_api_docs.py 同步")
        print("运行: python scripts/gen_api_docs.py")
        return False
    print(f"[FAIL] git diff 执行异常: {err}")
    return False


def check_version_consistency() -> bool:  # noqa: PLR0912,PLR0915
    """检查版本号一致性（以 version.txt 为权威源）"""
    print("\n=== [2/4] 检查版本号一致性 ===")

    # 读取权威版本号 (version.txt)  # noqa: ERA001
    version_file = ROOT / "version.txt"
    if not version_file.exists():
        print(f"[FAIL] 版本文件不存在: {version_file}")
        return False
    canonical_version = version_file.read_text(encoding="utf-8").strip()
    if not canonical_version:
        print(f"[FAIL] 版本文件为空: {version_file}")
        return False
    if not re.match(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?$", canonical_version):
        print(f"[FAIL] 版本号格式不正确: {canonical_version}")
        return False

    # 验证各文件版本号
    issues = []

    # constants.py 现在 import 自 _version.py（运行时读取 version.txt），检查 import 正确
    constants = SRC_ROOT / "core" / "constants.py"
    constants_content = constants.read_text(encoding="utf-8")
    if "from .._version import __version__" not in constants_content:
        issues.append("constants.py 未从 _version.py 导入版本号")

    # README.md badge
    readme = ROOT / "README.md"
    readme_content = readme.read_text(encoding="utf-8")
    m = re.search(r"Flutter_Scaffold-v([\d.]+)", readme_content)
    readme_version = m.group(1) if m else ""
    if readme_version != canonical_version:
        issues.append(f"README.md 版本号不一致: {readme_version} != {canonical_version}")

    # README.en.md badge
    readme_en = ROOT / "README.en.md"
    readme_en_content = readme_en.read_text(encoding="utf-8")
    m = re.search(r"Flutter_Scaffold-v([\d.]+)", readme_en_content)
    readme_en_version = m.group(1) if m else ""
    if readme_en_version != canonical_version:
        issues.append(f"README.en.md 版本号不一致: {readme_en_version} != {canonical_version}")

    # CHANGELOG.md 最新版本标题（第一个 ## [X.Y.Z] 在 [Unreleased] 之后）
    changelog = ROOT / "CHANGELOG.md"
    changelog_content = changelog.read_text(encoding="utf-8")
    # 找到 [Unreleased] 之后的第一个版本标题
    unreleased_idx = changelog_content.find("## [Unreleased]")
    if unreleased_idx >= 0:
        after_unreleased = changelog_content[unreleased_idx:]
        m = re.search(r"##\s+\[([\d.]+)\]", after_unreleased)
        changelog_version = m.group(1) if m else ""
    else:
        changelog_version = ""
    if changelog_version != canonical_version:
        issues.append(f"CHANGELOG.md 版本号不一致: {changelog_version} != {canonical_version}")

    # pyproject.toml 版本号（dynamic version，从 version.txt 读取）
    pyproject = ROOT / "pyproject.toml"
    pyproject_content = pyproject.read_text(encoding="utf-8")
    # dynamic version 没有直接的 version 字段，检查是否配置了 dynamic + version.txt
    if 'dynamic = ["version"]' not in pyproject_content:
        issues.append('pyproject.toml 未配置 dynamic = ["version"]')
    if 'file = "version.txt"' not in pyproject_content:
        issues.append("pyproject.toml 未配置 version.txt 作为动态版本源")

    # setup.py 版本号
    setup_py = ROOT / "setup.py"
    if setup_py.exists():
        setup_content = setup_py.read_text(encoding="utf-8")
        m = re.search(r'version\s*=\s*"([^"]+)"', setup_content)
        setup_version = m.group(1) if m else ""
        if setup_version != canonical_version:
            issues.append(f"setup.py 版本号不一致: {setup_version} != {canonical_version}")

    # _version.py fallback 版本号
    version_py = SRC_ROOT / "_version.py"
    version_py_content = version_py.read_text(encoding="utf-8")
    m = re.search(r'else\s+"([^"]+)"', version_py_content)
    fallback_version = m.group(1) if m else ""
    if fallback_version != canonical_version:
        issues.append(f"_version.py fallback 版本不一致: {fallback_version} != {canonical_version}")

    if issues:
        print(f"版本号对比: 权威版本={canonical_version}")
        for issue in issues:
            print(f"[FAIL] {issue}")
        return False

    print(f"[OK] 版本号一致: {canonical_version}")
    return True


def check_plan_lint() -> bool:
    """运行 plan_lint_v2.py 检查"""
    print("\n=== [3/4] 运行 plan_lint_v2.py 检查 ===")

    plan_files = [
        ROOT / "Spec" / "plans" / "01-REVIEW-2026-11.md",
        ROOT / "Spec" / "plans" / "02-BACKLOG-REVIEW.md",
        ROOT / "Spec" / "plans" / "03-RISKS-REVIEW.md",
        ROOT / "Spec" / "plans" / "04-DECISIONS-PYTHON.md",
    ]

    for f in plan_files:
        if not f.exists():
            print(f"[FAIL] 计划文件不存在: {f}")
            return False

    code, out, err = run_cmd(
        [sys.executable, str(ROOT / "scripts" / "plan_lint_v2.py"), *[str(f) for f in plan_files]],
        capture=False,
    )

    if code != 0:
        print(f"[FAIL] plan_lint_v2.py 检查失败:\n{err}")
        return False

    print("[OK] plan_lint_v2.py 检查通过")
    return True


def check_exports() -> bool:  # noqa: PLR0912,PLR0915
    """检查导出符号：白名单/黑名单/必需导出

    只检查 ALLOWED_EXPORTS 中定义的模块，忽略内部实现细节。
    只检查模块级定义（不递归进入函数/类内部）。
    """
    print("\n=== [4/4] 检查导出符号白名单/黑名单/必需导出 ===")

    # 只检查 ALLOWED_EXPORTS 中定义的模块
    allowed_modules = set(ALLOWED_EXPORTS.keys())

    # 收集所有实际导出（只检查 ALLOWED_EXPORTS 中定义的模块）
    actual_exports: Dict[str, Set[str]] = {}

    for py_file in SRC_ROOT.rglob("*.py"):
        if "__pycache__" in py_file.parts or py_file.name.startswith("test_"):
            continue

        try:
            source = py_file.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(py_file))
        except Exception as e:
            print(f"[WARN] 解析失败 {py_file}: {e}")
            continue

        # 获取模块名
        try:
            module_name = (
                py_file.relative_to(SRC_ROOT.parent).with_suffix("").as_posix().replace("/", ".")
            )
        except ValueError:
            # 文件不在 SRC_ROOT 下，跳过
            continue

        # 只检查 ALLOWED_EXPORTS 中定义的模块
        if module_name not in ALLOWED_EXPORTS:
            continue

        # 只遍历模块级节点（tree.body），不递归进入函数/类内部
        # 但需要处理模块级的 If 语句（如 console 的条件定义）
        # 通过默认参数绑定 module_name，避免闭包晚绑定（B023）
        def process_module_node(node, module_name=module_name):
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and not node.name.startswith("_"):
                actual_exports.setdefault(module_name, set()).add(node.name)
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                actual_exports.setdefault(module_name, set()).add(node.name)
                # 类的方法也是模块级导出的一部分
                for item in node.body:
                    if isinstance(
                        item, (ast.FunctionDef, ast.AsyncFunctionDef)
                    ) and not item.name.startswith("_"):
                        actual_exports.setdefault(module_name, set()).add(
                            f"{node.name}.{item.name}"
                        )
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and not target.id.startswith("_"):
                        actual_exports.setdefault(module_name, set()).add(target.id)
            elif isinstance(node, ast.If):
                # 处理模块级 if/else 语句中的赋值（如 console 的条件定义）
                for stmt in node.body:
                    process_module_node(stmt)
                for stmt in node.orelse:
                    process_module_node(stmt)

        for node in tree.body:
            process_module_node(node)

    # 检查黑名单
    violations = []
    for mod, symbols in actual_exports.items():
        for sym in symbols:
            if sym in FORBIDDEN_EXPORTS:
                violations.append(f"[FORBIDDEN] {mod}.{sym} 在黑名单中")
            # 检查模块级黑名单
            for forbidden in FORBIDDEN_EXPORTS:
                if forbidden.startswith(mod + ".") or forbidden == sym:
                    violations.append(f"[FORBIDDEN] {mod}.{sym} 匹配黑名单: {forbidden}")  # noqa: PERF401

    # 检查必需导出
    missing = []
    for mod, required in REQUIRED_EXPORTS.items():
        actual = actual_exports.get(mod, set())
        for req in required:
            if req not in actual:
                missing.append(f"[MISSING] {mod}.{req} 必需但未导出")  # noqa: PERF401

    # 检查白名单外的导出（警告但不阻塞，除非严格模式）
    extra = []
    for mod, symbols in actual_exports.items():
        allowed = ALLOWED_EXPORTS.get(mod, set())
        for sym in symbols:
            if sym not in allowed and sym not in FORBIDDEN_EXPORTS:
                extra.append(f"[EXTRA] {mod}.{sym} 不在白名单中")  # noqa: PERF401

    if violations:
        print("[FAIL] 发现黑名单违规:")
        for v in violations:
            print(f"  {v}")
        return False

    if missing:
        print("[FAIL] 缺少必需导出:")
        for m in missing:
            print(f"  {m}")
        return False

    if STRICT_MODE and extra:
        print("[FAIL] 严格模式：发现未授权导出:")
        for e in extra:
            print(f"  {e}")
        return False
    if extra:
        print("[WARN] 发现未授权导出（非严格模式下仅警告）:")
        for e in extra:
            print(f"  {e}")

    print("[OK] 导出符号检查通过")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="CI 守门统一入口 - 严格模式")
    parser.add_argument(
        "--skip-tests", action="store_true", help="跳过 pytest 运行（仅运行守门检查）"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("CI 守门统一入口 - 严格模式")
    print("=" * 60)

    checks: list[tuple[str, bool]] = []

    def finish() -> int:
        """把 ci_guards 检查结果写入临时 JSON，供统一汇总读取"""
        write_results(
            "ci_guards",
            passed=sum(1 for _, ok in checks if ok),
            failed=sum(1 for _, ok in checks if not ok),
        )
        return 0 if all(ok for _, ok in checks) else 1

    # 1. pytest 测试（可选跳过）
    if not args.skip_tests:
        print("\n=== [0/4] 运行 pytest 测试 ===")
        code, out, err = run_cmd([sys.executable, "-m", "pytest", "tests/", "-m", "not slow", "-q"])
        checks.append(("pytest", code == 0))
        if code != 0:
            print("[FAIL] pytest 失败")
            finish()
            return 1
        print("[OK] pytest 通过")

    # 1. gen_api_docs + git diff
    ok = check_gen_api_docs()
    checks.append(("gen_api_docs", ok))
    if not ok:
        finish()
        return 1

    # 2. 版本一致性
    ok = check_version_consistency()
    checks.append(("version_consistency", ok))
    if not ok:
        finish()
        return 1

    # 2. plan_lint
    ok = check_plan_lint()
    checks.append(("plan_lint", ok))
    if not ok:
        finish()
        return 1

    # 3. 导出符号检查
    ok = check_exports()
    checks.append(("exports", ok))
    if not ok:
        finish()
        return 1

    finish()

    print("\n" + "=" * 60)
    print("[OK] 所有 CI 守门检查通过")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    import tomllib
    import re

    code = main()
    # 末尾打印统一汇总（位置：[OK] 所有 CI 守门检查通过 之后）。
    # 诚实性由 result_collector 时效戳保证：commit 场景 hooks 段无新鲜数据时
    # 如实显示 not collected（钩子状态见上方 pre-commit 表），绝不冒充本次结果。
    # 退出码只由自身检查决定，防止内外层循环投毒。
    print_summary()
    sys.exit(code)
