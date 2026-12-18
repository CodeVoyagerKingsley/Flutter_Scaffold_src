"""Interactive menu tests with fully isolated InquirerPy and text prompts."""

from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.cli import dispatcher


def _selection(value=None, error=None):
    prompt = MagicMock()
    if error is not None:
        prompt.execute.side_effect = error
    else:
        prompt.execute.return_value = value
    return prompt


class InteractiveCase:
    @pytest.fixture(autouse=True)
    def _isolate_terminal(self):
        console = MagicMock()
        prompt = MagicMock()
        prompt.ask.return_value = ""
        with patch("flutter_scaffold.templates.manager.TemplateManager"), patch(
            "flutter_scaffold.utils.console.print_banner"
        ), patch("flutter_scaffold.utils.console.console", console), patch.object(
            dispatcher, "console", console
        ), patch.object(dispatcher, "_clear_screen"), patch(
            "InquirerPy.inquirer"
        ) as inquirer, patch("rich.prompt.Prompt", prompt), patch.object(
            dispatcher, "Prompt", prompt
        ):
            self.console = console
            self.prompt = prompt
            self.inquirer = inquirer
            yield

    def select(self, *values):
        prompts = []
        for value in values:
            if isinstance(value, BaseException):
                prompts.append(_selection(error=value))
            else:
                prompts.append(_selection(value))
        self.inquirer.select.side_effect = prompts

    def simple(self, *answers):
        self.inquirer.select.side_effect = RuntimeError("NoConsoleScreenBufferError")
        self.prompt.ask.side_effect = list(answers)
        return dispatcher.run_interactive_mode()


class TestInquirerMainMenu(InteractiveCase):
    def test_exit(self):
        self.select("exit")
        assert dispatcher.run_interactive_mode() == 0

    def test_keyboard_interrupt(self):
        self.select(KeyboardInterrupt())
        assert dispatcher.run_interactive_mode() == 0
        self.console.print.assert_called_with("\n[yellow]已取消[/yellow]")

    @pytest.mark.parametrize(("saved", "delay"), [(True, 0.8), (False, 1)])
    def test_language_save_result(self, saved, delay):
        self.select("language", "zh", "back", "exit")
        with patch(
            "flutter_scaffold.core.constants.save_language", return_value=saved
        ) as save, patch.object(dispatcher, "get_current_lang", return_value="en"), patch(
            "time.sleep"
        ) as sleep:
            assert dispatcher.run_interactive_mode() == 0
        save.assert_called_once_with("zh")
        sleep.assert_called_once_with(delay)

    def test_language_keyboard_interrupt(self):
        self.select("language", KeyboardInterrupt(), "exit")
        assert dispatcher.run_interactive_mode() == 0

    def test_language_none_returns_to_main_menu(self):
        self.select("language", None, "exit")
        assert dispatcher.run_interactive_mode() == 0

    def test_help_and_suppressed_input_interrupt(self):
        self.select("help", "exit")
        with patch.object(dispatcher, "_show_full_help") as show_help, patch(
            "builtins.input", side_effect=KeyboardInterrupt
        ):
            assert dispatcher.run_interactive_mode() == 0
        show_help.assert_called_once_with()


class TestInquirerCreatePatch(InteractiveCase):
    @pytest.mark.parametrize("created", [True, False])
    def test_create_result(self, created):
        self.select("create", "exit")
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class, patch(
            "flutter_scaffold.creators.project.ProjectCreator"
        ) as creator_class:
            wizard_class.return_value.run.return_value = {"name": "demo"}
            creator_class.return_value.create.return_value = created
            assert dispatcher.run_interactive_mode() == 0
        creator_class.return_value.create.assert_called_once_with()
        self.prompt.ask.assert_called_once_with("\n按回车键返回主菜单")

    def test_create_cancelled_config(self):
        self.select("create", "exit")
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class, patch(
            "flutter_scaffold.creators.project.ProjectCreator"
        ) as creator_class:
            wizard_class.return_value.run.return_value = None
            assert dispatcher.run_interactive_mode() == 0
        creator_class.assert_not_called()

    def test_create_keyboard_interrupt(self):
        self.select("create", "exit")
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class:
            wizard_class.return_value.run.side_effect = KeyboardInterrupt
            assert dispatcher.run_interactive_mode() == 0

    def test_patch_failure_waits_for_return(self):
        self.select("patch", "exit")
        with patch("flutter_scaffold.wizards.patch.PatchWizard") as wizard_class:
            wizard_class.return_value.run.return_value = False
            assert dispatcher.run_interactive_mode() == 0
        self.prompt.ask.assert_called_once_with("\n按回车键返回主菜单")

    def test_patch_success(self):
        self.select("patch", "exit")
        with patch("flutter_scaffold.wizards.patch.PatchWizard") as wizard_class:
            wizard_class.return_value.run.return_value = True
            assert dispatcher.run_interactive_mode() == 0
        self.prompt.ask.assert_not_called()

    def test_patch_keyboard_interrupt(self):
        self.select("patch", "exit")
        with patch("flutter_scaffold.wizards.patch.PatchWizard") as wizard_class:
            wizard_class.return_value.run.side_effect = KeyboardInterrupt
            assert dispatcher.run_interactive_mode() == 0


