# {{ProjectName}} — 项目总索引

> **单一权威现状入口** · 只覆盖不追加 · 每次开工、切换任务必读

---

## 📦 项目元信息

| 项 | 值 |
|---|---|
| **项目名** | `{{ProjectName}}` |
| **包名/组织** | `{{Organization}}` |
| **显示名** | `{{DisplayName}}` |
| **版本** | `{{Version}}` (默认 `1.0.0+1`) |
| **目标平台** | `{{Platforms}}` (默认 `windows, linux, macos, android, ios, web`) |
| **Flutter SDK** | `>=3.50.0 <4.0.0` |
| **Dart SDK** | `>=3.5.0 <4.0.0` |

---

## 🏗️ 技术栈锁定（脚手架预选，不可随意更换）

| 层 | 方案 | 版本锁定文件 | 备注 |
|---|---|---|---|
| **状态管理** | **Riverpod** (`flutter_riverpod` + `riverpod_annotation` + `riverpod_generator`) | `tool/versions.yaml` | 编译期安全、易测试、代码生成友好 |
| **依赖注入** | Riverpod 自带 (`ProviderScope`, `ref`) | — | 无需额外 DI 框架 |
| **本地存储** | **Drift** (`drift` + `drift_dev` + `sqlite3_flutter_libs`) | `tool/versions.yaml` | 类型安全 SQL、迁移生成、DAO 模式 |
| **网络层** | **Dio** + **Retrofit** (`dio` + `retrofit` + `retrofit_generator`) | `tool/versions.yaml` | 注解生成 API 接口、拦截器链、统一错误处理 |
| **JSON 序列化** | `freezed` + `json_serializable` | `tool/versions.yaml` | 密封类、不可变、代码生成 |
| **路由** | `go_router` | `tool/versions.yaml` | 声明式、深链接、重定向守卫 |
| **国际化** | `flutter_localizations` + `intl` + `slang` | `tool/versions.yaml` | 类型安全翻译、编译期检查 |
| **代码生成** | `build_runner` + `melos` (monorepo 时) | `tool/versions.yaml` | 统一入口 `tool/codegen.dart` |
| **Lint** | `very_good_analysis` + 自定义规则 | `analysis_options.yaml` | 严格、零警告基线 |
| **格式化** | `dart format` / `flutter format` | — | CI 强制 `--set-exit-if-changed` |
| **Git Hooks** | `lefthook` | `lefthook.yml` | pre-commit: format + analyze + test |
| **CI** | GitHub Actions | `.github/workflows/` | analyze → test → build → artifact |

> ⚠️ **更换上述任何核心依赖需：**
> 1. 在 `Spec/02-DECISIONS.md` 新增 ADR 记录理由
> 2. 同步更新 `tool/versions.yaml`、`pubspec.yaml`、`analysis_options.yaml`
> 3. 跑通 `flutter analyze` + `flutter test` + `flutter build <platform>`

---

## 🗂️ 关键文件清单（生成即有，按层级）

```
{{ProjectName}}/
├── lib/
│   ├── main.dart                    # 入口：ProviderScope + GoRouter + Slang 初始化
│   ├── core/
│   │   ├── config/                  # 环境配置、常量、Theme、Router 配置
│   │   ├── di/                      # Riverpod Provider 定义（依赖注入图）
│   │   ├── platform/                # PlatformAdapter 抽象 + 各平台实现
│   │   ├── errors/                  # Failure/Exception 统一建模
│   │   └── utils/                   # 通用工具（Logger、DateTime 扩展等）
│   ├── data/
│   │   ├── source/
│   │   │   ├── local/               # Drift 数据库、DAO、迁移
│   │   │   └── remote/              # Retrofit API 接口、Dio 拦截器、DTO
│   │   └── repository/              # Repository 实现（组合 local + remote）
│   ├── domain/
│   │   ├── entity/                  # 业务实体（Freezed 不可变类）
│   │   ├── repository/              # Repository 接口（抽象契约）
│   │   └── usecase/                 # UseCase 单一职责业务逻辑
│   └── presentation/
│       ├── common/                  # 共享 Widget、Extension、Constants
│       ├── {{feature_a}}/           # 功能模块 A（示例：Home、Settings）
│       │   ├── view/                # 页面/组件（ConsumerWidget + HookWidget）
│       │   ├── viewmodel/           # Riverpod Notifier/AsyncNotifier
│       │   └── state/               # UI 状态（Freezed 密封类）
│       └── {{feature_b}}/           # 功能模块 B...
├── test/
│   ├── unit/                        # 单测：UseCase、Repository、ViewModel
│   ├── widget/                      # Widget 测试
│   └── integration/                 # 集成测试（可选）
├── tool/
│   ├── codegen.dart                 # 统一代码生成入口（build_runner + slang + 自定义）
│   └── versions.yaml                # 依赖版本锁定单一源头
├── analysis_options.yaml            # Lint 规则（very_good_analysis + 自定义）
├── lefthook.yml                     # Git hooks 配置
├── melos.yaml                       # Monorepo 脚本（单包可忽略）
├── pubspec.yaml
└── README.md
```

