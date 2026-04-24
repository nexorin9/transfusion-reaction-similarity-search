"""数据验证模块单元测试"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data_validator import (
    DataValidator,
    ValidationError,
    PatientValidationError,
    CaseValidationError
)


class TestDataValidatorPatient:
    """患者数据验证测试"""

    def setup_method(self):
        """每个测试方法前 setup"""
        self.validator = DataValidator()

    def test_valid_patient_data(self):
        """测试合法患者数据通过验证"""
        patient = {
            "patient_id": "P001",
            "symptoms": [
                {"symptom_id": "FEVER", "severity": "MODERATE"},
                {"symptom_id": "CHILLS", "severity": "LIGHT"}
            ],
            "blood_product": "红细胞悬液",
            "transfusion_volume": 300
        }
        # 不应该抛出异常
        self.validator.validate_patient(patient)

    def test_valid_patient_minimal(self):
        """测试最小合法患者数据（只有必填字段）"""
        patient = {
            "patient_id": "P002",
            "symptoms": [
                {"symptom_id": "RASH", "severity": "SEVERE"}
            ]
        }
        self.validator.validate_patient(patient)

    def test_missing_patient_id(self):
        """测试缺少 patient_id 抛出 ValidationError"""
        patient = {
            "symptoms": [
                {"symptom_id": "FEVER", "severity": "MODERATE"}
            ]
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "patient_id" in e.message

    def test_missing_symptoms(self):
        """测试缺少 symptoms 抛出 ValidationError"""
        patient = {
            "patient_id": "P003"
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "symptoms" in e.message

    def test_empty_symptoms_list(self):
        """测试空症状列表抛出 ValidationError"""
        patient = {
            "patient_id": "P004",
            "symptoms": []
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "不能为空" in e.message

    def test_invalid_symptom_id(self):
        """测试非法症状类型抛出 ValidationError"""
        patient = {
            "patient_id": "P005",
            "symptoms": [
                {"symptom_id": "INVALID_SYMPTOM", "severity": "MODERATE"}
            ]
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "symptom_id" in e.message and "无效" in e.message

    def test_invalid_severity(self):
        """测试非法严重程度抛出 ValidationError"""
        patient = {
            "patient_id": "P006",
            "symptoms": [
                {"symptom_id": "FEVER", "severity": "INVALID_SEVERITY"}
            ]
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "severity" in e.message and "无效" in e.message

    def test_symptom_not_dict(self):
        """测试症状不是字典抛出 ValidationError"""
        patient = {
            "patient_id": "P007",
            "symptoms": ["FEVER"]  # 应该是字典
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "必须是字典" in e.message

    def test_missing_symptom_id_in_item(self):
        """测试症状项缺少 symptom_id 抛出 ValidationError"""
        patient = {
            "patient_id": "P008",
            "symptoms": [
                {"severity": "MODERATE"}  # 缺少 symptom_id
            ]
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "symptom_id" in e.message

    def test_missing_severity_in_symptom(self):
        """测试症状项缺少 severity 抛出 ValidationError"""
        patient = {
            "patient_id": "P009",
            "symptoms": [
                {"symptom_id": "FEVER"}  # 缺少 severity
            ]
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "severity" in e.message

    def test_invalid_blood_product_type(self):
        """测试非字符串 blood_product 抛出 ValidationError"""
        patient = {
            "patient_id": "P010",
            "symptoms": [
                {"symptom_id": "FEVER", "severity": "MODERATE"}
            ],
            "blood_product": 123  # 应该是字符串
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "blood_product" in e.message and "字符串" in e.message

    def test_invalid_transfusion_volume(self):
        """测试无效 transfusion_volume 抛出 ValidationError"""
        patient = {
            "patient_id": "P011",
            "symptoms": [
                {"symptom_id": "FEVER", "severity": "MODERATE"}
            ],
            "transfusion_volume": -100  # 必须是正数
        }
        try:
            self.validator.validate_patient(patient)
            assert False, "应该抛出 PatientValidationError"
        except PatientValidationError as e:
            assert "transfusion_volume" in e.message


class TestDataValidatorCase:
    """历史案例数据验证测试"""

    def setup_method(self):
        """每个测试方法前 setup"""
        self.validator = DataValidator()

    def test_valid_case_data(self):
        """测试合法案例数据通过验证"""
        case = {
            "case_id": "C001",
            "patient_id": "P001",
            "symptoms": [
                {"symptom_id": "FEVER"},
                {"symptom_id": "CHILLS"}
            ],
            "reaction_type": "FEBRILE",
            "onset_minutes": 30,
            "outcome": "痊愈",
            "disposal_steps": ["停止输血", "通知医生"]
        }
        self.validator.validate_case(case)

    def test_valid_case_minimal(self):
        """测试最小合法案例数据"""
        case = {
            "case_id": "C002",
            "patient_id": "P002",
            "symptoms": [
                {"symptom_id": "RASH"}
            ],
            "reaction_type": "ALLERGIC"
        }
        self.validator.validate_case(case)

    def test_missing_case_id(self):
        """测试缺少 case_id 抛出 ValidationError"""
        case = {
            "patient_id": "P001",
            "symptoms": [{"symptom_id": "FEVER"}],
            "reaction_type": "FEBRILE"
        }
        try:
            self.validator.validate_case(case)
            assert False, "应该抛出 CaseValidationError"
        except CaseValidationError as e:
            assert "case_id" in e.message

    def test_missing_patient_id(self):
        """测试缺少 patient_id 抛出 ValidationError"""
        case = {
            "case_id": "C003",
            "symptoms": [{"symptom_id": "FEVER"}],
            "reaction_type": "FEBRILE"
        }
        try:
            self.validator.validate_case(case)
            assert False, "应该抛出 CaseValidationError"
        except CaseValidationError as e:
            assert "patient_id" in e.message

    def test_invalid_reaction_type(self):
        """测试非法 reaction_type 抛出 ValidationError"""
        case = {
            "case_id": "C004",
            "patient_id": "P004",
            "symptoms": [{"symptom_id": "FEVER"}],
            "reaction_type": "INVALID_TYPE"
        }
        try:
            self.validator.validate_case(case)
            assert False, "应该抛出 CaseValidationError"
        except CaseValidationError as e:
            assert "reaction_type" in e.message and "无效" in e.message

    def test_all_valid_reaction_types(self):
        """测试所有合法 reaction_type 都能通过验证"""
        valid_types = ["ALLERGIC", "HEMOLYTIC", "FEBRILE", "OTHER"]
        for rt in valid_types:
            case = {
                "case_id": f"C_{rt}",
                "patient_id": "P_TEST",
                "symptoms": [{"symptom_id": "FEVER"}],
                "reaction_type": rt
            }
            self.validator.validate_case(case)

    def test_invalid_onset_minutes(self):
        """测试无效 onset_minutes 抛出 ValidationError"""
        case = {
            "case_id": "C005",
            "patient_id": "P005",
            "symptoms": [{"symptom_id": "FEVER"}],
            "reaction_type": "FEBRILE",
            "onset_minutes": -10  # 必须是非负数
        }
        try:
            self.validator.validate_case(case)
            assert False, "应该抛出 CaseValidationError"
        except CaseValidationError as e:
            assert "onset_minutes" in e.message

    def test_invalid_disposal_steps_type(self):
        """测试无效 disposal_steps 类型抛出 ValidationError"""
        case = {
            "case_id": "C006",
            "patient_id": "P006",
            "symptoms": [{"symptom_id": "FEVER"}],
            "reaction_type": "FEBRILE",
            "disposal_steps": "不是列表"  # 应该是列表
        }
        try:
            self.validator.validate_case(case)
            assert False, "应该抛出 CaseValidationError"
        except CaseValidationError as e:
            assert "disposal_steps" in e.message


class TestDataValidatorGetters:
    """数据验证器 getter 方法测试"""

    def setup_method(self):
        """每个测试方法前 setup"""
        self.validator = DataValidator()

    def test_get_valid_symptom_ids(self):
        """测试获取合法症状类型ID集合"""
        ids = self.validator.get_valid_symptom_ids()
        assert isinstance(ids, set)
        assert "FEVER" in ids
        assert "CHILLS" in ids
        assert "RASH" in ids

    def test_get_valid_severity_levels(self):
        """测试获取合法严重程度等级集合"""
        levels = self.validator.get_valid_severity_levels()
        assert isinstance(levels, set)
        assert "LIGHT" in levels
        assert "MODERATE" in levels
        assert "SEVERE" in levels

    def test_get_valid_reaction_types(self):
        """测试获取合法反应类型集合"""
        types = self.validator.get_valid_reaction_types()
        assert isinstance(types, set)
        assert "ALLERGIC" in types
        assert "HEMOLYTIC" in types
        assert "FEBRILE" in types
        assert "OTHER" in types


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])