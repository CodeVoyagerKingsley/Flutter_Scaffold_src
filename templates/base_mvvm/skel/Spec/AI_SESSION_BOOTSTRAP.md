# {{ProjectName}} — AI Session Bootstrap

> **新会话第一动作**：读此文件 → 按「启动三步走」→ 直接上手。  
> 无需阅读旧归档、`Spec/{{ProjectName}} 开发进度归档.md` 已停用（仅作历史留存）。

---

## 🚀 启动三步走（通用，照抄即用）

```text
1. 读 Spec/00-INDEX.md          # 30 秒拿全貌：技术栈、架构、关键文件、活跃待办
2. 读 Spec/03-NEVER-RETRY.md    # 50 条去重黑名单（P0~P3），开工前必读，违者必重现
3. 按 00-INDEX.md「活跃待办」推进 —— 当前阻塞项在文件内标注
```

> **一句话版**（可直接发给下一个 AI）：  
> 请先读 `Spec/00-INDEX.md` 拿全貌，再读 `Spec/03-NEVER-RETRY.md` 的 50 条黑名单，随后按 `00-INDEX.md` 的“活跃待办”推进——阻塞项在文件内标注。

---

## ⚙️ 关键约定（Flutter 项目通用，修改前必读）

1. **子进程编码**：所有 `subprocess.run` / `Process.run` 必须加 `encoding='utf-8', errors='ignore'`，避免 Windows GBK 乱码。
2. **跨平台路径**：使用 `pathlib.Path`，避免硬编码分隔符；Windows 与 Unix 路径分隔符自动适配。
3. **日志与输出**：统一使用结构化日志（如 `logging` / `dart:developer`），避免 `print` / `stdout.writeln` 直接写控制台。
4. **异常处理**：捕获具体异常而非 `Exception`；`try/except` / `try/catch` 块内不做重型操作，仅记录、转换、抛出。
5. **资源清理**：`async with` / `using` / `try/finally` 确保文件句柄、网络连接、数据库连接及时释放。
6. **状态管理**：UI 状态单向流动；业务逻辑与 UI 解耦，通过 Repository/UseCase 暴露接口。
7. **测试优先**：新增功能先写单测/Widget 测试，再实现；覆盖率阈值在 `01-STATE.md` 标注。

---

## 🛠️ 常见修改场景（Flutter 项目通用）

### 场景 A：新增业务模块（Feature）
1. 在 `lib/features/` 下新建模块目录，包含 `domain/`、`data/`、`presentation/`
2. 在 `domain/repository.dart` 定义抽象接口
3. 在 `data/repository_impl.dart` 实现接口，组合本地/远程数据源
4. 在 `presentation/viewmodel/` 编写 Riverpod/Bloc Notifier
5. 在 `presentation/view/` 编写 ConsumerWidget/HookWidget 页面
6. 在 `core/di/` 注册 Provider/Module

### 场景 B：修改数据层（本地/远程）
1. 修改 Drift/SQLite Schema → 运行 `dart run drift_dev schema generate`
2. 修改 Retrofit/Dio API 接口 → 运行 `dart run build_runner build`
3. 同步更新 Repository 实现与 UseCase
4. 跑通单测 + 集成测

### 场景 C：新增依赖/升级版本
1. `pubspec.yaml` 修改 `dependencies` / `dev_dependencies`
2. `dart pub get` / `flutter pub get`
3. 若涉及代码生成：`dart run build_runner build --delete-conflicting-outputs`
3. 检查 `flutter analyze` 零警告、测试全绿

---

## 🛠️ 调试技巧（Flutter 通用）

```bash
# 热重载调试
flutter run --hot

# 释放模式性能分析
flutter run --profile --trace-startup

# 单测 + 覆盖率
flutter test --coverage
genhtml coverage/lcov.info -o coverage/html

# 静态分析
flutter analyze --no-fatal-infos

# 依赖树检查
flutter pub deps --style=compact

# 真机/模拟器集成测试
flutter test integration_test/
```

---

## 🗺️ 知识库导航（需要深入时查阅）

| 文件 | 定位 | 读取时机 | 维护规则 |
|---|---|---|---|
| **`Spec/00-INDEX.md`** | **项目总索引** | 每次开工、切换任务、需要关键文件清单 | **唯一权威现状入口**，只覆盖不追加 |
| **`Spec/01-STATE.md`** | **当前架构快照** | 需要模块边界、数据流、SpringBoardFolder API、已知问题 | 只覆盖不追加，与代码强绑定 |
| **`Spec/02-DECISIONS.md`** | **架构决策记录 (ADR)** | 需要“为什么这么做”、已废止项、历史演进 | 只增不改，废止打 `⚰️ DEPRECATED` |
| **`Spec/03-NEVER-RETRY.md`** | **反模式黑名单** | **开工前必读**，代码评审、排查疑难 | 去重后 50 条，分 P0~P3，自检清单在文末 |
| **`Spec/plans/*.md`** | **主题计划** | 开始某专题前（数据层、窗口预热、Categories 业务、图标选择器、拖拽排序、FFI 接入） | 独立演进，完成项打勾或归档 |
| **`Spec/log/YYYY-MM/YYYY-MM-DD.md`** | **每日流水账** | 追溯“当时为什么这么想”、复盘、审计 | 只追加不回改，按天归档，文件名 `YYYY-MM-DD.md` |
| **`Spec/{{ProjectName}} 开发进度归档.md`** | **旧归档（停用）** | 仅作历史留存、迁移审计源 | **日常忽略**，git 已跟踪可随时找回 |

