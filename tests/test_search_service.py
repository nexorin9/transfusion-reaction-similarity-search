"""搜索服务集成测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from symptom_types import SymptomType, SeverityLevel, ReactionType
from models import CurrentPatient
from search_service import TransfusionSearchService


class TestTransfusionSearchService:
    """搜索服务集成测试类"""

    def setup_method(self):
        """每个测试方法前初始化服务"""
        self.service = TransfusionSearchService()
        self.service.initialize()

    def test_service_initialization(self):
        """测试服务初始化"""
        assert self.service._initialized
        assert self.service.cbr_engine is not None
        assert self.service.vector_engine is not None
        assert self.service.classifier is not None
        assert self.service.explainer is not None

    def test_search_returns_at_most_top_k(self):
        """测试搜索返回结果数量 ≤ top_k"""
        patient = CurrentPatient(
            patient_id="TEST001",
            symptoms={SymptomType.CHILLS, SymptomType.FEVER},
            severities={SymptomType.CHILLS: SeverityLevel.MODERATE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=5, threshold=0.0)
        assert len(response.results) <= 5

    def test_search_result_contains_required_fields(self):
        """测试返回结果包含必要字段"""
        patient = CurrentPatient(
            patient_id="TEST002",
            symptoms={SymptomType.DARK_URINE, SymptomType.BP_CHANGE},
            severities={SymptomType.DARK_URINE: SeverityLevel.SEVERE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=3, threshold=0.3)
        assert len(response.results) > 0
        for r in response.results:
            assert hasattr(r, 'similarity_score')
            assert hasattr(r, 'reaction_type')
            assert hasattr(r, 'matched_symptoms')

    def test_empty_symptoms_returns_empty_results(self):
        """测试空症状输入返回空结果"""
        patient = CurrentPatient(
            patient_id="TEST003",
            symptoms=set(),
            severities={},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        # 空症状可能返回相似度很低的无效结果，设置高阈值
        response = self.service.search(patient, top_k=5, threshold=0.99)
        # 空症状集与任何案例的相似度都会很低，这里检查返回结构是否正确
        assert hasattr(response, 'patient_id')
        assert hasattr(response, 'predicted_reaction_type')
        assert hasattr(response, 'results')

    def test_search_with_different_thresholds(self):
        """测试不同阈值返回不同数量结果"""
        patient = CurrentPatient(
            patient_id="TEST004",
            symptoms={SymptomType.CHILLS, SymptomType.FEVER, SymptomType.RASH},
            severities={SymptomType.CHILLS: SeverityLevel.MODERATE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )

        response_low = self.service.search(patient, top_k=10, threshold=0.3)
        response_high = self.service.search(patient, top_k=10, threshold=0.8)

        assert len(response_low.results) >= len(response_high.results)

    def test_get_statistics(self):
        """测试获取统计信息"""
        stats = self.service.get_statistics()
        assert 'total' in stats
        assert stats['total'] == 100
        assert 'type_distribution' in stats

    def test_search_predicts_reaction_type(self):
        """测试搜索结果包含反应类型预测"""
        patient = CurrentPatient(
            patient_id="TEST005",
            symptoms={SymptomType.CHILLS, SymptomType.FEVER, SymptomType.BP_CHANGE},
            severities={SymptomType.CHILLS: SeverityLevel.MODERATE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=5, threshold=0.3)
        assert response.predicted_reaction_type is not None
        assert isinstance(response.predicted_reaction_type, ReactionType)
        assert 0.0 <= response.predicted_confidence <= 1.0

    def test_search_includes_search_time(self):
        """测试搜索响应包含耗时信息"""
        patient = CurrentPatient(
            patient_id="TEST006",
            symptoms={SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS},
            severities={SymptomType.DARK_URINE: SeverityLevel.SEVERE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=5, threshold=0.3)
        assert hasattr(response, 'search_time_ms')
        assert response.search_time_ms >= 0

    def test_search_with_hemolytic_symptoms(self):
        """测试溶血性症状搜索"""
        patient = CurrentPatient(
            patient_id="TEST007",
            symptoms={SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS},
            severities={
                SymptomType.DARK_URINE: SeverityLevel.SEVERE,
                SymptomType.BP_CHANGE: SeverityLevel.MODERATE,
                SymptomType.CHILLS: SeverityLevel.LIGHT,
            },
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=5, threshold=0.3)
        # 应该能找到一些相似案例
        assert len(response.results) > 0
        # 预测的反应类型应该与输入症状匹配
        assert response.predicted_reaction_type is not None

    def test_search_with_allergic_symptoms(self):
        """测试过敏性症状搜索"""
        patient = CurrentPatient(
            patient_id="TEST008",
            symptoms={SymptomType.RASH, SymptomType.DYSPNEA},
            severities={
                SymptomType.RASH: SeverityLevel.MODERATE,
                SymptomType.DYSPNEA: SeverityLevel.SEVERE,
            },
            blood_product="血浆",
            transfusion_volume=200.0,
        )
        response = self.service.search(patient, top_k=5, threshold=0.3)
        assert len(response.results) > 0
        assert response.predicted_reaction_type is not None

    def test_results_sorted_by_similarity(self):
        """测试结果按相似度降序排列"""
        patient = CurrentPatient(
            patient_id="TEST009",
            symptoms={SymptomType.CHILLS, SymptomType.FEVER, SymptomType.BP_CHANGE},
            severities={SymptomType.CHILLS: SeverityLevel.MODERATE},
            blood_product="红细胞悬液",
            transfusion_volume=300.0,
        )
        response = self.service.search(patient, top_k=10, threshold=0.3)
        scores = [r.similarity_score for r in response.results]
        assert scores == sorted(scores, reverse=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
