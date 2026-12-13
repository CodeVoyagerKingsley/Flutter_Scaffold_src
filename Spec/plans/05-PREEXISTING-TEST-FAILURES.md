# 05-PREEXISTING-TEST-FAILURES.md

> 预存测试失败修复计划 | 风险等级：🔴 高危（阻断所有提交、污染 CI 判断、掩盖真实回归）

---

## 背景

- **发现时间**：2026-12-10 本地全量 pytest 运行暴露
- **失败总数**：69 个（712 passed, 5 skipped, 69 failed）
- **核心原因**：`rich.console` 单例 mock 设计缺陷 → `side_effect` 队列耗尽抛 `StopIteration`
- **影响范围**：6 个测试文件，69 个测试用例
- **现状**：导致 `ci_guards.py` 全量测试全挂，任何提交均被 pre-commit 拦截
- **未推送 GitHub**：本地已拦截，未污染远程 CI

---

## 风险评估

| 维度 | 评级 | 说明 |
|------|------|------|
| **阻断提交** | 🔴 Critical | 所有 `git commit` 被 pre-commit 拦截，开发停滞 |
| **掩盖回归** | 🔴 Critical | 真实代码回归被预存失败淹没，无法分辨 |
| **CI 误判** | 🟠 High | GitHub Actions 若跑全量 pytest 同样会挂，现 workflow 未跑全量 |
| **技术债累积** | 🟠 High | mock 设计缺陷蔓延至 6 个测试文件，修复成本随时间指数增长 |

---

## 失败分布

| 模块 | 失败数 | 核心错误 | 根因定位 |
|------|--------|----------|----------|
| `tests/test_commands_doctor.py` | 20+ | `StopIteration` in `console.print` mock | `side_effect` 有限队列耗尽 |
| `tests/test_utils_icons.py` | 5 | `StopIteration` in `console.print` mock | 同 `console` 单例 mock 污染 |
| `tests/test_creators_project.py` | 20+ | 各类 mock 失败、顺序依赖 | mock 隔离不当、全局状态泄漏 |
| `tests/test_commands_verify.py` | 7 | mock 问题 | mock 配置不完整 |
| `tests/test_patchers_project.py` | 4 | 顺序依赖 | 测试间共享可变状态 |
| `tests/test_typer_cli.py` | 3 | 版本断言 `assert '1.2.0' == '1.3.0'` | 版本号硬编码 |
| `tests/test_core_constants.py` | 2 | 受其他测试污染 | 全局 mock 未清理 |

---

## 核心缺陷：`console` mock 设计

```python
# 当前错误模式（tests/test_commands_doctor.py 等）
with patch("flutter_scaffold.utils.console.console") as mock_console:
    mock_console.print.side_effect = [None, None, ...]  # 有限队列
    # 代码多次调用 console.print → 队列耗尽 → StopIteration
```

**问题**：
1. `console` 是全局单例，多测试并行/顺序跑时相互污染
2. `side_effect` 有限队列，实际调用次数不可控（DEBUG 打印多、少不定）
3. 无 `try/finally` 恢复原单例，污染后续测试

---

## 修复策略

### 阶段 1：核心缺陷修复（影响 25+ 失败）
- [ ] **重构 `console` mock 工具函数** (`tests/conftest.py` 新增)
  - 提供 `mock_console()` fixture：返回 `MagicMock()` 默认无限调用
  - 自动 `patch` 全局单例，`yield` 后自动恢复
  - 所有测试改用 fixture，禁用手写 `patch("flutter_scaffold.utils.console.console")`

### 阶段 2：模块级修复（并行可做）
| 模块 | 负责人 | 预估工时 | 依赖 |
|------|--------|----------|------|
| `test_commands_doctor.py` | - | 4h | 阶段 1 完成 |
| `test_utils_icons.py` | - | 2h | 阶段 1 完成 |
| `test_creators_project.py` | - | 6h | 阶段 1 + 测试隔离重构 |
| `test_commands_verify.py` | - | 2h | 阶段 1 完成 |
| `test_patchers_project.py` | - | 1h | 测试顺序独立化 |
| `test_typer_cli.py` | - | 0.5h | 版本号动态获取 |
| `test_core_constants.py` | - | 0.5h | 全局 mock 清理 |

### 阶段 3：回归防护
- [ ] 新增 `tests/conftest.py` 统一 mock 策略文档
- [ ] CI 新增 `pytest --co` 仅跑受影响测试（本地预提交）
- [ ] 文档化《测试 Mock 规范》进 `AI_SESSION_BOOTSTRAP.md`

---

## 里程碑

| 日期 | 里程碑 | 验收标准 |
|------|--------|----------|
| D+1 | 完成 `conftest.py` mock fixture | 单独跑 `test_commands_doctor.py` 全绿 |
| D+3 | 完成核心 3 模块修复 | `test_commands_doctor.py` `test_utils_icons.py` `test_commands_verify.py` 全绿 |
| D+5 | 完成全部 6 模块修复 | **全量 pytest 788 passed, 0 failed** |
| D+5 | 更新文档与 CI 配置 | `ci_guards.py` 可跑全量通过，pre-commit 取消 `--skip-tests` |

---

## 当前阻塞项

1. **无法提交任何代码** - pre-commit 全挂
2. **无法升版本推送** - v1.3.0 搁置
3. **GitHub Actions 未验证全量** - workflow 缺全量 pytest job

---

## 紧急行动（明天优先）

1. 创建 `tests/conftest.py` 统一 `mock_console` fixture
2. 修 `test_commands_doctor.py` 20+ 失败（最高优先级，影响面最广）
3. 验证单模块通过后，逐模块推进

---

## 备注

- **严禁** 使用 `--no-verify`、`--skip-tests`、选择性跑测试绕过
- **每次提交前** 必须跑完整 pre-commit（含全量测试修复后）
- 修复完成前，**不升版本、不打标签、不推送 master**

---

<sub>Created: 2026-12-10 23:xx | Owner: AI Assistant | Review: Kingsley</sub>
