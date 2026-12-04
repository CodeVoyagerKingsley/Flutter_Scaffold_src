# 贡献指南

## 贡献指南

感谢你对 Flutter_Scaffold 的关注！我们欢迎任何形式的贡献，包括但不限于：

- 🐛 报告 Bug
- 💡 提出新功能建议
- 📝 改进文档
- 🔧 提交代码修复
- 🧪 编写测试用例
- 🌍 翻译多语言内容

---

## 行为准则

本项目采用 [Contributor Covenant](https://www.contributor-covenant.org/zh-CN/version/2/1/code_of_conduct/) 行为准则。参与本项目即表示同意遵守该准则。

**核心原则**：
- **友善与包容**：尊重不同背景、经验水平的贡献者
- **建设性沟通**：批评代码而非人，提供具体的改进建议
- **零容忍骚扰**：任何形式的骚扰、歧视、人身攻击都将被严肃处理

如发现违规行为，请联系维护团队：1312144+KingsleyQi@user.noreply.gitee.com

---

## 如何贡献

## 开发环境搭建

```bash
# 推荐使用 Python 3.8+
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装开发依赖
pip install -e ".[dev]"

# 安装 pre-commit 钩子
pre-commit install
```

## 代码风格

本项目使用以下工具保证代码质量：

| 工具 | 用途 | 配置文件 |
|------|------|----------|
| `ruff` | 快速 linting & 格式化 | `pyproject.toml` |
| `black` | 代码格式化 | `pyproject.toml` |
| `mypy` | 静态类型检查 | `pyproject.toml` |
| `pytest` | 单元测试 | `pyproject.toml` |

**运行检查**：
```bash
# 格式化 + lint
ruff check --fix .
ruff format .

# 类型检查
mypy src/

# 运行测试（排除慢速测试）
pytest -m "not slow"

# 完整本地 CI
python scripts/local_ci.py --stage all
```

### 5. 提交规范

采用 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/v1.0.0/) 规范：

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

**类型**：
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 重构
- `perf`: 性能优化
- `test`: 测试相关
- `chore`: 构建/工具/依赖更新
- `ci`: CI 配置变更

**示例**：
```
feat(cli): add --dry-run flag to create command

fix(parser): handle empty template config gracefully

docs: update CONTRIBUTING.md with commit convention
```

## 测试规范

- **新功能必须包含测试**：看门狗测试优先（TDD）
- **测试命名**：`test_<module>_<behavior>`
- **测试分类**：
  - 快速单元测试：`pytest -m "not slow"`（< 60s）
  - 慢速/集成测试：`pytest -m slow`（需显式运行）
- **变异测试**：`python scripts/mutation_test.py`（验证测试质量）

## 提交规范

---

## Pull Request 流程

### PR 检查清单

提交 PR 前请确认：

- [ ] 所有测试通过（`pytest -m "not slow"`）
- [ ] 代码风格检查通过（`ruff check . && ruff format --check .`）
- [ ] 类型检查通过（`mypy src/`）
- [ ] 本地 CI 通过（`python scripts/local_ci.py --stage all`）
- [ ] 更新相关文档（README、CHANGELOG、Spec 文档）
- [ ] 提交信息符合 Conventional Commits

### PR 标题格式

```
<type>(<scope>): <description>
```

例如：`feat(templates): add clean_architecture template`

### 审查流程

1. **自动化检查**：GitHub Actions 运行完整 CI（测试、flutter analyze、版本检查）
2. **代码审查**：至少一位维护者 Approve
3. **合并策略**：Squash and merge，保持提交历史整洁

### 发布流程

版本发布由维护团队执行：

1. 更新 `pyproject.toml` 版本号
2. 运行 `python scripts/version_check.py` 验证一致性
3. 生成 CHANGELOG（自动从提交信息）
4. 打 Tag 并推送
5. GitHub Actions 自动发布 PyPI

---

## 开发指南

### 项目结构

```
Flutter_Scaffold/
├── src/flutter_scaffold/     # 核心源码
│   ├── cli/                  # CLI 解析与分发
│   ├── commands/             # 子命令实现
│   ├── core/                 # 核心逻辑、常量、异常
│   ├── creators/             # 项目创建器
│   ├── templates/            # 模板管理
│   ├── utils/                # 工具函数
│   ├── wizards/              # 交互向导
│   └── patchers/             # 补丁修改器
├── tests/                    # 测试套件
│   ├── test_*_watchdog.py    # 看门狗测试（TDD 产物）
│   └── test_*.py             # 普通单元测试
├── scripts/                  # 辅助脚本
│   ├── local_ci.py           # 本地 CI
│   ├── mutation_test.py      # 变异测试
│   ├── plan_lint_v2.py       # 计划文档 linter
│   └── version_check.py      # 版本一致性检查
└── Spec/                     # 规范文档（项目自身遵循）
    ├── plans/                # 计划文档
    └── ...
```

### 关键约定（BS-003 / BS-004）

| 约定 | 说明 |
|------|------|
| 子进程编码 | 所有 `subprocess.run` 必须 `encoding='utf-8', errors='ignore'` |
| Windows `.bat` | 使用 `flutter.bat` 全路径 + `shell=False`，注入 PATH |
| Banner 打印 | 仅打印一次，步骤间用 ANSI 原地刷新 |
| 模板路径 | 向上四级定位项目根 `Path(__file__).parent.parent.parent.parent / "templates"` |
| 执行约束 | 同命令失败 2 次停止、单任务 ≤ 20 条命令、禁 > 60s 命令、禁测试 hack 源码 |

### 添加新模板

1. 在 `templates/` 下创建目录（如 `templates/clean_architecture/`）
2. 必需文件：`structure.yaml`、`manifest.yaml`、`modules.yaml`、`pubspec_deps.yaml`
3. `skel/` 目录存放模板文件（Jinja2 语法）
4. 在 `tests/` 添加模板渲染测试

### 多语言支持

语言包在 `src/flutter_scaffold/core/constants.py` 的 `L` 字典中：
- 添加新语言：在 `L` 中新增键值对
- 使用：`L['key'].format(...)` 或 `L['key']`
- 语言切换通过配置文件 `~/.flutter_scaffold/config.yaml`

---

## 问题反馈

- **Bug 报告**：使用 GitHub Issues，按模板填写
- **功能建议**：先在 Issues 讨论，达成共识再实现
- **安全问题**：请直接邮件联系维护者，不公开披露

---

## 致谢

感谢所有贡献者让 Flutter_Scaffold 变得更好！

<a href="https://github.com/Kingsley/Flutter_Scaffold/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=Kingsley/Flutter_Scaffold" />
</a>

---

*本文档参考了 [Contributor Covenant](https://www.contributor-covenant.org/) 和 [Keep a Changelog](https://keepachangelog.com/)*
