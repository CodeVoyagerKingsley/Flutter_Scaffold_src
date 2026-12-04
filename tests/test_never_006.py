#!/usr/bin/env python3
"""test_never_006.py - NEVER-006 看门狗测试

NEVER-006: 不要在 utils/icons.py 或其他模块中使用未导入的标准库

现象：使用 `json.dumps()` 但文件头部未 `import json`。
后果：`NameError: name 'json' is not defined`，图标生成功能不可用。
正确做法：文件顶部补全所有标准库导入。

看门狗验证：
1. 所有 .py 文件中使用的标准库模块必须在文件顶部导入
2. 精确匹配模块用法（排除注释、字符串字面量、其他词汇的子串）
"""

import ast
import tokenize
import io
import re
from pathlib import Path


ROOT = Path(__file__).parent.parent
SRC = ROOT / "src" / "flutter_scaffold"


def get_imported_modules(content: str) -> set:
    """提取文件中已导入的模块名（仅顶层绝对导入）"""
    imports = set()
    try:
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.level == 0:  # 仅绝对导入
                    imports.add(node.module.split(".")[0])
    except SyntaxError:
        pass
    return imports


def strip_comments_and_strings(content: str) -> str:
    """移除注释和字符串字面量，仅保留代码结构"""
    result = []
    try:
        tokens = tokenize.generate_tokens(io.StringIO(content).readline)
        for tok_type, tok_string, _, _, _ in tokens:
            if tok_type not in (tokenize.COMMENT, tokenize.STRING):
                result.append(tok_string)
    except (tokenize.TokenError, StopIteration):
        # fallback: 简单正则去除注释和字符串
        content = re.sub(r"#.*", "", content)
        content = re.sub(r'""".*?"""', "", content, flags=re.DOTALL)
        content = re.sub(r"'''.*?'''", "", content, flags=re.DOTALL)
        content = re.sub(r'"[^"]*"', "", content)
        content = re.sub(r"'[^']*'", "", content)
        return content
    return "".join(result)


