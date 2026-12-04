# {{ProjectName}} — 反模式黑名单 (NEVER-RETRY)

> **去重后 50 条** · 分级 P0(必现崩溃/数据丢失) ~ P3(代码腐化) · 开工前必读、代码评审、排查疑难时自检

---

## 🔴 P0 — 必现崩溃 / 数据丢失 / 安全漏洞

| 编号 | 反模式 | 正确做法 | 典型后果 |
|---|---|---|---|
| **NEVER-001** | `BuildContext` 跨异步间隙使用（`await` 后用 `context`） | `mounted` 检查 / `context.mounted` (Flutter 3.7+) / 捕获 `Navigator` 引用 | `StateError: build() called after dispose()`、导航崩溃 |
| **NEVER-002** | `StreamController` / `Timer` / `AnimationController` 未 `dispose` | `StatefulWidget.dispose()` / `AutoDispose` / `ref.onDispose()` | 内存泄漏、多次回调、崩溃 |
| **NEVER-003** | `ListView`/`GridView` 无 `shrinkWrap` + 无限制父级 | `ListView.builder` + `shrinkWrap: true` / `Flexible` / `Expanded` | `RenderFlex overflow`、布局崩溃 |
| **NEVER-004** | Drift 事务中混用 `select()` 与 `update()` 导致死锁 | 事务内仅用 `transaction(() async { ... })` 封装、避免嵌套事务 | 数据库死锁、ANR |
| **NEVER-005** | Dio `BaseOptions.baseUrl` 末尾带 `/` + `@GET("/api")` 导致双斜杠 | `baseUrl` 不带尾斜杠、路径以 `/` 开头 | 请求 404、签名校验失败 |
| **NEVER-006** | `freezed` 密封类未覆盖所有 `when`/`map` 分支 | `when(orElse: ...)` / 编译期 `exhaustive` 检查 | 新增子类时运行时崩溃 |
| **NEVER-007** | `go_router` `redirect` 返回同路由造成无限重定向 | `redirect` 仅做守卫、返回 `null` 或不同路径 | 白屏、栈溢出 |
| **NEVER-008** | `Riverpod` `ref.read` 在 `build`/`buildAsync` 外调用未注册 Provider | 仅在 `Notifier`/`Consumer`/`Provider` 内用 `ref` | `ProviderNotFoundException` |
| **NEVER-009** | `slang` 翻译键缺失参数 / 类型不匹配 | 生成后编译即报错、CI 强制 `dart run slang` | 运行时 `FormatException` |
| **NEVER-010** | `PlatformChannel` 调用未检查 `Platform.isXxx` 导致桌面端崩溃 | `if (Platform.isWindows) ...` / `PlatformAdapter` 抽象 | `MissingPluginException`、原生崩溃 |

---

## 🟠 P1 — 逻辑错误 / 性能陷阱 / 体验破坏

| 编号 | 反模式 | 正确做法 |
|---|---|---|
| **NEVER-011** | `setState` 在 `dispose` 后调用 | `mounted` 守卫 / `AutoDisposeNotifier` |
| **NEVER-012** | `ListView` 里直接 `itemBuilder` 返回 `FutureBuilder` | 用 `FutureProvider` + `Consumer` / 预加载数据 |
| **NEVER-013** | `Riverpod` `StateNotifier` 直接 `state = newState` 触发多次 rebuild | 用 `freezed` 密封类、`state = state.copyWith(...)` |
| **NEVER-014** | `Drift` `select().watch()` 返回 `Stream<List<T>>` 直接传给 `ListView.builder` | 用 `StreamBuilder` 或 `Consumer` + `AsyncValue<List<T>>` |
| **NEVER-015** | `Retrofit` `@GET` 返回 `Future<Response<T>>` 未处理 4xx/5xx | 统一 `ErrorMappingInterceptor` 映射为 `Failure` |
| **NEVER-016** | `go_router` `path` 参数未 `Uri.decodeComponent` 导致中文乱码 | `pathParameters['id']?.let(Uri.decodeComponent)` |
| **NEVER-017** | `Dio` 拦截器链顺序错误：`Auth` 在 `Retry` 之后导致刷新 Token 重试失效 | 顺序：Connectivity → Auth → Logging → Retry → ErrorMap |
| **NEVER-018** | `flutter_riverpod` `ProviderScope` 嵌套导致 override 失效 | 仅在 `main.dart` 根部单层 `ProviderScope` |
| **NEVER-019** | `slang` 多语言 JSON 缺少 `locale` 字段导致回退语言错误 | 每个 `i18n/{{lang}}.json` 必须含 `"locale": "zh_CN"` |
| **NEVER-020** | `freezed` `@Default` 值为可变对象（`[]`/`{}`）导致共享引用 | `@Default([])` 仅用于不可变字面量、可变用工厂构造 |

---

## 🟡 P2 — 代码腐化 / 可维护性下降 / 技术债

