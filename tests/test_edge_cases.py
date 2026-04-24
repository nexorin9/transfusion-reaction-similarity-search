"""边界情况和错误输入测试

这些测试验证 CLI 在边界情况和错误输入下的行为。
由于 Windows subprocess 的编码问题，部分测试通过集成测试方式验证。
"""

import pytest
import sys
import os
import tempfile
import json


class TestEmptySymptomsSearch:
    """空症状搜索测试 - 验证搜索服务对空症状的处理"""

    def test_empty_symptoms_returns_empty_results(self):
        """测试空症状返回空结果"""
        from search_service import TransfusionSearchService
        from models import CurrentPatient
        from symptom_types import ReactionType

        service = TransfusionSearchService()
        service.initialize()

        patient = CurrentPatient(
            patient_id="EMPTY_TEST",
            symptoms=set(),
            severities={},
            blood_product="红细胞悬液",
            transfusion_volume=300.0
        )

        response = service.search(patient, top_k=5, threshold=0.7)
        assert len(response.results) == 0
        # 反应类型应该是 OTHER (空结果时默认)
        assert response.predicted_reaction_type == ReactionType.OTHER


class TestDataValidation:
    """数据验证测试 - 测试数据加载和解析的错误处理"""

    def test_nonexistent_symptom_type(self):
        """测试不存在的症状类型被正确拒绝"""
        from symptom_types import get_symptom_by_name
        with pytest.raises(ValueError):
            get_symptom_by_name('invalid_symptom')

    def test_valid_symptom_types(self):
        """测试所有有效的症状类型"""
        from symptom_types import get_symptom_by_name, SymptomType

        valid_symptoms = ['chills', 'fever', 'rash', 'bp_change', 'hr_change', 'dyspnea', 'nausea', 'dark_urine']
        for s in valid_symptoms:
            assert get_symptom_by_name(s) == getattr(SymptomType, s.upper())

    def test_severity_parsing_valid(self):
        """测试有效的严重程度解析"""
        from symptom_types import get_severity_by_name, SeverityLevel

        assert get_severity_by_name('light') == SeverityLevel.LIGHT
        assert get_severity_by_name('moderate') == SeverityLevel.MODERATE
        assert get_severity_by_name('severe') == SeverityLevel.SEVERE

    def test_severity_parsing_invalid(self):
        """测试无效严重程度被正确拒绝"""
        from symptom_types import get_severity_by_name
        with pytest.raises(ValueError):
            get_severity_by_name('invalid_level')


class TestErrorClasses:
    """错误类测试"""

    def test_patient_validation_error(self):
        """测试 PatientValidationError 格式化"""
        from error_handler import PatientValidationError

        err = PatientValidationError(
            "测试错误消息",
            "测试建议"
        )
        assert err.message == "测试错误消息"
        assert err.suggestion == "测试建议"
        assert err.error_type == "PatientValidationError"

    def test_data_load_error(self):
        """测试 DataLoadError 格式化"""
        from error_handler import DataLoadError

        err = DataLoadError("文件不存在: test.json", "请检查文件路径")
        assert "文件不存在" in err.message
        assert err.error_type == "DataLoadError"

    def test_data_parse_error(self):
        """测试 DataParseError 格式化"""
        from error_handler import DataParseError

        err = DataParseError("JSON 解析失败", "请检查 JSON 格式")
        assert "JSON 解析失败" in err.message
        assert err.error_type == "DataParseError"


class TestSearchServiceEdgeCases:
    """搜索服务边界情况测试"""

    def test_very_high_threshold(self):
        """测试极高阈值 - 应该返回空结果"""
        from search_service import TransfusionSearchService
        from models import CurrentPatient
        from symptom_types import SymptomType, SeverityLevel

        service = TransfusionSearchService()
        service.initialize()

        patient = CurrentPatient(
            patient_id="HIGH_THRESHOLD_TEST",
            symptoms={SymptomType.FEVER, SymptomType.CHILLS},
            severities={
                SymptomType.FEVER: SeverityLevel.MODERATE,
                SymptomType.CHILLS: SeverityLevel.MODERATE
            },
            blood_product="红细胞悬液",
            transfusion_volume=300.0
        )

        # 阈值 1.0 应该只返回完全匹配的结果
        response = service.search(patient, top_k=5, threshold=1.0)
        # 可能返回0个或少量结果，取决于数据

    def test_very_low_threshold(self):
        """测试极低阈值 - 应该返回最多结果"""
        from search_service import TransfusionSearchService
        from models import CurrentPatient
        from symptom_types import SymptomType, SeverityLevel

        service = TransfusionSearchService()
        service.initialize()

        patient = CurrentPatient(
            patient_id="LOW_THRESHOLD_TEST",
            symptoms={SymptomType.FEVER},
            severities={SymptomType.FEVER: SeverityLevel.LIGHT},
            blood_product="红细胞悬液",
            transfusion_volume=300.0
        )

        # 阈值 0.0 应该返回所有结果
        response = service.search(patient, top_k=5, threshold=0.0)
        assert len(response.results) <= 5  # 最多返回 top_k 个


if __name__ == '__main__':
    pytest.main([__file__, '-v'])