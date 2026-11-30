#!/usr/bin/env python3
"""
Minimal Counter 模板看门狗测试

验证：
1. 模板目录结构完整
2. 必需配置文件存在
3. skel/ 目录包含最小计数器应用结构
4. pubspec_deps.yaml 仅包含必要依赖
4. modules.yaml 为空或仅基础模块
"""

import yaml
from pathlib import Path


ROOT = Path(__file__).parent.parent
TEMPLATE_DIR = ROOT / "templates" / "minimal_counter"
MANIFEST = TEMPLATE_DIR / "manifest.yaml"
STRUCTURE = TEMPLATE_DIR / "structure.yaml"
PUBSPEC_DEPS = TEMPLATE_DIR / "pubspec_deps.yaml"
MODULES = TEMPLATE_DIR / "modules.yaml"
SKEL_DIR = TEMPLATE_DIR / "skel"


def test_template_dir_exists():
    """模板目录存在"""
    assert TEMPLATE_DIR.exists(), "templates/minimal_counter/ 不存在"
    assert TEMPLATE_DIR.is_dir(), "templates/minimal_counter/ 不是目录"


def test_manifest_exists_and_valid():
    """manifest.yaml 存在且格式正确"""
    assert MANIFEST.exists(), "manifest.yaml 不存在"
    
    with open(MANIFEST, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert data["name"] == "minimal_counter"
    assert "version" in data
    assert "description" in data
    assert "author" in data
    assert "min_flutter_version" in data
    assert "min_dart_version" in data
    assert "platforms" in data
    assert isinstance(data["platforms"], list)
    # minimal_counter 模块应为空
    assert "modules" in data
    assert data["modules"] == []


def test_structure_exists_and_valid():
    """structure.yaml 存在且包含最小结构"""
    assert STRUCTURE.exists(), "structure.yaml 不存在"
    
    with open(STRUCTURE, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert "structure" in data
    structure = data["structure"]
    
    # 最小结构：lib + main.dart + counter page
    lib = structure.get("lib", {})
    assert "main.dart" in str(lib) or "views" in lib or "pages" in lib, "缺少主页面结构"
    
    # Spec 目录（保持文档体系）
    assert "Spec" in structure, "缺少 Spec 目录"
    
    # Windows runner
    assert "windows" in structure, "缺少 windows 目录"


def test_pubspec_deps_minimal():
    """pubspec_deps.yaml 仅包含必要依赖"""
    assert PUBSPEC_DEPS.exists(), "pubspec_deps.yaml 不存在"
    
    with open(PUBSPEC_DEPS, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    deps = data.get("dependencies", {})
    dev_deps = data.get("dev_dependencies", {})
    
    # 必须有 flutter
    assert "flutter" in deps
    
    # 最小依赖：仅 provider 状态管理
    assert "provider" in deps, "缺少 provider"
    
    # 不应有过多依赖
    assert "equatable" not in deps, "minimal 不应有 equatable"
    assert "dartz" not in deps and "fpdart" not in deps, "minimal 不应有函数式库"
    assert "get_it" not in deps and "injectable" not in deps, "minimal 不应有 DI"
    assert "flutter_bloc" not in deps and "bloc" not in deps, "minimal 不应有 Bloc"
    assert "drift" not in deps, "minimal 不应有数据库"
    assert "dio" not in deps, "minimal 不应有网络库"
    assert "flutter_svg" not in deps, "minimal 不应有 SVG"
    assert "window_manager" not in deps, "minimal 不应有窗口管理"
    
    # dev_dependencies 基础
    assert "flutter_test" in dev_deps
    assert "flutter_lints" in dev_deps


def test_modules_empty():
    """modules.yaml 为空"""
    assert MODULES.exists(), "modules.yaml 不存在"
    
    with open(MODULES, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert "modules" in data
    assert data["modules"] == [], "minimal_counter 模块应为空"


def test_skel_structure_minimal():
    """skel/ 目录包含最小计数器结构"""
    assert SKEL_DIR.exists(), "skel/ 目录不存在"
    
    # lib 目录
    lib_dir = SKEL_DIR / "lib"
    assert lib_dir.exists(), "skel/lib 不存在"
    
    # main.dart 模板
    main_file = lib_dir / "main.dart.j2"
    assert main_file.exists(), "skel/lib/main.dart.j2 不存在"
    
    # counter page 模板
    views_dir = lib_dir / "views"
    assert views_dir.exists(), "skel/lib/views 不存在"
    
    counter_file = views_dir / "counter_page.dart.j2"
    assert counter_file.exists(), "skel/lib/views/counter_page.dart.j2 不存在"
    
    # counter viewmodel
    viewmodels_dir = lib_dir / "viewmodels"
    assert viewmodels_dir.exists(), "skel/lib/viewmodels 不存在"
    
    counter_vm_file = viewmodels_dir / "counter_viewmodel.dart.j2"
    assert counter_vm_file.exists(), "skel/lib/viewmodels/counter_viewmodel.dart.j2 不存在"
    
    # Spec 目录
    spec_dir = SKEL_DIR / "Spec"
    assert spec_dir.exists(), "skel/Spec 不存在"
    
    # Windows runner
    windows_dir = SKEL_DIR / "windows" / "runner"
    assert windows_dir.exists(), "skel/windows/runner 不存在"


def test_main_dart_template():
    """main.dart.j2 包含必要占位符"""
    main_file = SKEL_DIR / "lib" / "main.dart.j2"
    content = main_file.read_text(encoding="utf-8")
    
    # 必须包含关键占位符
    assert "{{ProjectName}}" in content
    assert "{{Organization}}" in content
    assert "{{DisplayName}}" in content
    assert "runApp" in content
    assert "ProviderScope" in content or "ChangeNotifierProvider" in content
    assert "MaterialApp" in content


def test_counter_page_template():
    """counter_page.dart.j2 包含必要结构"""
    counter_file = SKEL_DIR / "lib" / "views" / "counter_page.dart.j2"
    content = counter_file.read_text(encoding="utf-8")
    
    assert "{{ProjectName}}" in content
    assert "Consumer" in content or "ChangeNotifierProvider" in content
    assert "FloatingActionButton" in content
    assert "Text" in content
    assert "CounterViewModel" in content


def test_counter_viewmodel_template():
    """counter_viewmodel.dart.j2 包含必要结构"""
    vm_file = SKEL_DIR / "lib" / "viewmodels" / "counter_viewmodel.dart.j2"
    content = vm_file.read_text(encoding="utf-8")
    
    assert "{{ProjectName}}" in content
    assert "ChangeNotifier" in content
    assert "notifyListeners" in content
    assert "increment" in content.lower() or "add" in content.lower()
    assert "int" in content


def test_spec_templates():
    """Spec/ 目录包含文档模板"""
    spec_dir = SKEL_DIR / "Spec"
    
    required_specs = [
        "00-INDEX.md.j2",
        "01-STATE.md.j2",
        "02-DECISIONS.md.j2",
        "03-NEVER-RETRY.md.j2",
        "AI_SESSION_BOOTSTRAP.md.j2",
    ]
    
    for spec in required_specs:
        assert (spec_dir / spec).exists(), f"Spec/{spec} 不存在"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v", "-x"])