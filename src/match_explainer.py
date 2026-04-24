"""症状匹配解释器 - 生成相似案例的症状匹配解释"""

from typing import List, Dict, Set, Optional
from dataclasses import dataclass

from symptom_types import SymptomType, SeverityLevel, SYMPTOM_TYPE_NAMES, SEVERITY_LEVEL_NAMES
from models import MatchedSymptom


@dataclass
class MatchExplanation:
    """匹配解释结果"""
    matched: List[MatchedSymptom]
    unmatched_query: List[SymptomType]  # 查询中有但案例中没有的
    unmatched_case: List[SymptomType]   # 案例中有但查询中没有的
    match_rate: float                   # 匹配率 0.0-1.0


class MatchExplainer:
    """症状匹配解释器"""

    def __init__(self):
        pass

    def explain(self, query_symptoms: List[SymptomType],
                case_symptoms: Set[SymptomType],
                query_severities: Optional[Dict[SymptomType, SeverityLevel]] = None,
                case_severities: Optional[Dict[SymptomType, SeverityLevel]] = None) -> MatchExplanation:
        """生成查询与历史案例之间的症状匹配解释

        Args:
            query_symptoms: 查询患者的症状列表
            case_symptoms: 历史案例的症状集合
            query_severities: 查询患者的严重程度映射
            case_severities: 历史案例的严重程度映射

        Returns:
            MatchExplanation 解释结果
        """
        query_set = set(query_symptoms)
        matched_types = query_set & case_symptoms
        unmatched_query = query_set - case_symptoms
        unmatched_case = case_symptoms - query_set

        # 构建匹配的症状详情
        matched = []
        for st in matched_types:
            q_sev = query_severities.get(st) if query_severities else None
            c_sev = case_severities.get(st) if case_severities else None
            is_matched = (q_sev == c_sev) if (q_sev and c_sev) else True
            matched.append(MatchedSymptom(
                symptom_type=st,
                query_severity=q_sev,
                case_severity=c_sev,
                is_matched=is_matched
            ))

        # 计算匹配率
        total_unique = len(query_set | case_symptoms)
        match_rate = len(matched_types) / total_unique if total_unique > 0 else 0.0

        return MatchExplanation(
            matched=matched,
            unmatched_query=list(unmatched_query),
            unmatched_case=list(unmatched_case),
            match_rate=round(match_rate, 2)
        )

    def format_explanation(self, explanation: MatchExplanation,
                          include_severity: bool = True) -> str:
        """生成可读的解释文本

        Args:
            explanation: 匹配解释结果
            include_severity: 是否包含严重程度信息

        Returns:
            可读的解释文本，格式如：'匹配：发热(+)、寒战(+)；不匹配：皮疹(-)'
        """
        parts = []

        # 匹配的症状
        if explanation.matched:
            matched_parts = []
            for m in explanation.matched:
                name = SYMPTOM_TYPE_NAMES.get(m.symptom_type, m.symptom_type.value)
                if include_severity and m.query_severity and m.case_severity:
                    q_sev_name = SEVERITY_LEVEL_NAMES.get(m.query_severity, m.query_severity.value)
                    c_sev_name = SEVERITY_LEVEL_NAMES.get(m.case_severity, m.case_severity.value)
                    matched_parts.append(f"{name}(查询:{q_sev_name}/案例:{c_sev_name})")
                else:
                    matched_parts.append(f"{name}(+)")
            parts.append("匹配：" + "、".join(matched_parts))
        else:
            parts.append("匹配：无")

        # 查询中有但案例中没有的
        if explanation.unmatched_query:
            unmatched_names = [
                SYMPTOM_TYPE_NAMES.get(st, st.value) + "(-)"
                for st in explanation.unmatched_query
            ]
            parts.append("查询独有：" + "、".join(unmatched_names))

        # 案例中有但查询中没有的
        if explanation.unmatched_case:
            unmatched_names = [
                SYMPTOM_TYPE_NAMES.get(st, st.value) + "(-)"
                for st in explanation.unmatched_case
            ]
            parts.append("案例独有：" + "、".join(unmatched_names))

        return "；".join(parts)

    def format_brief(self, explanation: MatchExplanation) -> str:
        """生成简短解释（仅显示匹配和不匹配症状名称）"""
        matched_names = [
            SYMPTOM_TYPE_NAMES.get(m.symptom_type, m.symptom_type.value)
            for m in explanation.matched
        ]
        unmatched_names = [
            SYMPTOM_TYPE_NAMES.get(st, st.value)
            for st in explanation.unmatched_query
        ]

        result = "匹配: " + (", ".join(matched_names) if matched_names else "无")
        if unmatched_names:
            result += " | 不匹配: " + ", ".join(unmatched_names)
        return result

    def get_match_summary(self, explanation: MatchExplanation) -> Dict:
        """获取匹配的汇总信息

        Returns:
            包含汇总信息的字典
        """
        return {
            "matched_count": len(explanation.matched),
            "unmatched_query_count": len(explanation.unmatched_query),
            "unmatched_case_count": len(explanation.unmatched_case),
            "match_rate": explanation.match_rate,
            "matched_symptoms": [m.symptom_type.value for m in explanation.matched],
            "unmatched_query_symptoms": [s.value for s in explanation.unmatched_query],
        }
