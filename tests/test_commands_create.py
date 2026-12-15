#!/usr/bin/env python3
"""commands/create.py（薄壳层）覆盖率测试

覆盖：_create_parser 参数解析、execute 的非交互/交互/取消分支、
_build_config 全字段构造（默认值、TitleCase、逗号拆分）。
ProjectCreator / CreateWizard 均 mock，不触达真实创建流程。
"""

from unittest.mock import MagicMock, patch

from flutter_scaffold.commands.create import CreateCommand


def make_cmd() -> CreateCommand:
    return CreateCommand()


def parse(argv):
    return make_cmd()._create_parser().parse_args(argv)


class TestParser:
    def test_flags_roundtrip(self):
        args = parse(
            [
                "-n",
                "demo",
                "-o",
                "com.example",
                "--no-auto-deps",
                "--no-verify-analyze",
                "--no-network-probe",
                "--dry-run",
                "--modules",
                "a,b",
                "--uac-level",
                "highestAvailable",
            ]
        )
        assert args.name == "demo"
        assert args.org == "com.example"
        assert args.auto_deps is False
        assert args.verify_analyze is False
        assert args.no_network_probe is True
        assert args.dry_run is True
        assert args.modules == "a,b"
        assert args.uac_level == "highestAvailable"

    def test_defaults(self):
        args = parse(["-n", "demo", "--no-interaction"])
        assert args.auto_deps is True
        assert args.verify_analyze is True
        assert args.no_network_probe is False
        assert args.template == "base_mvvm"
        assert args.uac_level == "asInvoker"

    def test_aliases_exist(self):
        cmd = make_cmd()
        assert cmd.aliases == ["c", "new"]


class TestExecuteNonInteractive:
    def test_missing_name_returns_1(self):
        cmd = make_cmd()
        args = parse(["--no-interaction"])
        assert cmd.execute(args) == 1

    def test_missing_org_returns_1(self):
        cmd = make_cmd()
        args = parse(["-n", "demo", "--no-interaction"])
        assert cmd.execute(args) == 1

    def test_success_returns_0(self):
        cmd = make_cmd()
        args = parse(["-n", "demo", "-o", "com.example", "--no-interaction"])
        with patch("flutter_scaffold.commands.create.ProjectCreator") as mock_creator:
            mock_creator.return_value.create.return_value = True
            assert cmd.execute(args) == 1 * 0
            mock_creator.return_value.create.assert_called_once()

    def test_creator_failure_returns_1(self):
        cmd = make_cmd()
        args = parse(["-n", "demo", "-o", "com.example", "--no-interaction"])
        with patch("flutter_scaffold.commands.create.ProjectCreator") as mock_creator:
            mock_creator.return_value.create.return_value = False
            assert cmd.execute(args) == 1


class TestExecuteInteractive:
    def test_wizard_success(self):
        cmd = make_cmd()
        args = parse(["-n", "ignored"])
        fake_config = MagicMock()
        with patch("flutter_scaffold.commands.create.CreateWizard") as mock_wizard, patch(
            "flutter_scaffold.commands.create.ProjectCreator"
        ) as mock_creator:
            mock_wizard.return_value.run.return_value = fake_config
            mock_creator.return_value.create.return_value = True
            assert cmd.execute(args) == 0
        mock_wizard.return_value.run.assert_called_once()

    def test_wizard_cancelled_returns_1(self):
        cmd = make_cmd()
        args = parse(["-n", "ignored"])
        with patch("flutter_scaffold.commands.create.CreateWizard") as mock_wizard, patch(
            "flutter_scaffold.commands.create.ProjectCreator"
        ) as mock_creator:
            mock_wizard.return_value.run.return_value = None
            assert cmd.execute(args) == 1
            mock_creator.assert_not_called()


class TestBuildConfig:
    def test_defaults(self):
        cmd = make_cmd()
        args = parse(["-n", "demo", "-o", "com.example", "--no-interaction"])
        config = cmd._build_config(args)
        assert config.name == "demo"
        assert config.organization == "com.example"
        assert config.display_name == "Demo"  # TitleCase 去空格
        assert config.version == "1.0.0+1"
        assert config.platforms == ["windows", "linux", "macos", "web"]
        assert config.uac_level == "asInvoker"
        assert config.template == "base_mvvm"
        assert config.modules == []
        assert config.auto_deps is True
        assert config.verify_analyze is True
        assert config.network_probe is True
        assert config.dry_run is False
        assert config.no_interaction is True

    def test_explicit_values(self):
        cmd = make_cmd()
        args = parse(
            [
                "-n",
                "my_app",
                "-o",
                "com.test",
                "-p",
                "D:/out",
                "--display-name",
                "My App",
                "--version",
                "2.0.0+3",
                "--platforms",
                "android,ios",
                "--modules",
                "m1,m2",
                "--icon",
                "icon.png",
                "--no-network-probe",
            ]
        )
        config = cmd._build_config(args)
        assert config.path == "D:/out"
        assert config.display_name == "My App"
        assert config.version == "2.0.0+3"
        assert config.platforms == ["android", "ios"]
        assert config.modules == ["m1", "m2"]
        assert config.icon_path == "icon.png"
        assert config.network_probe is False