class TestInquirerVerify(InteractiveCase):
    def test_back(self):
        self.select("verify", "back", "exit")
        assert dispatcher.run_interactive_mode() == 0

    def test_manual_path(self, tmp_path):
        self.select("verify", "manual", "back", "exit")
        self.prompt.ask.return_value = f"  {tmp_path}  "
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            assert dispatcher.run_interactive_mode() == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_manual_blank_uses_cwd(self, tmp_path):
        self.select("verify", "manual", "back", "exit")
        self.prompt.ask.return_value = "   "
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class, patch.object(
            dispatcher.Path, "cwd", return_value=tmp_path
        ):
            assert dispatcher.run_interactive_mode() == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_gui_path(self, tmp_path):
        self.select("verify", "gui", "back", "exit")
        with patch(
            "flutter_scaffold.utils.filesystem.pick_folder_gui", return_value=str(tmp_path)
        ), patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            assert dispatcher.run_interactive_mode() == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_gui_cancel_and_unknown_action(self):
        self.select("verify", "gui", "unknown", "back", "exit")
        with patch("flutter_scaffold.utils.filesystem.pick_folder_gui", return_value=None), patch(
            "flutter_scaffold.commands.verify.VerifyCommand"
        ) as command_class:
            assert dispatcher.run_interactive_mode() == 0
        command_class.assert_not_called()

    def test_verify_keyboard_interrupt(self, tmp_path):
        self.select("verify", "manual", "back", "exit")
        self.prompt.ask.return_value = str(tmp_path)
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            command_class.return_value.run.side_effect = KeyboardInterrupt
            assert dispatcher.run_interactive_mode() == 0


class TestInquirerDoctor(InteractiveCase):
    def test_back(self):
        self.select("doctor", "back", "exit")
        assert dispatcher.run_interactive_mode() == 0

    def test_scan_keyboard_interrupt(self):
        self.select("doctor", KeyboardInterrupt(), "exit")
        assert dispatcher.run_interactive_mode() == 0

    @pytest.mark.parametrize(("scan", "run_args"), [("normal", []), ("deep", ["--deep-scan"])])
    def test_scan_and_exit(self, scan, run_args):
        self.select("doctor", scan, "exit")
        with patch("flutter_scaffold.commands.doctor.DoctorCommand") as command_class:
            assert dispatcher.run_interactive_mode() == 0
        command_class.return_value.run.assert_called_once_with(run_args)

    @pytest.mark.parametrize("scan", ["normal", "deep"])
    def test_scan_and_back(self, scan):
        self.select("doctor", scan, "back", "back", "exit")
        with patch("flutter_scaffold.commands.doctor.DoctorCommand"):
            assert dispatcher.run_interactive_mode() == 0

    @pytest.mark.parametrize("scan", ["normal", "deep"])
    def test_command_keyboard_interrupt(self, scan):
        self.select("doctor", scan, "back", "exit")
        with patch("flutter_scaffold.commands.doctor.DoctorCommand") as command_class:
            command_class.return_value.run.side_effect = KeyboardInterrupt
            assert dispatcher.run_interactive_mode() == 0

    @pytest.mark.parametrize("scan", ["normal", "deep"])
    def test_done_prompt_keyboard_interrupt(self, scan):
        self.select("doctor", scan, KeyboardInterrupt(), "back", "exit")
        with patch("flutter_scaffold.commands.doctor.DoctorCommand"):
            assert dispatcher.run_interactive_mode() == 0

    def test_none_done_action_exits(self):
        self.select("doctor", "normal", None)
        with patch("flutter_scaffold.commands.doctor.DoctorCommand"):
            assert dispatcher.run_interactive_mode() == 0


class TestSimpleMainMenu(InteractiveCase):
    def test_fallback_and_exit(self):
        assert self.simple("7") == 0
        self.console.print.assert_any_call(
            "[yellow]检测到当前终端不支持交互菜单，回退到简单文本菜单...[/yellow]"
        )

    def test_other_inquirer_errors_are_not_hidden(self):
        self.inquirer.select.side_effect = RuntimeError("unexpected")
        with pytest.raises(RuntimeError, match="unexpected"):
            dispatcher.run_interactive_mode()

    @pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
    def test_main_prompt_cancelled(self, error):
        assert self.simple(error) == 0

    def test_help(self):
        with patch.object(dispatcher, "_show_full_help") as show_help, patch(
            "builtins.input", side_effect=EOFError
        ):
            assert self.simple("5", "7") == 0
        show_help.assert_called_once_with()

    @pytest.mark.parametrize(("saved", "delay"), [(True, 0.8), (False, 1)])
    def test_language_save_result(self, saved, delay):
        with patch.object(dispatcher, "save_language", return_value=saved) as save, patch(
            "time.sleep"
        ) as sleep:
            assert self.simple("6", "2", "3", "7") == 0
        save.assert_called_once_with("en")
        sleep.assert_called_once_with(delay)

    def test_language_back(self):
        with patch.object(dispatcher, "save_language") as save:
            assert self.simple("6", "3", "7") == 0
        save.assert_not_called()

    @pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
    def test_language_prompt_cancelled(self, error):
        assert self.simple("6", error, "7") == 0


