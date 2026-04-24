"""数据验证模块 - 验证患者输入数据和历史案例数据的完整性"""

from typing import Dict, Any, List, Optional, Set


# 合法的症状类型ID集合
VALID_SYMPTOM_IDS: Set[str] = {
    "CHILLS", "FEVER", "RASH", "BP_CHANGE",
    "HR_CHANGE", "DYSPNEA", "NAUSEA", "DARK_URINE"
}

# 合法的严重程度值
VALID_SEVERITY_LEVELS: Set[str] = {"LIGHT", "MODERATE", "SEVERE"}

# 合法的反应类型
VALID_REACTION_TYPES: Set[str] = {"ALLERGIC", "HEMOLYTIC", "FEBRILE", "OTHER"}


class ValidationError(Exception):
    """数据验证错误基类"""

    def __init__(self, message: str, field: Optional[str] = None):
        """初始化验证错误

        Args:
            message: 错误信息
            field: 错误字段名（可选）
        """
        self.message = message
        self.field = field
        super().__init__(self.format_message())

    def format_message(self) -> str:
        """格式化错误消息

        Returns:
            格式化的错误消息
        """
        if self.field:
            return f"[{self.field}] {self.message}"
        return self.message


class PatientValidationError(ValidationError):
    """患者数据验证错误"""
    pass


class CaseValidationError(ValidationError):
    """历史案例数据验证错误"""
    pass


