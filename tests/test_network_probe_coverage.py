#!/usr/bin/env python3
"""utils/network.py 覆盖率提升测试 - 目标 90%+
覆盖缺失分支：异常处理、边界条件、错误分类、Google 连通性检测、用户友好错误信息
"""

import asyncio
import json
import os
import socket
import ssl
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

import pytest

from flutter_scaffold.utils.network import (
    ProbeCache,
    RegionDetector,
    HTTPProbe,
    NetworkProbe,
    Region,
    Source,
    SourceType,
    FailureReason,
    ProbeResult,
    ProbeAttempt,
    CHINA_SOURCES,
    OVERSEA_SOURCES,
    probe_network,
    setup_network_env,
)


class TestProbeCacheEdgeCases:
    """ProbeCache 边界条件与异常分支"""

    def test_load_corrupted_cache_file(self):
        """加载损坏的缓存文件（覆盖 _load 异常分支）"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("invalid json {{{")
            cache_file = f.name

        try:
            cache = ProbeCache(cache_dir=Path(cache_file).parent, ttl_seconds=600)
            # _load 在初始化时被调用，损坏文件应返回空字典
            assert cache._cache == {}
        finally:
            os.unlink(cache_file)  # noqa: PTH108

    def test_load_missing_cache_file(self):
        """加载不存在的缓存文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ProbeCache(cache_dir=Path(tmpdir), ttl_seconds=600)
            assert cache._cache == {}

    def test_save_cache_exception(self):
        """保存缓存异常（覆盖 _save 异常分支）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ProbeCache(cache_dir=Path(tmpdir), ttl_seconds=600)

            # 模拟写入失败
            with patch("builtins.open", side_effect=PermissionError("Permission denied")):
                # _save 内部捕获异常并 pass，不应抛出
                # 需要传 Region 枚举，不是字符串
                result = ProbeResult(
                    region=Region.CHINA,
                    source_used="test",
                    success=True,
                    latency_ms=100,
                    attempts=[],
                    error_reason="",
                )
                cache.set(Region.CHINA, result)
                # 验证没有抛出异常即可

    def test_get_expired_entry(self):
        """获取过期缓存条目（覆盖 TTL 过期逻辑）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ProbeCache(cache_dir=Path(tmpdir), ttl_seconds=1)  # 1秒 TTL

            result = ProbeResult(
                region=Region.CHINA,
                source_used="test",
                success=True,
                latency_ms=100,
                attempts=[],
                error_reason="",
            )
            cache.set(Region.CHINA, result)

            # 立即获取应该存在
            assert cache.get(Region.CHINA) is not None

            # 等待过期
            time.sleep(1.1)

            # 过期后应该返回 None 且删除缓存
            assert cache.get(Region.CHINA) is None

    def test_get_corrupted_entry(self):
        """获取损坏的缓存条目（覆盖 get 中的异常分支）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ProbeCache(cache_dir=Path(tmpdir), ttl_seconds=600)

            # 手动写入损坏数据
            cache._cache["probe_china"] = {
                "timestamp": time.time(),
                "data": "corrupted data",  # 非 dict
            }
            cache._save()

            # 获取时应捕获异常并返回 None
            assert cache.get(Region.CHINA) is None


class TestRegionDetectorEdgeCases:
    """RegionDetector 边界条件"""

    def test_detect_timezone_exception(self):
        """时区检测异常（覆盖 detect 中的异常分支）"""
        with patch("time.timezone", side_effect=Exception("timezone error")):
            region = RegionDetector.detect()
            # 异常时应回退到语言检测或默认 OVERSEA
            assert region in (Region.CHINA, Region.OVERSEA)

    def test_detect_language_zh(self):
        """语言检测中文（覆盖语言启发式）"""
        with patch.dict(os.environ, {"LANG": "zh_CN.UTF-8", "LC_ALL": ""}, clear=True):
            region = RegionDetector.detect()
            assert region == Region.CHINA

    def test_detect_language_zh_tw(self):
        """语言检测繁体中文"""
        with patch.dict(os.environ, {"LANG": "zh_TW.UTF-8", "LC_ALL": ""}, clear=True):
            region = RegionDetector.detect()
            assert region == Region.CHINA

    def test_detect_language_zh_hk(self):
        """语言检测港版中文"""
        with patch.dict(os.environ, {"LANG": "zh_HK.UTF-8", "LC_ALL": ""}, clear=True):
            region = RegionDetector.detect()
            assert region == Region.CHINA

    def test_detect_default_oversea(self):
        """默认回退海外（覆盖默认分支）"""
        with patch.dict(os.environ, {"LANG": "en_US.UTF-8", "LC_ALL": ""}, clear=True), patch(
            "time.timezone", 0
        ):
            region = RegionDetector.detect()
            assert region == Region.OVERSEA


class TestHTTPProbeEdgeCases:
    """HTTPProbe 边界条件与错误分类"""

    @pytest.mark.asyncio
    async def test_probe_url_ssl_error(self):
        """SSL 错误处理（覆盖 SSLError 分支）"""
        probe = HTTPProbe(timeout=5.0)

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = ssl.SSLError("TLS handshake failed")

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.TLS_HANDSHAKE_FAILED.value

    @pytest.mark.asyncio
    async def test_probe_url_http_error(self):
        """HTTP 错误处理（覆盖 HTTPError 分支 - TLS 成功 = 网络通）"""
        probe = HTTPProbe(timeout=5.0)

        http_error = urllib.error.HTTPError("https://example.com", 404, "Not Found", {}, None)

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = http_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            # HTTP 错误 = TLS 成功 = 网络通
            assert success is True
            assert error_type is None

    @pytest.mark.asyncio
    async def test_probe_url_urlerror_ssl(self):
        """URLError 包含 SSL 错误（覆盖 URLError 中 SSL 子分支）"""
        probe = HTTPProbe(timeout=5.0)

        url_error = urllib.error.URLError(ssl.SSLError("certificate verify failed"))

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = url_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.TLS_HANDSHAKE_FAILED.value

    @pytest.mark.asyncio
    async def test_probe_url_urlerror_timeout(self):
        """URLError 包含超时（覆盖 socket.timeout 子分支）"""
        probe = HTTPProbe(timeout=5.0)

        url_error = urllib.error.URLError(socket.timeout("timed out"))

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = url_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.CONNECTION_TIMEOUT.value

    @pytest.mark.asyncio
    async def test_probe_url_urlerror_dns(self):
        """URLError 包含 DNS 错误（覆盖 socket.gaierror 子分支）"""
        probe = HTTPProbe(timeout=5.0)

        url_error = urllib.error.URLError(socket.gaierror("Name or service not known"))

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = url_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.DNS_FAILURE.value

    @pytest.mark.asyncio
    async def test_probe_url_urlerror_connection_refused(self):
        """URLError 包含连接拒绝（覆盖 ConnectionRefusedError 子分支）"""
        probe = HTTPProbe(timeout=5.0)

        url_error = urllib.error.URLError(ConnectionRefusedError("Connection refused"))

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = url_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.NETWORK_UNREACHABLE.value

    @pytest.mark.asyncio
    async def test_probe_url_urlerror_connection_reset(self):
        """URLError 包含连接重置（覆盖 ConnectionResetError 子分支）"""
        probe = HTTPProbe(timeout=5.0)

        url_error = urllib.error.URLError(ConnectionResetError("Connection reset by peer"))

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = url_error

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.PROXY_INTERFERENCE.value

    @pytest.mark.asyncio
    async def test_probe_url_socket_timeout(self):
        """直接 socket.timeout（覆盖 socket.timeout 分支）"""
        probe = HTTPProbe(timeout=5.0)

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = socket.timeout("timeout")

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.CONNECTION_TIMEOUT.value

    @pytest.mark.asyncio
    async def test_probe_url_socket_gaierror(self):
        """直接 socket.gaierror（覆盖 socket.gaierror 分支）"""
        probe = HTTPProbe(timeout=5.0)

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = socket.gaierror("Name or service not known")

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.DNS_FAILURE.value

    @pytest.mark.asyncio
    async def test_probe_url_generic_exception(self):
        """通用异常兜底（覆盖 Exception 分支）"""
        probe = HTTPProbe(timeout=5.0)

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = RuntimeError("unknown error")

            success, latency, error_type, error_detail = await probe.probe_url(
                "https://example.com"
            )

            assert success is False
            assert error_type == FailureReason.UNKNOWN.value

    def test_classify_urllib_error_http_4xx(self):
        """分类 HTTP 4xx 错误（覆盖 _classify_urllib_error 4xx 分支）"""
        probe = HTTPProbe()
        http_error = urllib.error.HTTPError("https://example.com", 403, "Forbidden", {}, None)

        error_type, error_detail = probe._classify_urllib_error(http_error)

        assert error_type == FailureReason.HTTP_ERROR.value
        assert "HTTP 403" in error_detail

    def test_classify_urllib_error_http_5xx(self):
        """分类 HTTP 5xx 错误（覆盖 _classify_urllib_error 5xx 分支）"""
        probe = HTTPProbe()
        http_error = urllib.error.HTTPError(
            "https://example.com", 500, "Internal Server Error", {}, None
        )

        error_type, error_detail = probe._classify_urllib_error(http_error)

        assert error_type == FailureReason.HTTP_ERROR.value
        assert "HTTP 500" in error_detail

    def test_classify_urllib_error_generic(self):
        """分类通用 URLError（覆盖 _classify_urllib_error 兜底分支）"""
        probe = HTTPProbe()
        url_error = urllib.error.URLError("unknown error")

        error_type, error_detail = probe._classify_urllib_error(url_error)

        assert error_type == FailureReason.UNKNOWN.value


class TestNetworkProbeGoogleReachable:
    """_check_google_reachable 覆盖"""

    @pytest.mark.asyncio
    async def test_check_google_reachable_success(self):
        """Google 连通成功（覆盖成功分支）"""
        probe = NetworkProbe()

        with patch("urllib.request.build_opener") as mock_opener:
            mock_response = MagicMock()
            mock_response.__enter__ = MagicMock(return_value=mock_response)
            mock_response.__exit__ = MagicMock(return_value=False)
            mock_opener.return_value.open.return_value = mock_response

            result = await probe._check_google_reachable()

            assert result is True
            assert probe._google_reachable is True

    @pytest.mark.asyncio
    async def test_check_google_reachable_failure(self):
        """Google 连通失败（覆盖失败分支）"""
        probe = NetworkProbe()

        with patch("urllib.request.build_opener") as mock_opener:
            mock_opener.return_value.open.side_effect = Exception("connection failed")

            result = await probe._check_google_reachable()

            assert result is False
            assert probe._google_reachable is False

    @pytest.mark.asyncio
    async def test_check_google_reachable_cached(self):
        """Google 连通性缓存（覆盖缓存分支）"""
        probe = NetworkProbe()
        probe._google_reachable = True

        result = await probe._check_google_reachable()

        assert result is True

    @pytest.mark.asyncio
    async def test_get_sources_china_google_ok(self):
        """中国用户 Google 通 -> 官方源（覆盖 get_sources google_ok=True 分支）"""
        probe = NetworkProbe()

        with patch.object(probe, "_check_google_reachable", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = True

            sources = await probe.get_sources(Region.CHINA)

            # Google 通 -> 用 OVERSEA_SOURCES
            assert sources == OVERSEA_SOURCES

    @pytest.mark.asyncio
    async def test_get_sources_china_google_fail(self):
        """中国用户 Google 不通 -> 国内镜像（覆盖 get_sources google_ok=False 分支）"""
        probe = NetworkProbe()

        with patch.object(probe, "_check_google_reachable", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = False

            sources = await probe.get_sources(Region.CHINA)

            assert sources == CHINA_SOURCES

    @pytest.mark.asyncio
    async def test_get_sources_oversea(self):
        """海外用户直接用官方源（覆盖 get_sources OVERSEA 分支）"""
        probe = NetworkProbe()

        sources = await probe.get_sources(Region.OVERSEA)

        assert sources == OVERSEA_SOURCES


class TestNetworkProbeProbeAllErrorHandling:
    """probe_all 错误处理与用户友好错误信息"""

    @pytest.mark.asyncio
    async def test_probe_all_all_sources_fail(self):
        """所有源站失败 -> 错误归因与用户友好信息（覆盖 probe_all 失败分支）"""
        # Create fresh probe to avoid cache
        probe = NetworkProbe(cache=ProbeCache(ttl_seconds=0))  # No cache

        # Mock the HTTPProbe to always fail
        with patch.object(probe.probe, "probe_url", new_callable=AsyncMock) as mock_probe_url:
            mock_probe_url.return_value = (
                False,
                100,
                FailureReason.DNS_FAILURE.value,
                "DNS failed",
            )

            with patch.object(probe, "get_sources", new_callable=AsyncMock) as mock_get_sources:
                mock_get_sources.return_value = CHINA_SOURCES[:1]  # 只用一个源站

            result = await probe.probe_all(Region.CHINA)

            assert result.success is False
            assert result.error_reason == FailureReason.DNS_FAILURE.value
            assert result.user_friendly_error is not None
            assert "DNS" in result.user_friendly_error

    @pytest.mark.asyncio
    async def test_probe_all_priority_error_selection(self):
        """错误优先级选择（覆盖 error_types min 逻辑）"""
        probe = NetworkProbe(cache=ProbeCache(ttl_seconds=0))  # No cache

        # Mock probe_url to return different errors for different calls
        call_count = 0

        async def mock_probe_url_func(url):  # noqa: ARG001
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                return (False, 100, FailureReason.CONNECTION_TIMEOUT.value, "timeout")
            return (False, 100, FailureReason.DNS_FAILURE.value, "dns fail")

        with patch.object(probe.probe, "probe_url", new_callable=AsyncMock) as mock_probe_url:
            mock_probe_url.side_effect = mock_probe_url_func

            with patch.object(probe, "get_sources", new_callable=AsyncMock) as mock_get_sources:
                mock_get_sources.return_value = CHINA_SOURCES[:1]

            result = await probe.probe_all(Region.CHINA)

            assert result.success is False
            # DNS 优先级高于 timeout
            assert result.error_reason == FailureReason.DNS_FAILURE.value

    @pytest.mark.asyncio
    async def test_probe_all_no_error_types(self):
        """无错误类型兜底（覆盖 error_reason UNKNOWN 分支）"""
        probe = NetworkProbe(cache=ProbeCache(ttl_seconds=0))  # No cache

        # Mock probe_url to return success=False but error_type=None
        async def mock_probe_url_func(url):  # noqa: ARG001
            return (False, 100, None, "")

        with patch.object(probe.probe, "probe_url", new_callable=AsyncMock) as mock_probe_url:
            mock_probe_url.side_effect = mock_probe_url_func

            with patch.object(probe, "get_sources", new_callable=AsyncMock) as mock_get_sources:
                mock_get_sources.return_value = CHINA_SOURCES[:1]

            result = await probe.probe_all(Region.CHINA)

            assert result.success is False
            assert result.error_reason == FailureReason.UNKNOWN.value


class TestGenerateUserFriendlyError:
    """_generate_user_friendly_error 全分支覆盖"""

    def test_generate_dns_failure_error(self):
        """DNS 失败错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.DNS_FAILURE.value,
                "dns fail",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "DNS" in msg
        assert "114.114.114.114" in msg

    def test_generate_timeout_error(self):
        """超时错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.CONNECTION_TIMEOUT.value,
                "timeout",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "超时" in msg
        assert "防火墙" in msg

    def test_generate_tls_error(self):
        """TLS 错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.TLS_HANDSHAKE_FAILED.value,
                "tls fail",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "TLS" in msg
        assert "中间人" in msg

    def test_generate_http_error(self):
        """HTTP 错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.HTTP_ERROR.value,
                "http 403",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "HTTP" in msg
        assert "代理" in msg
        assert "VPN" in msg

    def test_generate_proxy_error(self):
        """代理干扰错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.PROXY_INTERFERENCE.value,
                "proxy interference",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "代理" in msg or "VPN" in msg

    def test_generate_network_unreachable_error(self):
        """网络不可达错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.NETWORK_UNREACHABLE.value,
                "unreachable",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "不可达" in msg

    def test_generate_content_mismatch_error(self):
        """内容不匹配错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.CONTENT_MISMATCH.value,
                "mismatch",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "篡改" in msg or "异常" in msg

    def test_generate_unknown_error(self):
        """未知错误信息"""
        probe = NetworkProbe()

        attempts = [
            ProbeAttempt(
                "test",
                SourceType.PUB_INDEX,
                "https://test.com",
                False,
                100,
                FailureReason.UNKNOWN.value,
                "unknown",
            ),
        ]

        msg = probe._generate_user_friendly_error(attempts)

        assert "未知错误" in msg

    def test_generate_empty_attempts(self):
        """空尝试列表（覆盖空分支）"""
        probe = NetworkProbe()

        msg = probe._generate_user_friendly_error([])

        assert "未知错误" in msg