| 编号 | 反模式 | 正确做法 |
|---|---|---|
| **NEVER-021** | 业务逻辑写在 Widget `build` 里 | 提取到 `UseCase` / `ViewModel` |
| **NEVER-022** | `Repository` 直接暴露 `Drift` `Table`/DAO 给上层 | 只暴露 `Entity` / `Result<Entity, Failure>` |
| **NEVER-023** | `UseCase` 做多件事（如：查询+缓存+网络+日志） | 单一职责，组合多个小 UseCase |
| **NEVER-024** | `domain` 层引用 `flutter_riverpod` / `dio` / `drift` | 纯 Dart，零外部依赖 |
| **NEVER-025** | `data` 层直接 import `presentation` Widget | 依赖倒置，`data` 实现 `domain` 接口 |
| **NEVER-026** | 硬编码字符串（API 路径、Key、错误码） | 抽到 `core/constants/` / `core/config/` |
| **NEVER-027** | `print` / `debugPrint` 残留生产代码 | 统一 `Logger` (`core/utils/logger.dart`) |
| **NEVER-028** | `async` 函数不 `await` 直接返回 `Future` 导致异常丢失 | 统一 `Result<T, Failure>` 封装、顶层统一处理 |
| **NEVER-029** | `Equatable`/`freezed` 实体未覆盖 `props` 导致集合去重失效 | `freezed` 自动生成 `==`/`hashCode` |
| **NEVER-030** | 测试用 `pumpWidget` 无 `pumpAndSettle` 导致异步断言失败 | `await tester.pumpAndSettle()` / `pumpFrames` |

---

## 🟢 P3 — 风格不统一 / 可读性 / 最佳实践偏离

| 编号 | 反模式 | 正确做法 |
|---|---|---|
| **NEVER-031** | `import 'package:flutter/src/...'` 导入私有 API | 仅 `package:flutter/...` 公开 API |
| **NEVER-032** | `const` 关键字缺失（Widget、List、Map 字面量） | `prefer_const_constructors: error` 强制 |
| **NEVER-033** | `final` 变量可改为 `const` 未改 | `prefer_const_declarations` |
| **NEVER-034** | 手写 `toJson`/`fromJson` 不用 `json_serializable` | 统一代码生成、CI 校验 |
| **NEVER-035** | `pubspec.yaml` 依赖版本用 `^`/`any` 未锁定 | `tool/versions.yaml` 单一源头、生成时同步 |
| **NEVER-036** | `analysis_options.yaml` 未 `exclude: ["**.g.dart", "**.freezed.dart"]` | 生成代码不参与 lint |
| **NEVER-037** | `git commit` 未跑 `lefthook` / CI 红了强行合并 | `pre-commit` 强制、CI 必绿 |
| **NEVER-038** | `flutter_gen`/`slang` 生成代码提交到 git | `.gitignore` 忽略、CI 重新生成校验 |
| **NEVER-039** | 多模块项目未用 `melos` 管理依赖版本 | `melos.yaml` + `tool/versions.yaml` |
| **NEVER-040** | `README.md` 无「快速开始 / 架构 / 测试 / 部署」四段 | 模板自带标准结构 |

---

## 📋 自检清单（代码评审 / 提交前 / 排查疑难时逐项核对）

```text
## P0 必查（漏一项拒绝合并）
[ ] NEVER-001: BuildContext 跨异步已守卫
[ ] NEVER-002: 所有 Controller/Stream/Timer 已 dispose
[ ] NEVER-003: 列表布局无溢出
[ ] NEVER-004: Drift 事务无死锁
[ ] NEVER-005: baseUrl + 路径拼接正确
[ ] NEVER-006: freezed when/map 覆盖全分支
[ ] NEVER-007: go_router redirect 无环
[ ] NEVER-008: ref.read 仅在合法位置
[ ] NEVER-009: slang 翻译键参数类型匹配
[ ] NEVER-010: PlatformChannel 有平台判断

## P1 核查（逻辑/性能）
[ ] NEVER-011 ~ NEVER-020 逐项对照

## P2 核查（架构/分层）
[ ] NEVER-021 ~ NEVER-030 逐项对照

## P3 核查（规范/卫生）
[ ] NEVER-031 ~ NEVER-040 逐项对照
```

---

## 🆕 新增条目模板（发现新坑时追加到对应级别表格）

```markdown
| **NEVER-XXX** | <简短反模式描述> | <正确做法> | <典型后果/发现场景> |
```

> **分级标准**：
> - **P0**: 上线必现崩溃/数据丢失/安全漏洞
> - **P1**: 逻辑错误/性能劣化/用户体验破坏，复现率高
> - **P2**: 架构腐化/技术债，长期维护成本指数级上升
> - **P3**: 风格不统一/可读性/最佳实践偏离，不影响功能

---

> **维护规则**：本文件**只增不改**（去重后保留 50 条上限，旧条目可合并/升级分级）。历史记录去 `Spec/log/`。
