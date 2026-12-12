# 变更日志

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 格式，
并遵循 [语义化版本](https://semver.org/lang/zh-CN/) 规范。

---

## [Unreleased]

### Added
- P2 变异测试基础设施 (`scripts/mutation_test.py`, `tests/test_mutation_watchdog.py`)
- CONTRIBUTING.md 贡献指南
- CHANGELOG.md 变更日志

### Changed
- 版本从 1.1.0 升级至 1.3.0 (P2/P3 里程碑完成)

---

## [1.3.0] - 2026-12-11

### Fixed
- P0-预存失败修复专项：修复 69 个预存测试失败
- 统一 Mock 基础设施 (`tests/mock_helpers.py`, `tests/conftest.py`)
- Doctor 模块核心修复：_find_adb/_find_flutter mock 策略重构
- Icons 模块修复：PIL mock 注入法解决 Pillow 缺失环境
- changelog_gen 脚本：Windows/MSYS2 git 命令兼容性 (bash -c)
- Typer CLI 兼容性：Click 8.1+ 短标志移除、版本标志预处理
- Core Constants：跨平台语言检测 mock 修复、版本号同步

### Changed
- Click 8.0.4 降级兼容 Typer 0.9.0
- Click 8.x Parameter.make_metavar 自适应补丁
- Typer 版本标志预处理 (--ver) 在 main.py 前置处理

---

## [1.2.0] - 2026-11-30

### Added
- **网络探测核心模块** (`src/flutter_scaffold/utils/network.py`): 三层探测 + 零依赖地域检测 + 失败归因 + 10min TTL 缓存 (500+ 行, 31 tests)
- **Pub Get 输出解析器** (`src/flutter_scaffold/utils/pubget_parser.py`): 解析 socket/timeout/TLS/DNS/HTTP/版本冲突错误 → 结构化 FailureReason (16 tests)
- **网络探测看门狗测试** (`tests/test_network_probe.py`): 31 测试覆盖地域检测/三层探测/缓存/失败归因/环境变量注入/失败终止流程
- **Pub Get 解析器看门狗测试** (`tests/test_pubget_parser.py`): 16 测试覆盖所有错误模式
- **创建流程前置探测**: `flutter create` 前自动探测，失败即终止，提示代理/VPN/地域建议
- **环境变量自动注入**: 优先级 用户环境变量 > 探测成功源 > 默认官方源
- **Doctor 网络诊断命令**: `flutter_scaffold doctor --network` 三层探测 + 归因 + 建议
- **Pub Get 解析集成创建流程**: `_flutter_pub_get` 集成 `pubget_parser`，失败时显示包名/源地址/错误类型
- **变异测试集成 CI**: GitHub Actions + Gitee Go 集成 mutmut (mutation-testing job/stage)
- **语言包拆分独立 YAML**: `locales/zh.yaml`, `locales/en.yaml` 从 constants.py 迁出，运行时加载 + 缓存
- **argparse 动态帮助文本**: 自定义 `DynamicHelpFormatter` 继承 `argparse.HelpFormatter`，`--help` 支持中英实时切换
- **生成项目模板同步多语言**: 所有模板 (base_mvvm/clean_architecture/minimal_counter) 内置 i18n:
  - 依赖: `flutter_localizations` + `intl` + `intl_utils`
  - 配置: `l10n.yaml` (支持 en/zh)
  - 翻译: `app_en.arb`, `app_zh.arb` (30+ 通用字符串)
  - 入口: `main.dart` 配置 `AppLocalizations.delegate` + localeResolutionCallback

### Changed
- 版本从 1.1.0 升级至 1.3.0
- `constants.py` 移除内嵌语言包，改为从 YAML 加载 (`_load_lang_from_yaml` + `_LANG_CACHE`)
- `parser.py` 重构: `build_parser(lang)` 接受 lang 参数，延迟构建避免模块级静态帮助文本
- `dispatcher.py` 使用动态解析器，帮助显示随语言切换
- `test_never_015.py` 更新: 验证 `DynamicHelpFormatter` 存在 + `build_parser` 接受 lang 参数
- 所有模板 `pubspec_deps.yaml` 新增 i18n 依赖
- `typer_cli.py` version 显示同步至 1.2.0

### Fixed
- `test_typer_cli.py` 文件计数宽松匹配 (Windows 编码兼容)
- `test_template_minimal_counter.py` main.dart.j2 包含必要占位符
- 中文 YAML 语言键补全: `doctor_debug_adb_not_found` 等

---

## [1.1.0] - 2026-11-29

### Added
- **CLI 框架迁移**: argparse → Typer + CliRunner (#9.1)
- **ADR-021**: Python CLI 选型理由、CLI 框架选型、语言系统设计文档化
- **GitHub Actions CI**: pytest + flutter analyze + 版本检查完整流水线
- **GitHub Actions 看门狗测试**: `test_github_workflow.py` (8 tests)
- **NEVER-RETRY P1 条目转 pytest**: `test_never_005` ~ `test_never_011` (14 tests)
- **语言系统文档化**: argparse `--help` 静态文本限制 (`README.md`, `test_readme_help_limitation.py` - 7 tests)
- **Typer CLI 看门狗测试**: `test_typer_cli.py` (27 tests)
- **ADR-021 看门狗测试**: `test_adr_021.py` (12 tests)
- **版本一致性检查**: `scripts/version_check.py` (7 个文件)
- **Pre-commit 钩子**: 本地 CI 自动化

### Fixed
- `UnboundLocalError: console` (main.py 多余导入)
- `run_verify` 缺失导致 patch 后 verify 失败
- `_render_templates` editable install 路径失效
- 计划文档门禁零报错：plan_lint_v2.py 4 份文档 0 FAIL
- 本地 CI 硬化：argv 列表、sys.executable、空集合保护、MVVM 结构校验

### Changed
- 双 CI 配置：GitHub Actions + Gitee Go
- pytest 体系落地：test_plan_lint.py (17) + test_local_ci.py (3)
- NEVER-RETRY P0 条目转 pytest: test_never_001 ~ test_never_004

### Removed
- 遗留 argparse parser (parser.py 标记为 deprecated)

---

## [1.0.2] - 2026-11-29

### Changed
- 版本号统一升级至 1.0.2 (跨 7 个文件一致性)
- 测试断言同步更新版本号

### Fixed
- test_typer_cli.py 版本断言同步
- test_adr_021.py 页脚版本号同步

---

## [1.0.1] - 2026-11-28

### Added
- P0 任务全部完成：双 CI、pytest 体系、本地 CI 硬化、计划文档门禁
- GitHub Actions CI (`.github/workflows/ci.yml`)
- Gitee Go CI (`.workflow/ci.yml`)
- 本地 CI 脚本 (`scripts/local_ci.py`)
- 计划文档 linter (`scripts/plan_lint_v2.py`)
- 4 份计划文档通过 lint 验证
- NEVER-RETRY P0 条目测试骨架 (4 tests)

### Fixed
- Windows 子进程编码问题 (UTF-8 + errors='ignore')
- Flutter SDK PATH 注入问题
- 模板路径解析 (向上四级定位项目根)
- Rich Console ANSI 转义序列处理

---

## [1.0.0] - 2026-11-27

### Added
- 初始版本发布
- Flutter 专用脚手架生成器核心功能
- MVVM 架构模板 (base_mvvm)
- 四大子命令: create / patch / verify / doctor
- 交互式向导
- 多语言支持 (中/英)
- Windows UAC 清单支持
- 图标生成 (Pillow)
- Spec 文档体系自生成

---

## 版本对比链接

[Unreleased]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.3.0...HEAD
[1.2.0]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.1.0...v1.3.0
[1.1.0]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Kingsley/Flutter_Scaffold/releases/tag/v1.0.0
