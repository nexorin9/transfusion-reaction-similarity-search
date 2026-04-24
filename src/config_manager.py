"""配置管理模块 - 统一加载、验证和管理系统配置"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List


class ConfigError(Exception):
    """配置相关错误基类"""
    pass


class ConfigLoadError(ConfigError):
    """配置加载错误"""
    pass


class ConfigValidationError(ConfigError):
    """配置验证错误"""
    pass


class ConfigManager:
    """配置管理器 - 统一管理应用程序配置"""

    # 必填顶层配置项
    REQUIRED_TOP_LEVEL_KEYS = ["symptom_types", "reaction_type_rules", "cbr"]

    # 必填 CBR 配置项
    REQUIRED_CBR_KEYS = ["default_threshold", "default_top_k"]

    # 必填症状类型配置项
    REQUIRED_SYMPTOM_KEYS = ["id", "name"]

    # 必填反应类型规则配置项
    REQUIRED_REACTION_RULE_KEYS = ["description"]

    def __init__(self, config_path: Optional[str] = None):
        """初始化配置管理器

        Args:
            config_path: 配置文件路径（可选）
        """
        self.config_path = config_path or self._get_default_config_path()
        self._config: Dict[str, Any] = {}
        self._loaded: bool = False

    def _get_default_config_path(self) -> str:
        """获取默认配置文件路径

        Returns:
            默认配置文件路径
        """
        # 优先查找项目根目录的 config.yaml
        current_dir = Path(__file__).parent
        project_root = current_dir.parent
        default_path = project_root / "config.yaml"
        if default_path.exists():
            return str(default_path)

        # 退而查找当前目录
        if Path("config.yaml").exists():
            return "config.yaml"

        return "config.yaml"

    def load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """加载配置文件

        Args:
            config_path: 配置文件路径（可选，会覆盖初始化时的路径）

        Returns:
            配置字典

        Raises:
            ConfigLoadError: 配置加载失败
        """
        if config_path:
            self.config_path = config_path

        config_file = Path(self.config_path)

        if not config_file.exists():
            raise ConfigLoadError(
                f"配置文件不存在: {self.config_path}。"
                f"请检查路径或创建 config.yaml"
            )

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
            self._loaded = True

        except yaml.YAMLError as e:
            raise ConfigLoadError(f"YAML 解析错误: {e}")
        except Exception as e:
            raise ConfigLoadError(f"配置文件加载失败: {e}")

        return self._config

    def validate_config(self) -> List[str]:
        """验证配置完整性

        Returns:
            错误信息列表（空列表表示验证通过）

        Raises:
            ConfigValidationError: 配置验证失败
        """
        errors: List[str] = []

        # 检查必填顶层键
        for key in self.REQUIRED_TOP_LEVEL_KEYS:
            if key not in self._config:
                errors.append(f"缺少必填配置项: {key}")

        # 检查症状类型
        if "symptom_types" in self._config:
            symptom_types = self._config["symptom_types"]
            if not isinstance(symptom_types, list):
                errors.append("symptom_types 必须是列表")
            else:
                for idx, st in enumerate(symptom_types):
                    if not isinstance(st, dict):
                        errors.append(f"symptom_types[{idx}] 必须是字典")
                        continue
                    for key in self.REQUIRED_SYMPTOM_KEYS:
                        if key not in st:
                            errors.append(f"symptom_types[{idx}] 缺少必填字段: {key}")

        # 检查 CBR 配置
        if "cbr" in self._config:
            cbr_config = self._config["cbr"]
            if not isinstance(cbr_config, dict):
                errors.append("cbr 必须是字典")
            else:
                for key in self.REQUIRED_CBR_KEYS:
                    if key not in cbr_config:
                        errors.append(f"cbr 缺少必填配置: {key}")

                # 验证阈值范围
                if "default_threshold" in cbr_config:
                    threshold = cbr_config["default_threshold"]
                    if not isinstance(threshold, (int, float)) or not (0 <= threshold <= 1):
                        errors.append("cbr.default_threshold 必须是 0-1 之间的数字")

                # 验证 top_k 范围
                if "default_top_k" in cbr_config:
                    top_k = cbr_config["default_top_k"]
                    if not isinstance(top_k, int) or top_k < 1:
                        errors.append("cbr.default_top_k 必须是正整数")

        # 检查反应类型规则
        if "reaction_type_rules" in self._config:
            rules = self._config["reaction_type_rules"]
            if not isinstance(rules, dict):
                errors.append("reaction_type_rules 必须是字典")
            else:
                for rt_name, rt_config in rules.items():
                    if not isinstance(rt_config, dict):
                        errors.append(f"reaction_type_rules.{rt_name} 必须是字典")
                        continue
                    for key in self.REQUIRED_REACTION_RULE_KEYS:
                        if key not in rt_config:
                            errors.append(f"reaction_type_rules.{rt_name} 缺少必填字段: {key}")

        if errors:
            raise ConfigValidationError(
                f"配置验证失败，共 {len(errors)} 个错误:\n" +
                "\n".join(f"  - {err}" for err in errors)
            )

        return errors

    def get_config(self) -> Dict[str, Any]:
        """获取当前配置字典

        Returns:
            配置字典副本
        """
        if not self._loaded:
            self.load_config()
        return self._config.copy()

    def get(self, key: str, default: Any = None) -> Any:
        """获取指定配置项

        Args:
            key: 配置键（支持点号分隔的嵌套键，如 'cbr.default_threshold'）
            default: 默认值

        Returns:
            配置值或默认值
        """
        if not self._loaded:
            self.load_config()

        # 支持点号分隔的嵌套访问
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def reload(self) -> Dict[str, Any]:
        """重新加载配置（热更新）

        Returns:
            重新加载后的配置字典
        """
        self._loaded = False
        self._config = {}
        return self.load_config()

    def is_loaded(self) -> bool:
        """检查配置是否已加载

        Returns:
            是否已加载
        """
        return self._loaded

    def get_symptom_types(self) -> List[Dict[str, Any]]:
        """获取症状类型列表

        Returns:
            症状类型配置列表
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("symptom_types", [])

    def get_cbr_config(self) -> Dict[str, Any]:
        """获取 CBR 配置

        Returns:
            CBR 配置字典
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("cbr", {})

    def get_reaction_rules(self) -> Dict[str, Any]:
        """获取反应类型规则

        Returns:
            反应类型规则字典
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("reaction_type_rules", {})

    def get_vector_config(self) -> Dict[str, Any]:
        """获取向量引擎配置

        Returns:
            向量引擎配置字典
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("vector", {})

    def get_report_config(self) -> Dict[str, Any]:
        """获取报告配置

        Returns:
            报告配置字典
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("report", {})

    def get_data_config(self) -> Dict[str, Any]:
        """获取数据配置

        Returns:
            数据配置字典
        """
        if not self._loaded:
            self.load_config()
        return self._config.get("data", {})


# 全局默认配置管理器实例
_default_manager: Optional[ConfigManager] = None


def get_default_manager() -> ConfigManager:
    """获取全局默认配置管理器实例

    Returns:
        ConfigManager 单例
    """
    global _default_manager
    if _default_manager is None:
        _default_manager = ConfigManager()
    return _default_manager