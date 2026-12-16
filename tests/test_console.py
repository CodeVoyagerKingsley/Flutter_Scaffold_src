#!/usr/bin/env python3
"""utils/console.py 覆盖率测试

覆盖：GBKSafeWriter 的直写/UTF-8 buffer/ASCII 兜底/非 str 直写/flush/__getattr__、
print_banner 渲染、print_error/success/warning/info 四件套、encoding 导入失败分支。
"""

import importlib
import sys
from unittest.mock import MagicMock, patch

import pytest

from flutter_scaffold.utils import console as console_mod
from flutter_scaffold.utils.console import (
    print_banner,
    print_error,
    print_info,
    print_success,
    print_warning,
)

if sys.platform == "win32":
    from flutter_scaffold.utils.console import GBKSafeWriter


def make_error(exc=UnicodeEncodeError("gbk", "t", 0, 1, "bad")):
    return exc


@pytest.mark.skipif(sys.platform != "win32", reason="GBKSafeWriter 仅在 win32 分支定义")
class TestGBKSafeWriter:
    def _writer(self, stream):
        return GBKSafeWriter(stream)

    def test_write_str_direct(self):
        stream = MagicMock()
        self._writer(stream).write("hello")
        stream.write.assert_called_once_with("hello")

    def test_write_non_str_passthrough(self):
        stream = MagicMock()
        self._writer(stream).write(b"raw-bytes")
        stream.write.assert_called_once_with(b"raw-bytes")

    def test_unicode_error_writes_utf8_buffer(self):
        """直写抛 UnicodeEncodeError → UTF-8 字节写进 buffer"""
        stream = MagicMock()
        stream.write.side_effect = [make_error(), None]  # 第一次直写失败，兜底写成功
        writer = self._writer(stream)
        writer.write("中文内容")
        # buffer.write 收到 UTF-8 编码字节
        stream.buffer.write.assert_called_once()
        args, _ = stream.buffer.write.call_args
        assert args[0] == "中文内容".encode()

    def test_unicode_error_no_buffer_uses_decoded(self):
        """无 buffer 属性 → 解码后经 stream.write 写出"""
        stream = MagicMock(spec=["write", "flush"])  # spec 限制：无 buffer
        stream.write.side_effect = [make_error(), None]
        writer = self._writer(stream)
        writer.write("中文内容")
        assert stream.write.call_count == 2

    def test_ascii_fallback_when_buffer_also_fails(self):
        """Buffer 写入也失败 → ASCII 替换兜底"""
        stream = MagicMock()
        stream.write.side_effect = [make_error(), None]  # 直写失败，兜底第二次成功
        stream.buffer.write.side_effect = Exception("buffer 也不行")
        writer = self._writer(stream)
        writer.write("中文内容⚠")
        # 最终写入的是 ASCII 安全文本
        second_args = stream.write.call_args_list[1][0][0]
        assert all(ord(ch) < 128 for ch in second_args)

    def test_flush_delegates(self):
        stream = MagicMock()
        self._writer(stream).flush()
        stream.flush.assert_called_once()

    def test_getattr_delegates(self):
        stream = MagicMock()
        stream.custom_attr = 42
        assert self._writer(stream).custom_attr == 42


class TestPrintHelpers:
    """print_* 四件套经真实 console 执行（不抛错即可）"""

    def test_print_banner(self):
        with patch("flutter_scaffold.utils.console.render_font") as mock_render:
            mock_render.return_value = " ####\n #   \n ####\n"
            print_banner()  # 不应抛出
        mock_render.assert_called_once()

    def test_print_error(self):
        print_error("出错了")  # L.get 前缀 + 消息

    def test_print_success(self):
        print_success("成功了")

    def test_print_warning(self):
        print_warning("注意了")

    def test_print_info(self):
        print_info("提示了")


class TestEncodingImportFailure:
    """encoding 模块导入失败 → 模块级 try/except 静默（NEVER-047 同类场景的作用域化示范）"""

    def test_reload_with_encoding_missing(self):
        # 注意：utils/__init__.py 的重导出使包属性 console 被实例遮蔽，
        # 必须经 sys.modules 取真正的模块对象
        module = sys.modules["flutter_scaffold.utils.console"]
        original_console = module.console
        try:
            with patch.dict(sys.modules, {"flutter_scaffold.utils.encoding": None}):
                importlib.reload(module)  # 导入失败被 except 吞掉
            # 恢复正常加载
            importlib.reload(module)
        finally:
            # reload 会新建 console 实例——还原原实例，避免下游
            # （如 test_creators_project 的身份断言）被模块级污染（NEVER-047 教训）
            module.console = original_console
        assert module.console is original_console
