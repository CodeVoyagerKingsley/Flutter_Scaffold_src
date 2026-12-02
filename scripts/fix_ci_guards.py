import re

with open('scripts/ci_guards.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the check_exports function and replace it
old_func_start = 'def check_exports() -> bool:'
old_func_end = 'def main() -> int:'

start_idx = content.index(old_func_start)
end_idx = content.index(old_func_end, start_idx)

new_func = '''def check_exports() -> bool:
    """检查导出符号：白名单/黑名单/必需导出
    
    只检查 ALLOWED_EXPORTS 中定义的模块，忽略内部实现细节。
    只检查模块级定义（不递归进入函数/类内部）。
    """
    print("\\n=== [4/4] 检查导出符号白名单/黑名单/必需导出 ===")
    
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
            module_name = py_file.relative_to(SRC_ROOT.parent).with_suffix("").as_posix().replace("/", ".")
        except ValueError:
            # 文件不在 SRC_ROOT 下，跳过
            continue
        
        # 只检查 ALLOWED_EXPORTS 中定义的模块
        if module_name not in ALLOWED_EXPORTS:
            continue
        
        # 只遍历模块级节点（tree.body），不递归进入函数/类内部
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                actual_exports.setdefault(module_name, set()).add(node.name)
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                actual_exports.setdefault(module_name, set()).add(node.name)
                # 类的方法也是模块级导出的一部分
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not item.name.startswith("_"):
                        actual_exports.setdefault(module_name, set()).add(f"{node.name}.{item.name}")
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and not target.id.startswith("_"):
                        actual_exports.setdefault(module_name, set()).add(target.id)
    
    # 检查黑名单
    violations = []
    for mod, symbols in actual_exports.items():
        for sym in symbols:
            if sym in FORBIDDEN_EXPORTS:
                violations.append(f"[FORBIDDEN] {mod}.{sym} 在黑名单中")
            # 检查模块级黑名单
            for forbidden in FORBIDDEN_EXPORTS:
                if forbidden.startswith(mod + ".") or forbidden == sym:
                    violations.append(f"[FORBIDDEN] {mod}.{sym} 匹配黑名单: {forbidden}")
    
    # 检查必需导出
    missing = []
    for mod, required in REQUIRED_EXPORTS.items():
        actual = actual_exports.get(mod, set())
        for req in required:
            if req not in actual:
                missing.append(f"[MISSING] {mod}.{req} 必需但未导出")
    
    # 检查白名单外的导出（警告但不阻塞，除非严格模式）
    extra = []
    for mod, symbols in actual_exports.items():
        allowed = ALLOWED_EXPORTS.get(mod, set())
        for sym in symbols:
            if sym not in allowed and sym not in FORBIDDEN_EXPORTS:
                extra.append(f"[EXTRA] {mod}.{sym} 不在白名单中")
    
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
    elif extra:
        print("[WARN] 发现未授权导出（非严格模式下仅警告）:")
        for e in extra:
            print(f"  {e}")
    
    print("[OK] 导出符号检查通过")
    return True


'''

new_content = content[:start_idx] + new_func + content[end_idx:]

with open('scripts/ci_guards.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print('Done')