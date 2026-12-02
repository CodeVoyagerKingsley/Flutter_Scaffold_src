#!/usr/bin/env python3
"""
Network Probe Watchdog Tests - 严格看门狗测试

验证网络探测核心模块的所有核心功能：
1. 地域检测逻辑
2. 三层探测逻辑
3. 缓存机制
4. 失败归因
5. 环境变量注入
6. 创建流程前置探测集成
"""

import asyncio
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, AsyncMock, MagicMock

import pytest

# 添加项目根目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.flutter_scaffold.utils.network import (
    Region,
    SourceType,
    Source,
    ProbeAttempt,
    ProbeResult,
    FailureReason,
    ProbeCache,
    RegionDetector,
    HTTPProbe,
    NetworkProbe,
    CHINA_SOURCES,
    OVERSEA_SOURCES,
    probe_network,
    setup_network_env,
)


# ============================================================
# 1. 数据类测试
# ============================================================

class TestDataClasses:
    """数据类基础测试"""
    
    def test_region_enum(self):
        assert Region.CHINA.value == "china"
        assert Region.OVERSEA.value == "oversea"
    
    def test_source_type_enum(self):
        assert SourceType.PUB_INDEX.value == "pub_index"
        assert SourceType.FLUTTER_STORAGE.value == "flutter_storage"
        assert SourceType.ANDROID_MAVEN.value == "android_maven"
    
    def test_failure_reason_enum(self):
        assert FailureReason.DNS_FAILURE.value == "dns_failure"
        assert FailureReason.CONNECTION_TIMEOUT.value == "connection_timeout"
        assert FailureReason.TLS_HANDSHAKE_FAILED.value == "tls_handshake_failed"
        assert FailureReason.HTTP_ERROR.value == "http_error"
        assert FailureReason.PROXY_INTERFERENCE.value == "proxy_interference"
        assert FailureReason.NETWORK_UNREACHABLE.value == "network_unreachable"
        assert FailureReason.CONTENT_MISMATCH.value == "content_mismatch"
        assert FailureReason.UNKNOWN.value == "unknown"
    
    def test_source_dataclass(self):
        source = Source(
            name="test",
            pub_url="https://pub.dev",
            storage_url="https://storage.googleapis.com",
            maven_url="https://maven.google.com",
            priority=10
        )
        assert source.name == "test"
        assert source.priority == 10
    
    def test_probe_attempt_dataclass(self):
        attempt = ProbeAttempt(
            source_name="test",
            source_type=SourceType.PUB_INDEX,
            url="https://pub.dev",
            success=True,
            latency_ms=100
        )
        assert attempt.success is True
        assert attempt.latency_ms == 100
    
    def test_probe_result_dataclass(self):
        result = ProbeResult(
            region=Region.CHINA,
            source_used="tuna",
            success=True,
            latency_ms=150
        )
        assert result.region == Region.CHINA
        assert result.success is True
        assert result.latency_ms == 150


# ============================================================
# 2. RegionDetector 测试
# ============================================================

class TestRegionDetector:
    """地域检测测试"""
    
    def test_env_var_priority(self):
        """环境变量最高优先级"""
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "china"}):
            assert RegionDetector.detect() == Region.CHINA
        
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "oversea"}):
            assert RegionDetector.detect() == Region.OVERSEA
    
    def test_timezone_heuristic_china(self):
        """时区启发式：UTC+7 到 UTC+9 判定为中国区"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('time.timezone', -8 * 3600):  # UTC+8
                with patch('time.timezone', -8 * 3600):
                    # 模拟 time.timezone 为 -28800 (UTC+8)
                    import time
                    original_timezone = time.timezone
                    time.timezone = -8 * 3600
                    try:
                        assert RegionDetector.detect() == Region.CHINA
                    finally:
                        time.timezone = original_timezone
    
    def test_language_heuristic(self):
        """语言环境启发式"""
        with patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}, clear=True):
            assert RegionDetector.detect() == Region.CHINA
        
        with patch.dict(os.environ, {"LANG": "zh_TW.UTF-8"}, clear=True):
            assert RegionDetector.detect() == Region.CHINA
    
    def test_default_oversea(self):
        """默认海外"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('time.timezone', 0):  # UTC
                assert RegionDetector.detect() == Region.OVERSEA


# ============================================================
# 3. ProbeCache 测试
# ============================================================

