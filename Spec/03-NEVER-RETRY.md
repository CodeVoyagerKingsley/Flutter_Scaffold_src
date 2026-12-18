# Flutter_Scaffold 反模式黑名单 (NEVER-RETRY)

> 记录在开发与维护 Flutter_Scaffold 工具时必须避免的反模式。分级：P0（致命，绝对禁止）、P1（严重，尽量避免）、P2（一般，提醒注意）、P3（轻微，优化项）。

---

## P0 - 致命，绝对禁止

### NEVER-001: 不要在根目录维护单文件整合版 `Flutter_Scaffold.py`

**现象**：在项目根目录维护一个几千行的 `Flutter_Scaffold.py`，包含所有功能。
**后果**：难以测试、难以模块化、`pyproject.toml` 入口点与之脱节。
**正确做法**：所有代码位于 `src/flutter_scaffold/`，按职责拆分模块。

### NEVER-002: 不要在 Windows 上依赖系统 PATH 查找 `flutter` 命令

**现象**：`subprocess.run(["flutter", ...])` 不设置 `env["PATH"]`，期望系统 PATH 包含 Flutter SDK。
**后果**：用户机器若未将 Flutter SDK 加入系统 PATH，子进程报 `FileNotFoundError` 或 "flutter 不在 PATH"。
**正确做法**：通过 `_find_flutter()` 定位 `flutter.bat` 全路径，并将 bin 目录注入 `env["PATH"]`。

### NEVER-003: 不要用 Rich `console.print()` 直接输出 ANSI 转义序列

**现象**：`console.print("\033[16;1H\033[J", end="")`。
**后果**：Rich 将 `\033[16;1H\033[J` 当作普通文本，屏幕出现 `[16;1H[J` 乱码尾巴。
**正确做法**：使用 `sys.stdout.write("\033[12;1H\033[J")` 绕过 Rich，直接写终端。

### NEVER-004: 不要在交互向导的每个步骤重复打印 Banner

**现象**：`while` 循环内每次 `console.clear()` + `print_banner()`。
**后果**：大 ASCII 艺术字反复刷屏，用户视线无法聚焦，屏幕快速滚动。
**正确做法**：进入向导时打印一次 Banner，步骤间仅在 Banner 下方原地刷新标题。

---

## P1 - 严重，尽量避免

### NEVER-005: 不要在 `ProjectConfig` 中使用与向导收集键名不一致的字段

**现象**：向导收集 `org`，但 `ProjectConfig` 期望 `organization`，直接 `**self._collected` 会抛 `TypeError`。
**后果**：交互模式创建项目在最后一步崩溃。
**正确做法**：向导返回前做显式映射：`config_data["organization"] = config_data.pop("org")`。

### NEVER-006: 不要在 `utils/icons.py` 或其他模块中使用未导入的标准库

**现象**：使用 `json.dumps()` 但文件头部未 `import json`。
**后果**：`NameError: name 'json' is not defined`，图标生成功能不可用。
**正确做法**：文件顶部补全所有标准库导入。

### NEVER-007: 不要在子进程调用中省略 `encoding` 参数

**现象**：`subprocess.run([...], capture_output=True, text=True)` 不指定 `encoding='utf-8'`。
**后果**：Windows GBK 控制台下，Flutter 输出包含 UTF-8 字符时抛 `UnicodeDecodeError`。
**正确做法**：统一 `encoding='utf-8', errors='ignore'`。

---

## P2 - 一般，提醒注意

### NEVER-008: 不要在 README 中保留指向旧单文件入口的命令

**现象**：README 安装部分仍写 `python src/Flutter_Scaffold.py`。
**后果**：用户按文档操作会找不到文件或运行旧版代码。
**正确做法**：README 应推荐 `flutter_scaffold` 命令或 `python -m flutter_scaffold`。

### NEVER-009: 不要在模板 `pubspec_deps.yaml` 中使用与 Dart SDK 不兼容的依赖版本

**现象**：`ffigen: ^16.0.0` 导致 `flutter pub get` 版本解析失败。
**后果**：非交互模式在依赖安装阶段中断。
**正确做法**：发布前在真实 Flutter 环境中跑一次 `flutter pub get` 验证。

---

## P3 - 轻微，优化项

### NEVER-010: 不要在 `log/` 中修改已写入的条目

**现象**：回改历史日志。
**后果**：丢失变更溯源信息。
**正确做法**：`log/` 仅追加，不回改。

### NEVER-011: 不要在 `plans/` 中留空计划文件

