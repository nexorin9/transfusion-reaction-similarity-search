"""数据模型定义模块 - 定义输血反应病例相似性搜索系统的核心数据模型"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from datetime import datetime

from symptom_types import (
    SymptomType,
    SeverityLevel,
    ReactionType
)


@dataclass
class ReactionCase:
    """历史输血反应案例数据模型

    Attributes:
        case_id: 案例唯一标识
        patient_id: 患者ID
        symptoms: 症状列表（症状类型集合）
        severities: 症状严重程度映射 {症状类型: 严重程度}
        reaction_type: 反应类型（过敏性/溶血性/发热性/其他）
        onset_minutes: 输血开始到症状出现的时间（分钟）
        outcome: 转归结果（如：痊愈、好转、未愈等）
        disposal_steps: 处置措施列表
        blood_product: 血液制品类型（如：红细胞悬液、血浆等）
        transfusion_volume: 输血量（ml）
        record_time: 病历记录时间
    """
    case_id: str
    patient_id: str
    symptoms: Set[SymptomType]
    severities: Dict[SymptomType, SeverityLevel]
    reaction_type: ReactionType
    onset_minutes: int
    outcome: str
    disposal_steps: List[str]
    blood_product: str
    transfusion_volume: float
    record_time: Optional[datetime] = None

    def __post_init__(self):
        """验证数据有效性"""
        if not self.symptoms:
            raise ValueError("症状列表不能为空")
        if self.onset_minutes < 0:
            raise ValueError("发病时间不能为负数")
        if self.transfusion_volume <= 0:
            raise ValueError("输血量必须大于0")

    def get_symptom_list(self) -> List[str]:
        """返回症状类型名称列表"""
        return [s.value for s in self.symptoms]

    def to_dict(self) -> Dict:
        """转换为字典格式（用于序列化）"""
        return {
            "case_id": self.case_id,
            "patient_id": self.patient_id,
            "symptoms": self.get_symptom_list(),
            "severities": {s.value: sev.value for s, sev in self.severities.items()},
            "reaction_type": self.reaction_type.value,
            "onset_minutes": self.onset_minutes,
            "outcome": self.outcome,
            "disposal_steps": self.disposal_steps,
            "blood_product": self.blood_product,
            "transfusion_volume": self.transfusion_volume,
            "record_time": self.record_time.isoformat() if self.record_time else None
        }


@dataclass
class CurrentPatient:
    """当前患者数据模型（用于搜索查询）

    Attributes:
        patient_id: 患者ID
        symptoms: 症状列表（症状类型集合）
        severities: 症状严重程度映射 {症状类型: 严重程度}
        blood_product: 血液制品类型
        transfusion_volume: 输血量（ml）
        transfusion_start_time: 输血开始时间
        notes: 备注信息（可选）
    """
    patient_id: str
    symptoms: Set[SymptomType]
    severities: Dict[SymptomType, SeverityLevel]
    blood_product: str
    transfusion_volume: float
    transfusion_start_time: Optional[datetime] = None
    notes: Optional[str] = None

    def __post_init__(self):
        """验证数据有效性"""
        if self.transfusion_volume <= 0:
            raise ValueError("输血量必须大于0")

    def get_symptom_list(self) -> List[str]:
        """返回症状类型名称列表"""
        return [s.value for s in self.symptoms]

    def to_dict(self) -> Dict:
        """转换为字典格式（用于序列化）"""
        return {
            "patient_id": self.patient_id,
            "symptoms": self.get_symptom_list(),
            "severities": {s.value: sev.value for s, sev in self.severities.items()},
            "blood_product": self.blood_product,
            "transfusion_volume": self.transfusion_volume,
            "transfusion_start_time": self.transfusion_start_time.isoformat() if self.transfusion_start_time else None,
            "notes": self.notes
        }


@dataclass
class MatchedSymptom:
    """匹配的症状详情

    Attributes:
        symptom_type: 症状类型
        query_severity: 查询患者的严重程度
        case_severity: 历史案例的严重程度
        is_matched: 是否匹配
    """
    symptom_type: SymptomType
    query_severity: Optional[SeverityLevel]
    case_severity: Optional[SeverityLevel]
    is_matched: bool


@dataclass
class SearchResult:
    """搜索结果数据模型

    Attributes:
        case_id: 匹配的历史案例ID
        similarity_score: 相似度分数（0.0-1.0）
        reaction_type: 反应类型
        predicted_reaction_type: 预测的反应类型（来自分类器）
        predicted_confidence: 预测置信度（0.0-1.0）
        matched_symptoms: 匹配的症状详情列表
        unmatched_symptoms: 不匹配的症状列表
        disposal_steps: 处置建议（来自历史最佳案例）
        outcome: 历史案例转归
        onset_minutes: 历史案例发病时间
        blood_product: 血液制品类型
        similarity_breakdown: 相似度细分（可选）
    """
    case_id: str
    similarity_score: float
    reaction_type: ReactionType
    predicted_reaction_type: Optional[ReactionType] = None
    predicted_confidence: float = 0.0
    matched_symptoms: List[MatchedSymptom] = field(default_factory=list)
    unmatched_symptoms: List[SymptomType] = field(default_factory=list)
    disposal_steps: List[str] = field(default_factory=list)
    outcome: str = ""
    onset_minutes: int = 0
    blood_product: str = ""
    similarity_breakdown: Optional[Dict[str, float]] = None

    def __post_init__(self):
        """验证数据有效性"""
        if not 0.0 <= self.similarity_score <= 1.0:
            raise ValueError("相似度分数必须在0.0-1.0之间")
        if not 0.0 <= self.predicted_confidence <= 1.0:
            raise ValueError("置信度必须在0.0-1.0之间")

    def get_matched_symptom_names(self) -> List[str]:
        """返回匹配的症状名称列表"""
        return [m.symptom_type.value for m in self.matched_symptoms if m.is_matched]

    def get_unmatched_symptom_names(self) -> List[str]:
        """返回不匹配的症状名称列表"""
        return [s.value for s in self.unmatched_symptoms]

    def to_dict(self) -> Dict:
        """转换为字典格式（用于序列化）"""
        return {
            "case_id": self.case_id,
            "similarity_score": round(self.similarity_score, 4),
            "reaction_type": self.reaction_type.value,
            "predicted_reaction_type": self.predicted_reaction_type.value if self.predicted_reaction_type else None,
            "predicted_confidence": round(self.predicted_confidence, 4),
            "matched_symptoms": [
                {
                    "symptom": m.symptom_type.value,
                    "query_severity": m.query_severity.value if m.query_severity else None,
                    "case_severity": m.case_severity.value if m.case_severity else None,
                    "is_matched": m.is_matched
                }
                for m in self.matched_symptoms
            ],
            "unmatched_symptoms": self.get_unmatched_symptom_names(),
            "disposal_steps": self.disposal_steps,
            "outcome": self.outcome,
            "onset_minutes": self.onset_minutes,
            "blood_product": self.blood_product
        }


@dataclass
class SearchResponse:
    """搜索响应数据模型（包含完整搜索结果）

    Attributes:
        patient_id: 患者ID
        predicted_reaction_type: 预测的反应类型
        predicted_confidence: 预测置信度
        results: 搜索结果列表
        total_cases: 历史案例总数
        search_time_ms: 搜索耗时（毫秒）
        timestamp: 搜索时间
    """
    patient_id: str
    predicted_reaction_type: ReactionType
    predicted_confidence: float
    results: List[SearchResult]
    total_cases: int
    search_time_ms: float
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict:
        """转换为字典格式（用于序列化）"""
        return {
            "patient_id": self.patient_id,
            "predicted_reaction_type": self.predicted_reaction_type.value,
            "predicted_confidence": round(self.predicted_confidence, 4),
            "results": [r.to_dict() for r in self.results],
            "total_cases": self.total_cases,
            "search_time_ms": round(self.search_time_ms, 2),
            "timestamp": self.timestamp.isoformat()
        }
