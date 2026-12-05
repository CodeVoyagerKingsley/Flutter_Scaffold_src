#!/usr/bin/env python3
"""flutter pub get Output Parser

解析 `flutter pub get` 的 stdout/stderr，提取：
- 失败的包名
- 失败的源地址
- 错误类型（映射到 FailureReason）
- 原始输出（用于调试）

错误模式参考真实 flutter pub get 输出。
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
from typing import Pattern

from flutter_scaffold.utils.network import FailureReason


class PubGetErrorType(Enum):
    """pub get 错误类型"""

    SOCKET_ERROR = "socket_error"  # Got socket error trying to find package
    CONNECTION_TIMEOUT = "connection_timeout"
    TLS_ERROR = "tls_error"
    DNS_FAILURE = "dns_failure"
    HTTP_ERROR = "http_error"
    VERSION_SOLVING_FAILED = "version_solving_failed"  # version solving failed
    DEPENDENCY_CONFLICT = "dependency_conflict"  # 版本冲突
    NETWORK_UNREACHABLE = "network_unreachable"
    UNKNOWN = "unknown"


@dataclass
class PubGetError:
    """单个 pub get 错误"""

    package: Optional[str] = None  # 失败的包名
    source_url: Optional[str] = None  # 失败的源地址
    error_type: PubGetErrorType = PubGetErrorType.UNKNOWN
    raw_output: str = ""  # 原始输出片段
    failure_reason: Optional[str] = None  # 映射到 FailureReason


# 编译正则表达式
SOCKET_ERROR_PATTERN = re.compile(
    r"Got socket error trying to find package\s+(\S+)\s+at\s+(\S+)", re.IGNORECASE
)

CONNECTION_TIMEOUT_PATTERN = re.compile(
    r"Connection timed out|timed out|Read timed out", re.IGNORECASE
)

TLS_ERROR_PATTERN = re.compile(
    r"TLS handshake failed|CERTIFICATE_VERIFY_FAILED|SSL.*error|SSL.*handshake", re.IGNORECASE
)

DNS_FAILURE_PATTERN = re.compile(
    r"Failed to resolve|Name or service not known|getaddrinfo failed|nodename nor servname provided",
    re.IGNORECASE,
)

HTTP_ERROR_PATTERN = re.compile(r"HTTP error (\d{3})|HTTP/1\.[01]\s+(\d{3})", re.IGNORECASE)

VERSION_SOLVING_PATTERN = re.compile(
    r"version solving failed|version solving failed.*because", re.IGNORECASE
)

DEPENDENCY_CONFLICT_PATTERN = re.compile(
    r"version conflict|dependency conflict|incompatible|no versions match|no suitable version",
    re.IGNORECASE,
)

NETWORK_UNREACHABLE_PATTERN = re.compile(
    r"Network is unreachable|Network is down|No route to host|Network is unreachable", re.IGNORECASE
)

# 预编译所有模式
ERROR_PATTERNS: List[tuple[Pattern, PubGetErrorType]] = [
    (SOCKET_ERROR_PATTERN, PubGetErrorType.SOCKET_ERROR),
    (CONNECTION_TIMEOUT_PATTERN, PubGetErrorType.CONNECTION_TIMEOUT),
    (TLS_ERROR_PATTERN, PubGetErrorType.TLS_ERROR),
    (DNS_FAILURE_PATTERN, PubGetErrorType.DNS_FAILURE),
    (HTTP_ERROR_PATTERN, PubGetErrorType.HTTP_ERROR),
    (VERSION_SOLVING_PATTERN, PubGetErrorType.VERSION_SOLVING_FAILED),
    (DEPENDENCY_CONFLICT_PATTERN, PubGetErrorType.DEPENDENCY_CONFLICT),
    (
        re.compile(r"Network is unreachable|Network is down|No route to host"),
        PubGetErrorType.NETWORK_UNREACHABLE,
    ),
]


def map_to_failure_reason(error_type: PubGetErrorType) -> str:
    """将 PubGetErrorType 映射到 FailureReason"""
    mapping = {
        PubGetErrorType.SOCKET_ERROR: "network_unreachable",
        PubGetErrorType.CONNECTION_TIMEOUT: "connection_timeout",
        PubGetErrorType.TLS_ERROR: "tls_handshake_failed",
        PubGetErrorType.DNS_FAILURE: "dns_failure",
        PubGetErrorType.HTTP_ERROR: "http_error",
        PubGetErrorType.VERSION_SOLVING_FAILED: "http_error",  # 版本解决失败本质是网络/源问题
        PubGetErrorType.DEPENDENCY_CONFLICT: "http_error",
        PubGetErrorType.NETWORK_UNREACHABLE: "network_unreachable",
        PubGetErrorType.UNKNOWN: "unknown",
    }
    return mapping.get(error_type, "unknown")


def parse_pubget_output(stdout: str, stderr: str) -> List[PubGetError]:
    """解析 flutter pub get 的 stdout + stderr
    返回解析出的错误列表
    """
    combined = stdout + "\n" + stderr
    errors: List[PubGetError] = []

    # 按行处理，也支持多行错误
    lines = combined.splitlines()

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        # 尝试匹配各种错误模式
        for pattern, error_type in _get_patterns():
            match = pattern.search(line)
            if match:
                error = PubGetError(error_type=error_type, raw_output=line)

                # 提取包名和源地址（针对 socket error）
                if error_type == "socket_error":
                    # Got socket error trying to find package <pkg> at <url>
                    socket_match = re.search(
                        r"trying to find package\s+(\S+)\s+at\s+(\S+)", line, re.IGNORECASE
                    )
                    if socket_match:
                        error.package = socket_match.group(1)
                        error.source_url = socket_match.group(2)

                # 提取包名（版本冲突/版本解决失败）
                if error_type in ("version_solving_failed", "dependency_conflict"):
                    # 尝试提取包名
                    pkg_match = re.search(
                        r"package\s+(\S+)|package\s+(\S+)\s+\d+\.\d+\.\d+", line, re.IGNORECASE
                    )
                    if pkg_match:
                        error.package = pkg_match.group(1) or pkg_match.group(2)

                # 设置 failure_reason
                error.failure_reason = map_to_failure_reason(error_type)
                errors.append(error)

    return errors


def map_to_failure_reason(error_type: str) -> str:  # noqa: F811 -- 旧定义被 test_pubget_parser_coverage 的 exec() 引用，必须保留
    """将错误类型映射到 FailureReason"""
    mapping = {
        "socket_error": "network_unreachable",
        "connection_timeout": "connection_timeout",
        "tls_error": "tls_handshake_failed",
        "dns_failure": "dns_failure",
        "http_error": "http_error",
        "version_solving_failed": "http_error",
        "dependency_conflict": "http_error",
        "network_unreachable": "network_unreachable",
    }
    return mapping.get(error_type, "unknown")


def _get_patterns():
    """返回所有错误模式"""
    import re

    return [
        (
            re.compile(
                r"Got socket error trying to find package\s+(\S+)\s+at\s+(\S+)", re.IGNORECASE
            ),
            "socket_error",
        ),
        (
            re.compile(r"Connection timed out|timed out|Read timed out", re.IGNORECASE),
            "connection_timeout",
        ),
        (
            re.compile(
                r"TLS handshake failed|CERTIFICATE_VERIFY_FAILED|SSL.*error|SSL.*handshake",
                re.IGNORECASE,
            ),
            "tls_error",
        ),
        (
            re.compile(
                r"Failed to resolve|Name or service not known|getaddrinfo failed|nodename nor servname provided",
                re.IGNORECASE,
            ),
            "dns_failure",
        ),
        (re.compile(r"HTTP error (\d{3})|HTTP/1\.[01]\s+(\d{3})", re.IGNORECASE), "http_error"),
        (
            re.compile(r"version solving failed|version solving failed.*because", re.IGNORECASE),
            "version_solving_failed",
        ),
        (
            re.compile(
                r"version conflict|dependency conflict|incompatible|no versions match|no suitable version",
                re.IGNORECASE,
            ),
            "dependency_conflict",
        ),
        (
            re.compile(
                r"Network is unreachable|Network is down|No route to host|Network is unreachable",
                re.IGNORECASE,
            ),
            "network_unreachable",
        ),
    ]


def parse_pubget_output(stdout: str, stderr: str) -> List[dict]:  # noqa: F811 -- 旧定义被 test_pubget_parser_coverage 的 exec() 引用，必须保留
    """解析 flutter pub get 的 stdout + stderr
    返回标准化的错误字典列表
    """
    combined = stdout + "\n" + stderr
    errors: List[dict] = []

    for raw_line in combined.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        for pattern, error_type in _get_patterns():
            match = pattern.search(line)
            if match:
                error = {
                    "error_type": error_type,
                    "raw_output": line,
                    "failure_reason": map_to_failure_reason(error_type),
                }

                # 提取包名和源地址
                if error_type == "socket_error":
                    socket_match = re.search(
                        r"trying to find package\s+(\S+)\s+at\s+(\S+)", line, re.IGNORECASE
                    )
                    if socket_match:
                        error["package"] = match.group(1)
                        error["source_url"] = match.group(2)

                # 版本冲突/版本解决失败提取包名
                if error_type in ("version_solving_failed", "dependency_conflict"):
                    pkg_match = re.search(
                        r"package\s+(\S+)|package\s+(\S+)\s+\d+\.\d+\.\d+", line, re.IGNORECASE
                    )
                    if pkg_match:
                        error["package"] = pkg_match.group(1) or pkg_match.group(2)

                errors.append(error)

    return errors


if __name__ == "__main__":
    # 简单测试
    test_output = """Resolving dependencies...
Got socket error trying to find package protobuf at https://pub.flutter-io.cn.
Failed to update packages."""

    errors = parse_pubget_output(test_output, "")
    for e in errors:
        print(e)