# 精确匹配模块用法：模块名.属性、模块名.函数、import 模块、from 模块 import
STDLIB_USAGE_PATTERNS = {
    "json": [r"\bjson\.", r"\bimport\s+json\b", r"\bfrom\s+json\s+import"],
    "re": [r"\bre\.", r"\bimport\s+re\b", r"\bfrom\s+re\s+import"],
    "os": [r"\bos\.", r"\bimport\s+os\b", r"\bfrom\s+os\s+import"],
    "sys": [r"\bsys\.", r"\bimport\s+sys\b", r"\bfrom\s+sys\s+import"],
    "pathlib": [r"\bPath\(", r"\bpathlib\.", r"\bimport\s+pathlib\b", r"\bfrom\s+pathlib\s+import"],
    "typing": [r"\btyping\.", r"\bimport\s+typing\b", r"\bfrom\s+typing\s+import"],
    "datetime": [r"\bdatetime\.", r"\bimport\s+datetime\b", r"\bfrom\s+datetime\s+import"],
    "subprocess": [r"\bsubprocess\.", r"\bimport\s+subprocess\b", r"\bfrom\s+subprocess\s+import"],
    "shutil": [r"\bshutil\.", r"\bimport\s+shutil\b", r"\bfrom\s+shutil\s+import"],
    "tempfile": [r"\btempfile\.", r"\bimport\s+tempfile\b", r"\bfrom\s+tempfile\s+import"],
    "hashlib": [r"\bhashlib\.", r"\bimport\s+hashlib\b", r"\bfrom\s+hashlib\s+import"],
    "base64": [r"\bbase64\.", r"\bimport\s+base64\b", r"\bfrom\s+base64\s+import"],
    "uuid": [r"\buuid\.", r"\bimport\s+uuid\b", r"\bfrom\s+uuid\s+import"],
    "collections": [
        r"\bcollections\.",
        r"\bimport\s+collections\b",
        r"\bfrom\s+collections\s+import",
    ],
    "itertools": [r"\bitertools\.", r"\bimport\s+itertools\b", r"\bfrom\s+itertools\s+import"],
    "functools": [r"\bfunctools\.", r"\bimport\s+functools\b", r"\bfrom\s+functools\s+import"],
    "dataclasses": [
        r"\bdataclasses\.",
        r"\bimport\s+dataclasses\b",
        r"\bfrom\s+dataclasses\s+import",
        r"@dataclass\b",
    ],
    "enum": [r"\benum\.", r"\bimport\s+enum\b", r"\bfrom\s+enum\s+import", r"\bEnum\b"],
    "contextlib": [r"\bcontextlib\.", r"\bimport\s+contextlib\b", r"\bfrom\s+contextlib\s+import"],
    "argparse": [r"\bargparse\.", r"\bimport\s+argparse\b", r"\bfrom\s+argparse\s+import"],
    "configparser": [
        r"\bconfigparser\.",
        r"\bimport\s+configparser\b",
        r"\bfrom\s+configparser\s+import",
    ],
    "yaml": [r"\byaml\.", r"\bimport\s+yaml\b", r"\bfrom\s+yaml\s+import"],
    "importlib": [r"\bimportlib\.", r"\bimport\s+importlib\b", r"\bfrom\s+importlib\s+import"],
    "inspect": [r"\binspect\.", r"\bimport\s+inspect\b", r"\bfrom\s+inspect\s+import"],
    "textwrap": [r"\btextwrap\.", r"\bimport\s+textwrap\b", r"\bfrom\s+textwrap\s+import"],
    "string": [r"\bstring\.", r"\bimport\s+string\b", r"\bfrom\s+string\s+import"],
    "math": [r"\bmath\.", r"\bimport\s+math\b", r"\bfrom\s+math\s+import"],
    "random": [r"\brandom\.", r"\bimport\s+random\b", r"\bfrom\s+random\s+import"],
    "time": [r"\btime\.", r"\bimport\s+time\b", r"\bfrom\s+time\s+import"],
    "threading": [r"\bthreading\.", r"\bimport\s+threading\b", r"\bfrom\s+threading\s+import"],
    "asyncio": [r"\basyncio\.", r"\bimport\s+asyncio\b", r"\bfrom\s+asyncio\s+import"],
    "logging": [r"\blogging\.", r"\bimport\s+logging\b", r"\bfrom\s+logging\s+import"],
    "warnings": [r"\bwarnings\.", r"\bimport\s+warnings\b", r"\bfrom\s+warnings\s+import"],
    "traceback": [r"\btraceback\.", r"\bimport\s+traceback\b", r"\bfrom\s+traceback\s+import"],
    "signal": [r"\bsignal\.", r"\bimport\s+signal\b", r"\bfrom\s+signal\s+import"],
    "platform": [r"\bplatform\.", r"\bimport\s+platform\b", r"\bfrom\s+platform\s+import"],
    "socket": [r"\bsocket\.", r"\bimport\s+socket\b", r"\bfrom\s+socket\s+import"],
    "ssl": [r"\bssl\.", r"\bimport\s+ssl\b", r"\bfrom\s+ssl\s+import"],
    "http": [r"\bhttp\.", r"\bimport\s+http\b", r"\bfrom\s+http\s+import"],
    "urllib": [r"\burllib\.", r"\bimport\s+urllib\b", r"\bfrom\s+urllib\s+import"],
    "email": [r"\bemail\.", r"\bimport\s+email\b", r"\bfrom\s+email\s+import"],
    "html": [r"\bhtml\.", r"\bimport\s+html\b", r"\bfrom\s+html\s+import"],
    "xml": [r"\bxml\.", r"\bimport\s+xml\b", r"\bfrom\s+xml\s+import"],
    "csv": [r"\bcsv\.", r"\bimport\s+csv\b", r"\bfrom\s+csv\s+import"],
    "sqlite3": [r"\bsqlite3\.", r"\bimport\s+sqlite3\b", r"\bfrom\s+sqlite3\s+import"],
    "pickle": [r"\bpickle\.", r"\bimport\s+pickle\b", r"\bfrom\s+pickle\s+import"],
    "copy": [r"\bcopy\.", r"\bimport\s+copy\b", r"\bfrom\s+copy\s+import"],
    "pprint": [r"\bpprint\.", r"\bimport\s+pprint\b", r"\bfrom\s+pprint\s+import"],
    "io": [r"\bio\.", r"\bimport\s+io\b", r"\bfrom\s+io\s+import"],
    "statistics": [r"\bstatistics\.", r"\bimport\s+statistics\b", r"\bfrom\s+statistics\s+import"],
    "decimal": [r"\bdecimal\.", r"\bimport\s+decimal\b", r"\bfrom\s+decimal\s+import"],
    "fractions": [r"\bfractions\.", r"\bimport\s+fractions\b", r"\bfrom\s+fractions\s+import"],
    "numbers": [r"\bnumbers\.", r"\bimport\s+numbers\b", r"\bfrom\s+numbers\s+import"],
    "pathlib": [r"\bpathlib\.", r"\bimport\s+pathlib\b", r"\bfrom\s+pathlib\s+import"],
    "typing_extensions": [
        r"\btyping_extensions\.",
        r"\bimport\s+typing_extensions\b",
        r"\bfrom\s+typing_extensions\s+import",
    ],
}


def find_stdlib_usages(content: str) -> set:
    """查找文件中实际使用的标准库模块（排除注释、字符串字面量、词汇子串）"""
    # 先去除注释和字符串字面量
    code_only = strip_comments_and_strings(content)
    used = set()
    for mod, patterns in STDLIB_USAGE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, code_only):
                used.add(mod)
                break
    return used


def get_imported_modules(content: str) -> set:
    """提取文件中已导入的模块名（仅顶层绝对导入）"""
    imports = set()
    try:
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.level == 0:  # 仅绝对导入
                    imports.add(node.module.split(".")[0])
    except SyntaxError:
        pass
    return imports


def test_no_missing_stdlib_imports():
    """所有源文件使用的标准库必须已导入"""
    violations = []

    for py_file in SRC.rglob("*.py"):
        if "test_" in py_file.name or "__pycache__" in str(py_file):
            continue

        try:
            content = py_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        if len(content.strip()) < 50:
            continue

        imported = get_imported_modules(content)
        used = find_stdlib_usages(content)

        for mod in used:
            if mod not in imported:
                if mod in ("__future__", "__main__", "builtins", "typing"):
                    continue
                violations.append(
                    {
                        "file": str(py_file.relative_to(ROOT)),
                        "module": mod,
                    }
                )

    assert not violations, f"发现 {len(violations)} 处未导入标准库:\n" + "\n".join(
        f"  {v['file']}: 使用了 {v['module']} 但未导入" for v in violations
    )


def test_icons_py_has_json_import():
    """utils/icons.py 必须导入 json（历史 NEVER-006 触发点）"""
    icons_file = SRC / "utils" / "icons.py"
    content = icons_file.read_text(encoding="utf-8")

    assert (
        "import json" in content or "from json import" in content
    ), "icons.py 使用 json.dumps 但未导入 json"
    assert "json.dumps" in content or "json.loads" in content


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
