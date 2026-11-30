#!/usr/bin/env python3
"""
Clean Architecture 模板看门狗测试

验证：
1. 模板目录结构完整
2. 必需配置文件存在
3. skel/ 目录包含 Clean Architecture 分层结构
4. pubspec_deps.yaml 包含 Clean Architecture 所需依赖
5. modules.yaml 定义了核心模块
"""

import yaml
from pathlib import Path


ROOT = Path(__file__).parent.parent
TEMPLATE_DIR = ROOT / "templates" / "clean_architecture"
MANIFEST = TEMPLATE_DIR / "manifest.yaml"
STRUCTURE = TEMPLATE_DIR / "structure.yaml"
PUBSPEC_DEPS = TEMPLATE_DIR / "pubspec_deps.yaml"
MODULES = TEMPLATE_DIR / "modules.yaml"
SKEL_DIR = TEMPLATE_DIR / "skel"


def test_template_dir_exists():
    """模板目录存在"""
    assert TEMPLATE_DIR.exists(), "templates/clean_architecture/ 不存在"
    assert TEMPLATE_DIR.is_dir(), "templates/clean_architecture/ 不是目录"


def test_manifest_exists_and_valid():
    """manifest.yaml 存在且格式正确"""
    assert MANIFEST.exists(), "manifest.yaml 不存在"
    
    with open(MANIFEST, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert data["name"] == "clean_architecture"
    assert "version" in data
    assert "description" in data
    assert "author" in data
    assert "min_flutter_version" in data
    assert "min_dart_version" in data
    assert "platforms" in data
    assert isinstance(data["platforms"], list)
    assert "modules" in data


def test_structure_exists_and_valid():
    """structure.yaml 存在且包含 Clean Architecture 分层"""
    assert STRUCTURE.exists(), "structure.yaml 不存在"
    
    with open(STRUCTURE, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert "structure" in data
    structure = data["structure"]
    
    # Clean Architecture 核心层
    lib = structure.get("lib", {})
    assert "core" in lib, "缺少 core 层"
    assert "data" in lib, "缺少 data 层"
    assert "domain" in lib, "缺少 domain 层"
    assert "presentation" in lib, "缺少 presentation 层"
    
    # core 子层
    core = lib.get("core", {})
    assert "config" in core or "config" in [k for k in core.keys()], "core 缺少 config"
    
    # data 子层
    data_layer = lib.get("data", {})
    assert "repositories" in data_layer or "datasources" in data_layer, "data 缺少 repositories/datasources"
    
    # domain 子层
    domain = lib.get("domain", {})
    assert "entities" in domain, "domain 缺少 entities"
    assert "repositories" in domain, "domain 缺少 repositories (接口)"
    assert "usecases" in domain, "domain 缺少 usecases"
    
    # presentation 子层
    presentation = lib.get("presentation", {})
    assert "pages" in presentation or "widgets" in presentation or "bloc" in presentation, "presentation 缺少 pages/widgets/bloc"
    
    # Spec 目录
    assert "Spec" in structure, "缺少 Spec 目录"
    
    # Windows runner
    assert "windows" in structure, "缺少 windows 目录"


def test_pubspec_deps_exists_and_valid():
    """pubspec_deps.yaml 存在且包含 Clean Architecture 依赖"""
    assert PUBSPEC_DEPS.exists(), "pubspec_deps.yaml 不存在"
    
    with open(PUBSPEC_DEPS, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    deps = data.get("dependencies", {})
    dev_deps = data.get("dev_dependencies", {})
    
    # 核心依赖
    assert "flutter" in deps
    assert "equatable" in deps, "缺少 equatable (实体对比)"
    assert "dartz" in deps or "fpdart" in deps, "缺少函数式编程库 (Either/Option)"
    assert "get_it" in deps or "injectable" in deps, "缺少依赖注入"
    assert "flutter_bloc" in deps or "bloc" in deps, "缺少 Bloc/Cubit"
    
    # 可选：数据库、网络
    # assert "drift" in deps or "sqflite" in deps, "缺少本地存储"
    # assert "dio" in deps, "缺少网络库"
    
    # dev_dependencies
    assert "flutter_test" in dev_deps
    assert "flutter_lints" in dev_deps
    assert "bloc_test" in dev_deps or "mocktail" in dev_deps, "缺少测试工具"


def test_modules_exists_and_valid():
    """modules.yaml 存在且定义了核心模块"""
    assert MODULES.exists(), "modules.yaml 不存在"
    
    with open(MODULES, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    assert "modules" in data
    modules = data["modules"]
    assert isinstance(modules, list)
    assert len(modules) > 0, "至少定义一个模块"
    
    # 检查模块结构
    for module in modules:
        assert "name" in module
        assert "path" in module
        assert "description" in module


def test_skel_directory_structure():
    """skel/ 目录包含 Clean Architecture 文件结构"""
    assert SKEL_DIR.exists(), "skel/ 目录不存在"
    
    # 核心层文件
    core_dir = SKEL_DIR / "lib" / "core"
    assert core_dir.exists(), "skel/lib/core 不存在"
    
    # domain 层
    domain_dir = SKEL_DIR / "lib" / "domain"
    assert domain_dir.exists(), "skel/lib/domain 不存在"
    assert (domain_dir / "entities").exists(), "domain/entities 不存在"
    assert (domain_dir / "repositories").exists(), "domain/repositories 不存在"
    assert (domain_dir / "usecases").exists(), "domain/usecases 不存在"
    
    # data 层
    data_dir = SKEL_DIR / "lib" / "data"
    assert data_dir.exists(), "skel/lib/data 不存在"
    assert (data_dir / "repositories").exists(), "data/repositories 不存在"
    assert (data_dir / "datasources").exists(), "data/datasources 不存在"
    assert (data_dir / "models").exists(), "data/models 不存在"
    
    # presentation 层
    presentation_dir = SKEL_DIR / "lib" / "presentation"
    assert presentation_dir.exists(), "skel/lib/presentation 不存在"
    
    # Spec 目录
    spec_dir = SKEL_DIR / "Spec"
    assert spec_dir.exists(), "skel/Spec 不存在"
    
    # Windows runner
    windows_dir = SKEL_DIR / "windows" / "runner"
    assert windows_dir.exists(), "skel/windows/runner 不存在"


def test_domain_entities_template():
    """domain/entities 包含基础实体模板"""
    entities_dir = SKEL_DIR / "lib" / "domain" / "entities"
    assert entities_dir.exists()
    
    # 至少有一个实体模板文件
    entity_files = list(entities_dir.glob("*.dart.j2"))
    assert len(entity_files) > 0, "domain/entities 无模板文件"


def test_usecases_template():
    """domain/usecases 包含用例模板"""
    usecases_dir = SKEL_DIR / "lib" / "domain" / "usecases"
    assert usecases_dir.exists()
    
    usecase_files = list(usecases_dir.glob("*.dart.j2"))
    assert len(usecase_files) > 0, "domain/usecases 无模板文件"


def test_repository_interfaces():
    """domain/repositories 包含仓库接口模板"""
    repo_dir = SKEL_DIR / "lib" / "domain" / "repositories"
    assert repo_dir.exists()
    
    repo_files = list(repo_dir.glob("*.dart.j2"))
    assert len(repo_files) > 0, "domain/repositories 无模板文件"


def test_data_repositories_impl():
    """data/repositories 包含仓库实现模板"""
    repo_dir = SKEL_DIR / "lib" / "data" / "repositories"
    assert repo_dir.exists()
    
    repo_files = list(repo_dir.glob("*.dart.j2"))
    assert len(repo_files) > 0, "data/repositories 无模板文件"


def test_datasources_templates():
    """data/datasources 包含数据源模板"""
    ds_dir = SKEL_DIR / "lib" / "data" / "datasources"
    assert ds_dir.exists()
    
    # 本地和远程数据源
    local_files = list((ds_dir / "local").glob("*.dart.j2")) if (ds_dir / "local").exists() else []
    remote_files = list((ds_dir / "remote").glob("*.dart.j2")) if (ds_dir / "remote").exists() else []
    
    # 至少有其中一种
    assert len(local_files) + len(remote_files) > 0, "data/datasources 无模板文件"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v", "-x"])