#!/usr/bin/env python3
"""
flutter pub get 输出解析器看门狗测试

验证：
1. socket error 解析（包名、源地址）
2. 连接超时
3. TLS 错误
4. DNS 失败
4. HTTP 错误
5. 版本解决失败
6. 依赖冲突
7. 网络不可达
8. 错误类型映射到 FailureReason
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.flutter_scaffold.utils.pubget_parser import (
    parse_pubget_output,
    map_to_failure_reason,
    PubGetErrorType,
)


class TestPubGetParser:
    """flutter pub get 输出解析器测试"""
    
    def test_socket_error_parsing(self):
        """socket error 解析：提取包名和源地址"""
        output = """Resolving dependencies...
Got socket error trying to find package protobuf at https://pub.flutter-io.cn.
Failed to update packages."""
        
        errors = parse_pubget_output(output, "")
        
        assert len(errors) == 1
        error = errors[0]
        assert error["error_type"] == "socket_error"
        assert error["package"] == "protobuf"
        assert error["source_url"] == "https://pub.flutter-io.cn."
        assert error["failure_reason"] == "network_unreachable"
    
    def test_socket_error_variations(self):
        """socket error 变体"""
        variations = [
            "Got socket error trying to find package protobuf at https://pub.flutter-io.cn",
            "Got socket error trying to find package flutter_test at https://pub.flutter-io.cn",
            "got socket error trying to find package http at https://pub.dev",
        ]
        
        for output in variations:
            errors = parse_pubget_output(output, "")
            assert len(errors) == 1
            assert errors[0]["error_type"] == "socket_error"
            assert errors[0]["package"] is not None
            assert errors[0]["source_url"] is not None
    
    def test_connection_timeout(self):
        """连接超时"""
        output = """Resolving dependencies...
Connection timed out after 30000ms
Failed to update packages."""
        
        errors = parse_pubget_output(output, "")
        assert len(errors) >= 1
        assert any(e["error_type"] == "connection_timeout" for e in errors)
        assert errors[0]["failure_reason"] == "connection_timeout"
    
    def test_tls_error(self):
        """TLS 握手失败"""
        output = """Resolving dependencies...
TLS handshake failed
Certificate verify failed"""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "tls_error" for e in errors)
        assert errors[0]["failure_reason"] == "tls_handshake_failed"
    
    def test_dns_failure(self):
        """DNS 解析失败"""
        output = """Resolving dependencies...
Failed to resolve host: pub.flutter-io.cn
Name or service not known"""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "dns_failure" for e in errors)
        assert errors[0]["failure_reason"] == "dns_failure"
    
    def test_http_error(self):
        """HTTP 错误"""
        output = """Resolving dependencies...
HTTP error 404: Not Found
HTTP/1.1 500 Internal Server Error"""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "http_error" for e in errors)
        assert errors[0]["failure_reason"] == "http_error"
    
    def test_version_solving_failed(self):
        """版本解决失败"""
        output = """Resolving dependencies...
Because test depends on flutter_test from sdk which depends on test_api 0.7.14, version solving failed.
Because test depends on flutter_test from sdk which depends on test_api 0.7.14, version solving failed."""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "version_solving_failed" for e in errors)
        assert errors[0]["failure_reason"] == "http_error"
    
    def test_dependency_conflict(self):
        """依赖冲突"""
        output = """Resolving dependencies...
Because test >=1.16.6 <1.21.6 depends on analyzer ^1.0.0, version solving failed.
Because test depends on both flutter_test and bloc_test, version conflict."""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "dependency_conflict" for e in errors)
        assert errors[0]["failure_reason"] == "http_error"
    
    def test_network_unreachable(self):
        """网络不可达"""
        output = """Resolving dependencies...
Network is unreachable
Network is down"""
        
        errors = parse_pubget_output(output, "")
        assert any(e["error_type"] == "network_unreachable" for e in errors)
        assert errors[0]["failure_reason"] == "network_unreachable"
    
    def test_multiple_errors(self):
        """多个错误"""
        output = """Resolving dependencies...
Got socket error trying to find package protobuf at https://pub.flutter-io.cn.
Connection timed out
Failed to update packages."""
        
        errors = parse_pubget_output(output, "")
        # 应该能解析出多个错误
        assert len(errors) >= 1
    
    def test_empty_output(self):
        """空输出"""
        errors = parse_pubget_output("", "")
        assert len(errors) == 0
        
        errors = parse_pubget_output("   \n\n  \n", "")
        assert len(errors) == 0
    
    def test_no_match(self):
        """无匹配内容"""
        output = """Resolving dependencies...
Downloading packages...
All packages are up to date."""
        
        errors = parse_pubget_output(output, "")
        # 可能没有错误
        assert len(errors) == 0


class TestMapToFailureReason:
    """错误类型映射到 FailureReason 测试"""
    
    def test_all_mappings(self):
        """验证所有映射"""
        mappings = {
            "socket_error": "network_unreachable",
            "connection_timeout": "connection_timeout",
            "tls_error": "tls_handshake_failed",
            "dns_failure": "dns_failure",
            "http_error": "http_error",
            "version_solving_failed": "http_error",
            "dependency_conflict": "http_error",
            "network_unreachable": "network_unreachable",
            "unknown_type": "unknown",
        }
        
        for error_type, expected in [
            ("socket_error", "network_unreachable"),
            ("connection_timeout", "connection_timeout"),
            ("tls_error", "tls_handshake_failed"),
            ("dns_failure", "dns_failure"),
            ("http_error", "http_error"),
            ("version_solving_failed", "http_error"),
            ("dependency_conflict", "http_error"),
            ("network_unreachable", "network_unreachable"),
            ("unknown_type", "unknown"),
        ]:
            assert map_to_failure_reason(error_type) == expected


class TestEdgeCases:
    """边界情况"""
    
    def test_mixed_output(self):
        """混合输出"""
        output = """Resolving dependencies...
Downloading packages...
Got socket error trying to find package protobuf at https://pub.flutter-io.cn.
Downloading package2...
Connection timed out
Failed to update packages."""
        
        errors = parse_pubget_output(output, "")
        assert len(errors) >= 1
    
    def test_case_insensitive(self):
        """大小写不敏感"""
        variations = [
            "GOT SOCKET ERROR TRYING TO FIND PACKAGE PROTOBUF AT HTTPS://PUB.FLUTTER-IO.CN",
            "got socket error trying to find package protobuf at https://pub.flutter-io.cn",
            "Got Socket Error Trying To Find Package Protobuf At https://pub.flutter-io.cn",
        ]
        
        for output in variations:
            errors = parse_pubget_output(output, "")
            assert len(errors) == 1
            assert errors[0]["error_type"] == "socket_error"
    
    def test_real_world_output(self):
        """真实世界输出样本"""
        # 真实的 flutter pub get 失败输出
        output = """Resolving dependencies...
Flutter assets will be downloaded from https://storage.flutter-io.cn. Make sure you trust this source!
Resolving dependencies...
Got socket error trying to find package protobuf at https://pub.flutter-io.cn.
Failed to update packages."""
        
        errors = parse_pubget_output(output, "")
        assert len(errors) >= 1
        socket_errors = [e for e in errors if e["error_type"] == "socket_error"]
        assert len(socket_errors) >= 1
        assert socket_errors[0]["package"] == "protobuf"
        assert socket_errors[0]["source_url"] is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])