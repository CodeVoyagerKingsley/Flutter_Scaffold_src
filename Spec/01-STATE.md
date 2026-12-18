# Flutter_Scaffold 唯一权威现状

> 本文档记录 Flutter_Scaffold 工具本身的当前架构、模块、关键文件及已知问题。仅此文件为真，其他口头或零散说明均无效。

## 基本信息

| 字段 | 值 |
|------|-----|
| 工具名 | `flutter_scaffold` (短名 `fsc`) |
| 版本 | 1.3.0 |
| 作者 | Kingsley\|Kaixin9611 |
| 语言 | Python 3.8+ (当前运行 3.14.8 venv / 3.13.3 原生 Windows Python 供钩子环境) |
| 平台 | Windows 10/11 主力开发，目标支持 Linux/macOS/Web |
| 入口 | `src/flutter_scaffold/main.py` → `main()` |
| 入口点脚本 | `flutter_scaffold`, `fsc` (via `pip install -e .`) |

## 核心模块（src/flutter_scaffold/）

| 模块 | 职责 | 关键文件 |
|------|------|----------|
| `cli` | 命令行参数解析与分发 | `parser.py`, `dispatcher.py` |
| `commands` | create/patch/verify/doctor 四子命令 | `create.py`, `patch.py`, `verify.py`, `doctor.py`, `base.py` |
| `creators` | 项目创建核心（flutter create + 模板渲染 + pub get + analyze） | `project.py` |
| `core` | 配置数据类、模板引擎、异常、常量、语言包 | `config.py`, `template_engine.py`, `constants.py`, `exceptions.py` |
| `templates` | 模板加载与管理 | `manager.py`, `loader.py` |
| `utils` | 控制台输出、图标生成、文件系统、交互提示、子进程封装、参数校验、**网络探测、Pub Get 解析** | `console.py`, `icons.py`, `filesystem.py`, `prompts.py`, `subprocess.py`, `validation.py`, `network.py`, `pubget_parser.py` |
| `wizards` | 交互式创建向导（CreateWizard/PatchWizard） | `create.py`, `patch.py` |
| `patchers` | 现有项目补丁修改（org/显示名/版本/UAC/图标/依赖） | `project.py` |

## 内置模板

| 模板名 | 路径 | 说明 |
|--------|------|------|
| `base_mvvm` | `templates/base_mvvm/` | 默认模板，MVVM 架构 + Spec 文档体系 + Windows 原生适配 |

## 已知问题（Cosmetic）

| 问题 | 影响 | 备注 |
|------|------|------|
| `flutter pub get` 依赖网络访问 pub.flutter-io.cn | 网络不通时失败 | 已接入网络探测 + Pub Get 解析器，创建前自动探测、失败即终止并给出建议；极端情况可手动运行 `flutter pub get` |
| 交互模式需 InquirerPy 支持 Windows 终端 | 某些终端可能提示 xterm-256color | 建议使用 PowerShell 或 Windows Terminal；Git Bash 自动回退简单菜单 |

## 已修复问题（v1.0.0 后）

