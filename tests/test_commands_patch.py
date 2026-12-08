#!/usr/bin/env python3
"""commands/patch.py 覆盖率提升测试 - 目标 60%+

覆盖：_create_parser 全参数、execute（项目缺失/非 Flutter/无更新项/
非交互更新收集/依赖逗号拆分/interactive 向导/ScaffoldError/verify 联动）。
"""

from argparse import Namespace
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.core.exceptions import ScaffoldError
from flutter_scaffold.commands.patch import PatchCommand


@pytest.fixture
def cmd():
    with patch("flutter_scaffold.commands.patch.console", create=True):
        c = PatchCommand()
    c.console = MagicMock()
    c.print_error = MagicMock()
    return c


def make_project(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "pubspec.yaml").write_text("name: demo\nversion: 1.0.0+1\n", encoding="utf-8")
    return root


def mock_patcher(success=True):
    """PatchCommand 内的 ProjectPatcher 类整体 mock。"""
    instance = MagicMock()
    instance.is_flutter_project.return_value = True
    instance.patch.return_value = success
    p = patch("flutter_scaffold.commands.patch.ProjectPatcher", return_value=instance)
    return p, instance


class TestCreateParser:
    def test_parses_all_flags(self, cmd):
        parser = cmd._create_parser()
        args = parser.parse_args(
            [
                "--project",
                "C:/proj",
                "--org",
                "com.new",
                "--display-name",
                "New Name",
                "--version",
                "2.0.0+1",
                "--uac-level",
                "highestAvailable",
                "--windows-company-name",
                "Acme",
                "--windows-legal-copyright",
                "(C) Acme",
                "--icon",
                "C:/icon.png",
                "--add-deps",
                "provider,dio",
                "--remove-deps",
                "get",
                "--verify-analyze",
            ]
        )
        assert args.project == "C:/proj"
        assert args.org == "com.new"
        assert args.add_deps == "provider,dio"
        assert args.remove_deps == "get"
        assert args.uac_level == "highestAvailable"


class TestExecute:
    def test_project_missing(self, cmd):
        args = Namespace(
            project="Z:/no/such",
            interactive=False,
            verify_analyze=False,
            org=None,
            display_name=None,
            version=None,
            uac_level=None,
            windows_company_name=None,
            windows_legal_copyright=None,
            icon=None,
            add_deps=None,
            remove_deps=None,
        )
        assert cmd.execute(args) == 1
        cmd.print_error.assert_called_once()

    def test_non_flutter_dir_rejected(self, cmd, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        with patch(
            "flutter_scaffold.commands.patch.ProjectPatcher",
            side_effect=ScaffoldError("not flutter"),
        ):
            args = Namespace(
                project=str(empty),
                interactive=False,
                verify_analyze=False,
                org="com.x",
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1
        cmd.print_error.assert_called()

    def test_no_updates_returns_1(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(True)
        with p:
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=False,
                org=None,
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1

    def test_org_update_success(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(True)
        with p:
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=False,
                org="com.new",
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 0
        instance.patch.assert_called_once_with({"organization": "com.new"})

    def test_deps_comma_split(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(True)
        with p:
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=False,
                org=None,
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps="provider, dio",
                remove_deps="get",
            )
            assert cmd.execute(args) == 0
        updates = instance.patch.call_args[0][0]
        assert updates["add_deps"] == ["provider", "dio"]
        assert updates["remove_deps"] == ["get"]

    def test_verify_analyze_called_and_combined(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(True)
        with p, patch("flutter_scaffold.commands.verify.run_verify", return_value=0):
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=True,
                org="com.new",
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 0

    def test_verify_failure_forces_1(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(True)
        with p, patch("flutter_scaffold.commands.verify.run_verify", return_value=1):
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=True,
                org="com.new",
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1

    def test_patch_failure_returns_1(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, instance = mock_patcher(False)
        with p:
            args = Namespace(
                project=str(root),
                interactive=False,
                verify_analyze=False,
                org="com.new",
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1


class TestInteractive:
    def test_interactive_success(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, _ = mock_patcher(True)
        fake_wizard = MagicMock()
        fake_wizard.run.return_value = True
        with p, patch("flutter_scaffold.wizards.patch.PatchWizard", return_value=fake_wizard):
            args = Namespace(
                project=str(root),
                interactive=True,
                verify_analyze=False,
                org=None,
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 0
        fake_wizard.run.assert_called_once_with(str(root))

    def test_interactive_failure(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, _ = mock_patcher(True)
        fake_wizard = MagicMock()
        fake_wizard.run.return_value = False
        with p, patch("flutter_scaffold.wizards.patch.PatchWizard", return_value=fake_wizard):
            args = Namespace(
                project=str(root),
                interactive=True,
                verify_analyze=False,
                org=None,
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1

    def test_interactive_scaffold_error(self, cmd, tmp_path):
        root = make_project(tmp_path / "proj")
        p, _ = mock_patcher(True)
        fake_wizard = MagicMock()
        fake_wizard.run.side_effect = ScaffoldError("bad path")
        with p, patch("flutter_scaffold.wizards.patch.PatchWizard", return_value=fake_wizard):
            args = Namespace(
                project=str(root),
                interactive=True,
                verify_analyze=False,
                org=None,
                display_name=None,
                version=None,
                uac_level=None,
                windows_company_name=None,
                windows_legal_copyright=None,
                icon=None,
                add_deps=None,
                remove_deps=None,
            )
            assert cmd.execute(args) == 1
        cmd.print_error.assert_called_once()
