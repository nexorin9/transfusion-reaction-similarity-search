"""症状类型定义模块 - 定义输血反应相关的症状类型、严重程度和反应类型枚举"""

from enum import Enum
from typing import Dict


class SymptomType(Enum):
    """症状类型枚举 - 8种核心症状"""
    CHILLS = "chills"           # 寒战
    FEVER = "fever"             # 发热
    RASH = "rash"               # 皮疹
    BP_CHANGE = "bp_change"      # 血压变化
    HR_CHANGE = "hr_change"     # 心率变化
    DYSPNEA = "dyspnea"         # 呼吸困难
    NAUSEA = "nausea"           # 恶心呕吐
    DARK_URINE = "dark_urine"   # 尿色深


class SeverityLevel(Enum):
    """严重程度等级枚举"""
    LIGHT = "light"       # 轻度
    MODERATE = "moderate" # 中度
    SEVERE = "severe"    # 重度


class ReactionType(Enum):
    """反应类型枚举 - 4种主要输血反应类型"""
    ALLERGIC = "allergic"     # 过敏性反应
    HEMOLYTIC = "hemolytic"   # 溶血性反应
    FEBRILE = "febrile"       # 发热性反应
    OTHER = "other"           # 其他类型反应


# 反应类型分类规则
# 规则：症状组合 → 反应类型（用于 ReactionClassifier 的默认规则）
# 这些规则在 config.yaml 中也可配置，此处作为代码层面的备用规则
REACTION_TYPE_RULES: Dict[ReactionType, Dict[str, any]] = {
    ReactionType.HEMOLYTIC: {
        "required_symptoms": {SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS},
        "description": "溶血性反应三联征：尿色深 + 血压下降 + 寒战"
    },
    ReactionType.ALLERGIC: {
        "required_symptoms": {SymptomType.RASH, SymptomType.DYSPNEA},
        "description": "过敏性反应：皮疹 + 呼吸困难（可伴荨麻疹）"
    },
    ReactionType.FEBRILE: {
        "required_symptoms": {SymptomType.FEVER, SymptomType.CHILLS},
        "exclude_symptoms": {SymptomType.RASH, SymptomType.DARK_URINE},
        "description": "发热性反应：发热 + 寒战，无皮疹和尿色深"
    },
    ReactionType.OTHER: {
        "required_symptoms": set(),
        "description": "其他类型反应"
    }
}


# 症状类型到中文描述的映射
SYMPTOM_TYPE_NAMES = {
    SymptomType.CHILLS: "寒战",
    SymptomType.FEVER: "发热",
    SymptomType.RASH: "皮疹",
    SymptomType.BP_CHANGE: "血压变化",
    SymptomType.HR_CHANGE: "心率变化",
    SymptomType.DYSPNEA: "呼吸困难",
    SymptomType.NAUSEA: "恶心呕吐",
    SymptomType.DARK_URINE: "尿色深"
}


# 严重程度到中文描述的映射
SEVERITY_LEVEL_NAMES = {
    SeverityLevel.LIGHT: "轻度",
    SeverityLevel.MODERATE: "中度",
    SeverityLevel.SEVERE: "重度"
}


# 反应类型到中文描述的映射
REACTION_TYPE_NAMES = {
    ReactionType.ALLERGIC: "过敏性反应",
    ReactionType.HEMOLYTIC: "溶血性反应",
    ReactionType.FEBRILE: "发热性反应",
    ReactionType.OTHER: "其他类型反应"
}


def get_symptom_by_name(name: str) -> SymptomType:
    """根据症状名称（英文或中文）返回 SymptomType"""
    name_lower = name.lower()
    for st in SymptomType:
        if st.value == name_lower or SYMPTOM_TYPE_NAMES[st] == name:
            return st
    raise ValueError(f"未知的症状类型: {name}")


def get_severity_by_name(name: str) -> SeverityLevel:
    """根据严重程度名称（英文或中文）返回 SeverityLevel"""
    name_lower = name.lower()
    for sl in SeverityLevel:
        if sl.value == name_lower or SEVERITY_LEVEL_NAMES[sl] == name:
            return sl
    raise ValueError(f"未知的严重程度: {name}")


def get_reaction_type_by_name(name: str) -> ReactionType:
    """根据反应类型名称（英文或中文）返回 ReactionType"""
    name_lower = name.lower()
    for rt in ReactionType:
        if rt.value == name_lower or REACTION_TYPE_NAMES[rt] == name:
            return rt
    raise ValueError(f"未知的反应类型: {name}")
