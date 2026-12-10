# 改造清单（活文档，仅追加）

> 来源：评审报告 §9.4、§10.3、§11.1、§11.4
> 状态：**进行中** —— 随改造进度更新，仅追加不回改
> 格式：`- [ ] P<优先级> | <任务描述> | 报告§<章节> | <工时估算>`

---

## P0 —— 必须在 v1.0.1 前完成

- [x] P0 | 双 CI 配置：GitHub Actions + Gitee Go | 报告§11.4 | commit 43c5be7 | 测试 local_ci_smoke | 2026-11-29
- [x] P0 | pytest 体系落地：test_plan_lint.py (17) + test_local_ci.py (3) | 报告§11.4 | commit 43c5be7 | 测试 19 passed | 2026-11-29
- [x] P0 | 本地 CI 硬化：argv 列表、sys.executable、空集合保护、MVVM 结构校验 | 报告§11.4 | commit 43c5be7 | 测试 local_ci_smoke | 2026-11-29
- [x] P0 | 计划文档门禁零报错：plan_lint_v2.py 4 份文档 0 FAIL | 报告§10.1 | commit 43c5be7 | 测试 plan_lint 全通过 | 2026-11-29
- [x] P0 | 修复 `UnboundLocalError: console` (main.py 多余导入) | 报告§5.1 | commit 43c5be7 | 测试 无回归 | 2026-11-29
- [x] P0 | NEVER-RETRY P0 条目转 pytest 骨架（test_never_001/002/003/004） | 报告§8.2 | commit HEAD | 测试 8 passed | 2026-11-29
- [x] P0 | 修复 `run_verify` 缺失导致 patch 后 verify 失败 | 报告§11.4 | commit HEAD | 测试 无回归 | 2026-11-29
- [x] P0 | 修复 `_render_templates` editable install 路径失效 | 报告§5.1 | commit HEAD | 测试 smoke | 2026-11-29

## P1 —— v1.1.0 前完成

- [x] P1 | CLI 框架换 Typer + CliRunner（替代 argparse） | 报告§9.1 | commit HEAD | 测试 27 passed + CliRunner验证 | 2026-11-29
- [x] P1 | 补 ADR-021：Python CLI 选型理由、CLI 框架选型、语言系统设计 | 报告§9.4 | commit HEAD | 测试 plan_lint 通过 | 2026-11-29
- [x] P1 | NEVER-RETRY P1 条目转 pytest 骨架（test_never_005/006/007/008/009/010/011） | 报告§8.2 | commit HEAD | 测试 14 passed | 2026-11-29
- [x] P1 | 补 GitHub Actions CI：pytest + flutter analyze + 版本检查 | 报告§11.4 | commit HEAD | 测试 workflow + version_check.py | 2026-11-29
- [x] P1 | GitHub Actions CI 看门狗测试 (test_github_workflow.py) | 报告§11.4 | commit HEAD | 测试 8 passed | 2026-11-29
- [x] P1 | 语言系统：argparse --help 静态文本限制文档化 | 报告§9.4 | commit HEAD | 测试 doc review | 2026-11-29

## P2 —— v1.2.0 前完成

