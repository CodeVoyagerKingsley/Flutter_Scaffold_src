#!/usr/bin/env python3
"""
Network Probe Module - 零依赖网络探测核心

提供三层探测：Pub 索引 / Flutter Storage / Android Maven
零依赖地域检测：环境变量 > 时区 > 语言 > 默认海外
失败归因：DNS/超时/TLS/HTTP/代理干扰 + 10min 缓存
"""

import asyncio
import os
import time
import socket
import ssl
import json
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse
import urllib.request
import urllib.error


class Region(Enum):
    """用户地域"""
    CHINA = "china"
    OVERSEA = "oversea"


class SourceType(Enum):
    """源站类型"""
    PUB_INDEX = "pub_index"        # Pub 包索引
    FLUTTER_STORAGE = "flutter_storage"  # Flutter 二进制存储
    ANDROID_MAVEN = "android_maven"      # Android Maven 仓库


@dataclass(frozen=True)
class Source:
    """探测源站配置"""
    name: str
    pub_url: str
    storage_url: str
    maven_url: str
    priority: int = 0  # 数字越小优先级越高


@dataclass
class ProbeAttempt:
    """单次探测尝试记录"""
    source_name: str
    source_type: SourceType
    url: str
    success: bool
    latency_ms: int
    error_type: Optional[str] = None
    error_detail: str = ""
    timestamp: float = field(default_factory=time.time)


@dataclass
class ProbeResult:
    """探测结果"""
    region: Region
    source_used: Optional[str] = None
    success: bool = False
    latency_ms: int = 0
    attempts: List[ProbeAttempt] = field(default_factory=list)
    error_reason: str = ""
    cached: bool = False


class FailureReason(Enum):
    """失败归因分类"""
    DNS_FAILURE = "dns_failure"
    CONNECTION_TIMEOUT = "connection_timeout"
    TLS_HANDSHAKE_FAILED = "tls_handshake_failed"
    HTTP_ERROR = "http_error"
    PROXY_INTERFERENCE = "proxy_interference"
    NETWORK_UNREACHABLE = "network_unreachable"
    CONTENT_MISMATCH = "content_mismatch"
    UNKNOWN = "unknown"