1. `flutter create` 在 Windows 上因 PATH 缺少 Flutter SDK bin 而失败 → 注入 `env["PATH"]` 并使用 `flutter.bat` 全路径
2. `.bat` 文件子进程执行需要 `shell=True` → 改用全路径 + `shell=False`（更稳定）
3. 子进程输出编码错误 → 统一 `encoding='utf-8', errors='ignore'`
4. 模板路径解析错误（`src/templates` 而非项目根 `templates`） → 统一向上四级定位项目根
5. `pubspec_deps.yaml` 中 `ffigen ^16.0.0` 与 Dart SDK 冲突 → 升级为 `^23.0.0`
6. `wizards/create.py` 缺少 `import re` → 已补全
7. `wizards/create.py` 交互模式 banner 重复打印 + `[16;1H[J` ANSI 乱码 → 改为进向导时打印一次 banner，步骤间用 `sys.stdout.write("\033[12;1H\033[J")` 原地刷新
8. `ProjectConfig` 字段 `org` 与 `organization` 不匹配 → 向导返回前做 `org` → `organization` 映射
9. `utils/icons.py` 缺少 `import json` → 已补全
10. 根目录 `Flutter_Scaffold.py` 旧单文件整合版 → **已删除**，以 `src/flutter_scaffold/` 模块化版为准
11. Banner 改用 `cfonts`（block 字体）渲染，修复逐行居中导致字形错位，统一左偏移居中；新增 `BANNER_SHIFT` 视觉微调开关
12. `run_interactive_mode()` 主菜单、create 向导、patch 向导三处加 `try/except KeyboardInterrupt`，Ctrl+C 时正常退出不再抛出异常
13. 交互主菜单从 2 项扩充为 6 项（create / patch / verify / doctor / help / exit），与 README 对齐；verify 复用 `VerifyCommand`，doctor 复用 `DoctorCommand`
14. `utils/icons.py` Windows .ico 不再枚举 16/32/48/256/512 多个尺寸，只生成一个尺寸条目；源图最大边 >512 按比例缩到最长边 512；<=512 保持 1:1 原图尺寸，不放大
15. `creators/project.py` / `patchers/project.py` UAC 级别从修改 `windows/runner/runner.exe.manifest` 改为修改 `windows/runner/CMakeLists.txt` 的 `/MANIFESTUAC` 链接标志
16. `patchers/project.py` 增加严格 Flutter 项目校验：`__init__` 中直接调用 `is_flutter_project()`，非 Flutter 目录直接抛 `ScaffoldError`，拒绝误操作
17. `patchers/project.py` 元数据提取从 `pubspec.yaml` 真实读取 `name`/`version`/`description`，修复之前读了没赋值的 bug
18. `patchers/project.py` 组织标识符从 `android/app/build.gradle` 或 `ios/.../project.pbxproj` 推断，不再硬编码 `com.example`
19. `patchers/project.py` 增加平台感知扫描：浅层扫描一级子目录（windows/linux/macos/ios/android/web），不递归
20. `patchers/project.py` 增加降级处理：`can_compile()` 根据当前操作系统判断平台可编译性，对不可编译平台仍可修改文件但结尾汇报警告
21. `patchers/project.py` 所有 `_patch_*` 方法幂等化：`re.sub` 目标值已相同则不改变；`_patch_uac_level` 支持激活块替换、注释块取消注释、无块则追加
22. `wizards/patch.py` 增加路径选择降级：非 Flutter 目录不直接判死刑，提供“手动输入路径 / GUI 选择路径 / 返回上一步”三个选项，避免任意目录右键打开终端时被直接拒绝
23. 修复 Windows GBK 控制台下 Rich 输出 Unicode 字符（✓、✗、⚠、•）导致 `UnicodeEncodeError` 崩溃 → ASCII 状态符号、ASCII 盒绘字符、GBK-safe writer
24. `console.py` 增加 GBK-safe writer，自动替换不可编码字符，避免 `UnicodeEncodeError` 崩溃
25. 所有 Table 统一 `box=BOX_ASCII` 强制 ASCII 盒绘字符，Windows/Unix 显示一致
26. `doctor.py` 状态判断改为“版本优先”：只要能获取版本输出即标记已安装，不再依赖 `returncode`
27. `doctor.py` 新增 `_find_tool_path()` 跨平台工具路径查找：Windows 用 `where`、Unix 用 `which`
28. `doctor.py` 新增 `_find_ninja()` 从 MSBuild 同目录/父目录递归查找 `ninja.exe`
29. `doctor_elevated.py` 高权限子进程：`--deep-scan` 读 HKLM 系统 PATH、扫描系统级工具、扫描 VS 安装
30. `dispatcher.py` 新增 `--deep-scan`、交互菜单“深度扫描（需管理员权限）”，启动高权限子进程并合并结果
31. `dispatcher.py` 交互模式回退机制：检测到 `NoConsoleScreenBufferError` 自动回退简单文本菜单
32. `dispatcher.py` 交互菜单全部增加 `EOFError` 捕获，避免 Git Bash 等环境崩溃
33. `dart` 路径查找增加 Flutter SDK bin 目录降级查找
34. `ninja` 检测从 MSBuild 同目录/父目录递归搜索，解决 VS 自带 ninja 检测失败
35. `console.py` Windows 配置 `legacy_windows=True, safe_box=True` 强制 ASCII 盒绘字符
36. **修复 `_show_full_help()` 显示不全/乱码**：添加强制 flush、分隔线、每次 print 后双重 flush
37. **语言系统完善**：配置持久化 (`~/.flutter_scaffold/config.yaml`)、运行时切换、100+ 语言键、工具名称/前缀/前缀本地化
38. **交互菜单语言切换**：第 6 项「语言」→ 单选子菜单（中文/English/返回）→ 即时生效 + 持久化
39. **Doctor 命令全面国际化**：100+ 硬编码字符串迁移到语言系统，检查项名称/表格/状态/调试/帮助全覆盖
40. **`print_success/error/warning/info` 前缀本地化**：使用语言系统前缀键
41. **修复 `UnboundLocalError: console`**：删除 `main.py` 中多余导入
42. **Doctor 扫描模式 KeyboardInterrupt 处理**：所有 inquirer/Prompt 调用添加 try/except
43. **计划文档门禁零报错**：plan_lint_v2.py 全套 4 份 plan 文档 0 FAIL（C1-C9 全通过）
44. **双 CI 配置**：`.github/workflows/ci.yml` (GitHub Actions) 与 `.workflow/ci.yml` (Gitee Go) 双 CI 并存，各管各平台
45. **测试体系落地**：`pytest` + `test_plan_lint.py` (17 tests) + `test_local_ci.py` (3 tests)，marker 过滤正确
46. **本地 CI 硬化**：`argv` 列表、`sys.executable`、空集合保护、stage_smoke 内置 MVVM 结构校验
47. **MVVM 结构校验**：`assert_mvvm_structure()` 内置检查 lib/views/viewmodels/models、main.dart、provider/riverpod
47. **Gitee Go CI 配置**：`.workflow/ci.yml` (Gitee Go 语法) 与 `.github/workflows/ci.yml` (GitHub Actions) 双 CI 并存，各管各平台
48. **双 README 新增「运行测试」小节**：`py -m pytest tests/ -m "not slow" -v`
48. **Spec/AI_SESSION_BOOTSTRAP.md §3.5 新增执行约束（硬性规则 5 条）**
49. **临时文件清理**：清理 Spec/plans/checkfiles/ 16 个临时脚本/产物、清空空目录
50. **网络探测 TLS-first 重构**：`utils/network.py` 三层探测 + 零依赖地域检测 + 失败归因 + 10min TTL 缓存，官方源优先、storage.googleapis.com 4xx/404 视为成功、maven.google.com 可选、Google 连通性 HEAD 8s 无证书验证
51. **Pub Get 解析器**：`utils/pubget_parser.py` 解析 socket/timeout/TLS/DNS/HTTP/版本冲突错误 → 结构化 FailureReason，集成创建流程
52. **创建前置探测**：`flutter create` 前自动探测，失败即终止，提示代理/VPN/地域建议
53. **环境变量自动注入**：优先级 用户环境变量 > 探测成功源 > 默认官方源
54. **Doctor 网络诊断**：`flutter_scaffold doctor --network` 三层探测 + 归因 + 建议
55. **CI 守门统一入口**：`scripts/ci_guards.py` 合并 gen_api_docs + version_check + plan_lint + 白名单/黑名单/必需导出，严格模式零容忍
56. **版本号单一化**：`_version.py` 权威源 + `sync_version.py` 同步 pyproject.toml / README* / CHANGELOG，Pull/Push 双模式消费
57. **编码修复全链路**：CI 子进程 UTF-8 强制、控制台 GBK-safe writer、ASCII 状态符号/盒绘、pytest 编码噪音消除
58. **Doctor 命令测试覆盖率 96%**：删除重复 `_find_flutter()` 死代码，补全异常/回退/边界测试 21 例，修复 asyncio mock 冲突
59. **CI 守门统一入口**：`scripts/ci_guards.py` 合并 gen_api_docs + version_check + plan_lint + 导出符号检查，严格模式零容忍
60. **版本号单一化**：`_version.py` 权威源 + `sync_version.py` 双模式同步 + `version_check.py` 7 处一致性校验
61. **终端编码探测抽象层**：`encoding.py` 仅诊断（CP 65001/936/437 映射），`console.py` 保持 GBKSafeWriter，`subprocess.py` 显式 utf-8 满足 NEVER-007
62. **网络探测顺序降级策略**：Google TLS 通 → 官方源；失败 → flutter-io.cn 环境变量 → 测 storage.flutter-io.cn；失败 → 清华源；失败 → 阿里源；全挂 → 友好报错
63. **交互模式网络探测选项**：向导新增步骤 8/9「网络探测设置」，默认开启（利用降级策略），用户可选跳过，摘要显示状态
64. **Smoke test 无 VPN 通过**：移除 `--no-network-probe`，验证降级策略自动生效（Google 失败 → 自动降级到 cn-official）
65. **交互模式创建成功需用户确认**：`cli/dispatcher.py` create 分支成功时 `Prompt.ask("\n按回车键返回主菜单")`，修复自动返回主菜单体验问题
66. **发版核对清单**：新增 `CHECKLIST.md` 涵盖自动化守门/核心回归/文档同步/版本元数据/变更提交 5 大类
67. **归档时间戳强制规范**：`AI_SESSION_BOOTSTRAP.md` BS-008 要求 `shell date` 取真实时间，流水账按 `HH:MM 事件` 记录
68. **CI 守门自动化钩子**：`.pre-commit-config.yaml` + GitHub Actions / Gitee Go 集成，pre-commit 跑 `gen_api_docs` + `ci_guards`
69. **版本号单一化升级**：`version.txt` 独立权威源 + `pyproject.toml dynamic = ["version"]` + `tool.setuptools.dynamic.version.file = "version.txt"`，`_version.py` 运行时读取，`sync_version.py` 同步
70. **创建器覆盖率 84%**：`creators/project.py` 从 78%→84%（新增 13 个测试类，含 dry_run/网络探测跳过/失败分支/FileNotFoundError/回退/无依赖文件/无flutter/analyze/干运行树）
71. **回退重启**：CI 修复链失控后经评审回退至 `307b41f` 基线重建（备份分支与 stash 保全后弃用），按文件批次重做全部修复
72. **CI 工作流修复**：checkout 补 `name` 与 `fetch-depth: 0`/`fetch-tags: true`（CHANGELOG 测试依赖标签）、`"on"` 加引号（YAML 1.1 布尔键）、移除持续失败的 mutation job（恢复为阻塞门禁的方案已验证，独立提交执行）
73. **模板库归档修复**：`.gitignore` 根目录锚定（`/lib/` 等），补齐 `templates/base_mvvm/skel/lib/**` 24 个模板文件；干运行树输出分隔符跨平台统一
74. **mutmut 配置收敛**：`[tool.mutmut]` 仅选择覆盖 `src/` 的测试文件并 `also_copy` 模板与版本文件；`test_pubget_parser_coverage.py` 在 mutmut 环境下模块级 skip（exec 撞 trampoline）
75. **ruff 全量治理**：完整 `select` 恢复 + ADR-022 记录式豁免（中文标点/docstring/相对导入/测试类规则）；全仓库 3763→0（SIM117 AST 合并、死代码删除、ClassVar 补齐、批量 noqa 附理由）；`EXE001` 经 `git update-index --chmod=+x` 修复（Linux CI 独有）
76. **pre-commit 钩子根治**：`gen_api_docs.py` 强制 LF 输出（CRLF 换行符钩子死锁根除）；新增 `.gitattributes`（`* text=auto eol=lf` + 二进制白名单），行尾策略仓库级固化
77. **POSIX 兼容修复**：`_find_flutter` 保留 `os.path.expanduser`（`Path.expanduser` 在 HOME 不可用时抛 `RuntimeError`，与 `os.path` 失败返回原样的语义不同），逐点核对 mock 契约
78. **变异测试阻塞门禁恢复**：独立工作流 `mutation.yml`（路径触发 + `[mutation-full]` 全量基线 + 变更模块增量），Gitee 恢复变异 stage；mutmut 3.9 兼容链路全线打通（配置收敛、NEVER-033 ×14、语言包预加载、`src.` 导入清理、键名格式），单函数验证 rc=0 且 39 个变异体全部被杀死
79. **变异增量通配符修复（待推送）**：CI 增量首跑暴露双重前缀（`flutter_scaffold.flutter_scaffold.*`），mutation.yml 剥离 `src/flutter_scaffold/` 全前缀；`constants.py` 行尾归一。提交 `941ebb7` 待推送，推送后 Run Tests 应转绿
80. **覆盖率批次四圆满完成**：utils/subprocess.py 18.2%→94%（17 tests）、utils/filesystem.py 18.7%→91%（17 tests）、utils/flutter_version.py 22.9%→89%（21 tests）、cli/parser.py 11.2%→94%（21 tests）、utils/icons.py 18.7%→97%（10 tests）、utils/prompts.py 36%→100%（24 tests）。conftest.py InquirerPy mock 预置解决 prompt_toolkit 交互阻塞。全测试 722 passed、CI 守门全绿
81. **test_core_constants.py / test_utils_validation.py 跨平台测试修复**：修复 macOS/Linux CI 上 `ctypes.windll` 不存在导致的 `AttributeError`，使用 `patch.dict("sys.modules", ...)` 在导入前注入 mock；新增 `TestDetectSystemLanguage` 类包装 5 个 `_detect_system_language` 测试；Windows 测试增加 `patch("os.name", "nt")` 匹配源码逻辑；修复所有 lint 规则（SIM117/PLC0415/F811/S108/W292/EXE001）；40 tests 全通过，ruff check/format 全绿
82. **⚠️ 预存测试失败 69 个（高危阻断）**：本地全量 pytest 暴露 69 失败（712 passed, 5 skipped, 69 failed），核心原因 `rich.console` 单例 mock `side_effect` 队列耗尽 `StopIteration`。影响 6 个测试文件：`test_commands_doctor.py` 20+、`test_creators_project.py` 20+、`test_utils_icons.py` 5、`test_commands_verify.py` 7、`test_patchers_project.py` 4、`test_typer_cli.py` 3。导致 `ci_guards.py` 全挂、所有提交被拦截、v1.3.0 搁置。已创建 `Spec/plans/05-PREEXISTING-TEST-FAILURES.md` 修复计划。核心缺陷：`console` 全局单例 mock `side_effect` 有限队列耗尽、多测试污染。修复策略：阶段 1 `tests/conftest.py` 统一 `mock_console` fixture → 阶段 2 按模块修复（优先 `test_commands_doctor.py`）→ 阶段 3 全量通过后恢复 pre-commit 完整守门。**严禁** `--no-verify`/`--skip-tests` 绕过。**✅ 已于 2026-12-12/13 全部修复，781/782 通过（见第 83 条）**
83. **ResultCollector 三进程统一汇总架构落地**：pytest、pre-commit hooks、ci_guards 为三个独立进程，内存单例无法共享 → 新建 `tests/result_collector.py`，以 `%TEMP%/flutter_scaffold_ci_results/*.json` 临时文件为交换介质，各入口（conftest.py / ci_guards.py / run_hooks.py）最后注入自家总数，统一汇总行 `781 passed, 5 skipped, 12 hooks passed, 5 ci_guards passed — OK`；结果文件缺失如实显示 `not run`，不伪装通过
84. **pre-commit 本地环境根治（MSYS2）**：双根因——系统 python PEP 668 锁死 + MSYS2 python 3.14 与 virtualenv bin//Scripts/ 布局不兼容。修复：`default_language_version: python: python3.13`（原生 Windows Python 构建钩子环境）+ venv 补齐项目依赖（`--no-deps -e .`）+ `pyproject.toml` 钉 `click>=8.0,<8.1`（8.5 flag 严格校验破坏 --version）+ ruff ARG001 用 `# noqa` 修（pluggy 钩子参数名不可改）
85. **run_hooks.py 解析器修复**：pre-commit 状态行「点线与 Passed 间无空格」，`rsplit(maxsplit=1)` 永远取不到状态 → `endswith("Passed/Failed/Skipped")` 匹配；子进程补 `encoding="utf-8", errors="ignore"`（BS-003 #1）
86. **退出码循环投毒修复**：内层 ci_guards `print_summary()` 返回值含外层 hooks 旧数据并用于 sys.exit，外层毒内层、内层再毒外层 → ci_guards 退出码只由自身检查决定，汇总仅供显示
87. **sync_version CRLF 毒源修复**：`write_text` 未传 `newline="\n"`，Windows 文本模式每轮把 constants.py 毒回 CRLF，与 mixed-line-ending 钩子无限循环 → 两处写入显式 `newline="\n"`
88. **test_typer_cli 版本断言修复**：工作区 `constants.py` 被改坏（`__tool_name__ = ""`、`config_dir * "config.yaml"`），恢复 `"flutter_scaffold"` 与 `/` 运算符，`--version` 输出恢复 `flutter_scaffold 1.3.0`
89. **commit 场景汇总诚实性修复**：`hooks_results.json` 仅由 run_hooks.py 入口更新，commit 时内层 ci_guards 打印汇总读到旧数据（实际 Failed 显示全绿）→ result_collector 增加进程级时效戳（SESSION_START + ts），早于会话起点一律显示 `not run`；内层 ci_guards 只写不读，全局汇总唯一出口 = 最外层 run_hooks.py
90. **ruff 换行战争终结**：ruff-format 默认 `line-ending=auto` 跟随文件主导行尾，与 mixed-line-ending `--fix=lf` 形成 CRLF↔LF 无限打架 → `[tool.ruff.format] line-ending = "lf"` 钉死（字段必须在 format 子段，顶层报 unknown field）；`scripts/fix_crlf.py` 兜底纠正脚本落地
91. **本地门禁分层化 L0-L4（run_hooks.py 门禁编排器）**：L0 前置检查（必要文件 + py_compile 语法）；L1 钩子全量；L2a 治愈循环（AUTO_FIX_HOOKS 白名单失败 → fix_crlf 兜底 → 逐个重跑）；L2b 产物再生成（gen_api_docs）；L2c 终检兜底（管线期间外部写入 CRLF 也能自动归一）；L3 人工指引（ci_guards → --skip-tests / pytest -x）；L4 untracked 新文件提醒。**CRLF 毒源结论更正（2026-12-14）**：经 Process Monitor 实锤，写入者是 `scripts/mutation_test.py`（变异写入与 finally 恢复均无 newline 参数），并非此前推测的 IDE 自动保存——见 #93
92. **GitHub Actions 依赖冲突清剿 + typer 升级**：`click<8.1` 钉版与 mutmut（`click>=8.4.2`）ResolutionImpossible → 移除钉版，typer 0.9.0 升级 0.17.5（适配 click 8.2+，旧式双旗语法在 8.2+ 校验下非法，崩溃参数 `auto_deps`）；升级唤醒 `tests/test_core_constants.py` 的 `sys.modules["ctypes"]` 会话级污染（typer 0.17 急切 import rich，Windows 控制台探测拿假 ctypes）→ ctypes mock 作用域化（try/finally 还原）。终态：typer 0.17.5 + click 8.5.1 组合全量 782 passed
93. **CRLF 幽灵写入者实锤与修复（Process Monitor）**：`scripts/mutation_test.py` 的 `test_single_mutation()` 变异写入与 finally 恢复均用无 `newline` 的 `write_text`，每轮恢复把 constants.py 整文件写回 CRLF（202 行），长周期循环造成多日间歇性投毒（此前被误判为 IDE 写入/ruff-format 对抗）。修复：两处 write_text `newline="\n"` + 删除重复写入块 + `run_fast_tests` timeout 60→600（原值低于全量测试 154s+，每个变异都会 TimeoutExpired 误报 SURVIVED）。配套：汇总结论三态化（OK/PARTIAL/FAILED，`not collected` 不再伪装成通过）、pytest 段附带 collected 规模防子集冒充
94. **可执行位守卫落地（NEVER-049）**：Linux CI 报 EXE001 ×3 + EXE002 ×1（Windows 不记录可执行位，本地查不出）→ `git update-index --chmod` 修正 4 文件 + 新增守卫测试 `tests/test_exec_bit.py`（直查 git 索引模式与 shebang 一致性，跨平台，commit 阶段拦截）——守卫上岗首日即拦下其自身文件的同款违规
95. **覆盖率全量实测（2026-12-14，口径：venv + `-m "not slow"`，pytest-cov 7.1.0）**：总体 **73%**（3679 语句 / miss 1000）。实测表：doctor 95%、verify 97%、icons 98%、network 94%、subprocess 94%、parser 94%、manager 96%、validation 93%、filesystem 91%、flutter_version 89%、patchers 89%、wizards/create 86%、wizards/patch 87%、commands/patch 87%、creators 84%、constants 82%、config 94%、base 65%、exceptions 69%、template_engine 68%、console 57%、pubget_parser 68%、loader 40%、create.py 28%、typer_cli 25%、main 21%、dispatcher 20%、doctor_elevated 0%；TOTAL 73%。**两个测量盲区**：typer_cli/main/create 的 CLI 测试走子进程，coverage 默认不计——已开 `COVERAGE_PROCESS_START` 子进程覆盖修正；dispatcher 425 行 miss 为最大单点欠账（InquirerPy 深度 mock 方案仍未排期）
96. **覆盖率专项第一批完成（2026-12-15，按基线升序补齐 8 模块）**：doctor_elevated 0%→88%（12 tests）、main 21%→100%（9）、create.py 28%→100%（11）、loader 40%→100%（3）、console 57%→99%（13）、exceptions 69%→100%（20）、template_engine 68%→100%（9）、pubget_parser 68%→99%（15，源码切片 exec 测被遮蔽的 dataclass 版）。配置：`.coveragerc`（parallel）+ conftest `COVERAGE_PROCESS_START`（子进程 coverage 生效，CLI 子进程测试计入统计）。**剩余唯一大项：cli/dispatcher.py 20%（425 行 miss）**，需 InquirerPy 深度 mock 专项（详见 Spec/log/2026-12-15.md 关键技术点）
97. **CI Linux 首批曝光清剿（2026-12-16）**：① test_main.py VT 测试在 Linux 崩溃——`patch("ctypes.windll")` 对 Linux ctypes（无 windll 属性）→ 三处加 `create=True`；② 版本 fixture 失败原因不可见 → 改造为自诊断版：`_capture()` 捕获 version_check/sync 完整输出，失败时原样带入 pytest.exit 消息（下次 CI 失败原因自明）。独立 job "Version Consistency Check" 同提交通过，证明 7 项版本检查本身无恙，问题在 pytest 会话内环境（待诊断输出实锤）