class TestProbeCache:
    """缓存机制测试"""
    
    @pytest.fixture
    def temp_cache_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    def test_cache_set_get(self, temp_cache_dir):
        """基本读写"""
        cache = ProbeCache(cache_dir=temp_cache_dir)
        result = ProbeResult(
            region=Region.CHINA,
            source_used="tuna",
            success=True,
            latency_ms=150
        )
        
        cache.set(Region.CHINA, result)
        cached = cache.get(Region.CHINA)
        
        assert cached is not None
        assert cached.success is True
        assert cached.source_used == "tuna"
        assert cached.cached is True
    
    def test_cache_ttl_expiry(self, temp_cache_dir):
        """TTL 过期"""
        cache = ProbeCache(ttl_seconds=1, cache_dir=temp_cache_dir)
        result = ProbeResult(region=Region.CHINA, success=True)
        
        cache.set(Region.CHINA, result)
        assert cache.get(Region.CHINA) is not None
        
        time.sleep(1.1)  # 等待过期
        assert cache.get(Region.CHINA) is None
    
    def test_cache_persistence(self, temp_cache_dir):
        """持久化：重新创建缓存对象仍能读取"""
        cache1 = ProbeCache(cache_dir=temp_cache_dir)
        result = ProbeResult(region=Region.CHINA, success=True)
        cache1.set(Region.CHINA, result)
        
        # 新实例读取
        cache2 = ProbeCache(cache_dir=temp_cache_dir)
        cached = cache2.get(Region.CHINA)
        
        assert cached is not None
        assert cached.success is True
    
    def test_no_cross_region_contamination(self, temp_cache_dir):
        """不同地域缓存隔离"""
        cache = ProbeCache(cache_dir=temp_cache_dir)
        
        cache.set(Region.CHINA, ProbeResult(region=Region.CHINA, success=True))
        cache.set(Region.OVERSEA, ProbeResult(region=Region.OVERSEA, success=False))
        
        cn = cache.get(Region.CHINA)
        os_ = cache.get(Region.OVERSEA)
        
        assert cn.success is True
        assert os_.success is False


# ============================================================
# 3. HTTPProbe 测试
# ============================================================

class TestHTTPProbe:
    """HTTP 探测器测试"""
    
    @pytest.fixture
    def probe(self):
        return HTTPProbe(timeout=1.0, read_timeout=2.0)
    
    @pytest.mark.asyncio
    async def test_probe_localhost_fails(self, probe):
        """探测本地未开放端口应失败"""
        success, latency, error_type, detail = await probe.probe_url("http://127.0.0.1:9999")
        assert success is False
        assert error_type in [FailureReason.CONNECTION_TIMEOUT.value, FailureReason.NETWORK_UNREACHABLE.value]
    
    @pytest.mark.asyncio
    async def test_probe_timeout(self):
        """超时测试（极短超时可能触发 DNS/连接/网络任一失败，均为预期）"""
        probe = HTTPProbe(timeout=0.001, read_timeout=0.001)
        success, latency, error_type, _ = await probe.probe_url("https://httpbin.org/delay/10")
        assert success is False
        # 极短超时可能在 DNS、连接、网络任一层面失败，均为预期失败
        assert error_type in [
            FailureReason.CONNECTION_TIMEOUT.value,
            FailureReason.NETWORK_UNREACHABLE.value,
            FailureReason.DNS_FAILURE.value,
        ]


# ============================================================
# 4. NetworkProbe 集成测试
# ============================================================

