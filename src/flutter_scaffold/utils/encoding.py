# 终端编码探测（仅供诊断/日志，不改写入路径）

import sys


def _is_console_tty() -> bool:
    """判断底层控制台是否为 TTY（与写入侧保持同一流对象：sys.__stdout__）"""
    stream = sys.__stdout__
    return hasattr(stream, "isatty") and stream.isatty()


def get_console_codepage() -> int | None:
    """返回 Windows 控制台代码页；非 Windows / 非 TTY 返回 None

    仅在 stdout 连接到真实控制台时，才以控制台代码页为准；
    若 stdout 被重定向（管道/文件），返回 None，调用方应回退到流自身的编码。
    """
    if sys.platform != "win32":
        return None
    if not _is_console_tty():
        return None
    try:
        import ctypes

        return ctypes.windll.kernel32.GetConsoleOutputCP()
    except Exception:
        return None


def get_console_encoding() -> str:
    """返回建议的输出编码名（仅供 diagnostics/logging）

    映射规则：
      - CP 65001 → "utf-8"
      - CP 936   → "gbk"
      - 其他正代码页 → "cp{cp}"
      - 未知/非 TTY/非 Windows → sys.__stdout__.encoding 或 "utf-8"

    注意：此函数仅用于日志/诊断，**不建议直接用于 stream.reconfigure()**。
    实际写入路径继续走现有的 GBKSafeWriter / Console 抽象。
    """
    cp = get_console_codepage()
    if cp == 65001:  # noqa: PLR2004
        return "utf-8"
    if cp == 936:  # noqa: PLR2004
        return "gbk"
    if cp and cp > 0:
        return f"cp{cp}"
    return sys.__stdout__.encoding or "utf-8"
