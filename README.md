# Flutter_Scaffold

> 🌐 **Language:** [English](README.en.md) | 中文

<div align="center">
  <img src="https://img.shields.io/badge/Flutter_Scaffold-v1.2.0-blue?style=for-the-badge&logo=flutter" alt="Flutter Scaffold">
  <br>
  <a href="https://github.com/CodeVoyagerKingsley/Flutter_Scaffold_src/actions/workflows/ci.yml"><img src="https://github.com/CodeVoyagerKingsley/Flutter_Scaffold_src/actions/workflows/ci.yml/badge.svg" alt="CI Build Passing"></a>
  <img src="https://img.shields.io/badge/Python-3.8%2B-green?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License">
  <br>
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20Ubuntu&logo=ubuntu&labelColor=E95420&color=success" alt="Smoke Test - Ubuntu">
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20Windows&logo=windows&labelColor=0078D6&color=success" alt="Smoke Test - Windows">
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20macOS&logo=apple&labelColor=999999&color=success" alt="Smoke Test - macOS">
</div>
**Flutter 专用脚手架生成器** - 从零到可跑的 MVVM 项目一条龙

## ✨ 特性

- 🚀 **一键生成** - 交互式向导 + CLI 直驱模式双模式
- 🏗️ **标准 MVVM 架构** - 基于 MVVM 实战提炼的生产级架构
- 🎨 **Rich CLI 体验** - 渐变 Banner、交互菜单、进度条、表格输出
- 🔧 **双模式入口** - `create`/`patch`/`verify`/`doctor` 四子命令
- 📦 **模板化架构** - 支持多模板、模块化勾选、自定义模板扩展
- 🌐 **多语言支持** - 中英双语界面，配置持久化，交互菜单即时切换
- 🌐 **网络探测与自动降级** - 创建前三层探测（官方源 → 国内镜像），失败自动归因，10 分钟缓存
- 📦 **pub get 错误解析** - 结构化识别网络/版本冲突/依赖错误，给出针对性建议
- 🩺 **诊断增强** - `doctor --network` 网络诊断、`--deep-scan` 深度扫描（系统级工具链）

## 🚀 快速开始

### 安装

```bash
# 从源码安装（开发模式）
cd Flutter_Scaffold_src
pip install -e .

# 或直接运行源码（绕过 Scripts/ 里的旧入口点）
python -m flutter_scaffold

# 安装后可用命令：
flutter_scaffold  # 主命令
fsc               # 短别名
fsc_docs          # API 文档查询工具
```

### 使用方法

```bash
# 交互式创建（推荐新手）
flutter_scaffold
# 或
fsc

# 非交互式创建（适合 CI/CD）
flutter_scaffold create \
  --name my_app \
  --org com.mycompany \
  --platforms windows,linux,macos,web \
  --template base_mvvm \
  --auto-deps \
  --verify-analyze

# 修改现有项目
flutter_scaffold patch \
  --project ./my_app \
  --icon ./assets/new_icon.png \
  --uac-level requireAdministrator \
  --add-deps flutter_background_service

# 验收检查
flutter_scaffold verify --project ./my_app --strict

# 环境体检
flutter_scaffold doctor --verbose
flutter_scaffold doctor --network    # 网络诊断（三层探测 + 失败归因 + 建议）
flutter_scaffold doctor --deep-scan  # 深度扫描（需管理员权限，扫描系统级工具）

# API 文档查询
fsc_docs flutter_scaffold.cli.dispatcher._show_full_help
fsc_docs flutter_scaffold.commands.doctor.DoctorCommand execute
```

## 🎯 交互式演示

```
$ flutter_scaffold

╭──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                                                      │
│                                              ███████╗ ███████╗  ██████╗                                              │
│                                              ██╔════╝ ██╔════╝ ██╔════╝                                              │
│                                              █████╗   ███████╗ ██║                                                   │
│                                              ██╔══╝   ╚════██║ ██║                                                   │
│                                              ██║      ███████║ ╚██████╗                                              │
│                                              ╚═╝      ╚══════╝  ╚═════╝                                              │
│                           flutter_scaffold v1.1.0 | by Kingsley|Kaixin9611 | Python 3.13.3                           │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

┌──────────────────────────────────────────────┐
│  请选择操作模式                               │
├──────────────────────────────────────────────┤
│  1. 🚀 创建新项目 (create)                    │
│  2. 🔧 修改现有项目 (patch)                   │
│  3. ✅ 验收检查 (verify)                      │
│  4. 🩺 环境体检 (doctor)                      │
│  5. ❓ 查看帮助 (help)                        │
│  6. 🌐 语言 / Language                        │
│  7. 🚪 退出                                   │
└──────────────────────────────────────────────┘

# 选择 6 → 语言子菜单
┌──────────────────────────────────────────────┐
│  请选择语言 / Select Language                │
├──────────────────────────────────────────────┤
│  1. 🇨🇳 中文 (简体)                           │
│  2. 🇺🇸 English                               │
│  3. 返回上一步                                │
└──────────────────────────────────────────────┘
```

