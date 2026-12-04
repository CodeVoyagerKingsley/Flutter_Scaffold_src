# Utils module

from .console import console, print_banner, print_error, print_success, print_warning, print_info
from .filesystem import ensure_dir, copy_dir, write_file, read_file, find_files
from .prompts import (
    prompt_input,
    prompt_password,
    prompt_select,
    prompt_checkbox,
    prompt_confirm,
    prompt_path,
    prompt_file,
    confirm_overwrite,
)
from .subprocess import run_cmd, run_cmd_stream, check_tool_installed
from .validation import (
    validate_project_name,
    validate_reverse_domain,
    validate_version,
    validate_path,
    validate_url,
    to_pascal_case,
    to_snake_case,
)
from .icons import generate_icons
from .filesystem import pick_folder_gui, pick_file_gui
from .network import (
    Region,
    SourceType,
    Source,
    ProbeAttempt,
    ProbeResult,
    FailureReason,
    ProbeCache,
    RegionDetector,
    HTTPProbe,
    NetworkProbe,
    probe_network,
    setup_network_env,
)
from .flutter_version import (
    get_flutter_dependency_versions,
    get_flutter_version,
    get_flutter_version_obj,
    FlutterVersionResolver,
    FlutterVersion,
)

__all__ = [
    "console",
    "print_banner",
    "print_error",
    "print_success",
    "print_warning",
    "print_info",
    "ensure_dir",
    "copy_dir",
    "write_file",
    "read_file",
    "find_files",
    "prompt_input",
    "prompt_password",
    "prompt_select",
    "prompt_checkbox",
    "prompt_confirm",
    "prompt_path",
    "prompt_file",
    "confirm_overwrite",
    "run_cmd",
    "run_cmd_stream",
    "check_tool_installed",
    "validate_project_name",
    "validate_reverse_domain",
    "validate_version",
    "validate_path",
    "validate_url",
    "to_pascal_case",
    "to_snake_case",
    "generate_icons",
    "pick_folder_gui",
    "pick_file_gui",
    # network module exports
    "Region",
    "SourceType",
    "Source",
    "ProbeAttempt",
    "ProbeResult",
    "FailureReason",
    "ProbeCache",
    "RegionDetector",
    "HTTPProbe",
    "NetworkProbe",
    "probe_network",
    "setup_network_env",
    # flutter_version module exports
    "get_flutter_dependency_versions",
    "get_flutter_version",
    "get_flutter_version_obj",
    "FlutterVersionResolver",
    "FlutterVersion",
]
