#!/usr/bin/env python3
"""wizards/patch.py 覆盖率提升测试 - 目标 60%+

覆盖：降级路径循环（manual/gui/back）、类别选择、各字段收集、
确认摘要、ScaffoldError、verify 联动。
"""

from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.core.exceptions import ScaffoldError
from flutter_scaffold.wizards.patch import PatchWizard

META = {
    "name": "demo_app",
    "project_name": "demo_app",
    "display_name": "demo_app",
    "organization": "com.example",
    "version": "1.0.0+1",
    "uac_level": "asInvoker",
    "has_icon": False,
}


def make_patcher():
    instance = MagicMock()
    instance.is_flutter_project.return_value = True
    instance.meta = dict(META)
    instance.patch.return_value = True
    return instance


class WizardCase:
    """交互层全面隔离 + ProjectPatcher mock。"""

    @pytest.fixture(autouse=True)
    def _isolate(self):
        with patch("flutter_scaffold.wizards.patch.inquirer") as inquirer, patch(
            "flutter_scaffold.wizards.patch.Prompt"
        ) as prompt, patch("flutter_scaffold.wizards.patch.Confirm") as confirm, patch(
            "flutter_scaffold.wizards.patch.console"
        ), patch("flutter_scaffold.wizards.patch.print_banner"), patch(
            "flutter_scaffold.wizards.patch.pick_file_gui",
            return_value="C:/icon.png",
        ), patch(
            "flutter_scaffold.wizards.patch.pick_folder_gui",
            return_value="C:/proj",
        ), patch("flutter_scaffold.wizards.patch.ProjectPatcher") as patcher_cls, patch(
            "flutter_scaffold.commands.verify.run_verify", return_value=0
        ):
            self.inquirer = inquirer
            self.prompt = prompt
            self.confirm = confirm
            self.patcher_cls = patcher_cls
            self.patcher = make_patcher()
            patcher_cls.return_value = self.patcher
            self.confirm.ask.return_value = True
            # 安全默认：未配置的降级循环 select 直接 "back" 终止，避免无限循环
            self.inquirer.select.return_value.execute.return_value = "back"
            self.inquirer.checkbox.return_value.execute.return_value = ["back"]
            yield

    def _wizard(self):
        return PatchWizard(MagicMock())

    def _select_seq(self, values):
        seq = [MagicMock() for _ in values]
        for m, v in zip(seq, values):
            m.execute.return_value = v
        self.inquirer.select.side_effect = seq

    def _checkbox(self, value):
        self.inquirer.checkbox.return_value.execute.return_value = value


class TestDegradeLoop(WizardCase):
    def test_back_cancels(self):
        w = self._wizard()
        self._select_seq(["back"])
        assert w.run("Z:/no/such") is False

    def test_manual_recovers(self):
        w = self._wizard()
        # 降级循环：manual 输入有效路径 → 继续主流程；类别选 back 结束
        self._select_seq(["manual", "back"])
        self.prompt.ask.return_value = "C:/valid"
        # 第二次 ProjectPatcher 实例化（主流程）用有效项目
        self.patcher_cls.return_value = self.patcher
        self._checkbox(["back"])
        assert w.run("Z:/no/such") is False  # 类别 back → False

    def test_gui_recovers(self):
        w = self._wizard()
        self._select_seq(["gui", "back"])
        self._checkbox(["back"])
        assert w.run("Z:/no/such") is False

    def test_manual_empty_reprompts(self):
        w = self._wizard()
        self._select_seq(["manual", "back"])
        self.prompt.ask.side_effect = ["", "C:/valid"]
        self._checkbox(["back"])
        assert w.run("Z:/no/such") is False

    def test_valid_project_skips_degrade(self):
        w = self._wizard()
        self._checkbox(["back"])
        assert w.run("C:/valid") is False
        # ProjectPatcher 在主流程实例化一次（未进入降级循环）
        assert self.inquirer.select.call_count == 0


