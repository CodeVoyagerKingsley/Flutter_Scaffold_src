# 常量、语言包、默认值

import os
import sys
from pathlib import Path

# 工具元信息
__tool_name__ = "flutter_scaffold"
__short_name__ = "fsc"
__version__ = "1.0.2"
__author__ = "Kingsley|Kaixin9611"

# 配置文件路径：~/.flutter_scaffold/config.yaml
def _get_config_path() -> Path:
    home = Path.home()
    config_dir = home / ".flutter_scaffold"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "config.yaml"

# 读取配置文件中的语言设置
def _load_config_language() -> str | None:
    try:
        import yaml
        config_path = _get_config_path()
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data and "language" in data:
                    lang = data["language"]
                    if lang in ("zh", "en"):
                        return lang
    except Exception:
        pass
    return None

# 保存语言设置到配置文件
def save_language(lang: str) -> bool:
    """持久化语言设置到 ~/.flutter_scaffold/config.yaml"""
    if lang not in ("zh", "en"):
        return False
    try:
        import yaml
        config_path = _get_config_path()
        data = {}
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                loaded = yaml.safe_load(f)
                if loaded:
                    data = loaded
        data["language"] = lang
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True)
        return True
    except Exception:
        return False

# 自动检测语言（系统级兜底）
def _detect_system_language() -> str:
    if os.name == "nt":
        try:
            import ctypes
            if ctypes.windll.kernel32.GetUserDefaultUILanguage() == 2052:
                return "zh"
        except Exception:
            pass
    elif os.environ.get("LANG", "").startswith("zh"):
        return "zh"
    return "en"

# 获取当前语言：配置文件 > 系统检测 > 英文
def get_current_language() -> str:
    # 优先级：配置文件 > 系统检测 > 英文
    config_lang = _load_config_language()
    if config_lang:
        return config_lang
    return _detect_system_language()