class DataValidator:
    """数据验证器 - 验证患者和历史案例数据"""

    # 患者数据必填字段
    REQUIRED_PATIENT_FIELDS: List[str] = [
        "patient_id", "symptoms"
    ]

    # 症状字段结构
    SYMPTOM_FIELDS: List[str] = ["symptom_id", "severity"]

    # 历史案例必填字段
    REQUIRED_CASE_FIELDS: List[str] = [
        "case_id", "patient_id", "symptoms", "reaction_type"
    ]

    # 案例症状结构
    CASE_SYMPTOM_FIELDS: List[str] = [
        "symptom_id", "reaction_type"
    ]

    def __init__(self):
        """初始化数据验证器"""
        pass

    def validate_patient(self, patient: Dict[str, Any]) -> None:
        """验证患者数据完整性

        Args:
            patient: 患者数据字典

        Raises:
            PatientValidationError: 患者数据验证失败
        """
        errors: List[str] = []

        # 检查必填字段
        for field in self.REQUIRED_PATIENT_FIELDS:
            if field not in patient:
                errors.append(f"缺少必填字段: {field}")

        # 如果缺少必填字段，提前返回
        if errors:
            raise PatientValidationError(
                f"患者数据验证失败，共 {len(errors)} 个错误:\n" +
                "\n".join(f"  - {err}" for err in errors)
            )

        # 验证 patient_id
        if not patient.get("patient_id"):
            errors.append("patient_id 不能为空")
        elif not isinstance(patient["patient_id"], str):
            errors.append("patient_id 必须是字符串")

        # 验证 symptoms 列表
        symptoms = patient.get("symptoms", [])
        if not isinstance(symptoms, list):
            errors.append("symptoms 必须是列表")
        elif len(symptoms) == 0:
            errors.append("symptoms 不能为空列表")
        else:
            # 验证每个症状
            for idx, symptom in enumerate(symptoms):
                symptom_errors = self._validate_symptom_item(symptom, idx)
                errors.extend(symptom_errors)

        # 验证可选字段 blood_product
        if "blood_product" in patient and patient["blood_product"]:
            if not isinstance(patient["blood_product"], str):
                errors.append("blood_product 必须是字符串")

        # 验证可选字段 transfusion_volume
        if "transfusion_volume" in patient and patient["transfusion_volume"] is not None:
            vol = patient["transfusion_volume"]
            if not isinstance(vol, (int, float)) or vol <= 0:
                errors.append("transfusion_volume 必须是正数")

        if errors:
            raise PatientValidationError(
                f"患者数据验证失败，共 {len(errors)} 个错误:\n" +
                "\n".join(f"  - {err}" for err in errors)
            )

    def _validate_symptom_item(self, symptom: Any, idx: int) -> List[str]:
        """验证单个症状项

        Args:
            symptom: 症状数据
            idx: 症状索引

        Returns:
            错误列表
        """
        errors: List[str] = []

        if not isinstance(symptom, dict):
            errors.append(f"symptoms[{idx}] 必须是字典")
            return errors

        # 检查症状ID
        if "symptom_id" not in symptom:
            errors.append(f"symptoms[{idx}] 缺少 symptom_id")
        else:
            symptom_id = symptom["symptom_id"]
            if symptom_id not in VALID_SYMPTOM_IDS:
                errors.append(
                    f"symptoms[{idx}].symptom_id 无效: '{symptom_id}'，"
                    f"必须是 {', '.join(sorted(VALID_SYMPTOM_IDS))} 之一"
                )

        # 检查严重程度
        if "severity" not in symptom:
            errors.append(f"symptoms[{idx}] 缺少 severity")
        else:
            severity = symptom["severity"]
            if severity not in VALID_SEVERITY_LEVELS:
                errors.append(
                    f"symptoms[{idx}].severity 无效: '{severity}'，"
                    f"必须是 {', '.join(sorted(VALID_SEVERITY_LEVELS))} 之一"
                )

        return errors

    def validate_case(self, case: Dict[str, Any]) -> None:
        """验证历史案例数据格式

        Args:
            case: 历史案例数据字典

        Raises:
            CaseValidationError: 历史案例数据验证失败
        """
        errors: List[str] = []

        # 检查必填字段
        for field in self.REQUIRED_CASE_FIELDS:
            if field not in case:
                errors.append(f"缺少必填字段: {field}")

        # 如果缺少必填字段，提前返回
        if errors:
            raise CaseValidationError(
                f"历史案例数据验证失败，共 {len(errors)} 个错误:\n" +
                "\n".join(f"  - {err}" for err in errors)
            )

        # 验证 case_id
        if not case.get("case_id"):
            errors.append("case_id 不能为空")
        elif not isinstance(case["case_id"], str):
            errors.append("case_id 必须是字符串")

        # 验证 patient_id
        if not case.get("patient_id"):
            errors.append("patient_id 不能为空")
        elif not isinstance(case["patient_id"], str):
            errors.append("patient_id 必须是字符串")

        # 验证 reaction_type
        reaction_type = case.get("reaction_type")
        if reaction_type not in VALID_REACTION_TYPES:
            errors.append(
                f"reaction_type 无效: '{reaction_type}'，"
                f"必须是 {', '.join(sorted(VALID_REACTION_TYPES))} 之一"
            )

        # 验证 symptoms 列表
        symptoms = case.get("symptoms", [])
        if not isinstance(symptoms, list):
            errors.append("symptoms 必须是列表")
        elif len(symptoms) == 0:
            errors.append("symptoms 不能为空列表")
        else:
            # 验证每个症状
            for idx, symptom in enumerate(symptoms):
                symptom_errors = self._validate_case_symptom(symptom, idx)
                errors.extend(symptom_errors)

        # 验证可选字段 onset_minutes
        if "onset_minutes" in case and case["onset_minutes"] is not None:
            onset = case["onset_minutes"]
            if not isinstance(onset, (int, float)) or onset < 0:
                errors.append("onset_minutes 必须是非负数")

        # 验证可选字段 transfusion_volume
        if "transfusion_volume" in case and case["transfusion_volume"] is not None:
            vol = case["transfusion_volume"]
            if not isinstance(vol, (int, float)) or vol <= 0:
                errors.append("transfusion_volume 必须是正数")

        # 验证可选字段 outcome
        if "outcome" in case and case["outcome"]:
            if not isinstance(case["outcome"], str):
                errors.append("outcome 必须是字符串")

        # 验证可选字段 disposal_steps
        if "disposal_steps" in case and case["disposal_steps"]:
            steps = case["disposal_steps"]
            if not isinstance(steps, list):
                errors.append("disposal_steps 必须是列表")
            else:
                for idx, step in enumerate(steps):
                    if not isinstance(step, str):
                        errors.append(f"disposal_steps[{idx}] 必须是字符串")

        if errors:
            raise CaseValidationError(
                f"历史案例数据验证失败，共 {len(errors)} 个错误:\n" +
                "\n".join(f"  - {err}" for err in errors)
            )

    def _validate_case_symptom(self, symptom: Any, idx: int) -> List[str]:
        """验证案例中的单个症状项

        Args:
            symptom: 症状数据
            idx: 症状索引

        Returns:
            错误列表
        """
        errors: List[str] = []

        if not isinstance(symptom, dict):
            errors.append(f"symptoms[{idx}] 必须是字典")
            return errors

        # 检查症状ID
        if "symptom_id" not in symptom:
            errors.append(f"symptoms[{idx}] 缺少 symptom_id")
        else:
            symptom_id = symptom["symptom_id"]
            if symptom_id not in VALID_SYMPTOM_IDS:
                errors.append(
                    f"symptoms[{idx}].symptom_id 无效: '{symptom_id}'，"
                    f"必须是 {', '.join(sorted(VALID_SYMPTOM_IDS))} 之一"
                )

        return errors

    def get_valid_symptom_ids(self) -> Set[str]:
        """获取合法的症状类型ID集合

        Returns:
            合法症状类型ID集合
        """
        return VALID_SYMPTOM_IDS.copy()

    def get_valid_severity_levels(self) -> Set[str]:
        """获取合法的严重程度等级集合

        Returns:
            合法严重程度等级集合
        """
        return VALID_SEVERITY_LEVELS.copy()

    def get_valid_reaction_types(self) -> Set[str]:
        """获取合法的反应类型集合

        Returns:
            合法反应类型集合
        """
        return VALID_REACTION_TYPES.copy()