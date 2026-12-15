#!/usr/bin/env python3
"""templates/loader.py 覆盖率测试

覆盖：load_template 的三条路径——模板命中（返回 TemplateEngine 且回写 config.template）、
未命中（None）、默认 templates_root 路径推导。
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

from flutter_scaffold.templates.loader import load_template


class TestLoadTemplate:
    def test_found_returns_engine_and_sets_template(self):
        config = MagicMock()
        mock_manager = MagicMock()
        mock_manager.get_template.return_value = MagicMock()  # 模板命中

        with patch(
            "flutter_scaffold.templates.loader.TemplateManager", return_value=mock_manager
        ) as mock_tm, patch("flutter_scaffold.templates.loader.TemplateEngine") as mock_engine:
            result = load_template("base_mvvm", config, templates_root="T")

        mock_tm.assert_called_once_with(Path("T"))
        mock_manager.get_template.assert_called_once_with("base_mvvm")
        assert config.template == "base_mvvm"  # 命中后回写
        mock_engine.assert_called_once_with(config)
        assert result is mock_engine.return_value

    def test_not_found_returns_none(self):
        config = MagicMock()
        mock_manager = MagicMock()
        mock_manager.get_template.return_value = None  # 未命中

        with patch("flutter_scaffold.templates.loader.TemplateManager", return_value=mock_manager):
            result = load_template("nonexistent", config, templates_root="T")

        assert result is None
        # 未命中时不应回写 template 名
        assert config.template != "nonexistent"

    def test_default_templates_root_derived(self):
        """templates_root=None → 取 loader.py 同级的 ../templates"""
        config = MagicMock()
        mock_manager = MagicMock()
        mock_manager.get_template.return_value = MagicMock()

        with patch(
            "flutter_scaffold.templates.loader.TemplateManager", return_value=mock_manager
        ) as mock_tm, patch("flutter_scaffold.templates.loader.TemplateEngine"):
            load_template("base_mvvm", config)  # 不传 root

        called_path = mock_tm.call_args[0][0]
        assert Path(called_path).name == "templates"