**现象**：创建 `plans/xxx.md` 但长期不填写内容。
**后果**：索引中出现大量空壳计划，造成干扰。
**正确做法**：有明确内容时再新建计划文件。

---

### NEVER-012: 不要在 Windows 上使用 Unicode 字符（✓、✗、⚠、• 等）作为状态显示

**现象**：在 Windows GBK 控制台下，Rich 库输出的 Unicode 字符（✓、✗、⚠、• 等）无法编码，抛出 `UnicodeEncodeError: 'gbk' codec can't encode character` 崩溃。
**后果**：程序在 Windows 中文环境下直接崩溃，无法使用。
**正确做法**：
- 所有状态符号使用 ASCII 安全字符：`✓`→`[+]`、`✗`→`[-]`、`⚠`→`[!]`、`•`→`[i]`
- 所有 Table 强制使用 `box=BOX_ASCII` 强制 ASCII 盒绘字符
- Windows 控制台配置 `legacy_windows=True, safe_box=True` 强制 ASCII 盒绘字符
- 控制台输出包装 GBK-safe writer，自动替换不可编码字符

---

## P0 - 致命，绝对禁止（续）

### NEVER-013: 不要在 `main.py` 异常处理块中重复导入已在模块顶部导入的变量

**现象**：`main.py` 的 `except Exception` 块内有 `from flutter_scaffold.utils.console import console`，导致 Python 将 `console` 标记为 `main()` 函数的局部变量。当 `KeyboardInterrupt` 在 `except KeyboardInterrupt` 分支被捕获时，`console` 还未赋值（另一分支的赋值语句未执行），抛出 `UnboundLocalError: cannot access local variable 'console' where it is not associated with a value`。

**后果**：用户按 Ctrl+C 取消操作时，程序不打印"已取消"而抛出异常堆栈，体验极差。

**正确做法**：
- 模块顶部已 `from flutter_scaffold.utils.console import console`，异常处理分支直接使用该变量
- **严禁**在函数内部任何分支重复导入已在模块顶部导入的变量

---

### NEVER-014: 不要在 `_show_full_help()` 等大量输出函数中省略 `sys.stdout.flush()` / `sys.stderr.flush()`

**现象**：`_show_full_help()` 输出大量 Rich Panel/Table 文本，无任何 `flush()` 调用。

**后果**：Windows 控制台行缓冲/块缓冲导致输出延迟、乱序、甚至完全不显示（用户看到空白或闪退）。

**正确做法**：
- 函数入口强制 `sys.stdout.flush(); sys.stderr.flush()`
- 每次 `console.print()` 后紧跟 `sys.stdout.flush(); sys.stderr.flush()`
- 输出前添加视觉分隔线（如 `"\n" + "=" * 80`）作为边界

---

### NEVER-015: 不要在 `argparse` 解析器创建后才决定帮助文本语言

**现象**：`parser.add_argument("--deep-scan", help="深度扫描...")` 在模块导入时就生成静态帮助文本，无法随运行时语言切换。

**后果**：用户切换界面语言后，`flutter_scaffold --help` 仍显示原语言文本。

**正确做法**：
- 当前方案：接受 `argparse` 静态生成的限制，文档说明仅交互菜单支持语言切换
- 进阶方案（未实施）：自定义 `HelpFormatter` 或延迟构建解析器（如 `build_parser()` 接受 `lang` 参数），但需权衡复杂度

---

## P1 - 严重，尽量避免（续）

### NEVER-016: 不要在 Doctor 等核心命令中硬编码 100+ 字符串，不接入语言系统

**现象**：`doctor.py` 包含 100+ 硬编码字符串（面板标题、菜单项、表格标题/列、状态文案、调试信息、帮助文案、工具名称），无法随语言切换。

**后果**：用户切换界面语言后，Doctor 命令输出仍为原语言，体验割裂。

**正确做法**：
- 全部迁移到 `constants.py` 语言包，使用 `L['key']` 访问
- 工具名称提取为 `doctor_tool_flutter/dart/git/pillow/cmake/ninja/vs_build/adb/xcode` 等键
- 表格列/标题、状态文案、调试信息、帮助文案全覆盖
- `print_success/error` 前缀使用语言系统键

---

### NEVER-017: 不要在交互菜单/子菜单中缺少 `KeyboardInterrupt` 处理

**现象**：Doctor 扫描模式、`inquirer.select()`、`Prompt.ask()` 缺少 `KeyboardInterrupt` 处理。

