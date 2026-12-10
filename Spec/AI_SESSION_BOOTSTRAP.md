# AI 会话引导 (AI_SESSION_BOOTSTRAP.md)

> 给接手本项目的 AI 会话阅读的元流程文档。读完此文件，AI 应能快速了解如何安全地修改 Flutter_Scaffold 工具。

---

## BS-001: 项目定位

Flutter_Scaffold 是一个 **Flutter 专用脚手架生成器**，核心职责：

1. 执行 `flutter create --empty` 生成空 Flutter 项目
2. 渲染内置 `base_mvvm` 模板（MVVM 架构 + Spec 文档体系）
3. 写入依赖、运行 `flutter pub get` / `flutter analyze`
4. 提供 `create` / `patch` / `verify` / `doctor` 四个子命令
5. 提供交互式向导（非 CLI 直驱）

## BS-002: 源码快速定位

```
src/flutter_scaffold/
├── main.py              # 程序入口，main()
├── cli/
│   ├── parser.py        # argparse 参数解析
│   └── dispatcher.py    # dispatch() 分发，run_interactive_mode() 交互主循环
├── commands/
│   ├── base.py          # BaseCommand 基类
│   ├── create.py        # create 子命令
│   ├── patch.py         # patch 子命令
│   ├── verify.py        # verify 子命令
│   └── doctor.py        # doctor 子命令
├── creators/
│   └── project.py       # ProjectCreator：flutter create + 模板渲染 + pub get + analyze
├── core/
│   ├── config.py        # ProjectConfig 数据类
│   ├── template_engine.py  # Jinja2 模板渲染
│   ├── constants.py     # 常量与语言包 L
│   └── exceptions.py    # 异常定义
├── templates/
│   ├── manager.py       # TemplateManager：扫描与管理模板
│   └── loader.py        # 模板加载器
├── utils/
│   ├── console.py       # Rich Console 封装，print_banner()
│   ├── icons.py         # IconGenerator：图标生成（需 Pillow）
│   ├── filesystem.py    # 文件系统工具
│   ├── prompts.py       # 交互提示工具
│   ├── subprocess.py    # 子进程封装（统一 encoding='utf-8', errors='ignore'）
│   ├── validation.py    # 参数校验（项目名、反向域名）
│   └── __init__.py
├── wizards/
│   ├── create.py        # CreateWizard：交互式创建向导（8 步）
│   └── patch.py         # PatchWizard：交互式补丁向导
└── patchers/
    └── project.py       # ProjectPatcher：现有项目补丁修改
```

## BS-003: 关键约定（修改前必读）

1. **子进程编码**：所有 `subprocess.run` 必须加 `encoding='utf-8', errors='ignore'`，避免 Windows GBK 乱码。
2. **Windows `.bat` 执行**：使用 `flutter.bat` **全路径** + `shell=False`，并把 Flutter SDK bin 注入 `env["PATH"]`。不要依赖系统 PATH。
3. **Banner 只打印一次**：交互向导进入时打印一次 `print_banner()`，步骤间用 `sys.stdout.write("\033[12;1H\033[J")` 原地刷新，不要 `console.clear()` + 重印 banner。
4. **Rich 不要输出 ANSI 转义码**：`sys.stdout.write()` 绕过 Rich，`console.print()` 不要传入 `\033[...]` 转义序列。
5. **字段名一致性**：向导收集 `org`，`ProjectConfig` 期望 `organization`，返回前要做显式映射。
6. **模板路径**：模板位于项目根 `templates/`，不是 `src/templates`。代码中应向上四级定位项目根：`Path(__file__).parent.parent.parent.parent / "templates"`。
7. **Spec 文档体系**：本工具自身也遵循它生成项目的 Spec 规范，位于 `Spec/` 目录（00-INDEX, 01-STATE, 02-DECISIONS, 03-NEVER-RETRY, AI_SESSION_BOOTSTRAP, plans/, log/）。

---

## BS-004: 执行约束（硬性规则）

> 以下规则对所有 AI 会话强制生效，违反即视为会话失效。

1. **同一命令连续失败 2 次，必须停止并报告**，不得继续尝试第 3 次。
   报告内容：命令、失败原因、推测原因、建议的下一步。

2. **单次任务最多执行 20 条 shell 命令**。超过 20 条属于盲目试错，必须停止执行并重新规划。

3. **禁止跑超过 60 秒的命令**，除非该测试明确标注 `@pytest.mark.slow` 且已用 `pytest -m slow` 单独运行。