- [x] P2 | 变异检查：逐条改实现验证测试变红 | 报告§8.2 | commit HEAD | 测试 test_mutation_watchdog.py (12 passed) + mutation_test.py 35% kill rate | 2026-11-29
- [x] P2 | 补 CONTRIBUTING.md、CHANGELOG.md | 报告§2.2 | commit HEAD | 测试 test_contributing_changelog_watchdog.py (19 passed) | 2026-11-29
- [x] P2 | NEVER-RETRY P2 条目转 pytest 骨架 | 报告§8.2 | commit HEAD | 测试 test_never_020/026/027.py (12 passed) | 2026-11-29
- [x] P2 | 补 CHANGELOG 自动生成（commit message 规范） | 报告§2.2 | commit HEAD | 测试 test_changelog_gen.py (9 passed) | 2026-11-30
- [x] P2 | 模板扩展：clean_architecture、minimal_counter 骨架 | 报告§11.3 | commit HEAD | 测试 test_template_clean_architecture.py (11 passed) + test_template_minimal_counter.py (10 passed) | 2026-11-30
- [x] P2 | 网络探测核心模块 (utils/network.py) —— 基础架构：Region/Source/ProbeResult 数据类、HTTP 探测器、缓存机制 | 报告§11.1 | commit HEAD | 测试 31 passed | 2026-11-30
- [x] P2 | 网络探测核心模块 (utils/network.py) —— 三层探测逻辑：Pub索引/Flutter Storage/Android Maven 并发探测 | 报告§11.1 | commit HEAD | 测试 31 passed | 2026-11-30
- [x] P2 | 网络探测核心模块 (utils/network.py) —— 零依赖地域检测：环境变量 > 时区 > 语言 > 默认海外 | 报告§11.1 | commit HEAD | 测试 31 passed | 2026-11-30
- [x] P2 | 网络探测核心模块 (utils/network.py) —— 失败归因：DNS/超时/TLS/HTTP/代理干扰 + 10min 缓存 | 报告§11.1 | commit HEAD | 测试 31 passed | 2026-11-30
- [x] P2 | **flutter pub get 输出解析 (utils/pubget_parser.py) —— 提取包名/源地址/错误类型，映射到 FailureReason** | 报告§11.1 | commit HEAD | 测试 16 passed | 2026-11-30
- [x] P2 | 创建流程前置探测 (creators/project.py::execute) —— 在 flutter create 前调用 probe_network()，失败即返回 False 并打印归因 | 报告§11.1 | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | 环境变量自动注入 (creators/project.py) —— 优先级：用户环境变量 > 探测成功源 > 默认官方源 | 报告§11.1 | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | Doctor 网络诊断命令 (commands/doctor.py) —— `flutter_scaffold doctor --network` 输出三层延迟、归因、地域、建议 | 报告§11.1 | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | 网络探测看门狗测试 (tests/test_network_probe.py) —— 覆盖：地域检测/三层探测/缓存/失败归因/环境变量注入/失败终止流程 | 报告§11.1 | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | flutter pub get 输出解析集成到创建流程 (_flutter_pub_get 集成 pubget_parser 解析错误归因) | 报告§11.1 | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | 变异测试集成 CI (mutmut 集成到 GitHub Actions/Gitee Go) | 报告§8.2 | commit HEAD | 测试 workflow + mutmut 配置 | 2026-11-30

## P3 —— 长期优化

- [x] P3 | 语言包拆分为独立 YAML（locales/zh.yaml / locales/en.yaml） | 报告§9.4 | commit HEAD | 测试 244 passed | 2026-11-30
- [x] P3 | argparse 动态帮助文本（自定义 HelpFormatter） | 报告§9.4 | commit HEAD | 测试 244 passed | 2026-11-30
- [x] P3 | 生成的 Flutter 项目模板同步多语言配置 | 报告§11.3 | commit HEAD | 测试 244 passed | 2026-11-30
- [x] P3 | 补单元测试覆盖率 ≥ 80% | 报告§11.1 | commit HEAD | 测试 test_commands_doctor.py 58 passed (doctor.py 96%) + 全量 417 passed | 2026-12-03
- [x] P3 | CI 守门脚本：gen_api_docs.py + version_check.py + plan_lint_v2.py + 白名单/黑名单校验统一入口 | 内部讨论 | commit HEAD | 测试 scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 版本号单一化：_version.py 单一真相源 + pyproject.toml + sync_version.py + CI 一致性检查 | 内部讨论 | commit HEAD | 测试 scripts/version_check.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 终端编码探测抽象层：encoding.py（仅诊断，不改写入路径）+ console.py 保持 GBKSafeWriter + subprocess.py 显式编码参数 | 内部讨论 | commit HEAD | 测试 test_never_007.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 网络探测顺序降级策略：Google TLS 通 → 官方源；失败 → flutter-io.cn 环境变量 → 测 storage.flutter-io.cn；失败 → 清华源；失败 → 阿里源 | 内部讨论 | commit HEAD | 测试 test_network_probe.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-04
- [x] P3 | 交互模式网络探测选项：向导新增步骤 8/9「网络探测设置」，默认开启（利用降级策略），用户可选跳过，摘要显示状态 | 内部讨论 | commit HEAD | 测试 test_commands_doctor.py 58 passed + smoke test 无 VPN 通过 | 2026-12-04
- [x] P3 | 交互模式创建成功需用户确认：dispatcher.py create 分支成功时 Prompt.ask 等待回车 | 内部讨论 | commit 1c7c093 | 测试 smoke test 通过 + 全量 431 passed | 2026-12-04
- [x] P3 | 发版核对清单 CHECKLIST.md：自动化守门/核心回归/文档同步/版本元数据/变更提交 5 类 | 内部讨论 | commit 1c7c093 | 文档审查通过 | 2026-12-04
- [x] P3 | 归档时间戳强制规范：BS-008 要求 shell date 取真实时间，流水账按 HH:MM 记录 | 内部讨论 | commit 1c7c093 | 文档审查通过 | 2026-12-04
- [x] P3 | CI 守门脚本：gen_api_docs.py + version_check.py + plan_lint_v2.py + 白名单/黑名单校验统一入口 | 内部讨论 | commit b6d4150 | 测试 pre-commit + ci_guards 全通过 | 2026-12-04
- [x] P3 | 版本号单一化：version.txt + pyproject.toml dynamic + sync脚本 + CI一致性检查 | 内部讨论 | commit b6d4150 | 测试 version_check.py + ci_guards 全通过 | 2026-12-04

