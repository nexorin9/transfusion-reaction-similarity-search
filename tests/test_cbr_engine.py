"""CBR引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
import numpy as np
from symptom_types import SymptomType, SeverityLevel, ReactionType
from data_adapter import DataAdapter
from cbr_engine import CBREngine
from models import ReactionCase


class TestCBREngine:
    """CBR引擎测试类"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.adapter = DataAdapter()
        self.cases = self.adapter.load_reaction_cases()
        self.engine = CBREngine()
        self.engine.fit(self.cases)

    def test_fit_creates_correct_matrix_shape(self):
        """测试fit()后向量矩阵形状正确（n_cases × 8）"""
        assert self.engine.case_vectors is not None
        assert self.engine.case_vectors.shape == (len(self.cases), 8), \
            f"矩阵形状应为({len(self.cases)}, 8)，实际为{self.engine.case_vectors.shape}"

    def test_search_returns_at_most_top_k(self):
        """测试search()返回数量 ≤ top_k"""
        patient_vec = np.ones(8, dtype=np.float32)
        results = self.engine.search(patient_vec, top_k=5, threshold=0.0)
        assert len(results) <= 5, f"结果数量应≤5，实际为{len(results)}"

    def test_search_returns_results_sorted_by_similarity(self):
        """测试search()返回结果按相似度降序排列"""
        patient_vec = np.ones(8, dtype=np.float32)
        results = self.engine.search(patient_vec, top_k=10, threshold=0.0)
        scores = [score for _, score in results]
        assert scores == sorted(scores, reverse=True), "结果应按相似度降序排列"

    def test_threshold_filters_results(self):
        """测试阈值过滤（threshold=0.9时返回更少结果）"""
        patient_vec = np.ones(8, dtype=np.float32)

        results_low = self.engine.search(patient_vec, top_k=20, threshold=0.0)
        results_high = self.engine.search(patient_vec, top_k=20, threshold=0.9)

        assert len(results_high) <= len(results_low), \
            "高阈值应返回不多于低阈值的结果"

    def test_search_requires_fitted_engine(self):
        """测试未拟合引擎抛出异常"""
        new_engine = CBREngine()
        patient_vec = np.ones(8, dtype=np.float32)
        with pytest.raises(RuntimeError, match="未拟合"):
            new_engine.search(patient_vec)

    def test_empty_cases_handling(self):
        """测试空案例列表处理"""
        new_engine = CBREngine()
        new_engine.fit([])
        assert new_engine.get_case_count() == 0
        assert not new_engine.is_fitted()

    def test_get_case_count(self):
        """测试获取案例数量"""
        assert self.engine.get_case_count() == len(self.cases)

    def test_is_fitted(self):
        """测试引擎拟合状态"""
        assert self.engine.is_fitted()
        new_engine = CBREngine()
        assert not new_engine.is_fitted()

    def test_search_with_exclusion(self):
        """测试排除特定案例的检索"""
        patient_vec = np.ones(8, dtype=np.float32)

        # 获取一些案例ID用于排除
        exclude_ids = [self.cases[0].case_id, self.cases[1].case_id]

        results = self.engine.search(patient_vec, top_k=10, threshold=0.0)
        results_excluded = self.engine.search_with_exclusion(
            patient_vec, exclude_ids, top_k=10, threshold=0.0
        )

        # 排除后的结果不应包含被排除的案例
        excluded_case_ids = {cid for cid in exclude_ids}
        result_ids = {case.case_id for case, _ in results_excluded}
        assert len(excluded_case_ids & result_ids) == 0, "不应返回被排除的案例"

    def test_compute_similarity(self):
        """测试相似度计算方法"""
        vec1 = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        vec2 = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        vec3 = np.array([0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])

        sim_same = self.engine._compute_similarity(vec1, vec2)
        sim_diff = self.engine._compute_similarity(vec1, vec3)

        assert abs(sim_same - 1.0) < 0.0001, "相同向量相似度应为1"
        assert sim_same > sim_diff, "相同向量相似度应大于不同向量"

    def test_real_symptom_search(self):
        """测试真实症状检索"""
        # 使用与溶血性反应相关的症状
        patient_symptoms = [SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS]
        patient_severities = {
            SymptomType.DARK_URINE: SeverityLevel.SEVERE,
            SymptomType.BP_CHANGE: SeverityLevel.MODERATE,
            SymptomType.CHILLS: SeverityLevel.LIGHT,
        }
        patient_vector = self.engine.vector_engine.symptom_to_vector(
            patient_symptoms, patient_severities
        )

        results = self.engine.search(patient_vector, top_k=5, threshold=0.5)

        # 应该有结果返回
        assert len(results) > 0, "应返回相似案例"
        # 排序验证
        scores = [score for _, score in results]
        assert scores == sorted(scores, reverse=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
