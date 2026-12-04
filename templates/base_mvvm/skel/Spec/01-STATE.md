# {{ProjectName}} — 架构快照

> **只覆盖不追加** · 与代码强绑定 · 需要模块边界、数据流、关键 API 时读此文件

---

## 🏛️ 整体分层（Clean Architecture + MVVM）

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                       │
│  Widget (ConsumerWidget/HookWidget) → ViewModel (Notifier)  │
│                    ↓ 观察 / 触发                             │
│  State (Freezed Sealed Class) ←→ UI Events                  │
└─────────────────────────────────────────────────────────────┘
                              ↓ (依赖倒置：依赖 Repository 接口)
┌─────────────────────────────────────────────────────────────┐
│                       Domain Layer                          │
│  Entity (Freezed) ← Repository Interface ← UseCase          │
│  纯 Dart、零 Flutter 依赖、可单测                            │
└─────────────────────────────────────────────────────────────┘
                              ↓ (实现 Repository 接口)
┌─────────────────────────────────────────────────────────────┐
│                        Data Layer                           │
│  Repository Impl → Local DataSource (Drift DAO)             │
│                  → Remote DataSource (Retrofit API)         │
│                  → Cache Strategy (内存 + 本地)             │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      Core / Platform                        │
│  Config / DI / PlatformAdapter / Errors / Utils             │
└─────────────────────────────────────────────────────────────┘
```

---

## 📦 模块边界与依赖规则（违者 `flutter analyze` 报错）

| 模块 | 允许依赖 | 禁止依赖 | 备注 |
|---|---|---|---|
| `presentation` | `domain`, `core` | `data`, 具体实现类 | 只依赖 Repository 接口 |
| `domain` | `core` | `presentation`, `data`, 任何 Flutter/第三方 | 纯 Dart、零外部依赖 |
| `data` | `domain`, `core`, `drift`, `dio`, `retrofit` | `presentation` | 实现细节内聚 |
| `core` | 标准库、极少第三方 | 任何业务层 | 通用基础设施 |

> **强制约束**：`analysis_options.yaml` 已配置 `dependency_validator`，跨层违规直接报错。

---

## 🔄 核心数据流（以「设置页修改主题」为例）

```
User Action (UI)
    │
    ▼
ViewModel (ThemeNotifier extends AutoDisposeAsyncNotifier<ThemeState>)
    │ 1. 调用 UseCase: UpdateThemeUseCase.execute(themeMode)
    ▼
UseCase (单一职责)
    │ 2. 调用 Repository: ThemeRepository.updateTheme(themeMode)
    ▼
Repository Impl (ThemeRepositoryImpl)
    │ 3a. 本地持久化: LocalDataSource (Drift DAO) → INSERT/UPDATE
    │ 3b. (可选) 同步远程: RemoteDataSource (Retrofit) → PATCH /api/theme
    ▼
LocalDataSource (Drift) → 返回 Result<Unit, Failure>
    │
    ▼
UseCase 封装 Result → 返回 Result<ThemeMode, Failure>
    │
    ▼
ViewModel 更新 State (AsyncData / AsyncError)
    │
    ▼
UI 重建 (ConsumerWidget 监听 themeProvider.select((s) => s.themeMode))
```

---

## 🧩 已注册的核心 Provider（`lib/core/di/providers.dart`）

| Provider | 类型 | 作用域 | 说明 |
|---|---|---|---|
| `themeProvider` | `AutoDisposeAsyncNotifierProvider<ThemeNotifier, ThemeState>` | 页面级 | 主题状态、切换逻辑 |
| `settingsRepositoryProvider` | `Provider<SettingsRepository>` | 应用级 | 单例 Repository 实现 |
| `driftDatabaseProvider` | `Provider<AppDatabase>` | 应用级 | Drift 单例、懒初始化 |
| `dioClientProvider` | `Provider<Dio>` | 应用级 | 配置好的 Dio（拦截器链已装好） |
| `apiClientProvider` | `Provider<ApiClient>` | 应用级 | Retrofit 生成的客户端 |
| `connectivityProvider` | `StreamProvider<ConnectivityResult>` | 应用级 | 网络状态监听（离线队列用） |

---

## 🗃️ Drift 数据库 Schema（当前版本 `schemaVersion = 1`）

| 表 | 关键字段 | 索引 | 备注 |
|---|---|---|---|
| `user_settings` | `key` (PK), `value`, `updated_at` | `key` 唯一 | KV 存储，主题/语言/偏好设置 |
| `app_cache` | `id` (PK), `cache_key`, `cache_value`, `expires_at` | `cache_key`, `expires_at` | 通用缓存表、TTL 自动清理 |

> **迁移策略**：`tool/codegen.dart` 集成 `drift_dev schema dump` + `drift_dev schema generate`，版本升级时自动生成迁移脚本存入 `lib/data/source/local/migrations/`。

---

## 🌐 网络层拦截器链（`lib/core/di/dio_client.dart` 构建顺序）

```
Request →
  1. ConnectivityInterceptor (离线即抛 OfflineFailure) →
  2. AuthInterceptor (自动附加 Bearer Token、401 刷新) →
  3. LoggingInterceptor (dart:developer log, 仅 debug) →
  4. RetryInterceptor (指数退避，默认 3 次，仅幂等 GET/HEAD) →
  5. ErrorMappingInterceptor (DioException → Failure 统一建模) →
Response
```

---

## ⚠️ 已知问题 / 技术债（生成项目初始状态）

| 编号 | 模块 | 问题描述 | 严重度 | 计划解决 |
|---|---|---|---|---|
| **KNOWN-001** | `presentation` | 示例 `HomePage` 仍为占位 Widget，需替换为真实业务入口 | P3 | 首个业务闭环时替换 |
| **KNOWN-002** | `data/local` | Drift 数据库仅建 `user_settings`、`app_cache` 两表，业务表需按需添加 | P2 | 按领域模型逐步迁移 |
| **KNOWN-003** | `core/platform` | Windows/macOS/Linux 原生窗口控制（最小化/托盘/全屏）仅有空实现 | P3 | 需时接入 `window_manager` |
| **KNOWN-004** | `test` | 集成测试目录为空，需补 `integration_test/` 真机/模拟器跑法 | P2 | CI 阶段补齐 |
| **KNOWN-005** | `l10n` | `slang` 仅内置 `en`/`zh_CN`，其他语言需手动加 `i18n/{{lang}}.json` | P3 | 按发布地区扩展 |

---

## 📌 关键 API 速查（给 AI 秒查签名用）

| 场景 | 入口文件 | 关键类/函数 |
|---|---|---|
| 启动依赖图初始化 | `lib/main.dart` | `ProviderScope` + `GoRouter` + `Slang` |
| 主题切换 | `lib/presentation/settings/viewmodel/theme_notifier.dart` | `ThemeNotifier.toggleTheme()` |
| 本地 KV 读写 | `lib/data/source/local/settings_dao.dart` | `SettingsDao.get(key)`, `set(key, value)` |
| 网络请求统一入口 | `lib/data/source/remote/api_client.dart` | `ApiClient` (Retrofit 生成) |
| 统一错误建模 | `lib/core/errors/failures.dart` | `Failure` 密封类 + 子类 |

---

> **维护规则**：本文件**只覆盖不追加**。架构调整、模块边界变更、新增核心 Provider、Schema 升级时**全量覆盖更新**。历史记录去 `Spec/log/`。