---

## 🚦 活跃待办（新项目初始化后的标准起步项）

| 优先级 | 待办 | 验收标准 | 阻塞项 |
|---|---|---|---|
| **P0** | 跑通 `flutter analyze` 零警告 | `flutter analyze --no-fatal-infos` 退出码 0 | 无 |
| **P0** | 跑通 `flutter test` 全绿 | 覆盖率 ≥ 80%（core/domain 层） | 无 |
| **P0** | 配置 `slang` 国际化并生成 `lib/generated/` | `dart run slang` 成功、无报错 | 无 |
| **P0** | 配置 `go_router` 路由表 + 重定向守卫 | 热重载下导航正常、深链接可达 | 无 |
| **P1** | 接入 Drift 数据库 + 首张表（如 `UserSettings`） | `drift_dev` 生成 DAO、迁移脚本可跑 | 需先定 `domain/entity` |
| **P1** | 接入 Dio + Retrofit + BaseApiClient | 拦截器链：Auth、Logging、Error、Retry 就绪 | 需先定 `data/source/remote/dto` |
| **P1** | 完成首个业务闭环：`Settings` 页（读写本地配置） | UI ↔ ViewModel ↔ Repository ↔ Drift 打通 | 依赖 P0 Drift |
| **P2** | 配置 GitHub Actions CI（analyze + test + build APK） | 推送主分支自动跑绿、产出 Artifact | 无 |
| **P2** | 接入 `shorebird` / `codepush` 热更新（可选） | 发布补丁包可下发 | 需注册账号 |

> **阻塞项为空 = 可并行推进**。有阻塞项时在「阻塞项」列标注具体依赖。

---

## 🔗 关键文档跳转

| 需求 | 去哪里 |
|---|---|
| 当前架构快照、模块边界、数据流 | `Spec/01-STATE.md` |
| 架构决策记录（为什么选 Riverpod/Drift/Retrofit） | `Spec/02-DECISIONS.md` |
| Flutter/Dart 常见坑黑名单 | `Spec/03-NEVER-RETRY.md` |
| 专题计划（数据层、国际化、窗口预热等） | `Spec/plans/*.md` |
| 每日流水账 | `Spec/log/YYYY-MM/YYYY-MM-DD.md` |

---

## 🎯 验收基线（每次提交/合并前必须通过）

```bash
# 1. 静态分析零警告
flutter analyze --no-fatal-infos

# 2. 格式化检查
dart format --set-exit-if-changed .
flutter format --set-exit-if-changed .

# 3. 单测全绿 + 覆盖率
flutter test --coverage
# 可选：genhtml coverage/lcov.info -o coverage/html

# 4. 代码生成同步（CI 会跑）
dart run tool/codegen.dart

# 5. 各平台构建验证（按需）
flutter build apk --release
flutter build windows --release
flutter build web --release
```

---

> **维护规则**：本文件**只覆盖不追加**。关键文件清单、活跃待办、阻塞项变更时同步更新。历史记录去 `Spec/log/`。