class TestCategoryCollection(WizardCase):
    def _valid_start(self):
        self.patcher_cls.return_value = self.patcher

    def test_identity_display_version(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["identity", "display", "version"])
        self.prompt.ask.side_effect = [
            "com.new",
            "New Name",
            "2.0.0+1",
        ]
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        updates = self.patcher.patch.call_args[0][0]
        assert updates["organization"] == "com.new"
        assert updates["display_name"] == "New Name"
        assert updates["version"] == "2.0.0+1"

    def test_uac_selected(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["uac"])
        self._select_seq(["highestAvailable"])
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        assert self.patcher.patch.call_args[0][0]["uac_level"] == "highestAvailable"

    def test_uac_back_cancels(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["uac"])
        self._select_seq(["back"])
        assert w.run("C:/valid") is False

    def test_win_rc_fields(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["win_rc"])
        self.prompt.ask.side_effect = ["Acme", "(C) Acme"]
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        updates = self.patcher.patch.call_args[0][0]
        assert updates["windows_company_name"] == "Acme"
        assert updates["windows_legal_copyright"] == "(C) Acme"

    def test_icon_picked(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["icon"])
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        assert self.patcher.patch.call_args[0][0]["icon_path"] == "C:/icon.png"

    def test_deps_add(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["deps"])
        self._select_seq(["add"])
        self.prompt.ask.return_value = "provider, dio"
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        assert self.patcher.patch.call_args[0][0]["add_deps"] == ["provider", "dio"]

    def test_deps_remove(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["deps"])
        self._select_seq(["remove"])
        self.prompt.ask.return_value = "get"
        self.confirm.ask.return_value = True
        assert w.run("C:/valid") is True
        assert self.patcher.patch.call_args[0][0]["remove_deps"] == ["get"]

    def test_deps_back_cancels(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["deps"])
        self._select_seq(["back"])
        assert w.run("C:/valid") is False

    def test_no_updates_returns_true(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["icon"])
        # pick_file_gui 返回 None → 不进 updates
        with patch("flutter_scaffold.wizards.patch.pick_file_gui", return_value=None):
            assert w.run("C:/valid") is True
        self.patcher.patch.assert_not_called()

    def test_apply_rejected(self):
        w = self._wizard()
        self._valid_start()
        self._checkbox(["identity"])
        self.prompt.ask.return_value = "com.new"
        self.confirm.ask.return_value = False  # 拒绝应用
        assert w.run("C:/valid") is False


class TestVerifyFlow(WizardCase):
    def test_analyze_confirmed_and_passes(self):
        w = self._wizard()
        self.patcher_cls.return_value = self.patcher
        self._checkbox(["identity"])
        self.prompt.ask.return_value = "com.new"
        self.confirm.ask.side_effect = [True, True]  # 应用 + analyze
        with patch("flutter_scaffold.commands.verify.run_verify", return_value=0):
            assert w.run("C:/valid") is True

    def test_analyze_failure_fails(self):
        w = self._wizard()
        self.patcher_cls.return_value = self.patcher
        self._checkbox(["identity"])
        self.prompt.ask.return_value = "com.new"
        self.confirm.ask.side_effect = [True, True]
        with patch("flutter_scaffold.commands.verify.run_verify", return_value=1):
            assert w.run("C:/valid") is False

    def test_analyze_declined_skips(self):
        w = self._wizard()
        self.patcher_cls.return_value = self.patcher
        self._checkbox(["identity"])
        self.prompt.ask.return_value = "com.new"
        self.confirm.ask.side_effect = [True, False]  # 应用 ✓，analyze 跳过
        assert w.run("C:/valid") is True


class TestScaffoldError(WizardCase):
    def test_patcher_error_returns_false(self):
        w = self._wizard()
        # 主流程 ProjectPatcher 抛 ScaffoldError
        broken = MagicMock()
        broken.is_flutter_project.side_effect = ScaffoldError("broken")
        self.patcher_cls.return_value = broken
        assert w.run("C:/valid") is False
