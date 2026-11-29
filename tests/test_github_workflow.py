#!/usr/bin/env python3
"""
test_github_workflow.py - GitHub Actions 工作流看门狗测试

验证 .github/workflows/ci.yml 配置正确性：
1. 包含必要的作业
2. 包含必要的步骤
3. 语法正确
"""

import yaml
from pathlib import Path


ROOT = Path(__file__).parent.parent
WORKFLOW_FILE = ROOT / ".github" / "workflows" / "ci.yml"


def test_workflow_file_exists():
    """工作流文件必须存在"""
    assert WORKFLOW_FILE.exists(), ".github/workflows/ci.yml 不存在"


def test_workflow_yaml_valid():
    """工作流 YAML 语法必须正确"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(content)
        assert data is not None, "YAML 解析结果为空"
    except yaml.YAMLError as e:
        raise AssertionError(f"YAML 语法错误: {e}")


def test_workflow_has_required_jobs():
    """必须包含必要的作业"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    jobs = data.get("jobs", {})
    required_jobs = ["test", "flutter", "version-check"]
    
    for job in required_jobs:
        assert job in data.get("jobs", {}), f"缺少必要作业: {job}"


def test_test_job_has_required_steps():
    """test 作业必须包含必要步骤"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    test_job = data.get("jobs", {}).get("test", {})
    steps = test_job.get("steps", [])
    
    step_names = [step.get("name", "") for step in steps if isinstance(step, dict)]
    step_commands = [step.get("run", "") for step in steps if isinstance(step, dict) and step.get("run")]
    
    # 必须有 checkout
    assert any("checkout" in name.lower() for name in step_names), "缺少 checkout 步骤"
    
    # 必须设置 Python
    assert any("python" in name.lower() for name in step_names), "缺少 Python 设置步骤"
    
    # 必须安装依赖 (检查 run 命令中是否有 pip install)
    all_commands = " ".join(step_commands)
    assert "pip install" in all_commands, "缺少 pip install 步骤"
    
    # 必须运行测试
    assert any("pytest" in cmd for cmd in step_commands), "缺少 pytest 运行步骤"
    
    # 必须运行 plan_lint
    assert any("plan_lint" in cmd for cmd in step_commands), "缺少 plan_lint 步骤"
    
    # 必须运行版本检查
    assert any("version_check" in cmd for cmd in step_commands), "缺少 version_check 步骤"


def test_flutter_job_has_required_steps():
    """flutter 作业必须包含必要步骤"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    flutter_job = data.get("jobs", {}).get("flutter", {})
    steps = flutter_job.get("steps", [])
    
    step_names = [step.get("name", "") for step in steps if isinstance(step, dict)]
    step_commands = [step.get("run", "") for step in steps if isinstance(step, dict) and step.get("run")]
    
    # 必须有 checkout
    assert any("checkout" in name.lower() for name in step_names), "flutter job 缺少 checkout"
    
    # 必须设置 Flutter
    assert any("flutter" in name.lower() for name in step_names), "flutter job 缺少 Flutter 设置"
    
    # 必须运行 flutter analyze
    assert any("flutter analyze" in cmd for cmd in step_commands), "flutter job 缺少 flutter analyze"


def test_version_check_job():
    """version-check 作业必须存在"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    version_job = data.get("jobs", {}).get("version-check", {})
    assert version_job, "缺少 version-check 作业"
    
    steps = version_job.get("steps", [])
    step_commands = [step.get("run", "") for step in steps if isinstance(step, dict) and step.get("run")]
    
    # 必须运行 version_check.py
    assert any("version_check" in cmd for cmd in step_commands), "version-check job 缺少 version_check.py 运行"


def test_notify_on_failure():
    """必须有失败通知作业"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    notify_job = data.get("jobs", {}).get("notify", {})
    assert notify_job, "缺少 notify 失败通知作业"
    
    # 必须有 if: failure() 条件
    assert notify_job.get("if") == "failure()", "notify 作业缺少 failure() 条件"


def test_workflow_triggers():
    """工作流触发条件正确"""
    content = WORKFLOW_FILE.read_text(encoding="utf-8")
    data = yaml.safe_load(content)
    
    on_config = data.get("on", {})
    # YAML 解析后 on 是一个字典，push 和 pull_request 是键
    assert "push" in on_config, "缺少 push 触发"
    assert "pull_request" in on_config, "缺少 pull_request 触发"
    
    push_config = on_config.get("push", {})
    pr_config = on_config.get("pull_request", {})
    
    push_branches = push_config.get("branches", [])
    pr_branches = pr_config.get("branches", [])
    
    assert "master" in push_branches, "push 缺少 master 分支"
    assert "master" in pr_branches, "PR 缺少 master 分支"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])