#!/usr/bin/env python3
"""utils/filesystem.py 覆盖率提升测试 - 目标 60%+

覆盖：ensure_dir、copy_dir（ignore/缺失源/覆盖）、write_file/read_file、
find_files（递归/非递归）、pick_folder_gui 与 pick_file_gui 的
tkinter/zenity/osascript 降级链（全 mock，无真实窗口）。
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from flutter_scaffold.utils.filesystem import (
    copy_dir,
    ensure_dir,
    find_files,
    pick_file_gui,
    pick_folder_gui,
    read_file,
    write_file,
)


class TestEnsureDir:
    def test_creates_nested(self, tmp_path):
        result = ensure_dir(tmp_path / "a" / "b" / "c")
        assert result.is_dir()
        assert result == tmp_path / "a" / "b" / "c"

    def test_idempotent(self, tmp_path):
        d = ensure_dir(tmp_path / "x")
        assert ensure_dir(d) == d


class TestCopyDir:
    def _make_src(self, root: Path) -> Path:
        src = root / "src"
        (src / "sub").mkdir(parents=True)
        (src / "keep.txt").write_text("keep", encoding="utf-8")
        (src / "skip.log").write_text("skip", encoding="utf-8")
        (src / "sub" / "data.txt").write_text("data", encoding="utf-8")
        (src / "sub" / "skip.log").write_text("skip2", encoding="utf-8")
        return src

    def test_basic_copy(self, tmp_path):
        src = self._make_src(tmp_path)
        dst = tmp_path / "dst"
        copy_dir(src, dst)
        assert (dst / "keep.txt").read_text(encoding="utf-8") == "keep"
        assert (dst / "sub" / "data.txt").exists()

    def test_ignore_patterns(self, tmp_path):
        src = self._make_src(tmp_path)
        dst = tmp_path / "dst"
        copy_dir(src, dst, ignore_patterns=["*.log"])
        assert (dst / "keep.txt").exists()
        assert not (dst / "skip.log").exists()
        assert not (dst / "sub" / "skip.log").exists()

    def test_missing_src_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            copy_dir(tmp_path / "no_such", tmp_path / "dst")

    def test_dirs_exist_ok_overwrite(self, tmp_path):
        src = self._make_src(tmp_path)
        dst = tmp_path / "dst"
        dst.mkdir()
        (dst / "keep.txt").write_text("old", encoding="utf-8")
        copy_dir(src, dst)
        assert (dst / "keep.txt").read_text(encoding="utf-8") == "keep"


class TestReadWrite:
    def test_write_creates_parents(self, tmp_path):
        target = tmp_path / "a" / "b" / "file.txt"
        write_file(target, "hello", encoding="utf-8")
        assert target.read_text(encoding="utf-8") == "hello"

    def test_read_file(self, tmp_path):
        f = tmp_path / "f.txt"
        f.write_text("content", encoding="utf-8")
        assert read_file(f, encoding="utf-8") == "content"


class TestFindFiles:
    def test_recursive(self, tmp_path):
        (tmp_path / "a" / "b").mkdir(parents=True)
        (tmp_path / "a" / "b" / "x.dart").write_text("", encoding="utf-8")
        (tmp_path / "y.dart").write_text("", encoding="utf-8")
        found = find_files(tmp_path, "*.dart")
        assert len(found) == 2

    def test_non_recursive(self, tmp_path):
        (tmp_path / "a").mkdir()
        (tmp_path / "a" / "x.dart").write_text("", encoding="utf-8")
        (tmp_path / "y.dart").write_text("", encoding="utf-8")
        found = find_files(tmp_path, "*.dart", recursive=False)
        assert len(found) == 1
        assert found[0].name == "y.dart"


class TestPickFolderGui:
    def test_tkinter_path(self, tmp_path):
        with patch("tkinter.Tk") as mock_tk, patch(
            "tkinter.filedialog.askdirectory", return_value="C:/picked"
        ):
            result = pick_folder_gui("选择目录", str(tmp_path))
        assert result == "C:/picked"
        mock_tk.return_value.withdraw.assert_called()

    def test_tkinter_falls_to_zenity(self, tmp_path):
        with patch("tkinter.Tk", side_effect=Exception("no display")), patch(
            "shutil.which", return_value="/usr/bin/zenity"
        ), patch(
            "flutter_scaffold.utils.filesystem.subprocess.check_output",
            return_value="C:/zenity_dir\n",
        ):
            result = pick_folder_gui("选择目录")
        assert result == "C:/zenity_dir"

    def test_all_fail_returns_none(self):
        with patch("tkinter.Tk", side_effect=Exception("no display")), patch(
            "flutter_scaffold.utils.filesystem.subprocess.check_output",
            side_effect=Exception("no zenity"),
        ):
            assert pick_folder_gui("选择目录") is None


class TestPickFileGui:
    def test_tkinter_path(self):
        with patch("tkinter.Tk"), patch(
            "tkinter.filedialog.askopenfilename", return_value="C:/file.png"
        ):
            result = pick_file_gui("选择文件")
        assert result == "C:/file.png"

    def test_cancelled_returns_none(self):
        with patch("tkinter.Tk"), patch("tkinter.filedialog.askopenfilename", return_value=""):
            assert pick_file_gui("选择文件") is None

    def test_exception_returns_none(self):
        with patch("tkinter.Tk", side_effect=Exception("no display")):
            assert pick_file_gui("选择文件") is None


class TestOsascriptBranch:
    def test_darwin_uses_osascript(self):
        with patch("tkinter.Tk", side_effect=Exception("no display")), patch(
            "sys.platform", "darwin"
        ), patch("shutil.which", return_value="/usr/bin/osascript"), patch(
            "flutter_scaffold.utils.filesystem.subprocess.check_output",
            return_value="/Volumes/Proj\n",
        ):
            result = pick_folder_gui("选择目录")
        assert result == "/Volumes/Proj"