98. **mutmut 沙箱与 coverage 跨平台收尾（2026-12-17）**：`conftest.py` 向上定位同时含 `version.txt`/`pyproject.toml` 的项目根；当前 mutants 沙箱两者齐全，`SRC` 保持指向沙箱源码。`also_copy` 补 `README.md`/`README.en.md` 供版本检查读取；`.coveragerc` 删除 Windows 绝对 `data_file`，恢复默认数据文件位置；移除误提交的临时 `commit_msg.txt`。
99. **dispatcher 覆盖率专项完成（2026-12-18）**：删除 `dispatch()` 未使用的 `get_command_class()` 与被遮蔽的旧 `_safe_select()`（语句 529→507）；重写/新增 dispatcher 测试 98 个，覆盖 InquirerPy 与简单文本菜单全分支、回退异常、`_check_project_env`、safe helpers。`cli/dispatcher.py` 20%→**100%**，总体 82%→**93%**（3623 语句 / miss 247）。测试终态 946 passed / 1 skipped，run_hooks 门禁 12 hooks + 5 ci_guards 全绿。旧测试对 `sys.modules["InquirerPy"]` 的全局依赖清除，`test_utils_prompts.py` 改独立 autouse mock（见 NEVER-047 补充）。
100. **覆盖率第二批 + mutmut 沙箱修复（2026-12-18）**：CI 自诊断实锤沙箱缺 `.coveragerc`（COVERAGE_PROCESS_START 子进程炸）/`setup.py`/`CHANGELOG.md`（sync_version 被动目标）→ `also_copy` 三文件补齐。5 模块清零：base 65→100、constants 83→100、creators 85→100、wizards/create 86→100、patchers 89→100；总体 **93%→97%**（3594 语句 / miss 103），测试 1016 passed / 1 skipped。真实缺陷修复：① `_get_config_path` 的 `home / ""` 把 config.yaml 写到家目录根 → `home / ".flutter_scaffold"`；② wizards/create.py `_prompt_with_navigation` 类内重复定义（后遮前，35 语句死代码）→ 删前份；③ creators `_apply_uac_level` 的 `has_active_block` 不可达 → 删除冗余；④ Python 3.8 import 回退加 pragma。
101. **NEVER-050 落地（2026-12-18 CI）**：`patch("ctypes.windll.kernel32.X", create=True)` 在 Linux patch 解析阶段炸（create 只豁免最后一个属性）→ 修正为 `patch("ctypes.windll", create=True)` + `patch("os.name", "nt")`；Windows 本地全量 1016 passed 原理性无法预警，跨平台 mock 模式只能靠 NEVER-050 约定前置拦截。