> **语言持久化**：选择后即时生效，配置写入 `~/.flutter_scaffold/config.yaml`，重启自动恢复。

## 🏗️ 生成的项目结构

脚手架工具基于 `base_mvvm` 模板生成标准 MVVM 项目，结构如下：

```
my_app/
├── lib/
│   ├── main.dart                              # 应用入口
│   ├── core/                                  # 核心层
│   │   ├── constants/                         # 常量（颜色、主题、图标）
│   │   ├── utils/                             # 工具类
│   │   └── widgets/                           # 通用组件
│   ├── models/                                # 数据模型
│   ├── viewmodels/                            # 视图模型
│   ├── views/                                 # 视图层
│   └── packages/                              # 可复用文件夹组件
├── Spec/                                      # 文档系统
│   ├── 00-INDEX.md                            # 项目总索引
│   ├── 01-STATE.md                            # 唯一权威现状
│   ├── 02-DECISIONS.md                        # 架构决策记录
│   ├── 03-NEVER-RETRY.md                      # 反模式黑名单
│   ├── AI_SESSION_BOOTSTRAP.md                # AI 会话引导
│   ├── plans/                                 # 专题计划
│   └── log/                                   # 每日流水账
├── windows/                                   # Windows 原生层
│   └── runner/
│       ├── Runner.rc                          # 版本资源
│       ├── runner.exe.manifest                # UAC 配置
│       └── CMakeLists.txt                     # CMake 配置
├── pubspec.yaml
├── .analysis_options.yaml
└── README.md
```

## 🎨 核心技术栈

| 层 | 选型 | 关键约束 |
|---|---|---|
| UI 框架 | `CupertinoApp` | 遵循 Cupertino 设计规范 |
| 状态管理 | `Provider` + `ChangeNotifier` | 推荐 ViewModel 分层 |
| 图标/SVG | `flutter_svg` | 通用 SVG 图标支持 |
| 窗口控制 | `window_manager` | 跨平台窗口行为控制 |
| 字体 | 系统默认字体 | 无特殊字体依赖 |

## 🌐 语言系统

- **持久化配置**：`~/.flutter_scaffold/config.yaml` 存储 `language: zh|en`
- **运行时切换**：交互菜单第 6 项即时切换，无需重启
- **覆盖范围**：交互菜单、Doctor 命令、帮助文本、表格列、状态文案、调试信息、打印前缀
- **CLI 帮助限制**：`flutter_scaffold --help` 为静态生成，仅交互菜单支持动态切换

## 📦 内置模板

| 模板 | 说明 | 适用场景 | 状态 |
|---|---|---|---|
| `base_mvvm` | **默认** - 通用 MVVM 架构模板 | 企业级应用、管理后台、通用工具 | ✅ 可用 |
| `clean_architecture` | 纯净架构 - 分层解耦、依赖倒置 | 企业级应用、团队协作 | ✅ 可用 |
| `minimal_counter` | 最小计数器 - 仅核心脚手架 | 学习、原型验证、微型工具 | ✅ 可用 |

## 🔧 自定义模板

```bash
# 创建自定义模板
flutter_scaffold create --template ./my_custom_template.yaml

# 模板结构
my_template/
├── manifest.yaml          # 元数据
├── structure.yaml         # 目录树
├── pubspec_deps.yaml      # 依赖清单
├── skel/                  # 骨架文件（含 {{project_name}} 占位符）
│   ├── lib/
│   ├── test/
│   └── windows/
└── modules.yaml           # 模块定义
```

## 🛠️ 开发指南

### 环境要求
- Python 3.8+
- Flutter SDK 3.50+
- Dart 3.14+
- Windows 10/11 (开发) / Linux / macOS (待真机测试)

### 依赖安装
```bash
pip install -r requirements.txt
# 或
pip install -e ".[dev]"
```