**后果**：用户按 Ctrl+C 时抛出异常堆栈崩溃，而非友好退出/返回。

**正确做法**：
- 所有 `inquirer.select()` / `Prompt.ask()` 调用包 `try/except KeyboardInterrupt`
- 捕获后打印 `L['cancelled']` 并 `break`/`continue`/`return`
- 统一使用语言系统的 `L['cancelled']` 文案

---

### NEVER-018: 不要在 `main.py` 异常处理分支重复导入模块顶部已导入的变量

**现象**：`except Exception` 块内 `from flutter_scaffold.utils.console import console` 导致 `console` 成为局部变量，`except KeyboardInterrupt` 分支访问未赋值的局部变量。

**后果**：用户按 Ctrl+C 时抛 `UnboundLocalError` 而非打印"已取消"。

**正确做法**：
- 模块顶部统一导入，函数内分支直接使用
- **严禁**在异常处理分支内重复导入

---

### NEVER-019: 不要在 `_show_full_help()` 等大量输出函数中省略视觉分隔线

**现象**：`_show_full_help()` 直接输出 Panel/Table，无视觉分隔。

**后果**：输出内容与前文粘连，用户难以区分边界，Windows 控制台缓冲导致看似"无输出"。

**正确做法**：
- 输出前添加 `"\n" + "=" * 80` 作为视觉锚点
- 函数入口强制双重 flush

---

## P2 - 一般，提醒注意（续）

### NEVER-020: 不要在语言切换时遗漏 `argparse --help` 的静态生成限制

**现象**：用户切换界面语言后，`flutter_scaffold --help` 仍显示原语言。

**后果**：CLI 帮助与交互菜单语言不一致。

**正确做法**：
- 文档明确：`argparse` 帮助文本在解析器创建时静态生成，仅交互菜单支持动态切换
- 进阶方案（待定）：自定义 `HelpFormatter` 或延迟构建解析器

---

### NEVER-021: 不要在语言包中遗漏前缀键（error_prefix/success_prefix/warning_prefix/info_prefix）

**现象**：`print_success/error/warning/info` 硬编码前缀，无法随语言切换。

**后果**：成功/错误/警告/信息提示的前缀语言不跟随界面切换。

**正确做法**：
- 语言包中添加 `error_prefix`/`success_prefix`/`warning_prefix`/`info_prefix`
- `print_*` 函数使用 `L.get('xxx_prefix', '默认值')` 优雅降级

---

### NEVER-022: 不要在测试中硬编码 linter 路径为旧位置

**现象**：测试代码中 `from plan_lint_v2 import ...` 或 `sys.path.insert(..., "Spec/plans/checkfiles")` 硬编码旧 linter 路径。
**后果**：linter 移动到 `scripts/` 后测试导入失败。
**正确做法**：测试中动态计算路径 `Path(__file__).parent.parent / "scripts"` 或配置 `sys.path.insert(0, str(ROOT / "scripts"))`。

---

### NEVER-023: 不要在 `local_ci.py` 的 `stage_lint()` 中硬编码 linter 路径

**现象**：`CHECK = ROOT / "Spec" / "plans" / "checkfiles" / "plan_lint_v2.py"` 硬编码旧路径。
**后果**：linter 移动后 `stage_lint()` 找不到文件，报 `Errno 2`。
**正确做法**：`CHECK = ROOT / "scripts" / "plan_lint_v2.py"`，与 `plan_lint_v2.py` 实际位置对齐。

---

### NEVER-024: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 pytest 参数为 `-q --tb=short`

**现象**：`stage_test()` 硬编码 `["-q", "--tb=short"]`，忽略 `pyproject.toml` 中的 `addopts = "-v --strict-markers --strict-config"`。
**后果**：CI 与本地运行输出不一致，`--tb=short` 可能掩盖关键堆栈。
**正确做法**：直接调用 `python -m pytest tests/`，让 `pyproject.toml` 的 `addopts` 生效；或显式传入 `addopts` 中的参数。

---

### NEVER-025: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 `python -m pytest` 而不带 `-m "not slow"`

**现象**：`stage_test()` 调用 `python -m pytest tests/ -q --tb=short`，未过滤慢速测试。
**后果**：CI 跑满 60 秒超时，slow 标记测试（如 smoke test）拖慢流水线。
**正确做法**：`stage_test()` 追加 `-m "not slow"`，或在 CI 配置中显式传入 `-m "not slow"`。

---

### NEVER-026: 不要在 `.workflow/ci.yml` 中使用 `pip install -r requirements.txt` 当项目无此文件