# 语言包
LANG = {
    "zh": {
        "banner_author": "by Kingsley|Kaixin9611",
        "select_mode": "请选择操作模式",
        "menu_create": "创建新项目",
        "menu_patch": "修改现有项目",
        "menu_verify": "验收检查",
        "menu_doctor": "环境体检",
        "menu_help": "查看帮助",
        "menu_exit": "退出",
        "menu_language": "语言 / Language",
        "language_select": "请选择语言 / Select Language",
        "language_zh": "[CN] 中文 (简体)",
        "language_en": "[EN] English",
        "language_back": "返回上一步",
        "language_changed": "语言已切换为：{lang}",
        "project_name": "项目名称",
        "project_path": "保存位置",
        "organization": "组织标识符 (反向域名, 如 com.kingsley)",
        "display_name": "应用显示名称",
        "version": "版本号",
        "platforms": "目标平台",
        "uac_level": "Windows UAC 权限级别",
        "uac_asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
        "uac_highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
        "uac_requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
        "icon_path": "应用图标源文件",
        "template_select": "选择模板",
        "modules_select": "启用模块 (空格选中，回车确认)",
        "auto_deps": "自动安装依赖",
        "verify_analyze": "创建后自动 analyze 零容忍",
        "gui_path": "使用 GUI 文件夹选择",
        "no_interaction": "非交互模式",
        "dry_run": "仅预览，不落盘",
        "confirm_overwrite": "目标目录已存在，是否覆盖？",
        "creating": "正在创建项目...",
        "rendering": "渲染模板",
        "running_create": "执行 flutter create",
        "installing_deps": "安装依赖",
        "running_analyze": "运行 flutter analyze",
        "done": "完成！",
        "cancelled": "已取消",
        "error": "错误",
        "warning": "警告",
        "success": "成功",
        "error_prefix": "错误",
        "success_prefix": "成功",
        "warning_prefix": "警告",
        "info_prefix": "信息",
        "press_enter": "按 Enter 键继续...",
        "doctor_select_mode": "请选择扫描模式：",
        "doctor_normal": "1. 普通扫描",
        "doctor_deep": "2. 深度扫描（需管理员权限）",
        "doctor_back": "3. 返回上一步",
        "doctor_done_normal": "系统环境体检已完成，请选择后续操作：",
        "doctor_done_deep": "深度扫描已完成，请选择后续操作：",
        "doctor_exit": "1. 退出",
        "doctor_back_action": "2. 返回上一步",
        "doctor_bye": "再见",
        "doctor_panel_title": "环境体检",
        "doctor_deep_scan_start": "启动深度扫描（需要管理员权限）...",
        "doctor_deep_scan_error": "深度扫描子进程错误: {}",
        "doctor_deep_scan_timeout": "深度扫描超时",
        "doctor_deep_scan_fail": "深度扫描启动失败: {}",
        "doctor_deep_results_title": "=== 深度扫描结果 (系统级) ===",
        "doctor_system_path": "系统 PATH",
        "doctor_system_tools_title": "系统级工具",
        "doctor_system_tools_cols": ["工具", "状态", "版本"],
        "doctor_system_tool_installed": "[+] 已安装",
        "doctor_system_tool_not_found": "[-] 未找到",
        "doctor_system_tool_error": "[-] 错误",
        "doctor_vs_installations_title": "Visual Studio 安装",
        "doctor_vs_cols": ["版本", "路径", "产品"],
        "doctor_errors_title": "错误",
        "doctor_found_flutter": "找到 flutter: {}",
        "doctor_found_msbuild": "找到 msbuild: {}",
        "doctor_found_adb": "找到 adb: {}",
        "doctor_found_ninja": "找到 ninja: {}",
        "doctor_found_dart_flutter": "找到 dart (Flutter SDK): {}",
        "doctor_found_dart": "找到 dart: {}",
        "doctor_dart_not_found": "未找到 dart，将尝试系统 PATH",
        "doctor_checks_title": "环境检查",
        "doctor_checks_cols": ["工具", "状态", "版本/路径", "必需"],
        "doctor_status_installed": "[+] 已安装",
        "doctor_status_missing": "[-] 缺失",
        "doctor_status_optional": "[!] 可选",
        "doctor_req_yes": "是",
        "doctor_req_no": "否",
        "doctor_all_ok": "所有必需工具已就绪",
        "doctor_missing_tools": "缺少必需工具，请安装后重试",
        "doctor_arg_deep_scan": "深度扫描（需要管理员权限，读取系统环境变量 HKLM、扫描系统级工具）",
        "doctor_debug_adb_not_found": "DEBUG: shutil.which 未找到 adb",
        "doctor_debug_no_android_home": "DEBUG: 未设置 ANDROID_HOME/ANDROID_SDK_ROOT",
        "doctor_debug_common_path": "DEBUG: 常见路径 {} 存在={}",
        "doctor_debug_scan_path": "DEBUG: 开始遍历 PATH 查找 adb...",
        "doctor_debug_path_item": "DEBUG: PATH[{}] = {}",
        "doctor_debug_direct_hit": "DEBUG: 直接命中 {}",
        "doctor_debug_platform_tools_hit": "DEBUG: platform-tools 降级命中 {}",
        "doctor_debug_dir_name_hit": "DEBUG: 目录名推断命中 {}",
        "doctor_debug_path_done": "DEBUG: 遍历完 {} 个 PATH 目录，未找到 adb",
        "doctor_tool_flutter": "Flutter SDK",
        "doctor_tool_dart": "Dart SDK",
        "doctor_tool_git": "Git",
        "doctor_tool_pillow": "Pillow (图标生成)",
        "doctor_tool_cmake": "CMake",
        "doctor_tool_ninja": "Ninja",
        "doctor_tool_vs_build": "Visual Studio Build Tools",
        "doctor_tool_adb": "adb (platform-tools)",
        "doctor_tool_xcode": "Xcode 命令行工具",
        "uac_levels": {
            "asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
            "highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
            "requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
        },
        "platforms_list": {
            "windows": "Windows",
            "linux": "Linux",
            "macos": "macOS",
            "ios": "iOS",
            "android": "Android",
            "web": "Web",
        },
        "modules_list": {
            "core": "核心架构 (Provider/Routing/Theme/FFI/Utils/Widgets)",
            "springboard": "SpringBoardFolder 组件库",
            "splash": "零白屏启动序列",
            "auth": "登录/鉴权 (生物识别/三页向导/密码强度)",
            "dashboard": "密码列表 + 详情面板",
            "categories": "Win11 已固定区风格",
            "windows_cpp": "Windows 原生层 (Runner.rc/Manifest/CMakeLists)",
        },
    },
    "en": {
        "banner_author": "by Kingsley|Kaixin9611",
        "select_mode": "Select operation mode",
        "menu_create": "Create New Project",
        "menu_patch": "Patch Existing Project",
        "menu_verify": "Verify (Analyze)",
        "menu_doctor": "Environment Doctor",
        "menu_help": "Show Help",
        "menu_exit": "Exit",
        "menu_language": "Language / 语言",
        "language_select": "Select Language / 请选择语言",
        "language_zh": "[CN] Chinese (Simplified)",
        "language_en": "[EN] English",
        "language_back": "Back",
        "language_changed": "Language changed to: {lang}",
        "project_name": "Project Name",
        "project_path": "Save Location",
        "organization": "Organization (reverse domain, e.g. com.kingsley)",
        "display_name": "Application Display Name",
        "version": "Version",
        "platforms": "Target Platforms (comma separated)",
        "uac_level": "Windows UAC Level",
        "uac_asInvoker": "asInvoker (default, no UAC prompt, standard user)",
        "uac_highestAvailable": "highestAvailable (elevate if admin, standard if user)",
        "uac_requireAdministrator": "requireAdministrator (force admin, UAC prompt on launch)",
        "icon_path": "App Icon Source File",
        "template_select": "Select Template",
        "modules_select": "Enable Modules (space to select, enter to confirm)",
        "auto_deps": "Auto install dependencies",
        "verify_analyze": "Run analyze after create (zero tolerance)",
        "gui_path": "Use GUI folder picker",
        "no_interaction": "Non-interactive mode",
        "dry_run": "Preview only, no write",
        "confirm_overwrite": "Target directory exists. Overwrite?",
        "creating": "Creating project...",
        "rendering": "Rendering templates",
        "running_create": "Running flutter create",
        "installing_deps": "Installing dependencies",
        "running_analyze": "Running flutter analyze",
        "done": "Done!",
        "cancelled": "Cancelled",
        "error": "Error",
        "warning": "Warning",
        "success": "Success",
        "error_prefix": "Error",
        "success_prefix": "Success",
        "warning_prefix": "Warning",
        "info_prefix": "Info",
        "press_enter": "Press Enter to continue...",
        "doctor_select_mode": "Select scan mode:",
        "doctor_normal": "1. Normal scan",
        "doctor_deep": "2. Deep scan (requires admin)",
        "doctor_back": "3. Back",
        "doctor_done_normal": "System check completed. Select next action:",
        "doctor_done_deep": "Deep scan completed. Select next action:",
        "doctor_exit": "1. Exit",
        "doctor_back_action": "2. Back",
        "doctor_bye": "Goodbye",
        "doctor_panel_title": "Environment Check",
        "doctor_deep_scan_start": "Starting deep scan (requires admin)...",
        "doctor_deep_scan_error": "Deep scan subprocess error: {}",
        "doctor_deep_scan_timeout": "Deep scan timeout",
        "doctor_deep_scan_fail": "Deep scan startup failed: {}",
        "doctor_deep_results_title": "=== Deep Scan Results (System) ===",
        "doctor_system_path": "System PATH",
        "doctor_system_tools_title": "System Tools",
        "doctor_system_tools_cols": ["Tool", "Status", "Version"],
        "doctor_system_tool_installed": "[+] Installed",
        "doctor_system_tool_not_found": "[-] Not Found",
        "doctor_system_tool_error": "[-] Error",
        "doctor_vs_installations_title": "Visual Studio Installations",
        "doctor_vs_cols": ["Version", "Path", "Product"],
        "doctor_errors_title": "Errors",
        "doctor_found_flutter": "Found flutter: {}",
        "doctor_found_msbuild": "Found msbuild: {}",
        "doctor_found_adb": "Found adb: {}",
        "doctor_found_ninja": "Found ninja: {}",
        "doctor_found_dart_flutter": "Found dart (Flutter SDK): {}",
        "doctor_found_dart": "Found dart: {}",
        "doctor_dart_not_found": "Dart not found, will try system PATH",
        "doctor_checks_title": "Environment Check",
        "doctor_checks_cols": ["Tool", "Status", "Version/Path", "Required"],
        "doctor_status_installed": "[+] Installed",
        "doctor_status_missing": "[-] Missing",
        "doctor_status_optional": "[!] Optional",
        "doctor_req_yes": "Yes",
        "doctor_req_no": "No",
        "doctor_all_ok": "All required tools ready",
        "doctor_missing_tools": "Missing required tools, please install and retry",
        "doctor_arg_deep_scan": "Deep scan (requires admin, reads HKLM system env, scans system tools)",
        "doctor_debug_adb_not_found": "DEBUG: shutil.which did not find adb",
        "doctor_debug_no_android_home": "DEBUG: ANDROID_HOME/ANDROID_SDK_ROOT not set",
        "doctor_debug_common_path": "DEBUG: Common path {} exists={}",
        "doctor_debug_scan_path": "DEBUG: Starting PATH traversal to find adb...",
        "doctor_debug_path_item": "DEBUG: PATH[{}] = {}",
        "doctor_debug_direct_hit": "DEBUG: Direct hit {}",
        "doctor_debug_platform_tools_hit": "DEBUG: platform-tools fallback hit {}",
        "doctor_debug_dir_name_hit": "DEBUG: Directory name inference hit {}",
        "doctor_debug_path_done": "DEBUG: Completed {} PATH directories, adb not found",
        "doctor_tool_flutter": "Flutter SDK",
        "doctor_tool_dart": "Dart SDK",
        "doctor_tool_git": "Git",
        "doctor_tool_pillow": "Pillow (图标生成)",
        "doctor_tool_cmake": "CMake",
        "doctor_tool_ninja": "Ninja",
        "doctor_tool_vs_build": "Visual Studio Build Tools",
        "doctor_tool_adb": "adb (platform-tools)",
        "doctor_tool_xcode": "Xcode Command Line Tools",
        "uac_levels": {
            "asInvoker": "asInvoker (default, no UAC prompt, standard user)",
            "highestAvailable": "highestAvailable (elevate if admin, standard if user)",
            "requireAdministrator": "requireAdministrator (force admin, UAC prompt on launch)",
        },
        "platforms_list": {
            "windows": "Windows",
            "linux": "Linux",
            "macos": "macOS",
            "ios": "iOS",
            "android": "Android",
            "web": "Web",
        },
        "modules_list": {
            "core": "Core Architecture (Provider/Routing/Theme/FFI/Utils/Widgets)",
            "springboard": "SpringBoardFolder Component Library",
            "splash": "Zero White Screen Splash Sequence",
            "auth": "Auth (Biometric/3-step Wizard/Password Strength)",
            "dashboard": "Password List + Detail Pane",
            "categories": "Win11 Pinned Section Style",
            "windows_cpp": "Windows Native Layer (Runner.rc/Manifest/CMakeLists)",
        },
    }
}

