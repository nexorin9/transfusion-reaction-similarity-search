"""症状向量构建引擎 - 将症状列表转换为可计算的数值向量"""

import numpy as np
import yaml
from pathlib import Path
from typing import List, Dict, Set, Optional

from symptom_types import SymptomType, SeverityLevel
from logger import get_logger

logger = get_logger("SymptomVectorEngine")


class SymptomVectorEngine:
    """症状向量引擎 - 负责将症状转换为加权归一化向量"""

    # 默认症状权重（当 config.yaml 不可用时使用）
    DEFAULT_SYMPTOM_WEIGHTS = {
        SymptomType.CHILLS: 1.0,
        SymptomType.FEVER: 1.0,
        SymptomType.RASH: 1.0,
        SymptomType.BP_CHANGE: 1.2,
        SymptomType.HR_CHANGE: 1.0,
        SymptomType.DYSPNEA: 1.3,
        SymptomType.NAUSEA: 0.8,
        SymptomType.DARK_URINE: 1.2,
    }

    # 严重程度权重倍数
    SEVERITY_MULTIPLIERS = {
        SeverityLevel.LIGHT: 0.5,
        SeverityLevel.MODERATE: 1.0,
        SeverityLevel.SEVERE: 1.5,
    }

    def __init__(self, config_path: Optional[str] = None):
        """初始化向量引擎

        Args:
            config_path: 配置文件路径（可选）
        """
        self.config_path = config_path
        self.symptom_weights = self.DEFAULT_SYMPTOM_WEIGHTS.copy()
        self.severity_multipliers = self.SEVERITY_MULTIPLIERS.copy()
        self.dimension = len(SymptomType)
        self._load_config()

    def _load_config(self) -> None:
        """从配置文件加载权重配置"""
        if self.config_path is None:
            return

        config_file = Path(self.config_path)
        if not config_file.exists():
            return

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            # 加载症状权重
            if 'symptom_types' in config:
                for st_config in config['symptom_types']:
                    st_id = st_config.get('id', '')
                    weight = st_config.get('default_weight', 1.0)
                    try:
                        st = SymptomType[st_id]
                        self.symptom_weights[st] = weight
                    except KeyError:
                        pass

            # 加载严重程度权重
            if 'severity_levels' in config:
                for sl_config in config['severity_levels']:
                    sl_id = sl_config.get('id', '')
                    multiplier = sl_config.get('weight_multiplier', 1.0)
                    try:
                        sl = SeverityLevel[sl_id]
                        self.severity_multipliers[sl] = multiplier
                    except KeyError:
                        pass

        except Exception as e:
            logger.warning(f"配置加载失败: {e}，使用默认权重")

    def build_vector(self, symptoms: Set[SymptomType],
                     severities: Optional[Dict[SymptomType, SeverityLevel]] = None) -> np.ndarray:
        """将症状列表转换为加权向量

        Args:
            symptoms: 症状类型集合
            severities: 症状严重程度映射（可选）

        Returns:
            numpy 数组，维度为 self.dimension (8)
        """
        vector = np.zeros(self.dimension, dtype=np.float32)

        for idx, st in enumerate(SymptomType):
            if st in symptoms:
                weight = self.symptom_weights.get(st, 1.0)

                # 如果提供了严重程度，应用严重程度权重
                if severities and st in severities:
                    severity = severities[st]
                    severity_mult = self.severity_multipliers.get(severity, 1.0)
                    weight *= severity_mult

                vector[idx] = weight

        return vector

    def normalize_vector(self, vector: np.ndarray) -> np.ndarray:
        """对向量进行 L2 归一化

        Args:
            vector: 输入向量

        Returns:
            L2 归一化后的向量
        """
        norm = np.linalg.norm(vector)
        if norm == 0:
            return vector
        return vector / norm

    def symptom_to_vector(self, symptoms: List[SymptomType],
                         severities: Optional[Dict[SymptomType, SeverityLevel]] = None) -> np.ndarray:
        """将症状列表转换为归一化加权向量

        这是主要入口方法，将症状列表转换为可用于相似度计算的向量。

        Args:
            symptoms: 症状类型列表
            severities: 症状严重程度映射（可选）

        Returns:
            L2 归一化后的加权向量
        """
        symptom_set = set(symptoms)
        vector = self.build_vector(symptom_set, severities)
        return self.normalize_vector(vector)

    def get_symptom_index(self, symptom: SymptomType) -> int:
        """获取症状类型对应的向量索引

        Args:
            symptom: 症状类型

        Returns:
            索引值 (0-7)
        """
        return list(SymptomType).index(symptom)

    def vector_to_symptoms(self, vector: np.ndarray,
                          threshold: float = 0.1) -> List[tuple]:
        """将向量转换回症状列表（反向操作，用于解释）

        Args:
            vector: 症状向量
            threshold: 阈值，低于此值的分量被视为无意义

        Returns:
            [(症状类型, 值)] 列表，按值降序排列
        """
        result = []
        for idx, st in enumerate(SymptomType):
            value = vector[idx]
            if value >= threshold:
                result.append((st, value))
        return sorted(result, key=lambda x: x[1], reverse=True)

    def compute_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """计算两个向量的余弦相似度

        Args:
            vec1: 向量1
            vec2: 向量2

        Returns:
            余弦相似度 (0.0-1.0)
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def get_weight_info(self) -> Dict[str, float]:
        """获取当前配置的权重信息

        Returns:
            权重信息字典
        """
        return {
            "symptom_weights": {st.value: w for st, w in self.symptom_weights.items()},
            "severity_multipliers": {sl.value: m for sl, m in self.severity_multipliers.items()},
        }