**现象**：Gitee Go CI 配置写死 `pip install -r requirements.txt`。
**后果**：项目无 `requirements.txt`，CI 报错退出。
**正确做法**：检查仓库依赖管理方式。本项目依赖在 `pyproject.toml`，应用 `pip install -e ".[dev]"`。

---

### NEVER-027: 不要在 `pyproject.toml` 中配置 `addopts` 与 CI 命令行参数冲突

**现象**：`pyproject.toml` 有 `addopts = "-v --strict-markers --strict-config"`，CI 命令再加 `-q --tb=short`，导致 `-q` 覆盖 `-v`，输出变少。
**后果**：CI 日志缺少关键堆栈，排查困难。
**正确做法**：CI 直接运行 `pytest tests/ -m "not slow"`，让 `addopts` 生效；或显式覆盖为 `-v --tb=short`。

---

### NEVER-028: 不要在测试中硬编码 linter 旧路径 `Spec/plans/checkfiles/plan_lint_v2.py`

**现象**：`test_local_ci.py` 中 `CHECKFILES_DIR = PLANS_DIR / "checkfiles"`。
**后果**：linter 移动到 `scripts/` 后测试找不到文件。
**正确做法**：`CHECKFILES_DIR = ROOT / "scripts"`。

---

### NEVER-029: 不要在 `test_local_ci.py` 的 `test_lint_stage_exits_1_on_lint_failure` 中用 `shutil.copytree(CHECKFILES_DIR, ...)` 复制整个 checkfiles 目录

**现象**：测试复制 `Spec/plans/checkfiles` 但该目录已删除。
**后果**：`FileNotFoundError` 导致测试报错而非预期的 exit 1。
**正确做法**：仅复制单文件 `shutil.copy2(ROOT / "scripts" / "plan_lint_v2.py", fake_checkfiles / "plan_lint_v2.py")`。

---

### NEVER-030: 不要在 `local_ci.py` 的 `stage_test()` 中硬编码 `-q --tb=short` 而忽略 `pyproject.toml` 的 `addopts`

**现象**：`stage_test()` 使用 `["-q", "--tb=short"]`，覆盖了 `pyproject.toml` 的 `addopts = "-v --strict-markers --strict-config"`。
**后果**：CI 输出缺少 `-v` 详细信息，`--tb=short` 可能掩盖关键堆栈。
**正确做法**：`stage_test()` 直接调用 `python -m pytest tests/`，让 `pyproject.toml` 的 `addopts` 生效；或显式传入 `addopts` 中的参数。

---

### NEVER-031: 不要在 CI 配置中写死 `pip install -r requirements.txt` 当项目无此文件

**现象**：`.workflow/ci.yml` 写死 `pip install -r requirements.txt`。
**后果**：项目无 `requirements.txt`，CI 报错退出。
**正确做法**：检查仓库依赖管理方式。本项目依赖在 `pyproject.toml`，应用 `pip install -e ".[dev]"`。

---

### NEVER-032: 不要在 CI 中把 `-m "not slow"` 写成 `-m "not slow" -v` 导致 marker 过滤失效

**现象**：CI 命令 `python -m pytest tests/ -m "not slow" -v`，pytest 会把 `-v` 当作 marker 表达式的一部分。
**后果**：marker 过滤失效，slow 测试未被排除。
**正确做法**：`python -m pytest tests/ -m "not slow" -v` 应写为 `python -m pytest tests/ -m "not slow" -v`（pytest 9.x 支持），或显式分离：`python -m pytest tests/ -m "not slow" --verbose`。

---

### NEVER-033: 不要在测试中全局 patch `os.environ.get`

**现象**：测试用 `patch("os.environ.get", return_value=...)` 一次性覆盖所有环境变量读取。
**后果**：mutmut 生成的 trampoline 需要读取 `MUTMUT_DEPENDENCY_DEPTH` 等环境变量，全局 patch 会让统计收集为空，变异测试报 "could not find any test case for any mutant"。
**正确做法**：只 patch 具体 key，例如 `patch.dict(os.environ, {"PATH": "", "ANDROID_HOME": "/sdk"})`；不要替换 `os.environ.get` 本身。

---

### NEVER-034: 不要在脚本/CI 中使用与仓库实际大小写不一致的路径