4. **禁止用字符串替换修改源码来让测试通过**。如果测试需要改源码行为，应该改源码本身（加参数、加环境变量），不是在测试里 hack。

5. **交付物清单必须与 `git status` + `git diff` 一致**。列文件前先跑 `git status --short`，以实际输出为准，不得凭记忆列。
6. **严禁使用 `--no-verify`、`--skip-tests`、`-n` 等任何绕过 pre-commit / CI 守门的参数**。全量测试失败必须修复源码/测试，不得以任何形式绕过守门。违反即视为会话失效，需立即回滚并修复根因。

---

## BS-005: 常见修改场景

### 场景 A：添加新的 CLI 子命令

1. 在 `src/flutter_scaffold/commands/` 新建 `xxx.py`，继承 `BaseCommand`
2. 在 `src/flutter_scaffold/cli/parser.py` 注册子命令解析器
3. 在 `src/flutter_scaffold/cli/dispatcher.py` 的 `dispatch()` 添加分发逻辑
4. 在 `pyproject.toml` / `setup.py` 无需额外改动（entry points 指向 `main`）

### 场景 B：修改交互向导步骤

1. 编辑 `src/flutter_scaffold/wizards/create.py` 中的 `steps` 列表与对应 `_step_xxx` 方法
2. 如需新增字段，同步更新 `ProjectConfig`（`src/flutter_scaffold/core/config.py`）
3. 如新增字段名与向导收集键名不同，在 `run()` 返回前做显式映射

### 场景 C：替换或新增内置模板

1. 在 `templates/` 下新建模板目录，包含 `manifest.yaml`, `structure.yaml`, `pubspec_deps.yaml`, `skel/`, `modules.yaml`
2. `TemplateManager` 会自动扫描 `templates/` 子目录，无需代码改动
3. 在 `Spec/02-DECISIONS.md` 记录模板选型 rationale

### 场景 D：修改图标生成逻辑

1. 编辑 `src/flutter_scaffold/utils/icons.py`
2. 注意：需要 `Pillow`，且文件顶部必须 `import json`（`Contents.json` 使用）

## BS-006: 调试技巧

```bash
# 直接运行源码（绕过 Scripts/ 里的旧 exe）
cd E:\pythonFile\Flutter_Scaffold_src
python -m flutter_scaffold

# 非交互模式快速验证
python -m flutter_scaffold create --name smoke_test --org com.test --no-interaction --no-auto-deps --no-verify-analyze

# 查看实际执行的命令入口
where flutter_scaffold        # Windows
Get-Command flutter_scaffold  # PowerShell

# 重新安装可编辑版（当入口点脚本失效时）
pip uninstall flutter-scaffold -y
pip install -e .
```

## BS-007: 禁忌清单（参见 Spec/03-NEVER-RETRY.md）

- ❌ 不要在根目录维护 `Flutter_Scaffold.py` 单文件版（已删除）
- ❌ 不要依赖系统 PATH 查找 `flutter`
- ❌ 不要用 `console.print()` 输出 ANSI 转义序列
- ❌ 不要在交互向导每个步骤重印 banner
- ❌ 不要漏掉子进程 `encoding='utf-8', errors='ignore'`
- ❌ **交互模式创建成功后不得自动返回主菜单，必须提示用户按回车确认**（`cli/dispatcher.py` create 分支：成功分支也要 `Prompt.ask("\n按回车键返回主菜单")`）
- ❌ **严禁使用 `--no-verify`、`--skip-tests`、`-n` 等任何绕过 pre-commit / CI 守门的参数**。全量测试失败必须修复根因，不得以任何形式绕过守门。参见 `Spec/03-NEVER-RETRY.md` NEVER-041。

---

## BS-008: 归档步骤（Spec 文档体系）

> 每日开发结束需执行标准化归档，保持 Spec 文档体系同步。

**前置约束**：需推送时，必须先完成归档。**严禁使用 `--no-verify`、`--skip-tests` 绕过归档前的 pre-commit 检查。**

### 归档步骤（四步走）

1. **获取当前时间戳**：执行 `shell date` 命令获取 `YYYY-MM-DD HH:MM`，**严禁手写/推测时间**
   - Windows PowerShell：`Get-Date -Format "yyyy-MM-dd HH:mm"`
   - 记录为 `归档时间：2026-12-04 14:32` 写入流水账文件头