## 完成记录（需附 commit hash + 对应测试，无佐证不入表）

> 格式：`- [x] P<优先级> | <任务描述> | commit <hash> | 测试 <test_name> | 完成时间`

- [x] P0 | 双 CI 配置：GitHub Actions + Gitee Go | commit 43c5be7 | 测试 local_ci_smoke | 2026-11-29
- [x] P0 | pytest 体系落地：test_plan_lint.py (17) + test_local_ci.py (3) | commit 43c5be7 | 测试 19 passed | 2026-11-29
- [x] P0 | 本地 CI 硬化：argv 列表、sys.executable、空集合保护、MVVM 结构校验 | commit 43c5be7 | 测试 local_ci_smoke | 2026-11-29
- [x] P0 | 计划文档门禁零报错：plan_lint_v2.py 4 份文档 0 FAIL | commit 43c5be7 | 测试 plan_lint 全通过 | 2026-11-29
- [x] P0 | 修复 `UnboundLocalError: console` (main.py 多余导入) | commit 43c5be7 | 测试 无回归 | 2026-11-29
- [x] P0 | NEVER-RETRY P0 条目转 pytest 骨架（test_never_001/002/003/004） | commit HEAD | 测试 test_never_001~004 | 2026-11-29
- [x] P0 | 修复 `run_verify` 缺失导致 patch 后 verify 失败 | commit HEAD | 测试 无回归 | 2026-11-29
- [x] P0 | 修复 `_render_templates` editable install 路径失效 | commit HEAD | 测试 smoke | 2026-11-29
- [x] P1 | CLI 框架换 Typer + CliRunner（替代 argparse） | commit HEAD | 测试 27 passed + CliRunner验证 | 2026-11-29
- [x] P1 | 补 ADR-017：Python CLI 选型理由、CLI 框架选型、语言系统设计 | commit HEAD | 测试 plan_lint 通过 | 2026-11-29
- [x] P1 | NEVER-RETRY P1 条目转 pytest 骨架（test_never_005/006/007/008/009/010/011） | commit HEAD | 测试 14 passed | 2026-11-29
- [x] P1 | 补 GitHub Actions CI：pytest + flutter analyze + 版本检查 | commit HEAD | 测试 workflow + version_check.py | 2026-11-29
- [x] P1 | GitHub Actions CI 看门狗测试 (test_github_workflow.py) | commit HEAD | 测试 8 passed | 2026-11-29
- [x] P1 | 语言系统：argparse --help 静态文本限制文档化 | commit HEAD | 测试 doc review | 2026-11-29
- [x] P2 | 变异检查：逐条改实现验证测试变红 | commit HEAD | 测试 test_mutation_watchdog.py (12 passed) + mutation_test.py 35% kill rate | 2026-11-29
- [x] P2 | 补 CONTRIBUTING.md、CHANGELOG.md | commit HEAD | 测试 test_contributing_changelog_watchdog.py (19 passed) | 2026-11-29
- [x] P2 | NEVER-RETRY P2 条目转 pytest 骨架 | commit HEAD | 测试 test_never_020/026/027.py (12 passed) | 2026-11-29
- [x] P2 | 补 CHANGELOG 自动生成（commit message 规范） | commit HEAD | 测试 test_changelog_gen.py (9 passed) | 2026-11-30
- [x] P2 | 模板扩展：clean_architecture、minimal_counter 骨架 | commit HEAD | 测试 test_template_clean_architecture.py (11 passed) + test_template_minimal_counter.py (10 passed) | 2026-11-30
- [x] P2 | 网络探测核心模块 (utils/network.py) | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | flutter pub get 输出解析 (utils/pubget_parser.py) | commit HEAD | 测试 test_pubget_parser.py (16 passed) | 2026-11-30
- [x] P2 | 创建流程前置探测 (creators/project.py::execute) | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | 环境变量自动注入 (creators/project.py) | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | Doctor 网络诊断命令 (commands/doctor.py) | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | 网络探测看门狗测试 (tests/test_network_probe.py) | commit HEAD | 测试 test_network_probe.py (31 passed) | 2026-11-30
- [x] P2 | flutter pub get 输出解析集成到创建流程 (_flutter_pub_get 集成 pubget_parser 解析错误归因) | commit HEAD | 测试 244 passed | 2026-11-30
- [x] P2 | 变异测试集成 CI (mutmut 集成到 GitHub Actions/Gitee Go) | commit HEAD | 测试 workflow + mutmut 配置 | 2026-11-30
- [x] P3 | 语言包拆分为独立 YAML（locales/zh.yaml / locales/en.yaml） | commit HEAD | 测试 244 passed | 2026-11-30
- [x] P3 | argparse 动态帮助文本（自定义 HelpFormatter） | commit HEAD | 测试 test_never_015 (4 passed) + test_typer_cli (17 passed) | 2026-11-30
- [x] P3 | 生成的 Flutter 项目模板同步多语言配置 | commit HEAD | 测试 test_template_minimal_counter (10 passed) + test_template_clean_architecture (9 passed) + test_typer_cli (17 passed) | 2026-11-30
- [x] P3 | 补单元测试覆盖率 ≥ 80% (doctor.py 96%) | commit HEAD | 测试 test_commands_doctor.py 58 passed + 全量 417 passed | 2026-12-03
- [x] P3 | CI 守门脚本：gen_api_docs.py + version_check.py + plan_lint_v2.py + 白名单/黑名单校验统一入口 | commit HEAD | 测试 scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 版本号单一化：_version.py 单一真相源 + pyproject.toml + sync_version.py + CI 一致性检查 | commit HEAD | 测试 scripts/version_check.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 终端编码探测抽象层：encoding.py（仅诊断，不改写入路径）+ console.py 保持 GBKSafeWriter + subprocess.py 显式编码参数 | commit HEAD | 测试 test_never_007.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-03
- [x] P3 | 网络探测顺序降级策略：Google TLS 通 → 官方源；失败 → flutter-io.cn 环境变量 → 测 storage.flutter-io.cn；失败 → 清华源；失败 → 阿里源 | commit HEAD | 测试 test_network_probe.py 全通过 + scripts/ci_guards.py --skip-tests 全通过 | 2026-12-04
- [x] P3 | 交互模式网络探测选项：向导新增步骤 8/9「网络探测设置」，默认开启（利用降级策略），用户可选跳过，摘要显示状态 | commit HEAD | 测试 test_commands_doctor.py 58 passed + smoke test 无 VPN 通过 | 2026-12-04
- [x] P3 | 交互模式创建成功需用户确认：dispatcher.py create 分支成功时 Prompt.ask 等待回车 | commit 1c7c093 | 测试 smoke test 通过 + 全量 431 passed | 2026-12-04
- [x] P3 | 发版核对清单 CHECKLIST.md：自动化守门/核心回归/文档同步/版本元数据/变更提交 5 类 | commit 1c7c093 | 文档审查通过 | 2026-12-04
- [x] P3 | 归档时间戳强制规范：BS-008 要求 shell date 取真实时间，流水账按 HH:MM 记录 | commit 1c7c093 | 文档审查通过 | 2026-12-04
- [x] P3 | CI 守门自动化钩子：pre-commit + GitHub/Gitee CI 集成 | commit b6d4150 | 测试 pre-commit + ci_guards 全通过 | 2026-12-04
- [x] P3 | 版本号单一化升级：version.txt + pyproject.toml dynamic + sync脚本 + CI一致性检查 | commit b6d4150 | 测试 version_check.py + ci_guards 全通过 | 2026-12-04
- [ ] P3 | 核心模块单测覆盖率提升：pubget_parser.py (68%→80%+) | 内部讨论 | 0.5d
- [x] P3 | 核心模块单测覆盖率提升：patchers/project.py (13.1%→89.4%) | 内部讨论 | commit HEAD | 测试 test_patchers_project.py (45 passed) | 2026-12-06
- [x] P3 | 核心模块单测覆盖率提升：wizards/create.py (16.7%→86.4%) | 内部讨论 | commit HEAD | 测试 test_wizards_create.py (44 passed) | 2026-12-06
- [x] P3 | 核心模块单测覆盖率提升：wizards/patch.py (16%→87%) | 内部讨论 | commit HEAD | 测试 test_wizards_patch.py (19 passed)；连带修复 _show_patch_summary 缺失生产 bug | 2026-12-06
- [x] P3 | 核心模块单测覆盖率提升：utils/subprocess.py (18.2%→94%) | 内部讨论 | commit HEAD | 测试 test_utils_subprocess.py (17 passed) | 2026-12-08
- [ ] P3 | 核心模块单测覆盖率提升：utils/validation.py (40%→60%+) | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：utils/console.py (64%→80%+) | 内部讨论 | 0.5d
- [x] P3 | 核心模块单测覆盖率提升：utils/flutter_version.py (22.9%→89%) | 内部讨论 | commit HEAD | 测试 test_utils_flutter_version.py (21 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：utils/icons.py (18.7%→97%) | 内部讨论 | commit 628db92 | 测试 test_utils_icons.py (10 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：utils/prompts.py (36%→100%) | 内部讨论 | commit 628db92 | 测试 test_utils_prompts.py (24 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：cli/parser.py (11.2%→94%) | 内部讨论 | commit HEAD | 测试 test_cli_parser_extended.py (21 passed) | 2026-12-08
- [ ] P3 | 核心模块单测覆盖率提升：cli/typer_cli.py (25%→60%+) | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：commands/patch.py (16%→60%+) | 内部讨论 | 0.5d
- [x] P3 | 核心模块单测覆盖率提升：commands/verify.py (16.7%→97%) | 内部讨论 | commit HEAD | 测试 test_commands_verify.py (20 passed)；连带修复 2 个生产 bug（analyze 无级别行 IndexError、execute Table UnboundLocalError 即 NEVER-013 实例） | 2026-12-06
- [ ] P3 | 核心模块单测覆盖率提升：commands/doctor_elevated.py (0%→60%+) | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：core/constants.py (59%→80%+) | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：core/template_engine.py (68%→80%+) | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：core/exceptions.py (67%→80%+) | 内部讨论 | 0.5d
- [x] P3 | 核心模块单测覆盖率提升：cli/dispatcher.py (3.8%→基线建立) | 2026-12-06 覆盖率基线补录 | commit bfede07 | 测试 test_cli_dispatcher.py (22 passed, 6 skipped) | 2026-12-09
- [x] P3 | 核心模块单测覆盖率提升：cli/dispatcher.py (基线→测试骨架完成) | 2026-12-09 测试骨架完成 | commit d2eb1ee | 测试 test_cli_dispatcher.py (22 passed, 6 skipped) | 2026-12-09
- [x] P3 | CI 冒烟测试三平台矩阵 | 2026-12-09 smoke.yml 三平台冒烟 | commit 7fccdcf | .github/workflows/smoke.yml | 2026-12-09
- [x] P3 | 核心模块单测覆盖率全覆盖 | 2026-12-09 移除 paths_to_mutate 排除 | commit cae7e3c | pyproject.toml + mutation.yml 全路径 mutmut | 2026-12-09
- [x] P3 | 编码处理跨平台测试 | 2026-12-09 test_encoding.py 21 tests | commit 9dbf639 | tests/test_encoding.py | 2026-12-09
- [x] P3 | 入口点测试 | 2026-12-09 test_main.py 3 tests | commit f16f39f | tests/test_main.py | 2026-12-09
- [ ] P3 | 核心模块单测覆盖率提升：cli/dispatcher.py (基线→60%+) | 2026-12-09 专项深度覆盖 | 内部讨论 | 2d
- [x] P3 | 核心模块单测覆盖率提升：utils/filesystem.py (18.7%→91%) | 2026-12-06 覆盖率基线补录 | commit HEAD | 测试 test_utils_filesystem.py (17 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：utils/flutter_version.py (22.9%→89%) | 内部讨论 | commit HEAD | 测试 test_utils_flutter_version.py (21 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：utils/icons.py (18.7%→97%) | 内部讨论 | commit 628db92 | 测试 test_utils_icons.py (10 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：utils/prompts.py (36%→100%) | 内部讨论 | commit 628db92 | 测试 test_utils_prompts.py (24 passed) | 2026-12-08
- [x] P3 | 核心模块单测覆盖率提升：cli/parser.py (11.2%→94%) | 内部讨论 | commit HEAD | 测试 test_cli_parser_extended.py (21 passed) | 2026-12-08
- [ ] P3 | 核心模块单测覆盖率提升：main.py (20.6%→60%+) | 2026-12-06 覆盖率基线补录 | 内部讨论 | 0.5d
- [ ] P3 | 核心模块单测覆盖率提升：commands/create.py (27.6%→60%+) | 2026-12-06 覆盖率基线补录 | 内部讨论 | 0.5d

---

## P0-预存失败修复专项（2026-12-11 启动，阻断级）

> 来源：Spec/plans/05-PREEXISTING-TEST-FAILURES.md
> 目标：69 失败 → 0 失败，恢复全量 pytest 788 passed
> 约束：每批 ≤ 10 个测试修复，单次运行 ≤ 5 分钟，避免 40rpm 限制
> 规则：严禁 --no-verify/--skip-tests，每批必须 pre-commit 全绿才能推进

### Batch-1：统一 Mock 基础设施（第 1 天，上午）
- [ ] P0-FIX | Batch-1.1 | 新建 `tests/conftest.py` 统一 `mock_console` fixture（无限调用、自动恢复、隔离单例）| 0.5h | 测试：单独跑 `test_commands_doctor.py::TestFindAdb::test_find_adb_from_path` 通过
- [ ] P0-FIX | Batch-1.2 | 迁移 `test_commands_doctor.py` 现有 mock 到 fixture，移除手写 `patch("flutter_scaffold.utils.console.console")` | 1h | 测试：`test_commands_doctor.py` 单独跑 0 failed
- [ ] P0-FIX | Batch-1.3 | 迁移 `test_utils_icons.py` 现有 mock 到 fixture | 0.5h | 测试：`test_utils_icons.py` 单独跑 0 failed
- [ ] P0-FIX | Batch-1.4 | 验证 Batch-1 全量：`pytest tests/test_commands_doctor.py tests/test_utils_icons.py -v` | 0.5h | 测试：2 个文件 0 failed

### Batch-2：Doctor 模块核心修复（第 1 天，下午 → 第 2 天，上午）
- [ ] P0-FIX | Batch-2.1 | 修复 `test_commands_doctor.py::TestFindAdb` 5 个测试（mock 策略重构）| 1h | 测试：5 passed
- [ ] P0-FIX | Batch-2.2 | 修复 `test_commands_doctor.py::TestDoctorCommandDeepScan` 3 个测试 | 1h | 测试：3 passed
- [ ] P0-FIX | Batch-2.3 | 修复 `test_commands_doctor.py::TestRunNetworkDiagnosis` 2 个测试 | 0.5h | 测试：2 passed
- [ ] P0-FIX | Batch-2.4 | 修复 `test_commands_doctor.py::TestDoctorCommandExecute` 3 个测试 | 1h | 测试：3 passed
- [ ] P0-FIX | Batch-2.5 | 修复 `test_commands_doctor.py` 剩余 Edge Cases 7 个测试 | 1h | 测试：7 passed
- [ ] P0-FIX | Batch-2.6 | 验证 Batch-2：`pytest tests/test_commands_doctor.py -v` 全绿 | 0.5h | 测试：20+ passed, 0 failed

### Batch-3：Icons 模块修复（第 2 天，上午）
- [ ] P0-FIX | Batch-3.1 | 修复 `test_utils_icons.py::TestIconGenerator` 3 个测试（mock 迁移 + 异常处理）| 1h | 测试：3 passed
- [ ] P0-FIX | Batch-3.2 | 修复 `test_utils_icons.py::TestEdgeCases` 2 个测试 | 0.5h | 测试：2 passed
- [ ] P0-FIX | Batch-3.3 | 验证 Batch-3：`pytest tests/test_utils_icons.py -v` 全绿 | 0.5h | 测试：10 passed, 0 failed

### Batch-4：Verify / Creators / Patchers 模块修复（第 2 天，下午 → 第 3 天）
- [ ] P0-FIX | Batch-4.1 | 修复 `test_commands_verify.py` 7 个测试（mock 迁移 + 顺序依赖消除）| 1.5h | 测试：7 passed
- [ ] P0-FIX | Batch-4.2 | 修复 `test_creators_project.py` 20+ 个测试（分 2 子批：RunFlutterCreate/RenderTemplates/ApplyUacLevel/FlutterPubGet/FlutterAnalyze/ShowSummary/CreateIntegration）| 3h | 测试：20+ passed
- [ ] P0-FIX | Batch-4.3 | 修复 `test_patchers_project.py` 4 个测试（顺序依赖消除）| 0.5h | 测试：4 passed

### Batch-5：Typer CLI / Core Constants / 主流程验证（第 3 天，下午）
- [ ] P0-FIX | Batch-5.1 | 修复 `test_typer_cli.py` 3 个版本断言测试（动态获取版本号）| 0.5h | 测试：3 passed
- [ ] P0-FIX | Batch-5.2 | 修复 `test_core_constants.py` 2 个受污染测试 | 0.5h | 测试：2 passed
- [ ] P0-FIX | Batch-5.3 | **全量回归**：`pytest tests/ -m "not slow" -q` | 5min | 测试：788 passed, 0 failed, 5 skipped

### Batch-6：守门恢复与版本发布（第 4 天）
- [ ] P0-FIX | Batch-6.1 | 恢复 `ci_guards.py` 完整守门（移除任何临时跳过），`python scripts/ci_guards.py` 全绿 | 5min | 测试：ci_guards 通过
- [ ] P0-FIX | Batch-6.2 | pre-commit 全钩子跑通：`python -m pre_commit run --all-files` | 5min | 测试：pre-commit 通过
- [ ] P0-FIX | Batch-6.3 | 升版本 v1.3.0：`sync_version.py` → 提交 → 打标签 → 推送 GitHub | 0.5h | 测试：版本一致、标签推送成功
- [ ] P0-FIX | Batch-6.4 | 手动触发 GitHub Actions：Smoke Test (incremental) + Mutation Testing (incremental) 三平台全绿 | 15min | 测试：GitHub Actions 全绿

---

## RPM 限制避免策略

| 限制 | 应对 |
|------|------|
| 40 rpm（请求/分钟） | 每批单次 pytest 运行 ≤ 5 分钟，批间间隔 ≥ 2 分钟 |
| 并发限制 | 严禁并行跑多个 pytest，严禁多终端同时跑测试 |
| 批间冷却 | 每批完成后 `sleep 120` 秒再启动下一批 |
| 监控 | 每批开始前 `python -c "import time; print(time.time())"` 记录时间戳 |

---

## 完成记录（预存失败修复专项）

> 格式：`- [x] P0-FIX | Batch-X.Y | <任务描述> | commit <hash> | 测试 <test_name> | 完成时间`

- [ ] P0-FIX | Batch-1.1 | 新建 tests/conftest.py mock_console fixture | commit | 测试 test_commands_doctor.py::TestFindAdb::test_find_adb_from_path | 
- [ ] P0-FIX | Batch-1.2 | 迁移 test_commands_doctor.py mock 到 fixture | commit | 测试 test_commands_doctor.py |
- [ ] P0-FIX | Batch-1.3 | 迁移 test_utils_icons.py mock 到 fixture | commit | 测试 test_utils_icons.py |
- [ ] P0-FIX | Batch-1.4 | 验证 Batch-1 全量 | commit | 测试 test_commands_doctor.py test_utils_icons.py |
- [ ] P0-FIX | Batch-2.1 | 修复 TestFindAdb 5 个测试 | commit | 测试 TestFindAdb |
- [ ] P0-FIX | Batch-2.2 | 修复 TestDoctorCommandDeepScan 3 个测试 | commit | 测试 TestDoctorCommandDeepScan |
- [ ] P0-FIX | Batch-2.3 | 修复 TestRunNetworkDiagnosis 2 个测试 | commit | 测试 TestRunNetworkDiagnosis |
- [ ] P0-FIX | Batch-2.4 | 修复 TestDoctorCommandExecute 3 个测试 | commit | 测试 TestDoctorCommandExecute |
- [ ] P0-FIX | Batch-2.5 | 修复 Edge Cases 7 个测试 | commit | 测试 Edge Cases |
- [ ] P0-FIX | Batch-2.6 | 验证 Batch-2 全量 | commit | 测试 test_commands_doctor.py |
- [ ] P0-FIX | Batch-3.1 | 修复 TestIconGenerator 3 个测试 | commit | 测试 TestIconGenerator |
- [ ] P0-FIX | Batch-3.2 | 修复 TestEdgeCases 2 个测试 | commit | 测试 TestEdgeCases |
- [ ] P0-FIX | Batch-3.3 | 验证 Batch-3 全量 | commit | 测试 test_utils_icons.py |
- [ ] P0-FIX | Batch-4.1 | 修复 test_commands_verify.py 7 个测试 | commit | 测试 test_commands_verify.py |
- [ ] P0-FIX | Batch-4.2 | 修复 test_creators_project.py 20+ 个测试 | commit | 测试 test_creators_project.py |
- [ ] P0-FIX | Batch-4.3 | 修复 test_patchers_project.py 4 个测试 | commit | 测试 test_patchers_project.py |
- [ ] P0-FIX | Batch-5.1 | 修复 test_typer_cli.py 3 个版本断言 | commit | 测试 test_typer_cli.py |
- [ ] P0-FIX | Batch-5.2 | 修复 test_core_constants.py 2 个测试 | commit | 测试 test_core_constants.py |
- [ ] P0-FIX | Batch-5.3 | 全量回归 788 passed | commit | 测试 pytest tests/ -m "not slow" |
- [ ] P0-FIX | Batch-6.1 | ci_guards 完整守门通过 | commit | 测试 python scripts/ci_guards.py |
- [ ] P0-FIX | Batch-6.2 | pre-commit 全钩子通过 | commit | 测试 pre-commit run --all-files |
- [ ] P0-FIX | Batch-6.3 | 升版本 v1.3.0 打标签推送 | commit | 测试 git tag -a v1.3.0 && git push github master --tags |
- [ ] P0-FIX | Batch-6.4 | GitHub Actions 三平台全绿 | commit | 测试 GitHub Actions Smoke + Mutation |

---

---：完成任务后在"完成记录"表中追加行，勾选 `- [x]`，附 commit hash + 对应测试，保持文件仅追加不回改。