**现象**：仓库实际路径是 `Spec/docs/api_index.json`，脚本却写 `spec/docs/api_index.json`。
**后果**：Windows 大小写不敏感时"看起来正常"，Linux CI 上 `git diff --exit-code spec/docs/...` 匹配不到文件而静默通过，或写入另一个目录。
**正确做法**：以 `git ls-files` 的实际路径为准；`gen_api_docs.py`、`ci_guards.py`、pre-commit 与 Spec 文档统一使用 `Spec/docs`。

---

### NEVER-035: 不要为了通过 lint 静默收窄 ruff `select`

**现象**：CI lint 报大量历史告警时，把 `select` 从完整规则族收窄到只剩语法类规则。
**后果**：lint 门禁形同虚设，历史问题被掩盖，后续新增代码也失去约束。
**正确做法**：保留完整 `select`；确需豁免时逐条写入 ADR（如 ADR-022），给出理由与清理计划，不得静默降级。

---

### NEVER-036: 不要假设 `Path.expanduser` 与 `os.path.expanduser` 语义一致

**现象**：将 `os.path.expanduser(r"~\flutter\bin\flutter.bat")` 改写为 `Path(...).expanduser()`，本地 Windows 全绿后合入。
**后果**：POSIX 上反斜杠不是分隔符，`~\flutter...` 被当作 `~用户名` 形式查询 pwd 失败；`os.path.expanduser` 失败时返回原样，`Path.expanduser` 则抛 `RuntimeError`，Linux CI 测试崩溃。
**正确做法**：跨平台路径处理改动必须双平台验证；涉及 `~` 展开的场景保留 `os.path.expanduser`（或对失败分支做显式处理），并以 ADR/NEVER 记录 mock 契约。

---

### NEVER-037: 不要提交未通过 pre-commit `--all-files` 预检的改动

**现象**：改动文件仍带存量告警或 api_index 与源码不同步时直接 `git commit`，pre-commit 钩子修改文件后中止提交，反复出现提交失败。
**后果**：commit 静默失败，push 显示 Everything up-to-date，排查成本高。
**正确做法**：提交前先在本地执行全量钩子预检（含 ruff/ruff-format/gen-api-docs 与修复型钩子）；部分提交必须保证改动文件 100% 清洁且 `api_index.json` 与源码同批提交；钩子修改文件后重新暂存再提交。

---

### NEVER-038: 不要在测试中全局 mock `os.path.join`

**现象**：测试用 `patch("os.path.join", return_value=...)` 控制路径拼接结果。
**后果**：Python 3.13 的 `pathlib` 内部路径拼接使用 `os.path.join`，全局 mock 会劫持 `Path / str` 运算——被测代码不受影响的角落（如语言包加载 `_LOCALES_DIR / f"{lang}.yaml"`）被静默劫持，产生依赖 mock 值的假路径。
**正确做法**：对 `os.path.exists` 用基于参数的谓词 side_effect（`lambda p: "custom" in p`），对拼接结果的确切断言改为对返回候选的宽松断言；确需拼接控制时缩小 patch 范围。

---

### NEVER-039: 不要用环境变量判断"是否处于变异测试环境"

**现象**：mutmut 兼容性 skip 用 `os.environ.get("MUTMUT_DEPENDENCY_DEPTH")` 判断。
**后果**：该变量只在统计收集阶段设置；mutmut 的测试列表收集与 clean tests 阶段不设置，skip 失效，收集期崩溃复发。
**正确做法**：检测被 introspect 的源码内容本身（如 trampoline 标记 `_mutmut`），对所有 mutmut 阶段一律生效；此类判断写入测试文件注释与 ADR。

---

### NEVER-040: 交互向导测试的 mock 必须有安全默认值，新测试文件必须逐类验证

**现象**：向导/降级循环（`while True` + `inquirer.select`）的测试中，未配置 select mock（MagicMock 永不等于 "back"）导致无限循环；或步骤 mock 用恒定 `return_value` 导致步骤间无限乒乓。进程 CPU 100%、内存膨胀至 10 GB，几乎拖垮开发机。
**后果**：开发机卡死、丢失未保存工作；失控进程难以及时发现。
**正确做法**：
1. 交互 mock fixture 必须设安全默认值：未配置的 `select` 返回 "back"（终止循环）、未配置的 `checkbox` 返回 `["back"]`；
2. 长流程步骤 mock 用 `side_effect` 队列，禁止恒定 `return_value`（防无限乒乓）；
3. 新测试文件必须**逐测试类**前台验证（单次 ≤90s），确认无挂起、无内存增长后再整文件运行；
4. 每次跑测试前后检查残留 python 进程，CPU 持续增长立即 `taskkill /PID x /T /F`；
5. 永不并行运行多个 pytest。

