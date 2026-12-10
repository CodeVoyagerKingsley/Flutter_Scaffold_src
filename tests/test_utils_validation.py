#!/usr/bin/env python3
"""utils/validation.py 覆盖率提升测试 - 目标 60%+

覆盖：validate_version、validate_path、validate_url、
to_pascal_case、to_snake_case、validate_project_name、
validate_reverse_domain、validate_version_string。
"""

import pytest

from flutter_scaffold.utils.validation import (
    validate_version,
    validate_path,
    validate_url,
    to_pascal_case,
    to_snake_case,
    validate_project_name,
    validate_reverse_domain,
    validate_version_string,
)


class TestValidateVersion:
    """validate_version 测试"""

    def test_valid_versions(self):
        """合法版本号应返回 True"""
        valid_versions = [
            "1.0.0",
            "3.24.0",
            "2.1.0+1",
            "3.24.0-beta",
            "3.24.0-beta+1",
            "3.24.0-beta.1",
            "1.0.0-alpha.1",
            "0.0.1",
            "0.0.0",
        ]
        for v in valid_versions:
            assert validate_version(v) is True, f"Expected {v!r} to be valid"

    def test_invalid_versions(self):
        """非法版本号应返回 False"""
        invalid_versions = [
            "1.0",           # 缺少第三段
            "v1.0.0",        # 带前缀
            "1.0.0.0",       # 四段
            "abc",           # 非数字
            "",              # 空字符串
            "1.2",           # 只有两段
            "1.0.0-",        # 连字符后空
            "1.0.0-!",       # 特殊字符
            "1..0",          # 双点
            "1..0.0",        # 双点
        ]
        for v in invalid_versions:
            assert validate_version(v) is False, f"Expected {v!r} to be invalid"


class TestValidatePath:
    """validate_path 测试"""

    def test_valid_existing_path(self, tmp_path):
        """既有目录应返回 True"""
        assert validate_path(str(tmp_path)) is True
        assert validate_path(str(tmp_path), must_exist=True) is True
        assert validate_path(str(tmp_path), must_be_dir=True) is True

    def test_nonexistent_path(self, tmp_path):
        """不存在的路径应返回 True（可选参数）"""
        p = tmp_path / "nonexistent"
        assert validate_path(str(p)) is True
        assert validate_path(str(p), must_exist=True) is False

    def test_nonexistent_as_dir(self, tmp_path):
        """不存在的路径作为目录应返回 False"""
        p = tmp_path / "nonexistent"
        assert validate_path(str(p), must_be_dir=True) is False

    def test_file_as_dir(self, tmp_path):
        """文件路径作为目录参数应返回 False"""
        f = tmp_path / "file.txt"
        f.write_text("x")
        assert validate_path(str(f), must_be_dir=True) is False

    def test_nonexistent_file_as_dir(self, tmp_path):
        """不存在的文件作为目录参数应返回 False"""
        f = tmp_path / "file.txt"
        assert validate_path(str(f), must_be_dir=True) is False


class TestValidateUrl:
    """validate_url 测试"""

    def test_valid_urls(self):
        """合法 URL 应返回 True"""
        valid_urls = [
            "http://example.com",
            "https://example.com",
            "https://example.com/path",
            "https://example.com:8080/path?a=1",
            "https://sub.domain.com/path/to/resource",
        ]
        for u in valid_urls:
            assert validate_url(u) is True, f"Expected {u!r} to be valid"

    def test_invalid_urls(self):
        """非法 URL 应返回 False"""
        invalid_urls = [
            "",
            "ftp://example.com",
            "http://",
            "://example.com",
            "notaurl",
            "http://",  # 只有协议
            "htp://example.com",  # 拼写错误
        ]
        for u in invalid_urls:
            assert validate_url(u) is False, f"Expected {u!r} to be invalid"


class TestToPascalCase:
    """to_pascal_case 测试"""

    def test_snake_to_pascal(self):
        assert to_pascal_case("hello_world") == "HelloWorld"
        assert to_pascal_case("my_project_name") == "MyProjectName"
        assert to_pascal_case("a") == "A"
        assert to_pascal_case("") == ""


class TestToSnakeCase:
    """to_snake_case 测试"""

    def test_pascal_to_snake(self):
        assert to_snake_case("HelloWorld") == "hello_world"
        assert to_snake_case("MyProjectName") == "my_project_name"
        assert to_snake_case("A") == "a"
        assert to_snake_case("") == ""


class TestValidateProjectName:
    """validate_project_name 测试"""

    def test_valid_names(self):
        for name in ["my_app", "test", "a", "abc_def_123"]:
            assert validate_project_name(name) is True

    def test_invalid_names(self):
        for name in ["MyApp", "123abc", "-test", "test-name", "", "test name"]:
            assert validate_project_name(name) is False


class TestValidateReverseDomain:
    """validate_reverse_domain 测试"""

    def test_valid_domains(self):
        for domain in ["com.example", "com.example.myapp", "io.github.user", "a.b.c"]:
            assert validate_reverse_domain(domain) is True

    def test_invalid_domains(self):
        for domain in ["", "example", "Com.Example", "a..b", "-example.com", "example."]:
            assert validate_reverse_domain(domain) is False


class TestValidateVersionString:
    """validate_version_string 测试"""

    def test_valid(self):
        assert validate_version_string("1.0.0") is True
        assert validate_version_string("3.24.0+1") is True

    def test_invalid(self):
        assert validate_version_string("1.0") is False
        assert validate_version_string("") is False