class ProbeCache:
    """探测结果缓存 - 10分钟 TTL"""
    
    def __init__(self, ttl_seconds: int = 600, cache_dir: Optional[Path] = None):
        self.ttl_seconds = ttl_seconds
        self.cache_dir = cache_dir or Path.home() / ".flutter_scaffold" / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / "network_probe_cache.json"
        self._cache: Dict[str, Any] = {}
        self._load()
    
    def _load(self):
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}
    
    def _save(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    
    def _make_key(self, region: Region) -> str:
        return f"probe_{region.value}"
    
    def get(self, region: Region) -> Optional[ProbeResult]:
        key = self._make_key(region)
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        if time.time() - entry.get("timestamp", 0) > self.ttl_seconds:
            del self._cache[key]
            self._save()
            return None
        
        # 重构 ProbeResult
        try:
            data = entry["data"]
            attempts = [
                ProbeAttempt(
                    source_name=a["source_name"],
                    source_type=SourceType(a["source_type"]),
                    url=a["url"],
                    success=a["success"],
                    latency_ms=a["latency_ms"],
                    error_type=a.get("error_type"),
                    error_detail=a.get("error_detail", ""),
                    timestamp=a.get("timestamp", 0)
                ) for a in data.get("attempts", [])
            ]
            return ProbeResult(
                region=Region(data["region"]),
                source_used=data.get("source_used"),
                success=data["success"],
                latency_ms=data["latency_ms"],
                attempts=attempts,
                error_reason=data.get("error_reason", ""),
                cached=True
            )
        except Exception:
            return None
    
    def set(self, region: Region, result: ProbeResult):
        key = self._make_key(region)
        self._cache[key] = {
            "timestamp": time.time(),
            "data": {
                "region": result.region.value,
                "source_used": result.source_used,
                "success": result.success,
                "latency_ms": result.latency_ms,
                "attempts": [
                    {
                        "source_name": a.source_name,
                        "source_type": a.source_type.value,
                        "url": a.url,
                        "success": a.success,
                        "latency_ms": a.latency_ms,
                        "error_type": a.error_type,
                        "error_detail": a.error_detail,
                        "timestamp": a.timestamp
                    } for a in result.attempts
                ],
                "error_reason": result.error_reason
            }
        }
        self._save()


class RegionDetector:
    """零依赖地域检测：环境变量 > 时区 > 语言 > 默认海外"""
    
    @staticmethod
    def detect() -> Region:
        # 1. 环境变量最高优先级（用户显式控制）
        if region := os.getenv("FLUTTER_SCAFFOLD_REGION"):
            return Region(region.lower())
        
        # 2. 时区启发式（零依赖，离线可用）
        try:
            import time
            tz_offset = -time.timezone // 3600  # UTC 偏移小时
            if 7 <= tz_offset <= 9:  # UTC+7 到 UTC+9 覆盖中国/新加坡/日本/韩国
                return Region.CHINA
        except Exception:
            pass
        
        # 3. 语言环境启发式
        lang = os.getenv("LANG", "") + os.getenv("LC_ALL", "")
        if any(kw in lang.lower() for kw in ("zh_cn", "zh_cn", "zh_tw", "zh_hk")):
            return Region.CHINA
        
        # 4. 保守默认：海外
        return Region.OVERSEA


class HTTPProbe:
    """HTTP 探测器 - 零依赖，使用 urllib"""
    
    def __init__(self, timeout: float = 3.0, read_timeout: float = 5.0):
        self.timeout = timeout
        self.read_timeout = read_timeout
    
    async def probe_url(self, url: str) -> tuple[bool, int, Optional[str], str]:
        """
        探测单个 URL
        返回: (success, latency_ms, error_type, error_detail)
        """
        start = time.perf_counter()
        try:
            req = urllib.request.Request(url, method='HEAD')
            req.add_header('User-Agent', 'flutter_scaffold_network_probe/1.0')
            
            # 创建 SSL 上下文
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            # 创建 opener
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=ssl_context)
            )
            
            # 设置超时
            with opener.open(req, timeout=self.timeout) as response:
                latency_ms = int((time.perf_counter() - start) * 1000)
                return True, latency_ms, None, ""
                
        except urllib.error.URLError as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_type, error_detail = self._classify_urllib_error(e)
            return False, latency_ms, error_type, str(e)
        except socket.timeout:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.CONNECTION_TIMEOUT.value, "Connection timeout"
        except ssl.SSLError as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.TLS_HANDSHAKE_FAILED.value, str(e)
        except socket.gaierror as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.DNS_FAILURE.value, str(e)
        except Exception as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.UNKNOWN.value, str(e)
    
    def _classify_urllib_error(self, e: urllib.error.URLError) -> tuple[str, str]:
        """分类 urllib 错误"""
        reason = e.reason
        if isinstance(reason, socket.timeout):
            return FailureReason.CONNECTION_TIMEOUT.value, "Connection timeout"
        elif isinstance(reason, socket.gaierror):
            return FailureReason.DNS_FAILURE.value, str(reason)
        elif isinstance(reason, ssl.SSLError):
            return FailureReason.TLS_HANDSHAKE_FAILED.value, str(reason)
        elif isinstance(reason, ConnectionRefusedError):
            return FailureReason.NETWORK_UNREACHABLE.value, "Connection refused"
        elif isinstance(reason, ConnectionResetError):
            return FailureReason.PROXY_INTERFERENCE.value, "Connection reset (possible proxy interference)"
        elif hasattr(e, 'code') and isinstance(e.code, int):
            if 400 <= e.code < 500:
                return FailureReason.HTTP_ERROR.value, f"HTTP {e.code}"
            elif 500 <= e.code < 600:
                return FailureReason.HTTP_ERROR.value, f"HTTP {e.code} (server error)"
        return FailureReason.UNKNOWN.value, str(reason)


# 预定义源站配置
CHINA_SOURCES = [
    Source(
        name="cn-official",
        pub_url="https://pub.flutter-io.cn",
        storage_url="https://storage.flutter-io.cn",
        maven_url="https://maven.aliyun.com/repository/google",
        priority=10
    ),
    Source(
        name="tuna",
        pub_url="https://mirrors.tuna.tsinghua.edu.cn/dart-pub",
        storage_url="https://mirrors.tuna.tsinghua.edu.cn/flutter",
        maven_url="https://mirrors.tuna.tsinghua.edu.cn/google/maven",
        priority=20
    ),
    Source(
        name="sjtu",
        pub_url="https://mirror.sjtu.edu.cn/dart-pub",
        storage_url="https://mirror.sjtu.edu.cn/flutter",
        maven_url="https://mirror.sjtu.edu.cn/repository/google",
        priority=30
    ),
    Source(
        name="aliyun",
        pub_url="https://mirrors.aliyun.com/dart-pub",
        storage_url="https://mirrors.aliyun.com/flutter",
        maven_url="https://maven.aliyun.com/repository/google",
        priority=40
    ),
    Source(
        name="official",
        pub_url="https://pub.dev",
        storage_url="https://storage.googleapis.com",
        maven_url="https://maven.google.com",
        priority=50
    ),
]

OVERSEA_SOURCES = [
    Source(
        name="official",
        pub_url="https://pub.dev",
        storage_url="https://storage.googleapis.com",
        maven_url="https://maven.google.com",
        priority=10
    ),
    Source(
        name="tuna",
        pub_url="https://mirrors.tuna.tsinghua.edu.cn/dart-pub",
        storage_url="https://mirrors.tuna.tsinghua.edu.cn/flutter",
        maven_url="https://mirrors.tuna.tsinghua.edu.cn/google/maven",
        priority=20
    ),
    Source(
        name="sjtu",
        pub_url="https://mirror.sjtu.edu.cn/dart-pub",
        storage_url="https://mirror.sjtu.edu.cn/flutter",
        maven_url="https://mirror.sjtu.edu.cn/repository/google",
        priority=30
    ),
]