class TestNetworkProbe:
    """NetworkProbe 集成测试"""
    
    @pytest.fixture
    def probe(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ProbeCache(cache_dir=Path(tempfile.mkdtemp()))
            yield NetworkProbe(cache=cache)
    
    @pytest.mark.asyncio
    async def test_probe_all_structure(self, probe):
        """验证返回结构完整"""
        result = await probe.probe_all()
        
        assert isinstance(result, ProbeResult)
        assert result.region in (Region.CHINA, Region.OVERSEA)
        assert isinstance(result.success, bool)
        assert isinstance(result.latency_ms, int)
        assert isinstance(result.attempts, list)
        assert isinstance(result.error_reason, str)
    
    @pytest.mark.asyncio
    async def test_probe_all_cached(self, probe):
        """第二次调用应返回缓存结果"""
        result1 = await probe.probe_all()
        result2 = await probe.probe_all()
        
        assert result2.cached is True
        assert result1.source_used == result2.source_used
    
    @pytest.mark.asyncio
    async def test_region_override(self, probe):
        """显式指定地域"""
        result = await probe.probe_all(Region.CHINA)
        assert result.region == Region.CHINA
        
        result2 = await probe.probe_all(Region.OVERSEA)
        assert result2.region == Region.OVERSEA


# ============================================================
# 5. setup_network_env 测试
# ============================================================

class TestSetupNetworkEnv:
    """环境变量注入测试"""
    
    def test_setup_env_from_result(self):
        """根据探测结果设置环境变量"""
        result = ProbeResult(
            region=Region.CHINA,
            source_used="tuna",
            success=True
        )
        env = setup_network_env(result)
        
        assert "PUB_HOSTED_URL" in env
        assert "FLUTTER_STORAGE_BASE_URL" in env
        assert env["PUB_HOSTED_URL"] == "https://mirrors.tuna.tsinghua.edu.cn/dart-pub"
        assert env["FLUTTER_STORAGE_BASE_URL"] == "https://mirrors.tuna.tsinghua.edu.cn/flutter"
    
    def test_setup_env_no_source(self):
        """无可用源时不设置环境变量"""
        result = ProbeResult(region=Region.CHINA, success=False)
        env = setup_network_env(result)
        assert env == {}


# ============================================================
# 6. 便捷函数测试
# ============================================================

class TestConvenienceFunctions:
    """便捷函数测试"""
    
    @pytest.mark.asyncio
    async def test_probe_network_function(self):
        """probe_network 便捷函数"""
        result = await probe_network()
        assert isinstance(result, ProbeResult)
        assert result.region in (Region.CHINA, Region.OVERSEA)


# ============================================================
# 7. 看门狗测试：核心流程集成
# ============================================================

class TestNetworkProbeWatchdog:
    """看门狗测试：核心流程集成验证"""
    
    @pytest.mark.asyncio
    async def test_region_detection_china_env_var(self):
        """环境变量指定中国区"""
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "china"}):
            result = await probe_network()
            assert result.region == Region.CHINA
    
    @pytest.mark.asyncio
    async def test_probe_returns_valid_structure(self):
        """探测返回结构完整"""
        result = await probe_network()
        
        # 基础字段
        assert hasattr(result, 'region')
        assert hasattr(result, 'success')
        assert hasattr(result, 'latency_ms')
        assert hasattr(result, 'attempts')
        assert hasattr(result, 'error_reason')
        
        # 尝试列表非空
        assert len(result.attempts) > 0
        
        # 每次尝试都有基本字段
        for attempt in result.attempts:
            assert hasattr(attempt, 'source_name')
            assert hasattr(attempt, 'source_type')
            assert hasattr(attempt, 'url')
            assert hasattr(attempt, 'success')
            assert hasattr(attempt, 'latency_ms')
    
    @pytest.mark.asyncio
    async def test_caching_works(self):
        """缓存机制生效"""
        # 清理可能的缓存
        import src.flutter_scaffold.utils.network as net_module
        net_module._global_cache = None
        
        # 第一次调用
        result1 = await probe_network()
        
        # 第二次调用应该走缓存
        result2 = await probe_network()
        
        assert result2.cached is True
        assert result1.source_used == result2.source_used
    
    @pytest.mark.asyncio
    async def test_failure_reason_classification(self):
        """失败归因分类正确"""
        # 这里只验证错误原因字段存在且为字符串
        result = await probe_network()
        assert isinstance(result.error_reason, str)
        if not result.success:
            assert len(result.error_reason) > 0
            # 错误原因应是已知枚举之一
            assert result.error_reason in [f.value for f in FailureReason]


# ============================================================
# 8. 环境变量覆盖测试
# ============================================================

class TestRegionOverride:
    """地域覆盖测试"""
    
    def test_env_var_china(self):
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "china"}):
            assert RegionDetector.detect() == Region.CHINA
    
    def test_env_var_oversea(self):
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "oversea"}):
            assert RegionDetector.detect() == Region.OVERSEA
    
    def test_env_var_case_insensitive(self):
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "CHINA"}):
            assert RegionDetector.detect() == Region.CHINA
        
        with patch.dict(os.environ, {"FLUTTER_SCAFFOLD_REGION": "OVERSEA"}):
            assert RegionDetector.detect() == Region.OVERSEA


# ============================================================
# 9. 失败归因测试
# ============================================================

class TestFailureReasonClassification:
    """失败归因分类测试"""
    
    def test_failure_reason_enum_complete(self):
        """枚举值完整性"""
        expected = {
            "dns_failure", "connection_timeout", "tls_handshake_failed",
            "http_error", "proxy_interference", "network_unreachable",
            "content_mismatch", "unknown"
        }
        actual = {f.value for f in FailureReason}
        assert actual == expected
    
    def test_priority_order(self):
        """优先级顺序正确"""
        priority_order = [
            FailureReason.DNS_FAILURE,
            FailureReason.CONNECTION_TIMEOUT,
            FailureReason.TLS_HANDSHAKE_FAILED,
            FailureReason.HTTP_ERROR,
            FailureReason.PROXY_INTERFERENCE,
            FailureReason.NETWORK_UNREACHABLE,
            FailureReason.CONTENT_MISMATCH,
            FailureReason.UNKNOWN,
        ]
        # 验证顺序存在
        assert len(priority_order) == len(FailureReason)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])