class TestSetupNetworkEnv:
    """setup_network_env 覆盖"""

    def test_setup_network_env_with_source(self):
        """找到源站时设置环境变量"""
        result = ProbeResult(
            region=Region.CHINA,
            source_used="cn-official",
            success=True,
            latency_ms=100,
            attempts=[],
            error_reason="",
        )

        env = setup_network_env(result)

        assert "PUB_HOSTED_URL" in env
        assert "FLUTTER_STORAGE_BASE_URL" in env
        assert env["PUB_HOSTED_URL"] == "https://pub.flutter-io.cn"

    def test_setup_network_env_no_source(self):
        """未找到源站时返回空"""
        result = ProbeResult(
            region=Region.CHINA,
            source_used=None,
            success=False,
            latency_ms=0,
            attempts=[],
            error_reason="dns",
        )

        env = setup_network_env(result)

        assert env == {}

    def test_setup_network_env_source_not_found(self):
        """源站名不匹配时返回空"""
        result = ProbeResult(
            region=Region.CHINA,
            source_used="nonexistent",
            success=True,
            latency_ms=100,
            attempts=[],
            error_reason="",
        )

        env = setup_network_env(result)

        assert env == {}


class TestConvenienceFunctions:
    """便捷函数覆盖"""

    @pytest.mark.asyncio
    async def test_probe_network_function(self):
        """probe_network 便捷函数"""
        with patch(
            "flutter_scaffold.utils.network.NetworkProbe.probe_all", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = ProbeResult(
                region=Region.CHINA,
                source_used="test",
                success=True,
                latency_ms=100,
                attempts=[],
                error_reason="",
            )

            result = await probe_network(Region.CHINA)

            assert result.success is True
            mock_probe.assert_called_once_with(Region.CHINA)

    @pytest.mark.asyncio
    async def test_probe_network_default_region(self):
        """probe_network 默认地域"""
        with patch(
            "flutter_scaffold.utils.network.NetworkProbe.probe_all", new_callable=AsyncMock
        ) as mock_probe:
            mock_probe.return_value = ProbeResult(
                region=Region.CHINA,
                source_used="test",
                success=True,
                latency_ms=100,
                attempts=[],
                error_reason="",
            )

            result = await probe_network()

            mock_probe.assert_called_once_with(None)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
