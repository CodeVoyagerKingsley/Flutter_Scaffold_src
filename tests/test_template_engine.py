#!/usr/bin/env python3
"""core/template_engine.py 覆盖率测试

覆盖：_build_context 全字段（含 getattr 兜底默认值）、render_string 成功/失败、
render_file 成功/失败（tmp_path 真实文件）。
"""

import pytest

from flutter_scaffold.core.config import ProjectConfig
from flutter_scaffold.core.exceptions import TemplateRenderError
from flutter_scaffold.core.template_engine import TemplateEngine


def make_config(**overrides):
    base = {
        "name": "demo_app",
        "organization": "com.example",
        "display_name": "Demo App",
        "version": "1.3.0+5",
    }
    base.update(overrides)
    return ProjectConfig(**base)


class TestBuildContext:
    def test_core_keys(self):
        ctx = TemplateEngine(make_config()).context
        assert ctx["project_name"] == "demo_app"
        assert ctx["ProjectName"] == "DemoApp"  # PascalCase 属性
        assert ctx["organization"] == "com.example"
        assert ctx["display_name"] == "Demo App"
        assert ctx["version"] == "1.3.0+5"

    def test_version_components(self):
        ctx = TemplateEngine(make_config()).context
        assert ctx["version_name"] == "1.3.0"
        assert ctx["version_code"] == 1  # 独立字段，默认 1（非 +build 部分）
        assert ctx["version_major"] == 1
        assert ctx["version_minor"] == 3
        assert ctx["version_patch"] == 0
        assert ctx["version_build"] == 5  # +build 部分进 version_build

    def test_windows_derived_from_org(self):
        """windows_* 由 __post_init__ 从 organization/display_name 派生"""
        ctx = TemplateEngine(make_config()).context
        assert ctx["windows_company_name"] == "example"  # org_parts[-1]
        assert ctx["windows_product_name"] == "Demo App"
        assert "Copyright © 2026 example." in ctx["windows_legal_copyright"]
        assert ctx["windows_file_description"] == "Demo App"

    def test_windows_getattr_fallback(self):
        """_build_context 的 getattr 兜底分支：config 缺少 windows_* 属性时走默认值"""
        from types import SimpleNamespace

        # 只给基础属性，不含 windows_*（模拟字段缺失场景，覆盖 getattr 默认分支）
        slim = SimpleNamespace(
            name="slim",
            project_name_pascal="Slim",
            organization="org.only",
            display_name="Slim App",
            version="2.0.0",
            version_name="2.0.0",
            version_code=1,
            version_major=2,
            version_minor=0,
            version_patch=0,
            version_build=1,
            uac_level="asInvoker",
        )
        ctx = TemplateEngine(slim).context
        assert ctx["windows_company_name"] == "Company"  # getattr 兜底
        assert ctx["windows_product_name"] == "Slim App"  # 兜底 = display_name
        assert "Copyright ©" in ctx["windows_legal_copyright"]
        assert ctx["windows_file_description"] == "Slim App"


class TestRenderString:
    def test_success(self):
        engine = TemplateEngine(make_config())
        assert engine.render_string("Hello {{ project_name }}") == "Hello demo_app"

    def test_pascal_render(self):
        engine = TemplateEngine(make_config())
        assert engine.render_string("class {{ ProjectName }} {}") == "class DemoApp {}"

    def test_error_wrapped(self):
        engine = TemplateEngine(make_config())
        with pytest.raises(TemplateRenderError) as exc_info:
            engine.render_string("{{ unclosed ")
        assert "模板渲染失败" in str(exc_info.value)
        assert isinstance(exc_info.value.__cause__, Exception)


class TestRenderFile:
    def test_success_creates_parent_dirs(self, tmp_path):
        engine = TemplateEngine(make_config())
        src = tmp_path / "src" / "t.j2"
        src.parent.mkdir(parents=True)
        src.write_text("app: {{ project_name }}\n", encoding="utf-8")
        dst = tmp_path / "deep" / "nested" / "out.yaml"
        engine.render_file(src, dst)
        assert dst.read_text(encoding="utf-8") == "app: demo_app\n"  # 父目录自动创建

    def test_missing_src_wrapped(self, tmp_path):
        engine = TemplateEngine(make_config())
        with pytest.raises(TemplateRenderError) as exc_info:
            engine.render_file(tmp_path / "nope.j2", tmp_path / "out.txt")
        assert "文件渲染失败" in str(exc_info.value)