class TestSimpleCreatePatch(InteractiveCase):
    def test_create(self):
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class, patch(
            "flutter_scaffold.creators.project.ProjectCreator"
        ) as creator_class:
            wizard_class.return_value.run.return_value = {"name": "demo"}
            assert self.simple("1", "7") == 0
        creator_class.return_value.create.assert_called_once_with()

    def test_create_cancelled_config(self):
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class, patch(
            "flutter_scaffold.creators.project.ProjectCreator"
        ) as creator_class:
            wizard_class.return_value.run.return_value = None
            assert self.simple("1", "7") == 0
        creator_class.assert_not_called()

    def test_create_keyboard_interrupt(self):
        with patch("flutter_scaffold.wizards.create.CreateWizard") as wizard_class:
            wizard_class.return_value.run.side_effect = KeyboardInterrupt
            assert self.simple("1", "7") == 0

    def test_patch(self):
        with patch("flutter_scaffold.wizards.patch.PatchWizard") as wizard_class:
            wizard_class.return_value.run.return_value = True
            assert self.simple("2", "7") == 0
        wizard_class.return_value.run.assert_called_once_with(str(dispatcher.Path.cwd()))

    def test_patch_keyboard_interrupt(self):
        with patch("flutter_scaffold.wizards.patch.PatchWizard") as wizard_class:
            wizard_class.return_value.run.side_effect = KeyboardInterrupt
            assert self.simple("2", "7") == 0


class TestSimpleVerify(InteractiveCase):
    def test_back(self):
        assert self.simple("3", "3", "7") == 0

    @pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
    def test_path_prompt_cancelled(self, error):
        assert self.simple("3", error, "7") == 0

    def test_manual_path(self, tmp_path):
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            assert self.simple("3", "1", str(tmp_path), "3", "7") == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_manual_blank_uses_cwd(self, tmp_path):
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class, patch.object(
            dispatcher.Path, "cwd", return_value=tmp_path
        ):
            assert self.simple("3", "1", "  ", "3", "7") == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_gui_path(self, tmp_path):
        with patch(
            "flutter_scaffold.utils.filesystem.pick_folder_gui", return_value=str(tmp_path)
        ), patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            assert self.simple("3", "2", "3", "7") == 0
        command_class.return_value.run.assert_called_once_with(
            [f"--project={tmp_path}", "--strict"]
        )

    def test_gui_cancel_and_unknown_choice(self):
        with patch("flutter_scaffold.utils.filesystem.pick_folder_gui", return_value=None), patch(
            "flutter_scaffold.commands.verify.VerifyCommand"
        ) as command_class:
            assert self.simple("3", "2", "unknown", "3", "7") == 0
        command_class.assert_not_called()

    def test_verify_keyboard_interrupt(self, tmp_path):
        with patch("flutter_scaffold.commands.verify.VerifyCommand") as command_class:
            command_class.return_value.run.side_effect = KeyboardInterrupt
            assert self.simple("3", "1", str(tmp_path), "3", "7") == 0


class TestSimpleDoctor(InteractiveCase):
    def test_back(self):
        assert self.simple("4", "3", "7") == 0

    @pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
    def test_scan_prompt_cancelled(self, error):
        assert self.simple("4", error, "7") == 0

    @pytest.mark.parametrize(("scan", "run_args"), [("1", []), ("2", ["--deep-scan"])])
    def test_scan_and_exit(self, scan, run_args):
        with patch("flutter_scaffold.commands.doctor.DoctorCommand") as command_class:
            assert self.simple("4", scan, "1") == 0
        command_class.return_value.run.assert_called_once_with(run_args)

    @pytest.mark.parametrize("scan", ["1", "2"])
    def test_scan_and_back(self, scan):
        with patch("flutter_scaffold.commands.doctor.DoctorCommand"):
            assert self.simple("4", scan, "2", "3", "7") == 0

    @pytest.mark.parametrize("scan", ["1", "2"])
    def test_command_keyboard_interrupt(self, scan):
        with patch("flutter_scaffold.commands.doctor.DoctorCommand") as command_class:
            command_class.return_value.run.side_effect = KeyboardInterrupt
            assert self.simple("4", scan, "3", "7") == 0

    @pytest.mark.parametrize("scan", ["1", "2"])
    @pytest.mark.parametrize("error", [KeyboardInterrupt(), EOFError()])
    def test_done_prompt_cancelled(self, scan, error):
        with patch("flutter_scaffold.commands.doctor.DoctorCommand"):
            assert self.simple("4", scan, error, "3", "7") == 0
