"""症状向量引擎单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
import numpy as np
from symptom_types import SymptomType, SeverityLevel
from symptom_vector_engine import SymptomVectorEngine


class TestSymptomVectorEngine:
    """症状向量引擎测试类"""

    def setup_method(self):
        """每个测试方法前初始化引擎"""
        self.engine = SymptomVectorEngine()

    def test_dimension_is_8(self):
        """测试症状向量维度为8"""
        symptoms = [SymptomType.CHILLS, SymptomType.FEVER]
        vec = self.engine.symptom_to_vector(symptoms)
        assert len(vec) == 8, f"向量维度应为8，实际为{len(vec)}"

    def test_l2_normalized_vector_has_norm_1(self):
        """测试L2归一化后向量模为1"""
        symptoms = [SymptomType.CHILLS, SymptomType.FEVER]
        vec = self.engine.symptom_to_vector(symptoms)
        norm = np.linalg.norm(vec)
        assert abs(norm - 1.0) < 0.0001, f"归一化后向量模应为1，实际为{norm}"

    def test_empty_symptoms_returns_zero_vector(self):
        """测试空症状列表返回零向量"""
        empty_vec = self.engine.symptom_to_vector([])
        assert np.all(empty_vec == 0), "空症状应返回零向量"
        assert len(empty_vec) == 8, "零向量维度应为8"

    def test_single_symptom_returns_nonzero_vector(self):
        """测试单一症状返回非零向量"""
        single_vec = self.engine.symptom_to_vector([SymptomType.DARK_URINE])
        assert np.any(single_vec != 0), "单一症状应返回非零向量"
        # 验证特定索引有值（DARK_URINE对应索引）
        dark_urine_idx = list(SymptomType).index(SymptomType.DARK_URINE)
        assert single_vec[dark_urine_idx] != 0, "DARK_URINE索引应有值"

    def test_severity_weighting_affects_vector(self):
        """测试严重程度加权影响向量"""
        symptoms = [SymptomType.CHILLS, SymptomType.FEVER]

        # 无严重程度
        vec_no_sev = self.engine.symptom_to_vector(symptoms)
        # 有严重程度
        vec_with_sev = self.engine.symptom_to_vector(
            symptoms,
            {SymptomType.CHILLS: SeverityLevel.SEVERE, SymptomType.FEVER: SeverityLevel.LIGHT}
        )

        # 两个向量应该不同（因为SEVERE权重1.5和LIGHT权重0.5改变了比例）
        assert not np.allclose(vec_no_sev, vec_with_sev), \
            "严重程度应影响归一化向量（使用多症状时可验证）"

    def test_build_vector_returns_correct_values(self):
        """测试build_vector返回正确的值"""
        symptoms = {SymptomType.CHILLS, SymptomType.DARK_URINE}
        severities = {SymptomType.CHILLS: SeverityLevel.MODERATE}
        vec = self.engine.build_vector(symptoms, severities)

        chills_idx = list(SymptomType).index(SymptomType.CHILLS)
        dark_urine_idx = list(SymptomType).index(SymptomType.DARK_URINE)

        # CHILLS: 权重1.0 * MODERATE倍数1.0 = 1.0
        assert abs(vec[chills_idx] - 1.0) < 0.01, "CHILLS值应为1.0"
        # DARK_URINE: 权重1.2 * 默认1.0 = 1.2
        assert abs(vec[dark_urine_idx] - 1.2) < 0.01, "DARK_URINE值应为1.2"

    def test_normalize_vector_with_zero_input(self):
        """测试零向量归一化处理"""
        zero_vec = np.zeros(8, dtype=np.float32)
        result = self.engine.normalize_vector(zero_vec)
        assert np.all(result == 0), "零向量归一化应返回零向量"

    def test_symptom_to_index_mapping(self):
        """测试症状类型到索引的映射"""
        for idx, st in enumerate(SymptomType):
            assert self.engine.get_symptom_index(st) == idx, \
                f"{st}的索引应为{idx}"

    def test_vector_to_symptoms_conversion(self):
        """测试向量反向转换为症状列表"""
        symptoms = [SymptomType.CHILLS, SymptomType.FEVER, SymptomType.DYSPNEA]
        vec = self.engine.symptom_to_vector(symptoms)
        reconstructed = self.engine.vector_to_symptoms(vec, threshold=0.1)

        # 应该有3个症状
        assert len(reconstructed) == 3, f"应还原3个症状，实际{len(reconstructed)}"
        # 检查包含的索引
        reconstructed_types = [r[0] for r in reconstructed]
        for st in symptoms:
            assert st in reconstructed_types, f"{st}应出现在还原结果中"

    def test_all_symptom_types_have_weights(self):
        """测试所有症状类型都有权重配置"""
        for st in SymptomType:
            assert st in self.engine.symptom_weights, f"{st}应有权重配置"
            assert self.engine.symptom_weights[st] > 0, f"{st}权重应大于0"

    def test_all_severity_levels_have_multipliers(self):
        """测试所有严重程度等级都有倍数配置"""
        for sl in SeverityLevel:
            assert sl in self.engine.severity_multipliers, f"{sl}应有倍数配置"
            assert self.engine.severity_multipliers[sl] > 0, f"{sl}倍数应大于0"

    def test_severity_severe_has_highest_multiplier(self):
        """测试严重程度等级倍数递增"""
        assert self.engine.severity_multipliers[SeverityLevel.LIGHT] < \
               self.engine.severity_multipliers[SeverityLevel.MODERATE], \
               "LIGHT倍数应小于MODERATE"
        assert self.engine.severity_multipliers[SeverityLevel.MODERATE] < \
               self.engine.severity_multipliers[SeverityLevel.SEVERE], \
               "MODERATE倍数应小于SEVERE"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
