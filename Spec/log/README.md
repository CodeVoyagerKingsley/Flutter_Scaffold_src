# 开发流水账索引 (log)

| 日期 | 文件 | 里程碑 | 关键产出 |
|------|------|--------|----------|
| 2026-12-18 | [2026-12-18.md](2026-12-18.md) | dispatcher 20%→100% + 第二批 5 模块清零：总体 82%→**97%** | mutmut 沙箱补 .coveragerc/setup.py/CHANGELOG.md（CI 自诊断实锤）；修复 config 路径写错位置、wizard 方法重复定义、不可达 UAC 分支；终态 1016 passed + 12 hooks + 5 ci_guards，miss 仅剩 103 行 |
| 2026-12-17 | [2026-12-17.md](2026-12-17.md) | mutmut 沙箱与 coverage 配置跨平台收尾 + 归档事实纠错 | conftest 根目录锚定沙箱、also_copy 补 README、删除 coverage Windows 绝对路径、移除误提交的 commit_msg.txt；终态 866 passed + 12 hooks + 5 ci_guards，门禁 OK |
| 2026-12-16 | [2026-12-16.md](2026-12-16.md) | CI Linux 曝光清剿：VT create=True + 版本 fixture 自诊断 + scripts 包导入失败终局 | ctypes.windll 修复（create=True）、fixture 自诊断（Exit 带输出）、run_version_check/sync 改 cwd 锚定子进程（根治 No module named 'scripts'）、mutmut also_copy 补 scripts/；终态 866 passed + 门禁 EXIT=0 |
| 2026-12-15 | [2026-12-15.md](2026-12-15.md) | 覆盖率专项：8 模块补齐（0%/21%/25%/28%/40%/57%/69%/68% → 88-100%）+ 子进程 coverage 生效 + winreg 残留清零 | doctor_elevated/main/create/loader/console/exceptions/template_engine/pubget 新测试 80 个；COVERAGE_PROCESS_START 子进程统计；源码切片 exec 测遮蔽双实现；终态 866 passed + 门禁 EXIT=0；剩余 dispatcher 专项 |
| 2026-12-14 | [2026-12-14.md](2026-12-14.md) | 汇总三态化 + CRLF 幽灵写入者终局 + 可执行位守卫：775 passed + 12 hooks + 5 ci_guards | 结论三态化（OK/PARTIAL/FAILED）杜绝不完整伪装、collected 规模防子集冒充、mutation_test.py newline 修复 + timeout 600、conftest stdio UTF-8 根除 1501 连环 error、test_exec_bit.py 可执行位守卫（NEVER-044 更正 / NEVER-045/046/047/048/049） |
| 2026-12-13 | [2026-12-13.md](2026-12-13.md) | 守门恢复全绿 + 门禁分层化 L0-L4 + CI 依赖冲突清剿：782 passed + 12 hooks + 5 ci_guards | ResultCollector 三进程 JSON 汇总（时效戳防陈旧）、pre-commit 环境根治（python3.13）、ruff line-ending 钉 LF 终结换行战争、run_hooks.py 门禁编排器、typer 0.9→0.17.5 升级 + ctypes 会话污染修复（NEVER-047）、ADR-024/025 |
| 2026-12-10 | [2026-12-10.md](2026-12-10.md) | test_core_constants/test_utils_validation 跨平台修复 + 发现预存失败 69 个 | ctypes.windll mock、40 tests 全通过、lint 全绿、创建 05-PREEXISTING-TEST-FAILURES.md 高危计划 |
| 2026-12-09 | [2026-12-09.md](2026-12-09.md) | 批次五完成+全覆盖+smoke.yml | dispatcher 测试骨架、全覆盖 mutmut、encoding 跨平台、smoke.yml 三平台冒烟、742 passed |
| 2026-12-07 | [2026-12-07.md](2026-12-07.md) | CI 全绿+变异门禁恢复+覆盖率批次 1-3b | 变异增量通配符修复、4 个生产 bug、NEVER-038~040、582 passed |
| 2026-12-06 | [2026-12-06.md](2026-12-06.md) | 回退重启执行 | CI 工作流修复、ruff 全量治理启动、模板归档修复、交接快照 |
| 2026-12-05 | [2026-12-05.md](2026-12-05.md) | 回退重启 | master 回退至 307b41f、CI 失败根因清单、stash/backup 安全网与交接快照 |
| 2026-12-04 | [2026-12-04.md](2026-12-04.md) | P3 全结项 | 网络探测顺序降级、交互模式网络探测选项、Doctor 96% 覆盖率、CI 守门自动化、版本号单一化升级、创建器 84% 覆盖率、441 passed |
| 2026-12-03 | [2026-12-03.md](2026-12-03.md) | P3 全结项 | Doctor 96% 覆盖率、CI 守门统一入口、版本号单一化、编码探测抽象层、432 passed |
| 2026-12-01 | [2026-12-01.md](2026-12-01.md) | v1.2.0 | 网络探测 TLS-first、Google 连通性优化、Smoke test 自动清理、CI 全绿 |
| 2026-11-30 | [2026-11-30.md](2026-11-30.md) | v1.2.0 (P2/P3) | 网络探测、Pub Get 解析、变异测试 CI、i18n 全链路、动态帮助 |
