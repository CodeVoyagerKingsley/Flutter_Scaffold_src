# 常量、语言包、默认值

import os
import sys

# 工具元信息
__tool_name__ = "flutter_scaffold"
__short_name__ = "fsc"
__version__ = "1.0.0"
__author__ = "Kingsley|Kaixin9611"

# 自动检测语言
def detect_language() -> str:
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

CURRENT_LANG = detect_language()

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
        "press_enter": "按 Enter 键继续...",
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
        "press_enter": "Press Enter to continue...",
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

CURRENT_LANG = detect_language()
L = LANG[CURRENT_LANG]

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