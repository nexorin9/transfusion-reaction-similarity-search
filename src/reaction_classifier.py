"""基于规则的反应类型分类器 - 根据症状组合判断输血反应类型"""

from typing import Dict, List, Set, Tuple, Optional
import yaml
from pathlib import Path

from symptom_types import SymptomType, SeverityLevel, ReactionType
from logger import get_logger

logger = get_logger("ReactionClassifier")


class ReactionClassifier:
    """反应类型分类器 - 基于规则判断输血反应类型"""

    def __init__(self, config_path: Optional[str] = None):
        """初始化分类器

        Args:
            config_path: 配置文件路径（可选）
        """
        self.config_path = config_path
        self.rules: Dict[ReactionType, Dict] = {}
        self._load_rules()

    def _load_rules(self) -> None:
        """从配置文件加载分类规则"""
        # 默认规则（与 config.yaml 中的 reaction_type_rules 对应）
        self.rules = {
            ReactionType.HEMOLYTIC: {
                "required_symptoms": {SymptomType.DARK_URINE, SymptomType.BP_CHANGE, SymptomType.CHILLS},
                "min_match": 3,
                "description": "溶血性反应三联征：尿色深 + 血压下降 + 寒战"
            },
            ReactionType.ALLERGIC: {
                "required_symptoms": {SymptomType.RASH, SymptomType.DYSPNEA},
                "min_match": 2,
                "description": "过敏性反应：皮疹 + 呼吸困难"
            },
            ReactionType.FEBRILE: {
                "required_symptoms": {SymptomType.FEVER, SymptomType.CHILLS},
                "exclude_symptoms": {SymptomType.RASH, SymptomType.DARK_URINE},
                "min_match": 2,
                "description": "发热性反应：发热 + 寒战，无皮疹和尿色深"
            },
            ReactionType.OTHER: {
                "required_symptoms": set(),
                "min_match": 0,
                "description": "其他类型反应"
            }
        }

        # 如果提供了配置文件，尝试覆盖默认规则
        if self.config_path is None:
            return

        config_file = Path(self.config_path)
        if not config_file.exists():
            return

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            if 'reaction_type_rules' not in config:
                return

            # 解析配置文件中的规则
            for rt_name, rt_config in config['reaction_type_rules'].items():
                try:
                    rt = ReactionType[rt_name]
                    required = rt_config.get('required_symptoms', [])
                    required_symptoms = set()
                    for sym_name in required:
                        try:
                            required_symptoms.add(SymptomType[sym_name])
                        except KeyError:
                            pass

                    exclude = rt_config.get('excluded_symptoms', [])
                    exclude_symptoms = set()
                    for sym_name in exclude:
                        try:
                            exclude_symptoms.add(SymptomType[sym_name])
                        except KeyError:
                            pass

                    self.rules[rt] = {
                        "required_symptoms": required_symptoms,
                        "exclude_symptoms": exclude_symptoms,
                        "min_match": rt_config.get('min_match', 0),
                        "description": rt_config.get('description', '')
                    }
                except KeyError:
                    pass

        except Exception as e:
            logger.warning(f"规则加载失败: {e}，使用默认规则")

    def classify(self, symptoms: List[SymptomType],
                 severities: Optional[Dict[SymptomType, SeverityLevel]] = None) -> Tuple[ReactionType, float]:
        """根据症状组合分类反应类型

        Args:
            symptoms: 症状类型列表
            severities: 症状严重程度映射（可选）

        Returns:
            (ReactionType, confidence) 元组
        """
        symptom_set = set(symptoms)

        # 按优先级检查各反应类型
        priority_order = [
            ReactionType.HEMOLYTIC,
            ReactionType.ALLERGIC,
            ReactionType.FEBRILE,
            ReactionType.OTHER
        ]

        best_match: Optional[ReactionType] = None
        best_confidence = 0.0

        for rt in priority_order:
            if rt == ReactionType.OTHER:
                # OTHER 是默认类型
                if best_match is None:
                    best_match = ReactionType.OTHER
                    best_confidence = 0.5
                continue

            rule = self.rules.get(rt, {})
            required = rule.get("required_symptoms", set())
            exclude = rule.get("exclude_symptoms", set())
            min_match = rule.get("min_match", 0)

            if not required:
                continue

            # 检查是否有排除症状
            if exclude and exclude & symptom_set:
                continue

            # 计算匹配数量
            matched = required & symptom_set
            match_count = len(matched)

            if match_count >= min_match:
                # 计算置信度
                confidence = self._compute_confidence(
                    matched, required, min_match, severities
                )

                if confidence > best_confidence:
                    best_match = rt
                    best_confidence = confidence

        if best_match is None:
            best_match = ReactionType.OTHER
            best_confidence = 0.5

        return best_match, best_confidence

    def _compute_confidence(self, matched: Set[SymptomType],
                            required: Set[SymptomType],
                            min_match: int,
                            severities: Optional[Dict[SymptomType, SeverityLevel]]) -> float:
        """计算分类置信度

        Args:
            matched: 匹配的症状集合
            required: 必需的症状集合
            min_match: 最小匹配数量
            severities: 严重程度映射

        Returns:
            置信度 (0.0-1.0)
        """
        if not required:
            return 0.5

        # 基础置信度 = 匹配数 / 要求数（但不超过1.0）
        base_confidence = min(len(matched) / len(required), 1.0)

        # 严重程度加成
        severity_boost = 0.0
        if severities:
            for sym in matched:
                if sym in severities:
                    sev = severities[sym]
                    if sev == SeverityLevel.SEVERE:
                        severity_boost += 0.1
                    elif sev == SeverityLevel.MODERATE:
                        severity_boost += 0.05

        # 组合置信度（上限1.0）
        confidence = min(base_confidence + severity_boost, 1.0)

        return round(confidence, 2)

    def get_rule_description(self, reaction_type: ReactionType) -> str:
        """获取反应类型的规则描述

        Args:
            reaction_type: 反应类型

        Returns:
            规则描述字符串
        """
        rule = self.rules.get(reaction_type, {})
        return rule.get("description", "")

    def get_matching_symptoms(self, symptoms: List[SymptomType],
                             reaction_type: ReactionType) -> List[SymptomType]:
        """获取与特定反应类型匹配的症状

        Args:
            symptoms: 症状列表
            reaction_type: 目标反应类型

        Returns:
            匹配的症状列表
        """
        symptom_set = set(symptoms)
        rule = self.rules.get(reaction_type, {})
        required = rule.get("required_symptoms", set())
        return list(required & symptom_set)
