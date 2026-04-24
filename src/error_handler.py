"""错误处理模块 - 统一的异常定义和全局异常处理器"""

import functools
import sys
import traceback
from typing import Any, Callable, Optional, List

from logger import get_logger

logger = get_logger("error_handler")


class TransfusionSearchError(Exception):
    """输血反应相似性搜索系统错误基类"""

    error_type: str = "TransfusionSearchError"
    suggestion: str = "请联系系统管理员"

    def __init__(self, message: str, suggestion: Optional[str] = None):
        """初始化错误

        Args:
            message: 错误消息
            suggestion: 可操作建议（可选）
        """
        self.message = message
        if suggestion:
            self.suggestion = suggestion
        super().__init__(self.format_message())

    def format_message(self) -> str:
        """格式化完整错误消息

        Returns:
            格式化的错误消息，包含类型、消息和建议
        """
        return f"[{self.error_type}] {self.message}\n建议: {self.suggestion}"

    def to_dict(self) -> dict:
        """转换为字典格式

        Returns:
            错误信息的字典表示
        """
        return {
            "error_type": self.error_type,
            "message": self.message,
            "suggestion": self.suggestion
        }


class ConfigError(TransfusionSearchError):
    """配置相关错误"""
    error_type: str = "ConfigError"
    suggestion: str = "请检查 config.yaml 配置文件是否正确"


class DataError(TransfusionSearchError):
    """数据加载或处理错误"""
    error_type: str = "DataError"
    suggestion: str = "请检查数据文件格式是否正确"


class ValidationError(TransfusionSearchError):
    """数据验证错误"""
    error_type: str = "ValidationError"
    suggestion: str = "请检查输入数据是否完整且格式正确"


class SearchError(TransfusionSearchError):
    """搜索相关错误"""
    error_type: str = "SearchError"
    suggestion: str = "请检查搜索参数是否正确"


# 各类别详细错误子类
class ConfigLoadError(ConfigError):
    """配置加载错误"""
    error_type: str = "ConfigLoadError"
    suggestion: str = "请检查 config.yaml 文件是否存在且格式正确"


class ConfigValidationError(ConfigError):
    """配置验证错误"""
    error_type: str = "ConfigValidationError"
    suggestion: str = "请检查 config.yaml 中的必填字段和值是否完整"


class DataLoadError(DataError):
    """数据加载错误"""
    error_type: str = "DataLoadError"
    suggestion: str = "请检查数据文件路径是否正确"


class DataParseError(DataError):
    """数据解析错误"""
    error_type: str = "DataParseError"
    suggestion: str = "请检查数据文件格式是否为有效的 JSON"


class PatientValidationError(ValidationError):
    """患者数据验证错误"""
    error_type: str = "PatientValidationError"
    suggestion: str = "请检查患者数据是否包含必填字段"


class CaseValidationError(ValidationError):
    """历史案例数据验证错误"""
    error_type: str = "CaseValidationError"
    suggestion: str = "请检查历史案例数据格式是否正确"


class VectorBuildError(SearchError):
    """向量构建错误"""
    error_type: str = "VectorBuildError"
    suggestion: str = "请检查症状数据是否有效"


class RetrievalError(SearchError):
    """检索引擎错误"""
    error_type: str = "RetrievalError"
    suggestion: str = "请检查是否已加载历史案例数据"


class ClassifierError(SearchError):
    """分类器错误"""
    error_type: str = "ClassifierError"
    suggestion: str = "请检查分类规则配置是否正确"


def error_handler(func: Callable) -> Callable:
    """全局异常处理器装饰器

    捕获函数执行中的异常，输出用户友好的错误提示，
    并记录详细错误日志。对于 TransfusionSearchError，
    输出红色错误提示和可操作建议；对于其他异常，
    输出详细堆栈信息。

    Args:
        func: 需要装饰的函数

    Returns:
        装饰后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except TransfusionSearchError as e:
            # 已知的业务异常，输出友好提示并直接退出
            logger.error(f"{e.error_type}: {e.message}")
            print(f"\033[91m错误: {e.message}\033[0m", file=sys.stderr)
            print(f"\033[93m建议: {e.suggestion}\033[0m", file=sys.stderr)
            sys.exit(1)
        except FileNotFoundError as e:
            # 文件不存在错误
            logger.error(f"FileNotFoundError: {e}")
            filename = e.filename if e.filename else str(e)
            print(f"\033[91m错误: 数据文件未找到: {filename}\033[0m", file=sys.stderr)
            print("\033[93m建议: 请检查文件路径是否正确\033[0m", file=sys.stderr)
            sys.exit(1)
        except ValueError as e:
            # 值解析错误
            logger.error(f"ValueError: {e}")
            print(f"\033[91m错误: 数据格式错误: {e}\033[0m", file=sys.stderr)
            print("\033[93m建议: 请检查数据格式是否正确\033[0m", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            # 未知异常，输出详细信息和堆栈
            logger.error(f"未知错误: {e}\n{traceback.format_exc()}")
            print(f"\033[91m系统错误: {e}\033[0m", file=sys.stderr)
            print("\033[93m建议: 请联系系统开发者\033[0m", file=sys.stderr)
            print("\n详细堆栈:", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)

    return wrapper


def format_error_list(errors: List[TransfusionSearchError]) -> str:
    """格式化错误列表

    Args:
        errors: 错误列表

    Returns:
        格式化的错误字符串
    """
    if not errors:
        return ""

    lines = ["错误汇总:"]
    for i, err in enumerate(errors, 1):
        lines.append(f"  {i}. [{err.error_type}] {err.message}")

    return "\n".join(lines)