---

## 📋 归档步骤（三步走）

> 每日开发结束需执行标准化归档，保持 Spec 文档体系同步。

### 归档步骤（三步走）

1. **拆分流水账**：将 `Spec/log/README.md` 按日期拆分为 `YYYY-MM-DD.md` 文件，存入 `Spec/log/`
2. **重写索引**：将 `Spec/log/README.md` 重写为索引页，仅保留日期链接列表
3. **更新文档**：同步更新 `01-STATE.md`（已修复问题）、`02-DECISIONS.md`（新增 ADR）、`03-NEVER-RETRY.md`（新增禁忌）
4. **记录决策**：重大架构变更需在 `02-DECISIONS.md` 新增 ADR；新增禁忌在 `03-NEVER-RETRY.md` 追加 NEVER-XXX

> 原则：仅追加不回改，单文件不超 500 行，按日期分文件存储。

---

## 📝 归档规范（做完即存，减少下一会话“训练成本”）

### 何时归档
- 每次完成一个「活跃待办”或里程碑后
- 发现新坑、新决策、新约束时

### 改哪三份文件（按优先级）
| 优先级 | 文件 | 动作 |
|---|---|---|
| **P0** | `Spec/01-STATE.md` | **只覆盖不追加**——同步当前架构、模块边界、关键文件清单、已知问题 |
| **P0** | `Spec/log/YYYY-MM/YYYY-MM-DD.md` | **只追加不回改**——记录：做了什么 / 为什么 / 验证结果 / 遗留 |
| **P1** | `Spec/02-DECISIONS.md` | 有新架构决策/废止项时**只增不改**（打 `⚰️ DEPRECATED`） |
| **P2** | `Spec/03-NEVER-RETRY.md` | 发现新坑时追加（分级 P0~P3） |
| **P2** | `Spec/plans/*.md` | 完成项打勾、标记 Done 或归档 |
| **P3** | `Spec/00-INDEX.md` | 仅当关键文件清单/阻塞项变更时同步 |

### 归档最小动作清单（复制粘贴到会话末尾）
```text
## 归档检查
- [ ] 01-STATE.md 覆盖更新（架构、关键文件、已知问题）
- [ ] log/YYYY-MM-DD.md 追加今日流水账
- [ ] 02-DECISIONS.md 有新决策则追加 ADR
- [ ] 03-NEVER-RETRY.md 有新坑则追加
- [ ] plans/*.md 完成项标记
- [ ] 00-INDEX.md 关键文件/阻塞项同步
```

---

## 🔑 通用工作守则（跨项目通用）

| 守则 | 说明 |
|---|---|
| **先读后写** | 新会话必先读 `00-INDEX.md` + `03-NEVER-RETRY.md`，再动代码 |
| **单一权威** | 现状只看 `01-STATE.md`，决策只看 `02-DECISIONS.md`，坑只看 `03-NEVER-RETRY.md` |
| **只增不改 / 只覆盖不追加** | 物理文件边界强制纪律，防止历史版本污染检索 |
| **黑名单优先** | `03-NEVER-RETRY.md` 是“逆向需求”，开工前自检比写测试更高收益 |
| **阻塞项显性化** | `00-INDEX.md` 必须有「活跃待办」+「阻塞项」，无歧义指引下一步 |
| **验收基线** | 每个项目在 `01-STATE.md` 标注 `flutter analyze` / `cargo check` / `make test` 等零警告基线 |

---

## 🎯 给下一会话 AI 的标准提示词（可直接复用）

> 请先读 `Spec/AI_SESSION_BOOTSTRAP.md` 理解工作流，再读 `Spec/00-INDEX.md` 拿项目全貌，再读 `Spec/03-NEVER-RETRY.md` 黑名单，随后按 `00-INDEX.md` 的“活跃待办”推进。  
> **做完即按「归档规范」更新三份文件**（`01-STATE.md` / `02-DECISIONS.md` / `03-NEVER-RETRY.md` / `log/`），保持单一权威、零历史污染。

---

## ⛔ 禁忌清单（参见 Spec/03-NEVER-RETRY.md）

- ❌ 不要在 Windows 上使用 Unicode 字符（✓、✗、⚠、• 等）作为状态显示
- ❌ 不要在子进程调用中省略 `encoding='utf-8', errors='ignore'`
- ❌ 不要用 `console.print()` / `logger.info()` 直接输出 ANSI 转义序列
- ❌ 不要在交互/构建脚本每个步骤重复打印 Banner/Logo
- ❌ 不要在 `ProjectConfig` / 数据模型中使用与输入键名不一致的字段名
- ❌ 不要在代码中硬编码路径分隔符、编码、时区等平台相关常量
- ❌ 不要在 `pubspec.yaml` / `Cargo.toml` / `package.json` 中使用与 SDK 不兼容的依赖版本

---

> **核心理念**：这份文件教会 AI **“怎么工作”**（元流程）；`Spec/00-INDEX.md` 告诉 AI **“业务是什么”**（项目上下文）。两者解耦，换项目只需替换 `Spec/` 目录下的业务文档，**本文件永远不变**。