## 下一步计划

- `gen_api_docs.py` 自动化钩子（pre-commit/PR check）✅ 已完成（见第 68 条）
- 版本号单一化：`version.txt` 独立文件 + `pyproject.toml dynamic`（ADR-021 重评估条件 3）✅ 已完成（见第 69 条）
- **核心模块单测覆盖率提升（详见 02-BACKLOG-REVIEW.md 第 112-130 行）：**
  - 高优先：pubget_parser.py (68%→80%+)
  - 中优先：patchers/project.py (13%→60%+)、wizards/create.py (17%→60%+)、wizards/patch.py (16%→60%+)
  - 低优先：utils/validation.py (40%)、utils/console.py (64%)、core/constants.py (59%)、core/template_engine.py (68%)、core/exceptions.py (67%)、cli/typer_cli.py (25%)、commands/patch.py (16%)、commands/verify.py (17%)、commands/doctor_elevated.py (0%)
  - ✅ 已完成：utils/subprocess.py 94%、utils/filesystem.py 91%、utils/flutter_version.py 89%、cli/parser.py 94%、utils/icons.py 97%、utils/prompts.py 100%
- ✅ 已完成：utils/subprocess.py 94%、utils/filesystem.py 91%、utils/flutter_version.py 89%、cli/parser.py 94%、utils/icons.py 97%、utils/prompts.py 100%、cli/dispatcher.py 100%、commands/base.py 100%、core/constants.py 100%、creators/project.py 100%、wizards/create.py 100%、patchers/project.py 100%
- 剩余缺口（103 行）：commands/doctor.py 95%、wizards/patch.py 87%、commands/patch.py 87%、utils/flutter_version.py 91%、commands/doctor_elevated.py 87%、utils/network.py 97%、utils/filesystem.py 91%、cli/parser.py 94%、core/config.py 94%、utils/subprocess.py 94%、commands/verify.py 97%、utils/validation.py 93%、cli/typer_cli.py 98%、templates/manager.py 96%、utils/console.py 99%、utils/icons.py 98%
- 运行 `python scripts/gen_api_docs.py` 同步 API 索引
- 用户手动 `git add/commit/push` 归档提交

---

<sub>Generated by Flutter_Scaffold v1.3.0</sub>
