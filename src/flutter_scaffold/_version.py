# 版本号单一真相源：version.txt (项目根目录)
# 所有版本号变更只改 version.txt，其它文件由 sync_version.py 自动同步
# 此文件由 sync_version.py 根据 version.txt 自动生成

import pathlib

_VERSION_FILE = pathlib.Path(__file__).parent.parent.parent / "version.txt"
__version__ = (
    _VERSION_FILE.read_text(encoding="utf-8").strip() if _VERSION_FILE.exists() else "1.2.0"
)
__version_tuple__ = tuple(map(int, __version__.split(".")))
__version_info__ = (*__version_tuple__, "final", 0)  # PEP 440 兼容
