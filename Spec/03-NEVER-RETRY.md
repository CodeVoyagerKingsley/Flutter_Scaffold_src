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

---

<sub>Generated by Flutter_Scaffold v1.0.0</sub>