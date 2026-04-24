"""反应类型分类器单元测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from symptom_types import SymptomType, SeverityLevel, ReactionType
from reaction_classifier import ReactionClassifier


class TestReactionClassifier:
    """反应类型分类器测试类"""

    def setup_method(self):
        """每个测试方法前初始化分类器"""
        self.classifier = ReactionClassifier()

    def test_hemolytic_triad_classification(self):
        """测试溶血三联征 → HEMOLYTIC"""
        symptoms = [SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS]
        result, confidence = self.classifier.classify(symptoms)
        assert result == ReactionType.HEMOLYTIC, f"应为HEMOLYTIC，实际为{result}"
        assert 0.0 <= confidence <= 1.0

    def test_allergic_triad_classification(self):
        """测试过敏三联征 → ALLERGIC"""
        symptoms = [SymptomType.RASH, SymptomType.DYSPNEA]
        result, confidence = self.classifier.classify(symptoms)
        assert result == ReactionType.ALLERGIC, f"应为ALLERGIC，实际为{result}"
        assert 0.0 <= confidence <= 1.0

    def test_febrile_classification(self):
        """测试发热寒战无皮疹 → FEBRILE"""
        symptoms = [SymptomType.FEVER, SymptomType.CHILLS]
        result, confidence = self.classifier.classify(symptoms)
        assert result == ReactionType.FEBRILE, f"应为FEBRILE，实际为{result}"
        assert 0.0 <= confidence <= 1.0

    def test_non_matching_classification(self):
        """测试不匹配组合 → OTHER"""
        symptoms = [SymptomType.NAUSEA, SymptomType.HR_CHANGE]
        result, confidence = self.classifier.classify(symptoms)
        assert result == ReactionType.OTHER, f"应为OTHER，实际为{result}"

    def test_febrile_excludes_rash(self):
        """测试FEBRILE排除皮疹"""
        symptoms = [SymptomType.FEVER, SymptomType.CHILLS, SymptomType.RASH]
        result, confidence = self.classifier.classify(symptoms)
        assert result != ReactionType.FEBRILE, \
            f"有皮疹时不应分类为FEBRILE，实际为{result}"

    def test_febrile_excludes_dark_urine(self):
        """测试FEBRILE排除尿色深"""
        symptoms = [SymptomType.FEVER, SymptomType.CHILLS, SymptomType.DARK_URINE]
        result, confidence = self.classifier.classify(symptoms)
        assert result != ReactionType.FEBRILE, \
            f"有尿色深时不应分类为FEBRILE，实际为{result}"

    def test_severity_boosts_confidence(self):
        """测试严重程度提升置信度"""
        symptoms = [SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS]

        # 轻度
        _, conf_light = self.classifier.classify(
            symptoms, {SymptomType.DARK_URINE: SeverityLevel.LIGHT}
        )
        # 重度
        _, conf_severe = self.classifier.classify(
            symptoms, {SymptomType.DARK_URINE: SeverityLevel.SEVERE}
        )

        assert conf_severe >= conf_light, \
            "重度症状的置信度应大于等于轻度症状"

    def test_confidence_in_valid_range(self):
        """测试置信度在有效范围内"""
        test_cases = [
            [SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS],
            [SymptomType.RASH, SymptomType.DYSPNEA],
            [SymptomType.FEVER, SymptomType.CHILLS],
            [SymptomType.NAUSEA],
        ]

        for symptoms in test_cases:
            _, confidence = self.classifier.classify(symptoms)
            assert 0.0 <= confidence <= 1.0, \
                f"置信度应在0.0-1.0之间，实际为{confidence}"

    def test_get_rule_description(self):
        """测试获取规则描述"""
        desc = self.classifier.get_rule_description(ReactionType.HEMOLYTIC)
        assert "溶血" in desc or "hemolytic" in desc.lower()

        desc = self.classifier.get_rule_description(ReactionType.ALLERGIC)
        assert "过敏" in desc or "allergic" in desc.lower()

    def test_get_matching_symptoms(self):
        """测试获取匹配症状"""
        symptoms = [SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.FEVER]
        matched = self.classifier.get_matching_symptoms(
            symptoms, ReactionType.HEMOLYTIC
        )
        assert SymptomType.DARK_URINE in matched
        assert SymptomType.BP_CHANGE in matched
        assert SymptomType.FEVER not in matched

    def test_partial_hemolytic_match(self):
        """测试部分匹配溶血性反应"""
        # 只有2个溶血症状（不足3个）
        symptoms = [SymptomType.DARK_URINE, SymptomType.CHILLS]
        result, confidence = self.classifier.classify(symptoms)
        # 应该不匹配HEMOLYTIC（因为min_match=3）
        # 可能匹配OTHER或其他类型
        assert confidence < 1.0

    def test_multiple_reaction_symptoms(self):
        """测试多反应类型症状（应匹配优先级高的）"""
        # 同时有溶血和过敏症状 → 应匹配溶血（优先级1）
        symptoms = [
            SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS,
            SymptomType.RASH, SymptomType.DYSPNEA
        ]
        result, confidence = self.classifier.classify(symptoms)
        # 溶血优先级更高
        assert result == ReactionType.HEMOLYTIC


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
