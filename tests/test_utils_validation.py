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
        for v in ["1.0.0", "3.24.0", "2.1.0+1", "3.24.0-beta+5", "0.0.1-alpha"]:
            assert validate_version(v) is True

    def test_invalid_versions(self):
        for v in ["1.0", "v1.0.0", "1.0.0.0", "abc", "", "1.2", "3.24.0-beta"]:
            assert validate_version(v) is False


class TestValidatePath:
    """validate_path 测试"""

    def test_valid_existing_path(self, tmp_path):
        assert validate_path(str(tmp_path)) is True
        assert validate_path(str(tmp_path), must_exist=True) is True
        assert validate_path(str(tmp_path), only_directories=True) is True

    def test_nonexistent_path(self, tmp_path):
        p = tmp_path / "nonexistent"
        assert validate_path(str(p)) is True
        assert validate_path(str(p), must_exist=True) is False

    def test_nonexistent_as_dir(self, tmp_path):
        p = tmp_path / "notadir"
        p.mkdir()
        assert validate_path(str(p), only_directories=True) is True

    def test_nonexistent_as_dir_fail(self, tmp_path):
        p = tmp_path / "notadir"
        p.mkdir()
        p.rmdir()
        assert validate_path(str(p), only_directories=True) is False

    def test_file_as_dir(self, tmp_path):
        f = tmp_path / "file.txt"
        f.write_text("x")
        assert validate_path(str(f), only_directories=True) is False


class TestValidateUrl:
    """validate_url 测试"""

    def test_valid_urls(self):
        for u in [
            "http://example.com",
            "https://example.com",
            "https://example.com/path",
            "https://example.com:8080/path?a=1",
        ]:
            assert validate_url(u) is True

    def test_invalid_urls(self):
        for u in ["", "ftp://example.com", "http://", "://example.com", "notaurl"]:
            assert validate_url(u) is False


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
        for n in ["my_app", "test", "a", "abc_def_123"]:
            assert validate_project_name(n) is True

    def test_invalid_names(self):
        for n in ["MyApp", "123abc", "-test", "test-name", "", "test name"]:
            assert validate_project_name(n) is False


class TestValidateReverseDomain:
    """validate_reverse_domain 测试"""

    def test_valid_domains(self):
        for d in ["com.example", "com.example.myapp", "io.github.user", "a.b.c"]:
            assert validate_reverse_domain(d) is True

    def test_invalid_domains(self):
        for d in ["", "example", "Com.Example", "a..b", "-example.com", "example."]:
            assert validate_reverse_domain(d) is False


class TestValidateVersionString:
    """validate_version_string 测试"""

    def test_valid(self):
        assert validate_version_string("1.0.0") is True
        assert validate_version_string("3.24.0+1") is True

    def test_invalid(self):
        assert validate_version_string("1.0") is False
        assert validate_version_string("") is False