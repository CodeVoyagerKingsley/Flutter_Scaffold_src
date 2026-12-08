#!/usr/bin/env python3
"""pytest 配置 - 预先 mock InquirerPy"""

import sys
import types
from unittest.mock import MagicMock

# 在任何测试导入之前 mock InquirerPy
for mod in list(sys.modules.keys()):
    if "InquirerPy" in mod:
        del sys.modules[mod]

mock_inquirer = MagicMock()
mock_inquirer.text = MagicMock()
mock_inquirer.secret = MagicMock()
mock_inquirer.select = MagicMock()
mock_inquirer.checkbox = MagicMock()
mock_inquirer.confirm = MagicMock()

mock_base = MagicMock()
mock_base.control = MagicMock()
mock_base.control.Choice = MagicMock()

mock_validator = MagicMock()
mock_validator.PathValidator = MagicMock()

inquirer_pkg = types.ModuleType("InquirerPy")
inquirer_pkg.inquirer = mock_inquirer
inquirer_pkg.base = mock_base
inquirer_pkg.validator = mock_validator

sys.modules["InquirerPy"] = inquirer_pkg
sys.modules["InquirerPy.base"] = mock_base
sys.modules["InquirerPy.base.control"] = mock_base.control
sys.modules["InquirerPy.validator"] = mock_validator