class NetworkProbe:
    """网络探测主类"""
    
    def __init__(self, cache: Optional[ProbeCache] = None):
        self.cache = cache or ProbeCache()
        self.probe = HTTPProbe()
        self.region_detector = RegionDetector()
    
    def get_sources(self, region: Region) -> List[Source]:
        """根据地域获取源站列表（按优先级排序）"""
        sources = CHINA_SOURCES if region == Region.CHINA else OVERSEA_SOURCES
        return sorted(sources, key=lambda s: s.priority)
    
    async def probe_single(self, source: Source, source_type: SourceType) -> ProbeAttempt:
        """探测单个源站的单个层级"""
        url_map = {
            SourceType.PUB_INDEX: source.pub_url,
            SourceType.FLUTTER_STORAGE: source.storage_url,
            SourceType.ANDROID_MAVEN: source.maven_url,
        }
        url = url_map[source_type]
        success, latency_ms, error_type, error_detail = await self.probe.probe_url(url)
        return ProbeAttempt(
            source_name=source.name,
            source_type=source_type,
            url=url,
            success=success,
            latency_ms=latency_ms,
            error_type=error_type if not success else None,
            error_detail=error_detail if not success else ""
        )
    
    async def probe_source(self, source: Source) -> List[ProbeAttempt]:
        """并发探测单个源站的三层"""
        tasks = [
            self.probe_single(source, SourceType.PUB_INDEX),
            self.probe_single(source, SourceType.FLUTTER_STORAGE),
            self.probe_single(source, SourceType.ANDROID_MAVEN),
        ]
        return await asyncio.gather(*tasks)
    
    async def probe_all(self, region: Optional[Region] = None) -> ProbeResult:
        """完整探测流程：地域检测 -> 源站探测 -> 结果聚合"""
        # 1. 检测地域
        if region is None:
            region = self.region_detector.detect()
        
        # 2. 检查缓存
        cached = self.cache.get(region)
        if cached:
            return cached
        
        # 3. 获取源站列表
        sources = self.get_sources(region)
        
        # 4. 并发探测所有源站
        all_attempts = []
        source_used = None
        success = False
        total_latency = 0
        
        for source in sources:
            attempts = await self.probe_source(source)
            all_attempts.extend(attempts)
            
            # 检查该源站是否三层全通
            if all(a.success for a in attempts):
                success = True
                source_used = source.name
                total_latency = sum(a.latency_ms for a in attempts) // len(attempts)
                break  # 找到可用源站，停止探测
        
        # 4. 聚合结果
        if success:
            error_reason = ""
        else:
            # 聚合失败归因
            error_types = [a.error_type for a in all_attempts if a.error_type]
            if error_types:
                # 取优先级最高的错误类型
                priority_order = [
                    FailureReason.DNS_FAILURE.value,
                    FailureReason.CONNECTION_TIMEOUT.value,
                    FailureReason.TLS_HANDSHAKE_FAILED.value,
                    FailureReason.HTTP_ERROR.value,
                    FailureReason.PROXY_INTERFERENCE.value,
                    FailureReason.NETWORK_UNREACHABLE.value,
                    FailureReason.CONTENT_MISMATCH.value,
                    FailureReason.UNKNOWN.value,
                ]
                error_reason = min(error_types, key=lambda x: priority_order.index(x) if x in priority_order else 999)
            else:
                error_reason = FailureReason.UNKNOWN.value
        
        result = ProbeResult(
            region=region,
            source_used=source_used,
            success=success,
            latency_ms=total_latency,
            attempts=all_attempts,
            error_reason=error_reason
        )
        
        # 5. 缓存结果
        self.cache.set(region, result)
        
        return result


# 便捷函数
async def probe_network(region: Optional[Region] = None) -> ProbeResult:
    """便捷函数：执行完整网络探测"""
    probe = NetworkProbe()
    return await probe.probe_all(region)


def setup_network_env(result: ProbeResult) -> Dict[str, str]:
    """根据探测结果设置环境变量"""
    env = {}
    if result.source_used:
        # 找到对应的源站
        all_sources = CHINA_SOURCES + OVERSEA_SOURCES
        for source in all_sources:
            if source.name == result.source_used:
                env["PUB_HOSTED_URL"] = source.pub_url
                env["FLUTTER_STORAGE_BASE_URL"] = source.storage_url
                break
    return env


if __name__ == "__main__":
    # 简单测试
    async def test():
        result = await probe_network()
        print(f"Region: {result.region}")
        print(f"Success: {result.success}")
        print(f"Source: {result.source_used}")
        print(f"Latency: {result.latency_ms}ms")
        print(f"Error: {result.error_reason}")
        for a in result.attempts:
            print(f"  {a.source_name} {a.source_type.value}: {'OK' if a.success else 'FAIL'} ({a.latency_ms}ms) {a.error_type or ''}")
    
    asyncio.run(test())