2. **拆分流水账**：将 `Spec/log/README.md` 按日期拆分为 `YYYY-MM-DD.md` 文件，存入 `Spec/log/`
   - 文件名必须与 `shell date` 获取的日期一致（如 `2026-12-04.md`）
   - 内容按 **真实时间顺序** 记录（上午/中午/下午/晚间改为 `HH:MM 事件`）
3. **重写索引**：将 `Spec/log/README.md` 重写为索引页，仅保留日期链接列表
4. **更新文档**：同步更新 `01-STATE.md`（已修复问题）、`02-DECISIONS.md`（新增 ADR）、`03-NEVER-RETRY.md`（新增禁忌）
5. **记录决策**：重大架构变更需在 `02-DECISIONS.md` 新增 ADR；新增禁忌在 `03-NEVER-RETRY.md` 追加 NEVER-XXX

> 原则：仅追加不回改，单文件不超 500 行，按日期分文件存储。**时间戳以 `shell date` 为准，不得事后补写/修改**。

---

---

## BS-009: 核心模块速查表（高频改动文件函数索引）

> **用法**：接手任务先看此表，定位到「文件 + 函数」再打开源码。仅收录入口函数、对外导出、高频改动点。

### cli/dispatcher.py — 命令分发 & 交互菜单
| 函数 | 签名 | 一句话职责 | 关键调用链 |
|------|------|------------|------------|
| `dispatch()` | `dispatch(args) -> int` | 总分发入口，路由到子命令或交互模式 | `main.py:main()` → `dispatch()` |
| `run_interactive_mode()` | `-> int` | InquirerPy 交互主循环，6 选项菜单 | 无参数时自动进入 |
| `run_simple_menu()` | `-> int` | 纯文本菜单回退（Git Bash 等不支持 InquirerPy） | `run_interactive_mode()` 捕获异常后回退 |
| `_show_full_help()` | `-> None` | 打印完整帮助：主命令 + 所有子命令详情 + 示例 | `dispatch(args.command=="help")`、菜单选 5 |
| `_clear_screen()` | `-> None` | 跨平台清屏（Windows `cls`，Unix `clear`） | 菜单循环每轮开头调用 |

### utils/console.py — 统一输出 & GBK 安全
| 导出 | 类型 | 一句话职责 | 关键实现细节 |
|------|------|------------|--------------|
| `console` | `SafeConsole` 单例 | 全项目统一控制台对象 | 所有模块 `from ..utils.console import console` |
| `SafeConsole` | `rich.console.Console` 子类 | `print()` 自动 `encode(errors="replace")` + `flush()` | 解决 Windows GBK 终端 `UnicodeEncodeError` |
| `print_banner()` | `() -> None` | 打印 ASCII 艺术字 Banner + 版本信息 | 交互菜单每轮、CLI 启动时调用 |

### cli/parser.py — 参数解析器 (v1/v2 双版本)
| 函数 | 签名 | 区别 | 使用方 |
|------|------|------|--------|
| `build_parser()` | `-> ArgumentParser` | v1，含 `--deep-scan` 参数 | `main.py:main()` |
| `build_parser_v2()` | `-> ArgumentParser` | v2，结构同 v1 但独立实例 | `_show_full_help()` 需要完整解析器 |

### commands/doctor.py — 环境体检
| 类/函数 | 签名 | 职责 | 关键细节 |
|---------|------|------|----------|
| `DoctorCommand` | `class DoctorCommand` | 体检主逻辑类 | `run(args)` 入口 |
| `DoctorCommand.run()` | `run(args: List[str]) -> int` | 执行扫描、渲染 Rich 表格 | `box=BOX_ASCII` 避免 Unicode 线条乱码 |
| `_check_flutter()` | `-> CheckResult` | 检查 Flutter SDK | 返回 `(name, status, detail)` 元组 |
| `_check_java()` | `-> CheckResult` | 检查 Java/JDK | 同理 |
| `_check_android_studio()` | `-> CheckResult` | 检查 Android Studio | 同理 |
| `_check_vscode()` | `-> CheckResult` | 检查 VS Code + 插件 | 同理 |
| `_check_windows_sdk()` | `-> CheckResult` | 检查 Windows SDK (仅 Windows) | 同理 |

### wizards/create.py — 创建向导 (8 步)
| 类/函数 | 签名 | 职责 | 关键字段映射 |
|---------|------|------|--------------|
| `CreateWizard` | `class CreateWizard` | 交互式创建向导主类 | `run() -> ProjectConfig` |
| `CreateWizard.run()` | `run() -> Optional[ProjectConfig]` | 执行 8 步收集，返回配置 | 向导键 `org` → `ProjectConfig.organization` 显式映射 |

