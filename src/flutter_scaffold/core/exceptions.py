# 自定义异常类


class ScaffoldError(Exception):
    """脚手架基础异常"""

    def __init__(self, message: str, code: str = "SCAFFOLD_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


class TemplateError(ScaffoldError):
    """模板相关错误"""

    def __init__(self, message: str, template_name: str = ""):
        super().__init__(message, "TEMPLATE_ERROR")
        self.template_name = template_name


class ValidationError(ScaffoldError):
    """验证错误"""

    def __init__(self, message: str, field: str = ""):
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field


class TemplateNotFoundError(TemplateError):
    """模板未找到"""

    def __init__(self, template_name: str):
        super().__init__(f"模板不存在: {template_name}", template_name)


class ValidationError(ScaffoldError):
    """验证错误"""

    def __init__(self, message: str, field: str = ""):
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field


class TemplateRenderError(TemplateError):
    """模板渲染错误"""

    def __init__(self, message: str, template_file: str = ""):
        super().__init__(message, template_file)


class CommandError(ScaffoldError):
    """命令执行错误"""

    def __init__(self, message: str, command: str = "", return_code: int = -1):
        super().__init__(message, "COMMAND_ERROR")
        self.command = command
        self.return_code = return_code


class DependencyError(ScaffoldError):
    """依赖错误"""

    def __init__(self, message: str, package: str = ""):
        super().__init__(message, "DEPENDENCY_ERROR")
        self.package = package


class FilesystemError(ScaffoldError):
    """文件系统错误"""

    def __init__(self, message: str, path: str = ""):
        super().__init__(message, "FILESYSTEM_ERROR")
        self.path = path


class UserCancelledError(ScaffoldError):
    """用户取消操作"""

    def __init__(self, message: str = "用户取消操作"):
        super().__init__(message, "USER_CANCELLED")
