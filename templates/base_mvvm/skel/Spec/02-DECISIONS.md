# {{ProjectName}} — 架构决策记录 (ADR)

> **只增不改** · 废止项打 `⚰️ DEPRECATED` · 记录“为什么这么做”、已废止项、历史演进

---

## 目录

- [ADR-001: 状态管理选 Riverpod (而非 Bloc/Provider)](#adr-001-状态管理选-riverpod-而非-blocprovider)
- [ADR-002: 本地存储选 Drift (而非 Floor/Hive/ObjectBox)](#adr-002-本地存储选-drift-而非-floorhiveobjectbox)
- [ADR-003: 网络层选 Dio + Retrofit (而非 http/Chopper/GraphQL)](#adr-003-网络层选-dio--retrofit-而非-httpchoppergraphql)
- [ADR-004: 路由选 go_router (而非 auto_route/beamer)](#adr-004-路由选-go_router-而非-auto_routebeamer)
- [ADR-005: 国际化选 slang (而非 intl_arb/flutter_gen)](#adr-005-国际化选-slang-而非-intl_arbflutter_gen)
- [ADR-006: 代码生成管线统一入口 tool/codegen.dart](#adr-006-代码生成管线统一入口-toolcodegendart)
- [ADR-007: Lint 基线 very_good_analysis + 自定义规则](#adr-007-lint-基线-very_good_analysis--自定义规则)
- [ADR-008: Git Hooks 用 lefthook (而非 husky/pre-commit)](#adr-008-git-hooks-用-lefthook-而非-huskypre-commit)
- [ADR-009: 验收基线 flutter analyze 零警告](#adr-009-验收基线-flutter-analyze-零警告)
- [ADR-010: Clean Architecture 分层 + 依赖倒置](#adr-010-clean-architecture-分层--依赖倒置)

---

### ADR-001: 状态管理选 Riverpod (而非 Bloc/Provider)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}` (项目生成日)  
**决策者**: 脚手架预选

**背景**: 需要编译期安全、易测试、代码生成友好、学习曲线平缓的状态管理方案。

**备选对比**:

| 维度 | Riverpod | Bloc/Cubit | Provider |
|---|---|---|---|
| 编译期安全 | ✅ `ProviderScope` 检查 | ✅ BlocBuilder 类型推导 | ❌ 运行时才报错 |
| 代码生成 | ✅ `riverpod_generator` + `@riverpod` | ⚠️ 需配合 freezed | ❌ 无官方生成 |
| 测试友好 | ✅ `override` 极易 mock | ✅ `BlocTest` 成熟 | ✅ 易 mock |
| 学习曲线 | 低 (Provider 精神继承) | 中 (事件流思维) | 低 |
| 生态成熟度 | 官方推荐趋势、文档新 | 老牌、大厂落地多 | 维护模式 |

**决策**: **Riverpod**  
**理由**: 
1. `riverpod_generator` 让 Provider 定义变成注解，消除样板代码
2. 编译期发现未注册/循环依赖/类型不匹配
3. `ref.watch`/`ref.read` 语义清晰，无 `context.watch` 耦合
4. 官方文档把 Riverpod 作为「推荐方案」置顶

**后果**: 
- 依赖 `flutter_riverpod`, `riverpod_annotation`, `riverpod_generator`, `custom_lint`
- 所有 ViewModel 统一用 `AutoDisposeAsyncNotifier` / `Notifier`
- 状态类用 `Freezed` 密封类建模

---

### ADR-002: 本地存储选 Drift (而非 Floor/Hive/ObjectBox)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**背景**: 需要类型安全 SQL、支持迁移、DAO 模式、可观测查询、跨平台（含桌面端）。

**备选对比**:

| 方案 | 类型安全 | 迁移 | 可观测查询 | 桌面端 | 体积 | 学习成本 |
|---|---|---|---|---|---|---|
| **Drift** | ✅ 完全 | ✅ 生成脚本 | ✅ `watch` 流 | ✅ sqlite3 原生 | 中 | 中 |
| Floor | ✅ 注解驱动 | ✅ 简单 | ❌ 无流 | ✅ | 小 | 低 |
| Hive | ⚠️ 适配器 | ❌ 手写 | ❌ | ✅ | 小 | 低 |
| ObjectBox | ✅ 实体类 | ✅ 自动 | ✅ | ✅ | 大 | 低 |

**决策**: **Drift**  
**理由**:
1. 纯 Dart 实现、无原生二进制依赖（`sqlite3_flutter_libs` 只含 SQLite）
2. `drift_dev` 自动生成迁移脚本、`SELECT *` 类型安全映射
3. `watch` 返回 `Stream<List<T>>`，完美配合 Riverpod `StreamProvider`
4. 支持复杂查询（JOIN、子查询、窗口函数）、事务、自定义 SQL

**后果**:
- 依赖 `drift`, `drift_dev`, `sqlite3_flutter_libs`
- Schema 定义在 `lib/data/source/local/database.dart`
- 迁移脚本生成集成在 `tool/codegen.dart`

---

### ADR-003: 网络层选 Dio + Retrofit (而非 http/Chopper/GraphQL)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**背景**: 需要拦截器链、重试、认证刷新、请求/响应日志、类型安全 API 定义。

**备选对比**:

| 组合 | 拦截器 | 代码生成 | 重试/认证 | GraphQL 支持 |
|---|---|---|---|---|
| **Dio + Retrofit** | ✅ 成熟链 | ✅ 注解生成接口 | ✅ 易封装 | ⚠️ 需额外库 |
| http + Chopper | ⚠️ 简陋 | ✅ | ⚠️ 手写 | ❌ |
| GraphQL (Ferry) | ✅ | ✅ 强类型 | ✅ | ✅ 原生 |

**决策**: **Dio + Retrofit** (REST 场景)  
**理由**:
1. Dio 拦截器生态最全：Auth、Logging、Retry、Cache、Transform 一应俱全
2. Retrofit 注解 `@GET`, `@POST`, `@Query`, `@Body` 生成接口，**零样板代码**
3. 统一错误映射 `DioException → Failure` 只需一个拦截器
4. 如未来需 GraphQL，可增量引入 `ferry`/`artemis` 共存

**后果**:
- 依赖 `dio`, `retrofit`, `retrofit_generator`
- `lib/data/source/remote/api_client.dart` 为生成入口
- 拦截器链在 `lib/core/di/dio_client.dart` 组装

---

### ADR-004: 路由选 go_router (而非 auto_route/beamer)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**理由**:
1. 官方团队维护、声明式路由表、深链接、重定向守卫原生支持
2. 基于 `Router` API、无代码生成、热重载友好
3. `GoRoute` + `ShellRoute` + `Redirect` 覆盖 99% 场景

**后果**: 依赖 `go_router`，路由表在 `lib/core/config/router.dart`

---

### ADR-005: 国际化选 slang (而非 intl_arb/flutter_gen)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**理由**:
1. **类型安全**：`t.home.title` 编译期检查、参数类型推导
2. **零运行时开销**：生成纯 Dart 代码、无 `Intl.message` 运行时解析
3. **嵌套 JSON + 参数插值 + 复数形式** 全支持
4. `slang` 单命令生成、`flutter_gen` 仅做资源索引

**后果**: 依赖 `slang`, `slang_flutter`，翻译文件在 `i18n/`，生成在 `lib/generated/`

---

### ADR-006: 代码生成管线统一入口 tool/codegen.dart

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**理由**:
1. `build_runner watch` 内存泄漏/卡死、增量不可控
2. 统一入口可并行、缓存、失败快速反馈、CI 复用
3. 封装 `build_runner` + `slang` + `flutter_gen` + 自定义 generator

**后果**: 
- `tool/codegen.dart` 为唯一生成命令：`dart run tool/codegen.dart`
- CI 跑 `dart run tool/codegen.dart --check` 验证无未提交生成代码

---

### ADR-007: Lint 基线 very_good_analysis + 自定义规则

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**自定义规则（`analysis_options.yaml`）**:
```yaml
analyzer:
  plugins:
    - custom_lint  # Riverpod lint
  errors:
    avoid_print: error           # 禁 print，用 Logger
    avoid_unnecessary_containers: error
    prefer_const_constructors: error
    prefer_const_literals_to_create_immutables: error
    unused_import: error
    unused_local_variable: error
  exclude:
    - "**.g.dart"
    - "**.freezed.dart"
    - "**.gr.dart"
    - "**/generated/**"
linter:
  rules:
    - always_use_package_imports
    - avoid_dynamic_calls
    - avoid_relative_lib_imports
    - cancel_subscriptions
    - close_sinks
    - prefer_final_locals
    - prefer_single_quotes
```

**后果**: `flutter analyze --no-fatal-infos` 必须零警告（CI 强制）。

---

### ADR-008: Git Hooks 用 lefthook (而非 husky/pre-commit)

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**理由**:
1. 单二进制、无 Node 依赖、跨平台（Win/Mac/Linux）
2. YAML 配置、并行执行、阶段控制（pre-commit/pre-push/commit-msg）
3. 速度快（Rust 实现）

**配置 (`lefthook.yml`)**:
```yaml
pre-commit:
  parallel: true
  commands:
    format:
      glob: "*.dart"
      run: dart format --set-exit-if-changed {staged_files}
    analyze:
      run: flutter analyze --no-fatal-infos
    test:
      run: flutter test --coverage
```

---

### ADR-009: 验收基线 flutter analyze 零警告

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**规则**: 
- 本地提交前 `lefthook` 跑 `analyze` + `format` + `test`
- CI 必须通过 `flutter analyze --no-fatal-infos` 退出码 0
- 任何 `warning`/`info` 视为阻塞，必须修复或显式 `ignore` 并记录 ADR

---

### ADR-010: Clean Architecture 分层 + 依赖倒置

**状态**: `✅ ACCEPTED`  
**日期**: `{{Date}}`

**分层**: `presentation` → `domain` ← `data` ← `core`  
**依赖规则**: 内层不依赖外层，外层实现内层接口  
**强制手段**: `dependency_validator` 在 `analysis_options.yaml` 配置

---

> **新增 ADR 模板**（复制粘贴到文末）：
> ```markdown
> ### ADR-XXX: <标题>
> 
> **状态**: `✅ ACCEPTED` / `⚰️ DEPRECATED` / `🟡 PROPOSED`  
> **日期**: `YYYY-MM-DD`  
> **决策者**: <姓名/角色>
> 
> **背景**: <为什么要做这个决策>
> 
> **备选对比**: <表格或列表>
> 
> **决策**: <选择的方案>
> 
> **理由**: <核心论据 3-5 条>
> 
> **后果**: <依赖变更、代码结构影响、迁移成本>
> ```
>

---

> **维护规则**：本文件**只增不改**。废止项打 `⚰️ DEPRECATED` 保留原文。历史记录去 `Spec/log/`。