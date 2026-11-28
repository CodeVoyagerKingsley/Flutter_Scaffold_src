# ADR 草稿：Python 生态选型（待确认后并入 02-DECISIONS.md）

> 状态：**草稿** —— 待确认后并入 `Spec/02-DECISIONS.md`，不可直接修改权威源  
> 来源：评审报告 §8.1、§8.4、§8.2、§8.3  
> 确认后：删除此文件，将 ADR-017 到 ADR-020 追加至 `Spec/02-DECISIONS.md`

---

## ADR-017: CLI 框架选型 Python + Typer（替代 argparse）

**状态**：🟡 PROPOSED  
**日期**：2026-11-27  
**决策者**：待定

### 背景
当前使用 argparse 手动构建 CLI，存在：
- 子命令分发逻辑手写、易出错
- 无自动生成帮助文本的类型安全保障
- 缺乏现代 CLI 框架的 CliRunner 测试支持

### 备选对比

| 维度 | argparse (现状) | Typer | Click | Fire |
|------|----------------|-------|-------|------|
| 类型安全 | 无 | ✅ Pydantic 集成 | 部分 | 无 |
| 自动帮助 | 基础 | ✅ 丰富 | ✅ 丰富 | 基础 |
| 测试支持 | 手写 | ✅ CliRunner | ✅ CliRunner | 手写 |
| 学习曲线 | 低 | 低 | 中 | 低 |
| 生态成熟度 | 标准库 | 高 (FastAPI 同源) | 高 | 低 |

### 决策
**采用 Typer** 作为 CLI 框架

### 理由
1. 基于 Pydantic 的类型安全，减少运行时参数错误
2. 自动生成 `--help`、shell 补全
3. 内置 `typer.testing.CliRunner` 便于单测
- 与 Pydantic/FastAPI 生态一致，团队认知负担低
- 可平滑迁移：argparse → Typer 增量重构

### 后果
- 新增依赖 `typer>=0.9.0`
- 现有 `dispatcher.py`、`parser.py` 需重构
- CLI 入口参数解析逻辑重写

### 重新评估条件
- Typer 出现重大破坏性变更不兼容 Python 版本
- 出现更适合的 CLI 框架（如 CLI11 C++ 绑定、Rust CLI 框架 Python 绑定）
- 团队不再维护 Python CLI，技术栈整体迁移
- argparse 官方新增动态帮助/子命令分发能力，可替代 Typer 迁移

---

## ADR-018: Python CLI 选型理由（对比 Dart/C++）

**状态**：🟡 PROPOSED  
**日期**：2026-11-27  
**决策者**：待定

### 背景
评审报告 §8.1 对比 Python/Dart/C++ 三种方案

### 备选对比

| 维度 | Python (现状) | Dart | C++ |
|------|--------------|------|-----|
| 开发效率 | 高 | 中 | 低 |
| 生态成熟度 | 极高 | 中 | 低 |
| 分发便利性 | 需 Python 环境 | 单二进制 | 单二进制 |
| 跨平台 | 优 | 优 | 需交叉编译 |
| 团队熟悉度 | 高 | 低 | 低 |
| Flutter 生态融合 | 需 subprocess | 原生 | 需 FFI |

### 决策
**继续使用 Python** 作为脚手架主实现语言

### 理由
1. 开发效率最高，团队熟悉度最高
2. 富文本/表格/交互库最完善
3. 已知的分发侧妥协，详见 §8.2 / R-001
4. 接受分发侧代价：用户需 Python 环境
5. 通过 `subprocess` 调用 `flutter.bat` 复用 Flutter 工具链

### 后果
- 继续维护 `subprocess` 调用 `flutter.bat` 的路径查找、PATH 注入、编码处理
- 需维护 NEVER-RETRY 002/007/012/014/019 等衍生条目

### 重新评估条件
- Dart CLI 生态成熟度显著提升（如出现成熟的 Dart CLI 框架、Rich 等价库）
- Python 维护成本显著上升（如关键依赖停止维护、安全漏洞频发）
- 团队技术栈整体迁移至 Dart/Go/Rust
- Flutter 官方提供官方脚手架工具覆盖本工具核心功能

---

## ADR-019: 语言系统设计（中英双语、持久化、运行时切换）

