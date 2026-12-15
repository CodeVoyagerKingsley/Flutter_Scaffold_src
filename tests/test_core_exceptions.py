#!/usr/bin/env python3
"""core/exceptions.py 覆盖率测试

覆盖：全部 8 个异常类的属性、错误码、继承链与默认值。
"""

import pytest

from flutter_scaffold.core.exceptions import (
    CommandError,
    DependencyError,
    FilesystemError,
    ScaffoldError,
    TemplateError,
    TemplateNotFoundError,
    TemplateRenderError,
    UserCancelledError,
    ValidationError,
)


class TestScaffoldError:
    def test_message_and_code(self):
        err = ScaffoldError("出错了", "CUSTOM_CODE")
        assert err.message == "出错了"
        assert err.code == "CUSTOM_CODE"
        assert str(err) == "出错了"
        assert isinstance(err, Exception)

    def test_default_code(self):
        assert ScaffoldError("x").code == "SCAFFOLD_ERROR"


class TestSubclasses:
    def test_template_error(self):
        err = TemplateError("模板坏了", "my_template")
        assert err.code == "TEMPLATE_ERROR"
        assert err.template_name == "my_template"
        assert isinstance(err, ScaffoldError)

    def test_template_not_found(self):
        err = TemplateNotFoundError("missing_tpl")
        assert err.code == "TEMPLATE_ERROR"
        assert err.template_name == "missing_tpl"
        assert "missing_tpl" in str(err)
        assert isinstance(err, TemplateError)  # 继承链：NotFound → TemplateError

    def test_validation_error(self):
        err = ValidationError("名字不合法", "name")
        assert err.code == "VALIDATION_ERROR"
        assert err.field == "name"
        assert isinstance(err, ScaffoldError)

    def test_template_render_error(self):
        err = TemplateRenderError("渲染崩了", "main.dart.j2")
        assert err.template_name == "main.dart.j2"  # 复用 TemplateError 字段
        assert err.code == "TEMPLATE_ERROR"

    def test_command_error(self):
        err = CommandError("命令失败", "flutter pub get", 1)
        assert err.code == "COMMAND_ERROR"
        assert err.command == "flutter pub get"
        assert err.return_code == 1

    def test_command_error_defaults(self):
        err = CommandError("x")
        assert err.command == ""
        assert err.return_code == -1

    def test_dependency_error(self):
        err = DependencyError("缺依赖", "rich")
        assert err.code == "DEPENDENCY_ERROR"
        assert err.package == "rich"

    def test_filesystem_error(self):
        err = FilesystemError("路径有问题", "D:/out")
        assert err.code == "FILESYSTEM_ERROR"
        assert err.path == "D:/out"

    def test_user_cancelled_default_message(self):
        err = UserCancelledError()
        assert err.code == "USER_CANCELLED"
        assert err.message == "用户取消操作"

    def test_user_cancelled_custom_message(self):
        assert UserCancelledError("不干了").message == "不干了"

    @pytest.mark.parametrize(
        "cls",
        [
            TemplateError,
            TemplateNotFoundError,
            ValidationError,
            TemplateRenderError,
            CommandError,
            DependencyError,
            FilesystemError,
            UserCancelledError,
        ],
    )
    def test_all_inherit_scaffold_error(self, cls):
        assert issubclass(cls, ScaffoldError)
