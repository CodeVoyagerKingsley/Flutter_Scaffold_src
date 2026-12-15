#!/usr/bin/env python3
"""pubget_parser 对象版（dataclass 实现）覆盖率测试

文件内并存两套实现：dataclass 版（前）与 dict 版（后，遮蔽前者）。
dict 版已被 test_pubget_parser.py 覆盖；本测试通过源码切片 exec 调用
被遮蔽的 dataclass 版，覆盖其 map_to_failure_reason 与 parse_pubget_output。
"""

from pathlib import Path

import flutter_scaffold.utils.pubget_parser as pp


def _load_object_version():
    """切片装载被遮蔽的 dataclass 版实现

    - ns1：完整对象版（imports + 类 + 第一个 map + 第一个 parse）。
      parse 内部后绑定调用 map_to_failure_reason 与 _get_patterns——
      按模块运行时语义注入 str 版 map 与 dict 版 _get_patterns。
    - ns2：仅第一个 map（enum 版）本体，独立 exec 以覆盖其函数体。
    """
    src_path = Path(pp.__file__)
    src = src_path.read_text(encoding="utf-8")

    cut_second_map = src.index("def map_to_failure_reason(error_type: str)")
    cut_first_map = src.index("def map_to_failure_reason(error_type: PubGetErrorType)")
    cut_first_parse = src.index("def parse_pubget_output(stdout: str, stderr: str)")

    ns1 = {"__name__": "pubget_parser_object_version"}
    ns1["_get_patterns"] = pp._get_patterns
    exec(compile(src[:cut_second_map], str(src_path), "exec"), ns1)  # noqa: S102  # 遮蔽双实现测试：必须 exec 切片源码
    # exec 时源码内的 def 会把 map 覆盖为 enum 版——parse 运行时后绑定需要 str 版，
    # 必须在 exec 之后重新注入（顺序不可换）
    ns1["map_to_failure_reason"] = pp.map_to_failure_reason

    ns2 = {"__name__": "pubget_parser_enum_map"}
    exec(compile(src[:cut_first_parse], str(src_path), "exec"), ns2)  # noqa: S102
    return ns1, ns2


NS1, NS2 = _load_object_version()
obj_parse = NS1["parse_pubget_output"]
enum_map = NS2["map_to_failure_reason"]
ObjEnum = NS2["PubGetErrorType"]


class TestObjectMapToFailureReason:
    """map_to_failure_reason（enum 版）：全部枚举成员的映射"""

    def test_all_enum_members(self):
        expected = {
            ObjEnum.SOCKET_ERROR: "network_unreachable",
            ObjEnum.CONNECTION_TIMEOUT: "connection_timeout",
            ObjEnum.TLS_ERROR: "tls_handshake_failed",
            ObjEnum.DNS_FAILURE: "dns_failure",
            ObjEnum.HTTP_ERROR: "http_error",
            ObjEnum.VERSION_SOLVING_FAILED: "http_error",
            ObjEnum.DEPENDENCY_CONFLICT: "http_error",
            ObjEnum.NETWORK_UNREACHABLE: "network_unreachable",
            ObjEnum.UNKNOWN: "unknown",
        }
        for error_type, reason in expected.items():
            assert enum_map(error_type) == reason, f"{error_type} -> {reason}"

    def test_unknown_fallback(self):
        """映射表缺省键 → unknown"""
        assert enum_map(ObjEnum.UNKNOWN) == "unknown"


class TestObjectParse:
    """parse_pubget_output（dataclass 版）：八类错误 + 多错误 + 空输入"""

    def test_socket_error_extracts_package_and_url(self):
        errors = obj_parse(
            "Got socket error trying to find package protobuf at https://pub.flutter-io.cn.", ""
        )
        assert len(errors) == 1
        err = errors[0]
        assert err.error_type == "socket_error"
        assert err.package == "protobuf"
        assert err.source_url == "https://pub.flutter-io.cn."
        assert err.failure_reason == "network_unreachable"
        assert "protobuf" in err.raw_output

    def test_connection_timeout(self):
        errors = obj_parse("", "Connection timed out after 30s")
        assert len(errors) == 1
        assert errors[0].error_type == "connection_timeout"
        assert errors[0].failure_reason == "connection_timeout"

    def test_tls_error(self):
        errors = obj_parse("", "CERTIFICATE_VERIFY_FAILED: unable to verify")
        assert errors[0].error_type == "tls_error"
        assert errors[0].failure_reason == "tls_handshake_failed"

    def test_dns_failure(self):
        errors = obj_parse("Failed to resolve pub.flutter-io.cn", "")
        assert errors[0].error_type == "dns_failure"
        assert errors[0].failure_reason == "dns_failure"

    def test_http_error(self):
        errors = obj_parse("", "HTTP error 502 while fetching")
        assert errors[0].error_type == "http_error"
        assert errors[0].failure_reason == "http_error"

    def test_version_solving_failed_extracts_package(self):
        errors = obj_parse("version solving failed because package foo 1.0.0 not found", "")
        assert len(errors) == 1
        assert errors[0].error_type == "version_solving_failed"
        assert errors[0].package == "foo"

    def test_dependency_conflict_extracts_package(self):
        errors = obj_parse("dependency conflict on package bar 2.0.0", "")
        assert errors[0].error_type == "dependency_conflict"
        assert errors[0].package == "bar"

    def test_network_unreachable(self):
        errors = obj_parse("Network is unreachable", "")
        assert errors[0].error_type == "network_unreachable"
        assert errors[0].failure_reason == "network_unreachable"

    def test_multiple_errors_accumulate(self):
        output = "TLS handshake failed\nNetwork is unreachable"
        errors = obj_parse(output, "")
        assert len(errors) == 2
        assert errors[0].error_type == "tls_error"
        assert errors[1].error_type == "network_unreachable"

    def test_clean_output_returns_empty(self):
        assert obj_parse("Resolving dependencies...\nGot dependencies!", "") == []

    def test_empty_input(self):
        assert obj_parse("", "") == []

    def test_unmatched_line_ignored(self):
        assert obj_parse("some random line that matches no pattern", "") == []

    def test_stderr_and_stdout_combined(self):
        """Stdout 无错误、stderr 有错误 → 合并后仍能识别"""
        errors = obj_parse("Resolving dependencies...", "HTTP error 404")
        assert len(errors) == 1
        assert errors[0].error_type == "http_error"