**状态**：🟡 PROPOSED  
**日期**：2026-11-27  
**决策者**：待定

### 背景
工具早期仅基于系统环境自动检测语言（Windows 用 `GetUserDefaultUILanguage()`，Unix 用 `$LANG`），无显式切换选项。

### 决策
1. **配置持久化**：`~/.flutter_scaffold/config.yaml` 存储 `language: zh|en`
2. **运行时切换 API**：`save_language()` / `get_current_lang()` / `L` 代理类动态获取当前语言包
3. **100+ 语言键扩展**：覆盖 Doctor、工具名称、前缀、调试信息、语言菜单
4. **前缀本地化**：`print_success/error/warning/info` 使用 `L['success_prefix']` 等
5. **交互菜单语言项**：主菜单第 6 项「语言 / Language」→ 单选子菜单（中文/English/返回）→ 即时生效 + 0.8s 提示 + 持久化
6. **双路径支持**：InquirerPy 路径 + Simple Menu 回退路径

### 理由
- 持久化配置让用户偏好跨会话保留
- `L` 代理类保证 `L[key]` 总是返回当前语言文案，无需修改调用点
- 子菜单模式符合现有交互模式，键盘上下键可达
- 双路径保证 Git Bash 等终端也能使用语言切换

### 后果
- `argparse --help` 仍受限于静态生成（需重写 HelpFormatter 或延迟构建解析器）
- `constants.py` 语言键总数突破 100+

### 重新评估条件
- 出现更成熟的 i18n 方案（如 gettext/Flutter l10n 集成）
- 用户需求变更（如增加更多语言、RTL 支持）
- 出现更好的配置管理库替代 YAML
- 语言键数量爆发（>500）需迁移至专业 i18n 框架

---

## ADR-020: 系统级工具链依赖风险接受与缓解

**状态**：🟡 PROPOSED  
**日期**：2026-11-27  
**决策者**：待定

### 背景
评审报告 §8.2 指出：subprocess 调用 `flutter.bat` 引入 PATH/编码/缓冲三类平台差异

### 决策
接受风险，实施分层缓解：

1. **编码层**：`console.py` 新增 `GBKSafeWriter` 包装器，捕获 `UnicodeEncodeError` 并自动替换不可编码字符为 `?`
2. **路径查找层**：`_find_flutter()` 优先 `shutil.which`，Windows 用 `where`、Unix 用 `which`
3. **缓冲层**：`subprocess.run` 统一 `encoding='utf-8', errors='ignore'`
4. **路径注入**：`flutter.bat` 所在目录注入 `env["PATH"]`
5. **工具路径查找跨平台化**：`_find_tool_path()` 优先 `shutil.which`，Windows 用 `where`、Unix 用 `which`
5. **Ninja 检测增强**：从 MSBuild 同目录/父目录递归搜索 `ninja.exe`

### 理由
- GBK 编码是 Windows 中文环境默认控制台编码，无法避免
- `errors='ignore'` 或替换策略比崩溃更用户友好
- ASCII 字符在任何编码下都安全
- ASCII 盒绘字符在任何编码/终端下都能正确显示
- 版本优先策略比依赖 returncode 更稳健
- 跨平台工具路径查找提高可移植性

### 后果
- Windows GBK 环境下不再因 Unicode 字符崩溃
- 所有表格在 Windows/Unix 下显示一致
- 深度扫描（`--deep-scan`）能正确识别系统级工具

### 重新评估条件
- Windows 控制台默认编码改为 UTF-8（Windows 11 已支持 Beta UTF-8 模式）
- Microsoft 官方提供原生 UTF-8 控制台 API 且普及
- Flutter 官方提供 Python 原生 SDK，无需 subprocess 调用 flutter.bat
- 出现更好的跨平台工具路径查找库

---

## 待确认清单

- [ ] ADR-017: Typer 迁移时间窗口（建议 v1.1.0）
- [ ] ADR-018: Python 选型确认（团队共识）
- [ ] ADR-019: 语言系统设计确认
- [ ] ADR-020: 系统级工具链风险缓解确认

---

> 确认后，将 ADR-017~ADR-020 追加至 `Spec/02-DECISIONS.md`，删除本文件。