---

## P0 - 致命，绝对禁止（续）

### NEVER-041: 严禁使用 `--no-verify`、`--skip-tests`、`-n` 等任何绕过 pre-commit / CI 守门的参数

**现象**：提交或推送时使用 `git commit --no-verify`、`ci_guards.py --skip-tests`、`pytest --skip-tests` 等参数绕过 pre-commit hooks 或全量测试。

**后果**：
- 失去本地守门拦截回归的能力
- 预存测试失败被掩盖，真实回归无法被发现
- 污染 CI 判断，导致错误代码进入主分支
- 破坏团队对 CI/CD 体系的信任

**正确做法**：
- 全量测试失败必须**修复根因**（修源码、修测试、改 mock 策略），不得以任何形式绕过
- 若预存失败阻塞开发，需先建立修复计划（如 `Spec/plans/05-PREEXISTING-TEST-FAILURES.md`），按阶段逐个击破
- 紧急情况需绕过时，**必须**在提交信息中注明 `BYPASS: <理由>`，并在 24 小时内补修复 PR，经 Review 通过后合并

**根因**：2026-12-10 发现 69 个预存失败（`rich.console` mock `StopIteration`）导致 `ci_guards.py` 全挂，曾多次用 `--no-verify` 强推，造成守门失效。

---

### NEVER-042: pre-commit 状态行解析禁止用空白 rsplit，必须 endswith

**现象**：解析 pre-commit 输出 `hook-name............Passed` 时用 `line.rsplit(maxsplit=1)` 取状态词。

**后果**：点线与 `Passed` 之间**没有空格**，rsplit 把 `name.....Passed` 当作一个 token，status 永远匹配不上 → hooks 计数恒为 0/0/0，汇总「0 hooks passed」且毫无报错，静默失效。

**正确做法**：
- 用 `line.endswith(("Passed", "Failed", "Skipped"))` 匹配行尾状态词，再剥掉尾部点线取钩子名
- 写解析器前先 `repr()` 看真实输出的字节，不要凭记忆猜格式
- 解析结果为空时必须有告警或 debug dump，静默空结果等于失效

**根因**：2026-12-13 `run_hooks.py` 上线即静默失效，连续 3 轮汇总显示 0 hooks 才定位。

---

### NEVER-043: pluggy 钩子实现参数名必须与 hookspec 完全一致，禁止用下划线前缀修 lint

**现象**：`pytest_terminal_summary(terminalreporter, exitstatus, config)` 触发 ruff ARG001（未使用参数），改参数名为 `_exitstatus`/`_config` 消警。

**后果**：pluggy 校验 hookimpl 参数名与 hookspec 逐字匹配，改名即 `PluginValidationError`，pytest 在 conftest 加载阶段直接崩溃，且**只在嵌套调用（钩子内跑 pytest）时暴露**，直跑 pytest 因旧结果文件残留而误判通过。

**正确做法**：
- pytest/pluggy 钩子回调保留官方签名，lint 豁免用行尾 `# noqa: ARG001` 并注明原因
- 同类钩子：`pytest_sessionfinish`、`pytest_terminal_summary`、conftest 全部 hookimpl

**根因**：2026-12-13 为修 ARG001 改名，导致钩子内 ci_guards 的 pytest 崩溃（duration 0.71s 假失败），排查 2 小时。

---

### NEVER-044: 版本同步/文件生成器写文件必须显式 `newline="\n"`

**现象**：`Path.write_text(content, encoding="utf-8")` 在 Windows 上省略 `newline` 参数。

**后果**：文本模式默认换行翻译 `\n` → `\r\n`，每次运行版本同步都把已归一为 LF 的文件毒回 CRLF，与 mixed-line-ending 钩子形成**无限修复循环**（钩子修 → 同步器毒 → 下轮钩子再修），pre-commit 永远无法全绿。

**正确做法**：
- 所有写文本文件的代码统一 `write_text(..., encoding="utf-8", newline="\n")`
- 与 `.gitattributes`（`* text=auto eol=lf`）及 BS-003 子进程 UTF-8 约定同属行尾/编码纪律
- 新增生成器脚本（gen_api_docs、sync_version 等）Code Review 必查此点

**根因**：2026-12-13 mixed-line-ending 连续两轮 Failed，定位为 sync_version.py 两处 `write_text` 缺 `newline` 参数。

---

### NEVER-045: pre-commit CLI 一次只接受一个 hook-id；名称（name）与 ID 是两个体系

