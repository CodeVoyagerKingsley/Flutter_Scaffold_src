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
- 版本从 1.0.2 升级至 1.1.0 (P1 里程碑完成)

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

[Unreleased]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/Kingsley/Flutter_Scaffold/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Kingsley/Flutter_Scaffold/releases/tag/v1.0.0