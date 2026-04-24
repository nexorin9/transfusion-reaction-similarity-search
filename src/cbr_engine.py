"""基于 KNN 的案例检索引擎 (Case-Based Reasoning)"""

import numpy as np
from typing import List, Optional, Tuple
from sklearn.metrics.pairwise import cosine_similarity

from models import ReactionCase
from symptom_vector_engine import SymptomVectorEngine
from logger import get_logger

# 获取日志记录器
logger = get_logger("CBREngine")


class CBREngine:
    """案例检索引擎 - 使用余弦相似度进行 KNN 检索"""

    def __init__(self, vector_engine: Optional[SymptomVectorEngine] = None):
        """初始化 CBR 引擎

        Args:
            vector_engine: 症状向量引擎（可选，默认创建新实例）
        """
        self.vector_engine = vector_engine or SymptomVectorEngine()
        self.case_vectors: Optional[np.ndarray] = None
        self.cases: List[ReactionCase] = []
        self._fitted = False

    def fit(self, cases: List[ReactionCase]) -> None:
        """将历史案例集构建为向量矩阵

        Args:
            cases: ReactionCase 列表
        """
        self.cases = cases
        if not cases:
            self.case_vectors = None
            self._fitted = False
            return

        # 构建向量矩阵
        self.case_vectors = []
        for case in cases:
            vec = self.vector_engine.symptom_to_vector(
                list(case.symptoms),
                case.severities
            )
            self.case_vectors.append(vec)

        self.case_vectors = np.array(self.case_vectors)
        self._fitted = True
        logger.info(f"已构建 {len(cases)} 个案例的向量库，矩阵形状: {self.case_vectors.shape}")

    def search(self, patient_vector: np.ndarray, top_k: int = 5,
               threshold: float = 0.7) -> List[Tuple[ReactionCase, float]]:
        """KNN 相似度检索

        Args:
            patient_vector: 患者症状向量（应已归一化）
            top_k: 返回前 K 个最相似案例
            threshold: 相似度阈值，低于此值的案例被过滤

        Returns:
            [(ReactionCase, similarity_score)] 列表，按相似度降序排列
        """
        if not self._fitted or self.case_vectors is None:
            raise RuntimeError("CBR引擎未拟合，请先调用 fit()")

        if len(self.cases) == 0:
            return []

        # 计算余弦相似度
        patient_vec_2d = patient_vector.reshape(1, -1)
        similarities = cosine_similarity(patient_vec_2d, self.case_vectors)[0]

        # 获取排序后的索引
        sorted_indices = np.argsort(similarities)[::-1]

        results = []
        for idx in sorted_indices:
            score = float(similarities[idx])
            if score < threshold:
                break
            if len(results) >= top_k:
                break
            results.append((self.cases[idx], score))

        return results

    def _compute_similarity(self, query_vector: np.ndarray,
                           case_vector: np.ndarray) -> float:
        """计算两个向量的余弦相似度

        Args:
            query_vector: 查询向量
            case_vector: 案例向量

        Returns:
            余弦相似度 (0.0-1.0)
        """
        return float(cosine_similarity(
            query_vector.reshape(1, -1),
            case_vector.reshape(1, -1)
        )[0][0])

    def get_case_count(self) -> int:
        """获取已加载的案例数量"""
        return len(self.cases)

    def is_fitted(self) -> bool:
        """检查引擎是否已拟合"""
        return self._fitted

    def search_with_exclusion(self, patient_vector: np.ndarray,
                              exclude_case_ids: List[str],
                              top_k: int = 5,
                              threshold: float = 0.7) -> List[Tuple[ReactionCase, float]]:
        """检索并排除指定案例（用于交叉验证）

        Args:
            patient_vector: 患者症状向量
            exclude_case_ids: 需要排除的案例ID列表
            top_k: 返回前K个
            threshold: 相似度阈值

        Returns:
            排除后的检索结果
        """
        if not self._fitted:
            raise RuntimeError("CBR引擎未拟合")

        # 构建排除掩码
        exclude_set = set(exclude_case_ids)
        valid_indices = [
            i for i, case in enumerate(self.cases)
            if case.case_id not in exclude_set
        ]

        if not valid_indices:
            return []

        # 提取有效向量
        valid_vectors = self.case_vectors[valid_indices]
        valid_cases = [self.cases[i] for i in valid_indices]

        # 计算相似度
        patient_vec_2d = patient_vector.reshape(1, -1)
        similarities = cosine_similarity(patient_vec_2d, valid_vectors)[0]

        # 排序
        sorted_indices = np.argsort(similarities)[::-1]

        results = []
        for idx in sorted_indices:
            score = float(similarities[idx])
            if score < threshold:
                break
            if len(results) >= top_k:
                break
            results.append((valid_cases[idx], score))

        return results