**现象**：治愈循环复检时执行 `pre-commit run "mixed line ending" ruff ruff-format --all-files`——把输出解析到的钩子**名称**（带空格/中文后缀）当作 hook-id 传入。

**后果**：pre-commit 报 `unrecognized arguments` / `No hook with id` 后直接退出，输出中无任何状态行 → 解析结果为空 → 首轮 Failed 状态被原样保留，汇总显示假性"复检失败"，而文件实际已被兜底修复。

**正确做法**：
- `pre-commit run <hook-id>` 一次只接受一个 ID，多钩子复检必须逐个调用并合并结果
- 名称（name，可中文、带空格、带冒号后缀）与 ID（kebab-case）是两个体系，需维护名称→ID 映射表（如 `HOOK_CATALOG`），前缀匹配时注意 `ruff-format` 必须先于 `ruff` 判定
- 复检结果为空时必须有告警，静默空合并 = 治愈失效

**根因**：2026-12-13 治愈循环上线首轮即暴露，复检命令对全部失败钩子一次性传入名称列表。

---

### NEVER-046: ruff-format 的 line-ending 默认 auto 会跟随文件主导行尾，必须显式钉死

**现象**：未配置 `[tool.ruff.format] line-ending` 时，ruff-format 按"auto"策略跟随文件当前主导行尾格式化。

**后果**：CRLF 占多数的文件被 ruff-format 整文件规范化为 CRLF，与 mixed-line-ending 钩子（`--fix=lf`）形成 CRLF↔LF 无限打架——NEVER-044 修复 sync_version 后仍有 202 行整文件翻转，即此另一半根因。

**正确做法**：
- `pyproject.toml` 中 `[tool.ruff.format]` 子段显式配置 `line-ending = "lf"`（顶层 `[tool.ruff]` 下该字段报 unknown field，ruff 0.6.0 仅支持 format 子段）
- 与 NEVER-044（写入器 newline 参数）、`.gitattributes`（eol=lf）构成行尾纪律三件套

**根因**：2026-12-13 实时监控取证（2s 采样定位 12:20:36 翻转点）+ 逐钩子隔离复现，确认 ruff-format 与 mixed-line-ending 互相对抗。

**更正（2026-12-14，Process Monitor 实锤）**：CRLF 写入者的完整画像 = `scripts/mutation_test.py`——其 `test_single_mutation()` 的变异写入与 finally 恢复均用无 `newline` 参数的 `write_text`，每轮恢复把整文件写回 CRLF；`main()` 目标文件正是 constants.py。sync_version 只是写入者之一；变异脚本的长周期循环在多日间间歇性投毒，曾被误判为「IDE 写入」。修复：两处 write_text 均 `newline="\n"` + 删除重复写入块 + timeout 60→600（原值低于全量测试耗时，每个变异都会误报超时存活）。

---

### NEVER-047: 禁止在测试模块 import 期劫持 `sys.modules` 且不还原

**现象**：为规避非 Windows 平台的 `ctypes` AttributeError，在测试文件模块级执行 `sys.modules["ctypes"] = MagicMock(...)` 且永不还原。

**后果**：污染整个 pytest 会话——其后任何模块 `import ctypes` 都拿到 MagicMock。潜伏性强：依赖组合变化（如 typer 升级后急切 import rich）才引爆，rich 的 Windows 控制台探测拿到假对象导致全局 Console 行为劣化，下游 69 个测试以 StopIteration 形式连锁失败，且单文件运行无法复现（需全量会话）。

**正确做法**：
- 确需 import 期 mock：保存原模块 → 注入 mock → `try/finally` 还原（或 `del sys.modules[...]` 恢复未加载态）
- 首选 `patch.dict("sys.modules", ...)` 上下文管理器（退出自动还原），或 monkeypatch fixture
- 新增依赖前先评估其 import 链是否会被会话级 mock 污染（rich/curses/ctypes 等 Windows 探测类库高度敏感）

**根因**：2026-12-13 typer 0.9.0 → 0.17.5 升级后全量 69 失败，二分定位 test_core_constants.py 模块级 ctypes 劫持；typer 0.9 不急切 import rich 故长期潜伏未爆。

**补充案例（2026-12-18）**：`test_cli_dispatcher.py` 曾在 import 期把 `InquirerPy` 替换进 `sys.modules` 且不还原；`test_utils_prompts.py` 又直接读取该全局 mock。删除源污染后，后者 20 个用例 setup 才暴露 `AttributeError`。修复原则：测试不得读取其他测试留下的全局状态；mock 必须通过 autouse fixture patch 被测模块命名空间（如 `flutter_scaffold.utils.prompts.inquirer`）。

