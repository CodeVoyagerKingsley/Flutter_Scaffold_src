# 验证函数

import re
from pathlib import Path
from typing import Optional

from ..core.exceptions import ValidationError


def validate_project_name(name: str) -> bool:
    """验证 Dart package 名称规范"""
    return bool(re.match(r"^[a-z_][a-z0-9_]*$", name))


def validate_reverse_domain(domain: str) -> bool:
    """验证反向域名格式"""
    return bool(re.match(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+$", domain))


def validate_version(version: str) -> bool:
    """验证版本号格式 (semver + build number)"""
    # 支持 1.0.0, 1.0.0+1, 1.0.0-beta+1 等格式
    pattern = r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.]+)?(\+\d+)?$"
    return bool(re.match(pattern, version))


def validate_path(path: str, must_exist: bool = False, must_be_dir: bool = False) -> bool:
    """验证路径"""
    try:
        path_obj = Path(path).expanduser()
        if must_exist and not path_obj.exists():
            return False
        if must_be_dir and not path_obj.is_dir():
            return False
        return True
    except Exception:
        return False


def validate_url(url: str) -> bool:
    """验证 URL 格式"""
    pattern = r"^https?://[^\s/$.?#].[^\s]*$"
    return bool(re.match(pattern, url))


def to_pascal_case(snake_str: str) -> str:
    """snake_case 转 PascalCase"""
    return "".join(word.capitalize() for word in snake_str.split("_"))


def to_snake_case(pascal_str: str) -> str:
    """PascalCase 转 snake_case"""
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", pascal_str)
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def validate_project_name(name: str) -> bool:
    """验证项目名称"""
    return bool(re.match(r"^[a-z_][a-z0-9_]*$", name))


def validate_reverse_domain(domain: str) -> bool:
    """验证反向域名格式"""
    return bool(re.match(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+$", domain))


def validate_version_string(version: str) -> bool:
    """验证版本字符串"""
    return validate_version(version)