# 向后兼容：提供函数获取当前语言
def get_current_lang() -> str:
    """获取当前语言代码 (zh/en)"""
    return get_current_language()

def get_lang_dict() -> dict:
    """获取当前语言的完整语言包字典"""
    return LANG[get_current_language()]

# 兼容旧代码：L 支持 L[key] 和 L.get(key) 访问
class _LangProxy:
    def __getitem__(self, key):
        return get_lang_dict()[key]
    def get(self, key, default=None):
        return get_lang_dict().get(key, default)
    def __contains__(self, key):
        return key in get_lang_dict()
    def __iter__(self):
        return iter(get_lang_dict())
    def keys(self):
        return get_lang_dict().keys()
    def values(self):
        return get_lang_dict().values()
    def items(self):
        return get_lang_dict().items()

L = _LangProxy()

# CURRENT_LANG 作为只读属性访问（兼容旧代码 import CURRENT_LANG）
# 实际使用时应调用 get_current_lang()
class _CurrentLangProxy:
    def __str__(self):
        return get_current_language()
    def __repr__(self):
        return f"CURRENT_LANG({get_current_language()})"
    def __eq__(self, other):
        return get_current_language() == other

CURRENT_LANG = _CurrentLangProxy()

# 平台选择选项
PLATFORM_CHOICES = [
    ("windows", "Windows"),
    ("linux", "Linux"),
    ("macos", "macOS"),
    ("ios", "iOS"),
    ("android", "Android"),
    ("web", "Web"),
]

# UAC 级别选项
UAC_LEVELS = {
    "asInvoker": "asInvoker (默认, 不弹 UAC, 普通权限)",
    "highestAvailable": "highestAvailable (管理员则提权, 普通则不提)",
    "requireAdministrator": "requireAdministrator (强制管理员, 启动弹 UAC)",
}

# UAC 级别选项（英文）
UAC_LEVELS_EN = {
    "asInvoker": "asInvoker (default, no UAC prompt, standard user)",
    "highestAvailable": "highestAvailable (elevate if admin, standard if user)",
    "requireAdministrator": "requireAdministrator (force admin, UAC prompt on launch)",
}

# 默认平台
DEFAULT_PLATFORMS = ["windows", "linux", "macos", "web"]