### 代码规范
```bash
# 格式化
black src/
ruff check src/

# 类型检查
mypy src/

# 测试
pytest tests/
```

## 📚 文档体系（Spec/）

本工具自身也遵循它生成项目的 Spec 规范，所有文档归档于 `Spec/`：

```
Spec/
├── 00-INDEX.md            # 项目总索引（30秒拿全貌）
├── 01-STATE.md            # 唯一权威现状（架构、模块、关键文件、已知问题）
├── 02-DECISIONS.md        # 架构决策记录 ADR（模块化布局、flutter.bat 全路径、编码等）
├── 03-NEVER-RETRY.md      # 反模式黑名单（P0~P3，禁止维护单文件版、禁止依赖系统 PATH 等）
├── AI_SESSION_BOOTSTRAP.md # AI 会话引导（元流程，接手必读）
├── plans/                 # 专题计划（仅追加新建）
└── log/                   # 每日流水账（仅追加不回改）
```

快速入口：
- 接手项目 → [`Spec/AI_SESSION_BOOTSTRAP.md`](Spec/AI_SESSION_BOOTSTRAP.md)
- 了解当前现状 → [`Spec/01-STATE.md`](Spec/01-STATE.md)
- 了解设计决策 → [`Spec/02-DECISIONS.md`](Spec/02-DECISIONS.md)
- 了解禁忌 → [`Spec/03-NEVER-RETRY.md`](Spec/03-NEVER-RETRY.md)

## 🙏 致谢

本项目站在巨人的肩膀上。特别感谢以下开源项目：

- **[Rich](https://github.com/Textualize/rich)** (MIT) — 优雅的终端渲染、表格、进度条
- **[InquirerPy](https://github.com/kazhala/InquirerPy)** (MIT) — 交互式 CLI 提示
- **[Pillow](https://python-pillow.org/)** (MIT-CMU) — 图标生成图像处理
- **[cfonts](https://github.com/frostming/python-cfonts)** (MIT) — 炫酷控制台字体
- **[Pygments](https://pygments.org/)** (BSD-2-Clause) — 语法高亮
- **[PyYAML](https://pyyaml.org/)** (MIT) — 配置文件解析
- 所有传递依赖 — 本项目的基石

所有依赖均采用宽松协议，与 MIT 协议完全兼容。

## 🤝 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
3. 开启 Pull Request

---

## 🧪 运行测试

```bash
# 运行快速测试（排除慢速测试）
py -m pytest tests/ -m "not slow" -v
```

> 慢速测试（如 Flutter create 冒烟测试）标记为 `@pytest.mark.slow`，需单独运行：`pytest -m slow -v`。

---

## ⚠️ CLI --help 静态文本限制（重要）

> **NEVER-015 / NEVER-020**: `argparse` 解析器在模块导入时即生成静态帮助文本，无法随运行时语言切换。

### 技术原因
- `argparse.ArgumentParser` 在创建时（模块导入时）即解析所有 `add_argument(help=...)` 字符串
- 帮助文本在解析器构建时静态生成，无法动态替换
- 即使后续切换语言配置，`flutter_scaffold --help` 输出仍为原语言

### 影响范围

| 功能 | 语言切换支持 |
|------|-------------|
| 交互菜单 (`flutter_scaffold` 无参运行) | ✅ 完全支持 |
| 子命令帮助 (`flutter_scaffold create --help`) | ✅ Typer 动态生成 |
| **主帮助 (`flutter_scaffold --help`)** | **❌ 静态英文/中文** |

### 正确做法
1. **接受限制**：文档明确说明 `--help` 仅显示构建时语言，交互菜单支持动态切换
2. **进阶方案（待定）**：
   - 自定义 `HelpFormatter` 实现延迟渲染
   - `build_parser(lang)` 接受语言参数动态构建解析器
   - 迁移到 `click` / `typer` 完整支持（已完成 Typer 迁移，子命令帮助已动态）

### 相关文档
- ADR-017: Python CLI 选型理由
- NEVER-015: argparse 静态帮助文本限制
- NEVER-020: 语言切换时遗漏该限制文档化

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)

## 👨‍💻 作者

**Kingsley|Kaixin9611**

- Gitee: [@KingsleyQi](https://gitee.com/KingsleyQi)
- Email: 1312144+KingsleyQi@user.noreply.gitee.com

---

<div align="center">
  <sub>Built with ❤️ using Flutter_Scaffold v1.1.0</sub>
</div>
