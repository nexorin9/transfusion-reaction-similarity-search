"""统一日志管理模块"""

import logging
import sys
from pathlib import Path
from typing import Optional


class Logger:
    """统一日志管理器"""

    _instances: dict = {}
    _default_level = logging.INFO

    @classmethod
    def get_logger(cls, name: str, level: Optional[int] = None) -> logging.Logger:
        """获取日志记录器

        Args:
            name: 日志记录器名称（通常为模块名）
            level: 日志级别，默认 INFO

        Returns:
            logging.Logger 实例
        """
        if name in cls._instances:
            return cls._instances[name]

        logger = logging.getLogger(name)
        logger.setLevel(level or cls._default_level)
        logger.handlers.clear()

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        console_formatter = logging.Formatter(
            '\033[92m[%(asctime)s]\033[0m \033[96m[%(levelname)s]\033[0m \033[93m[%(name)s]\033[0m %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # 文件处理器（可选）
        log_dir = Path("logs")
        if log_dir.exists():
            file_handler = logging.FileHandler(
                log_dir / "transfusion_search.log",
                encoding="utf-8"
            )
            file_handler.setLevel(logging.DEBUG)
            file_formatter = logging.Formatter(
                '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

        cls._instances[name] = logger
        return logger

    @classmethod
    def set_level(cls, level: int) -> None:
        """设置默认日志级别

        Args:
            level: 日志级别（DEBUG/INFO/WARNING/ERROR）
        """
        cls._default_level = level
        for logger in cls._instances.values():
            logger.setLevel(level)

    @classmethod
    def debug(cls, name: str, message: str) -> None:
        """记录 DEBUG 级别日志"""
        cls.get_logger(name).debug(message)

    @classmethod
    def info(cls, name: str, message: str) -> None:
        """记录 INFO 级别日志"""
        cls.get_logger(name).info(message)

    @classmethod
    def warning(cls, name: str, message: str) -> None:
        """记录 WARNING 级别日志"""
        cls.get_logger(name).warning(message)

    @classmethod
    def error(cls, name: str, message: str) -> None:
        """记录 ERROR 级别日志"""
        cls.get_logger(name).error(message)


def get_logger(name: str) -> logging.Logger:
    """便捷函数：获取日志记录器

    Args:
        name: 日志记录器名称（通常为模块名）

    Returns:
        logging.Logger 实例
    """
    return Logger.get_logger(name)