---

### NEVER-048: 测试会话必须将父进程 stdio reconfigure 为 UTF-8

**现象**：全量套件爆发「1 failed + 1501 errors」，每个测试在 setup/teardown 统一报 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb4`。

**后果**：一个 GBK 字节毒化 pytest 会话级捕获流，其后全部测试连环 error；且错误指向任意测试，与真实缺陷位置无关，排查成本极高。

**机制**：pytest 的 fd 级捕获只重定向文件描述符，`sys.stdout` 对象仍是 cp936 包装器；SafeConsole/rich 写中文经 GBKSafeWriter 产出 GBK 字节进捕获文件，snap() 按 UTF-8 读取即崩。

**正确做法**：
- `tests/conftest.py` 模块级对 `sys.stdout/stderr/__stdout__/__stderr__` 执行 `reconfigure(encoding="utf-8")`
- 配套：子进程环境 `PYTHONUTF8=1` + `PYTHONIOENCODING=utf-8`（conftest 设置）；入口脚本自带 UTF-8 块（BS-003）
- 编码统一纪律三件套的第四件：写入器（NEVER-044）、子进程（BS-003）、测试捕获方（NEVER-045 系列）、父会话（本条）全覆盖

**根因**：2026-12-14 一次 GBK 写入毒化会话捕获流后，1501 个测试连环 error；此前多日「幽灵 CRLF/乱码」间歇现象的同源问题。

---

### NEVER-049: 新增带 shebang 的脚本必须同步 git 可执行位（Windows 上本地查不出来）

**现象**：Windows 上新增 `scripts/*.py`（带 `#!/usr/bin/env python3`），git mode 为 100644；本地 ruff 全绿（Windows 的 os.access(X_OK) 恒为 True），推到 Linux CI 后 ruff EXE001 才炸。反向：conftest 等无 shebang 文件被置为 100755 → EXE002。

**后果**：每次 CI 往返才发现，修复-推送-再炸循环消耗极大。

**正确做法**：
- 新增带 shebang 的脚本立即 `git update-index --chmod=+x <path>`；无 shebang 文件勿带可执行位
- 守卫测试 `tests/test_exec_bit.py` 已落地：直接查 git 索引模式与 shebang 一致性（跨平台有效），commit 阶段即拦截
- 历史：#75 曾修过同类问题（plan_lint_v2.py），属复发类缺陷，故立此条

**根因**：2026-12-14 fix_crlf.py / run_hooks.py / sync_version_hook.py 三个新脚本 644 推送，Linux CI EXE001 ×3 + conftest EXE002 ×1。

---

### NEVER-050: mock Windows 专属嵌套属性必须 patch 到第一层缺失属性（create=True 只豁免最后一个名字）

**现象**：为覆盖 `_detect_system_language` 的 ctypes 异常分支，写 `patch("ctypes.windll.kernel32.GetUserDefaultUILanguage", side_effect=OSError, create=True)`。Windows 本地全绿，Linux CI 在 patch **解析阶段**即炸：`AttributeError: module 'ctypes' has no attribute 'windll'`。

**后果**：失败发生在 `mock.getter()` 解析目标时，测试体根本没执行——本地（Windows 有 `windll`）永远无法复现，只有 Linux CI 才暴露；与 12-16 VT 修复同族，但是**变种**：`create=True` 只对 dotted 路径的**最后一个**属性生效，中间属性（`windll`）缺失时照样 AttributeError。

**正确做法**：
- patch 目标截断到**第一层平台缺失属性**：`patch("ctypes.windll", create=True)`，嵌套调用（`kernel32.X`）用返回的 MagicMock 配置
- 需要进入 Windows 分支的测试，同时 `patch("os.name", "nt")`，保证 Linux 上也真正执行被测分支而非绕过
- 检查清单：任何 mock 目标里同时出现平台专属属性链（windll/user32/GetConsoleCP 等）时，目标必须 ≤ 第一个平台专属属性
- 退出由 context manager 还原/删除补建属性，不产生 NEVER-047 式会话污染

**根因**：2026-12-18 CI（Linux）test_core_constants 新增用例炸在 patch 解析；Windows 全量 1016 passed 无法预警——平台属性存在性差异只能在 Linux 暴露，故必须靠本条模式约定而非"本地多跑几遍"。

<sub>Generated by Flutter_Scaffold v1.3.0</sub>
