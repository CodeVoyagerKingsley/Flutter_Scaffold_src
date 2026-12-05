#!/usr/bin/env python3
"""Network Probe Module - 零依赖网络探测核心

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

    PUB_INDEX = "pub_index"  # Pub 包索引
    FLUTTER_STORAGE = "flutter_storage"  # Flutter 二进制存储
    ANDROID_MAVEN = "android_maven"  # Android Maven 仓库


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
    error_reason: str = ""  # FailureReason enum value (保持向后兼容)
    user_friendly_error: str = ""  # 用户友好的错误信息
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
                with open(self.cache_file, encoding="utf-8") as f:  # noqa: PTH123
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    def _save(self):
        try:
            with open(self.cache_file, "w", encoding="utf-8") as f:  # noqa: PTH123
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
        except Exception:  # noqa: S110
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
                    timestamp=a.get("timestamp", 0),
                )
                for a in data.get("attempts", [])
            ]
            return ProbeResult(
                region=Region(data["region"]),
                source_used=data.get("source_used"),
                success=data["success"],
                latency_ms=data["latency_ms"],
                attempts=attempts,
                error_reason=data.get("error_reason", ""),
                cached=True,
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
                        "timestamp": a.timestamp,
                    }
                    for a in result.attempts
                ],
                "error_reason": result.error_reason,
            },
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
            if 7 <= tz_offset <= 9:  # UTC+7 到 UTC+9 覆盖中国/新加坡/日本/韩国  # noqa: PLR2004
                return Region.CHINA
        except Exception:  # noqa: S110
            pass

        # 3. 语言环境启发式
        lang = os.getenv("LANG", "") + os.getenv("LC_ALL", "")
        if any(kw in lang.lower() for kw in ("zh_cn", "zh_cn", "zh_tw", "zh_hk")):
            return Region.CHINA

        # 4. 保守默认：海外
        return Region.OVERSEA


class HTTPProbe:
    """HTTP 探测器 - 零依赖，使用 urllib

    核心原则：TLS 握手成功 = 网络通（不管 HTTP 状态码）
    失败判据：TLS 握手失败、DNS 失败、TCP 连接超时、连接拒绝、连接重置
    """

    def __init__(self, timeout: float = 30.0, read_timeout: float = 60.0):
        self.timeout = timeout
        self.read_timeout = read_timeout

    def _is_storage_url(self, url: str) -> bool:
        """判断是否为存储类 URL（存储桶通常不支持 HEAD）"""
        storage_patterns = [
            "storage.googleapis.com",
            "storage.flutter-io.cn",
            "mirrors.tuna.tsinghua.edu.cn/flutter",
            "mirror.sjtu.edu.cn/flutter",
            "mirrors.aliyun.com/flutter",
            "/flutter/",
            "maven.aliyun.com",
            "maven.google.com",
            "mirrors.tuna.tsinghua.edu.cn/google/maven",
            "mirror.sjtu.edu.cn/repository/google",
            "mirror.sjtu.edu.cn/google/maven",
        ]
        return any(pattern in url for pattern in storage_patterns)

    async def probe_url(self, url: str) -> tuple[bool, int, Optional[str], str]:  # noqa: PLR0911
        """探测单个 URL
        返回: (success, latency_ms, error_type, error_detail)

        核心原则：TLS 握手成功 = 网络通（不管 HTTP 状态码）
        失败判据：TLS 握手失败、DNS 失败、TCP 连接超时、连接拒绝、连接重置
        """
        start = time.perf_counter()
        is_storage = self._is_storage_url(url)
        method = "GET" if self._is_storage_url(url) else "HEAD"

        try:
            req = urllib.request.Request(url, method="GET" if is_storage else "HEAD")  # noqa: S310
            req.add_header("User-Agent", "flutter_scaffold_network_probe/1.0")
            if is_storage:
                # 存储 URL 用 Range: bytes=0-0 只取 1 字节，避免下载大文件
                req.add_header("Range", "bytes=0-0")

            # 创建 SSL 上下文 - 严格验证证书
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = True
            ssl_context.verify_mode = ssl.CERT_REQUIRED

            # 创建 opener
            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))

            # 设置超时
            with opener.open(req, timeout=self.timeout) as response:
                latency_ms = int((time.perf_counter() - start) * 1000)
                # TLS 握手成功 = 网络通（不管 HTTP 状态码）
                return True, latency_ms, None, ""

        except ssl.SSLError as e:
            # TLS 握手失败 = 网络不通（证书错误、协议不匹配、握手超时）
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.TLS_HANDSHAKE_FAILED.value, str(e)

        except urllib.error.HTTPError as e:
            # HTTP 错误 = TLS 握手成功 = 网络通
            latency_ms = int((time.perf_counter() - start) * 1000)
            return True, latency_ms, None, ""

        except urllib.error.URLError as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            # 区分：SSL 错误已在前面捕获，这里处理网络层错误
            if isinstance(e.reason, ssl.SSLError):
                return False, latency_ms, FailureReason.TLS_HANDSHAKE_FAILED.value, str(e.reason)
            if isinstance(e.reason, socket.timeout):
                return (
                    False,
                    latency_ms,
                    FailureReason.CONNECTION_TIMEOUT.value,
                    "Connection timeout",
                )
            if isinstance(e.reason, socket.gaierror):
                return False, latency_ms, FailureReason.DNS_FAILURE.value, str(e.reason)
            if isinstance(e.reason, ConnectionRefusedError):
                return (
                    False,
                    latency_ms,
                    FailureReason.NETWORK_UNREACHABLE.value,
                    "Connection refused",
                )
            if isinstance(e.reason, ConnectionResetError):
                return (
                    False,
                    latency_ms,
                    FailureReason.PROXY_INTERFERENCE.value,
                    "Connection reset (possible proxy interference)",
                )
            return False, latency_ms, FailureReason.NETWORK_UNREACHABLE.value, str(e.reason)

        except socket.timeout:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.CONNECTION_TIMEOUT.value, "Connection timeout"
        except socket.gaierror as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.DNS_FAILURE.value, str(e)
        except Exception as e:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return False, latency_ms, FailureReason.UNKNOWN.value, str(e)

    def _classify_urllib_error(self, e: urllib.error.URLError) -> tuple[str, str]:  # noqa: PLR0911
        """分类 urllib 错误"""
        reason = e.reason
        if isinstance(reason, socket.timeout):
            return FailureReason.CONNECTION_TIMEOUT.value, "Connection timeout"
        if isinstance(reason, socket.gaierror):
            return FailureReason.DNS_FAILURE.value, str(reason)
        if isinstance(reason, ssl.SSLError):
            return FailureReason.TLS_HANDSHAKE_FAILED.value, str(reason)
        if isinstance(reason, ConnectionRefusedError):
            return FailureReason.NETWORK_UNREACHABLE.value, "Connection refused"
        if isinstance(reason, ConnectionResetError):
            return (
                FailureReason.PROXY_INTERFERENCE.value,
                "Connection reset (possible proxy interference)",
            )
        if hasattr(e, "code") and isinstance(e.code, int):
            if 400 <= e.code < 500:  # noqa: PLR2004
                return FailureReason.HTTP_ERROR.value, f"HTTP {e.code}"
            if 500 <= e.code < 600:  # noqa: PLR2004
                return FailureReason.HTTP_ERROR.value, f"HTTP {e.code} (server error)"
        return FailureReason.UNKNOWN.value, str(reason)


# 预定义源站配置
CHINA_SOURCES = [
    Source(
        name="cn-official",
        pub_url="https://pub.flutter-io.cn",
        storage_url="https://storage.flutter-io.cn",
        maven_url="https://maven.aliyun.com/repository/google",
        priority=10,
    ),
    Source(
        name="tuna",
        pub_url="https://mirrors.tuna.tsinghua.edu.cn/dart-pub",
        storage_url="https://mirrors.tuna.tsinghua.edu.cn/flutter",
        maven_url="https://mirrors.tuna.tsinghua.edu.cn/google/maven",
        priority=20,
    ),
    Source(
        name="sjtu",
        pub_url="https://mirror.sjtu.edu.cn/dart-pub",
        storage_url="https://mirror.sjtu.edu.cn/flutter",
        maven_url="https://mirror.sjtu.edu.cn/repository/google",
        priority=30,
    ),
    Source(
        name="aliyun",
        pub_url="https://mirrors.aliyun.com/dart-pub",
        storage_url="https://mirrors.aliyun.com/flutter",
        maven_url="https://maven.aliyun.com/repository/google",
        priority=40,
    ),
    Source(
        name="official",
        pub_url="https://pub.dev",
        storage_url="https://storage.googleapis.com",
        maven_url="https://maven.google.com",
        priority=50,
    ),
]

OVERSEA_SOURCES = [
    Source(
        name="official",
        pub_url="https://pub.dev",
        storage_url="https://storage.googleapis.com",
        maven_url="https://maven.google.com",
        priority=10,
    ),
    Source(
        name="tuna",
        pub_url="https://mirrors.tuna.tsinghua.edu.cn/dart-pub",
        storage_url="https://mirrors.tuna.tsinghua.edu.cn/flutter",
        maven_url="https://mirrors.tuna.tsinghua.edu.cn/google/maven",
        priority=20,
    ),
    Source(
        name="sjtu",
        pub_url="https://mirror.sjtu.edu.cn/dart-pub",
        storage_url="https://mirror.sjtu.edu.cn/flutter",
        maven_url="https://mirror.sjtu.edu.cn/repository/google",
        priority=30,
    ),
]


# 预定义镜像源（按优先级排序）
MIRRORS = [
    # 优先级 1: 官方源（需要 Google 可达）
    {
        "name": "official",
        "pub": "https://pub.dev",
        "storage": "https://storage.googleapis.com",
        "maven": "https://maven.google.com",
        "need_google": True,
    },
    # 优先级 2: flutter-io.cn 官方中国镜像
    {
        "name": "flutter-io.cn",
        "pub": "https://pub.flutter-io.cn",
        "storage": "https://storage.flutter-io.cn",
        "maven": "https://maven.aliyun.com/repository/google",
        "env": {
            "PUB_HOSTED_URL": "https://pub.flutter-io.cn",
            "FLUTTER_STORAGE_BASE_URL": "https://storage.flutter-io.cn",
        },
    },
    # 优先级 3: 清华源
    {
        "name": "tuna",
        "pub": "https://mirrors.tuna.tsinghua.edu.cn/dart-pub",
        "storage": "https://mirrors.tuna.tsinghua.edu.cn/flutter",
        "maven": "https://mirrors.tuna.tsinghua.edu.cn/google/maven",
    },
    # 优先级 4: 阿里源
    {
        "name": "aliyun",
        "pub": "https://mirrors.aliyun.com/dart-pub",
        "storage": "https://mirrors.aliyun.com/flutter",
        "maven": "https://maven.aliyun.com/repository/google",
    },
]


class NetworkProbe:
    """网络探测主类"""

    def __init__(self, cache: Optional[ProbeCache] = None):
        self.cache = cache or ProbeCache()
        self.probe = HTTPProbe()
        self.region_detector = RegionDetector()
        self._google_reachable: Optional[bool] = None

    async def _check_google_reachable(self) -> bool:
        """快速探测 Google 连通性（GET 请求 www.google.com，8秒超时）

        直接测 www.google.com，通就走官方源，不通走国内镜像。
        TLS 握手成功即视为连通。允许自签名证书以兼容企业代理环境。
        """
        if self._google_reachable is not None:
            return self._google_reachable
        try:
            import urllib.request
            import ssl
            import time

            req = urllib.request.Request(
                "https://www.google.com",
                method="GET",
                headers={"User-Agent": "flutter_scaffold_network_probe/1.0"},
            )

            # 允许自签名证书以兼容企业代理环境
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE

            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))

            start = time.perf_counter()
            with opener.open(req, timeout=8) as response:
                # 只要能建立连接并收到响应即视为连通
                self._google_reachable = True
        except Exception:
            self._google_reachable = False
        return self._google_reachable

    async def get_sources(self, region: Region) -> List[Source]:
        """根据地域获取源站列表（按优先级排序）

        中国用户策略：
        - Google 存储可达 -> 有 VPN/代理，直接用官方源（最快、最稳）
        - Google 不通 -> 走国内镜像源
        海外用户直接用官方源
        """
        if region == Region.CHINA:
            # 中国用户：检测 Google 连通性判断是否有 VPN
            google_ok = await self._check_google_reachable()
            if google_ok:  # noqa: SIM108
                # Google 通 = 有 VPN/代理，直接用官方源（最快、最稳）
                sources = OVERSEA_SOURCES
            else:
                sources = CHINA_SOURCES
        else:
            sources = OVERSEA_SOURCES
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
            error_detail=error_detail if not success else "",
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
        """完整探测流程：地域检测 -> 源站探测 -> 结果聚合

        策略：尝试所有可用源站，直到找到三层全通的源站。
        中国用户：先检测 Google 连通性，有 VPN 则优先官方源，无 VPN 优先国内镜像。
        首选源站集合全失败时，自动尝试备选源站集合。
        所有源站都失败时，才返回失败结果。
        """
        # 1. 检测地域
        if region is None:
            region = self.region_detector.detect()

        # 2. 检查缓存
        cached = self.cache.get(region)
        if cached:
            return cached

        # 获取两套源站列表
        primary_sources = await self.get_sources(region)
        fallback_sources = OVERSEA_SOURCES if region == Region.CHINA else CHINA_SOURCES
        fallback_sources = sorted(fallback_sources, key=lambda s: s.priority)

        # 尝试探测：先主源站，失败则尝试备选
        for sources in [primary_sources, fallback_sources]:
            all_attempts = []
            source_used = None
            success = False
            total_latency = 0

            for source in sources:
                attempts = await self.probe_source(source)
                all_attempts.extend(attempts)

                # 检查该源站是否满足 Flutter pub get 所需的核心层（PUB_INDEX + FLUTTER_STORAGE）
                # ANDROID_MAVEN 为可选项，仅用于 Android 构建，不影响 pub get
                pub_ok = any(a.success for a in attempts if a.source_type == SourceType.PUB_INDEX)
                storage_ok = any(
                    a.success for a in attempts if a.source_type == SourceType.FLUTTER_STORAGE
                )
                if pub_ok and storage_ok:
                    success = True
                    source_used = source.name
                    total_latency = sum(a.latency_ms for a in attempts if a.success) // max(
                        1, sum(1 for a in attempts if a.success)
                    )
                    break  # 找到可用源站，停止探测

            if success:
                break  # 找到可用源站，停止尝试

        # 5. 聚合结果
        if success:
            error_reason = ""
            user_friendly_error = ""
        else:
            # 所有源站都失败，生成错误归因（保持向后兼容）和用户友好信息
            error_types = [a.error_type for a in all_attempts if a.error_type]
            if error_types:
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
                error_reason = min(
                    error_types,
                    key=lambda x: priority_order.index(x) if x in priority_order else 999,
                )
            else:
                error_reason = FailureReason.UNKNOWN.value

            # 生成用户友好的错误信息
            user_friendly_error = self._generate_user_friendly_error(all_attempts)

        result = ProbeResult(
            region=region,
            source_used=source_used,
            success=success,
            latency_ms=total_latency,
            attempts=all_attempts,
            error_reason=error_reason,
            user_friendly_error=user_friendly_error,
        )

        # 缓存结果
        self.cache.set(region, result)

        return result

    def _generate_user_friendly_error(self, attempts: List[ProbeAttempt]) -> str:
        """生成用户友好的错误信息（最后兜底才显示）"""
        # 收集所有错误类型
        error_types = [a.error_type for a in attempts if a.error_type]
        if not error_types:
            return "网络探测失败：未知错误"

        # 使用与 error_reason 相同的优先级逻辑，取优先级最高的错误类型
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
        main_error = min(
            error_types, key=lambda x: priority_order.index(x) if x in priority_order else 999
        )

        # 用户友好的错误信息映射
        error_messages = {
            FailureReason.HTTP_ERROR.value: (
                "网络请求返回 HTTP 错误（如 403/403/500）\n"
                "可能原因：代理/VPN 拦截、镜像源异常、服务端限流\n"
                "建议：\n"
                "  1. 检查代理/VPN 分流规则，确保 pub.dev/storage.googleapis.com 直连\n"
                "  2. 尝试关闭 VPN/代理，或配置分流规则放行 Flutter 相关域名\n"
                "  3. 设置环境变量 FLUTTER_SCAFFOLD_REGION=china 强制使用国内镜像源"
            ),
            FailureReason.PROXY_INTERFERENCE.value: (
                "检测到代理/VPN 干扰 Flutter 相关域名访问\n"
                "建议：\n"
                "  1. 关闭 VPN/代理，或配置分流规则直连 pub.dev/storage.googleapis.com\n"
                "  2. 设置环境变量 FLUTTER_SCAFFOLD_REGION=china 强制使用国内镜像源"
            ),
            FailureReason.CONNECTION_TIMEOUT.value: (
                "连接超时，网络延迟过高或被防火墙拦截\n"
                "建议：\n"
                "  1. 检查网络连接是否正常\n"
                "  2. 尝试关闭 VPN/代理\n"
                "  3. 设置 FLUTTER_SCAFFOLD_REGION=china 使用国内镜像源"
            ),
            FailureReason.DNS_FAILURE.value: (
                "DNS 解析失败，无法解析 Flutter 相关域名\n"
                "建议：\n"
                "  1. 检查 DNS 设置，尝试使用 114.114.114.114 或 8.8.8.8\n"
                "  2. 检查是否有 DNS 污染，尝试开启 DoH/DoT"
            ),
            FailureReason.TLS_HANDSHAKE_FAILED.value: (
                "TLS 握手失败，可能是中间人攻击或证书问题\n"
                "建议：\n"
                "  1. 检查是否有企业级防火墙/SSL 拦截\n"
                "  2. 尝试关闭 VPN/代理"
            ),
            FailureReason.NETWORK_UNREACHABLE.value: (
                "网络不可达，无法连接到任何 Flutter 源站\n"
                "建议：\n"
                "  1. 检查网络是否连通\n"
                "  2. 检查防火墙/杀毒软件是否拦截"
            ),
            FailureReason.CONTENT_MISMATCH.value: (
                "响应内容异常，可能被拦截或篡改\n建议：检查代理/VPN 是否修改了响应内容"
            ),
        }

        # 获取对应的错误信息
        message = error_messages.get(main_error, "网络探测失败：未知错误")

        # 附加通用建议
        message += "\n\n如果问题持续，可尝试：\n"
        message += "  export FLUTTER_SCAFFOLD_REGION=china  # 强制使用国内镜像\n"
        message += (
            "  或访问 https://github.com/flutter/flutter/wiki/Using-Flutter-in-China 查看详细指南"
        )

        return message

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
            print(
                f"  {a.source_name} {a.source_type.value}: {'OK' if a.success else 'FAIL'} ({a.latency_ms}ms) {a.error_type or ''}"
            )

    asyncio.run(test())