### creators/project.py — 项目创建器
| 类/函数 | 签名 | 职责 | 关键步骤 |
|---------|------|------|----------|
| `ProjectCreator` | `class ProjectCreator` | `flutter create` + 模板渲染 + `pub get` + `analyze` | `create() -> bool` |
| `ProjectCreator.create()` | `create() -> bool` | 完整创建流程 | 1. flutter create 2. render_template 3. pub get 4. analyze |

### core/config.py — 项目配置数据类
| 类/字段 | 类型 | 说明 |
|---------|------|------|
| `ProjectConfig` | `@dataclass` | 向导收集到的完整配置 |
| `name` | `str` | 项目名 (snake_case) |
| `organization` | `str` | 组织标识符 (反向域名) |
| `path` | `str` | 保存目录 |
| `display_name` | `str` | 应用显示名 |
| `version` | `str` | 版本号 (默认 "1.0.0+1") |
| `platforms` | `List[str]` | 目标平台列表 |
| `template` | `str` | 模板名 |
| `modules` | `List[str]` | 启用模块列表 |

### templates/manager.py — 模板管理
| 类/函数 | 签名 | 职责 |
|---------|------|------|
| `TemplateManager` | `class TemplateManager` | 扫描 `templates/` 子目录，加载 manifest/structure/pubspec_deps/modules |
| `TemplateManager.get_template()` | `get_template(name) -> Template` | 按名获取模板对象 |

---

## BS-010: 自动化 API 索引（机器可读）

> **产出**：`spec/docs/api_index.json`（由 `scripts/gen_api_docs.py` 生成，CI 自动更新）
> **用法**：需要完整函数签名/参数/返回类型时，直接查 JSON，不必读源码。

> **⚠️ 适用范围**：仅限 **Flutter_Scaffold 自身 Python 源码**（`src/flutter_scaffold/`）。
> 不适用于生成的 Flutter/Dart 项目、C/C++ 项目、或任何非 Python 代码库。
> 跨语言符号提取请用 LSP / tree-sitter / ctags 等通用工具链。

### ⚡ AI 必须遵循的工作流

| 时机 | 动作 | 命令 |
|------|------|------|
| **接手任务、需要查签名** | 先用查询工具秒出签名 | `python scripts/query_docs.py flutter_scaffold.cli.dispatcher._show_full_help` |
| **改完代码（增/删/改 public API）** | 同步更新索引 | `python scripts/gen_api_docs.py` |
| **提交前 / CI** | 自动跑（pre-commit hook 已配置） | 无需手动，`git commit` 自动触发 |

> **查询工具用法**（`scripts/query_docs.py`）：
> ```bash
> # 查函数/方法签名 + 中文 docstring
> python scripts/query_docs.py flutter_scaffold.cli.dispatcher._show_full_help
> python scripts/query_docs.py flutter_scaffold.commands.doctor.DoctorCommand execute
>
> # 查模块导出的所有符号（类型一览）
> python scripts/query_docs.py flutter_scaffold.utils.console
>
> # 查类的具体方法
> python scripts/query_docs.py flutter_scaffold.commands.doctor.DoctorCommand execute
> ```

### 生成/查询示例
```bash
# 生成/更新索引（改完代码后必跑）
python scripts/gen_api_docs.py

# 直接查 JSON（不想跑查询工具时）
jq '.flutter_scaffold.commands.doctor.DoctorCommand.run' spec/docs/api_index.json
```

**JSON 结构示例：**
```json
{
  "flutter_scaffold.cli.dispatcher": {
    "dispatch": {"signature": "dispatch(args) -> int", "docstring": "分发命令执行"},
    "run_interactive_mode": {"signature": "run_interactive_mode() -> int", "docstring": "运行交互式主菜单"},
    "_show_full_help": {"signature": "_show_full_help() -> None", "docstring": "显示完整帮助信息"}
  },
  "flutter_scaffold.utils.console": {
    "SafeConsole": {"methods": {"print": {"signature": "print(*args, **kwargs) -> None", "docstring": "安全打印，自动处理编码并 flush"}}},
    "console": {"type": "SafeConsole", "docstring": "全局单例"},
    "print_banner": {"signature": "print_banner() -> None", "docstring": "打印 Banner"}}
  }
}
```

---

<sub>Generated by Flutter_Scaffold v1.0.0</sub>
