"""搜索结果排序和过滤模块"""

from typing import List, Dict, Optional
from models import SearchResult
from symptom_types import ReactionType


class ResultRanker:
    """搜索结果排序器 - 支持多维度排序、过滤和聚合"""

    def __init__(self):
        pass

    def rank_by_similarity(self, results: List[SearchResult]) -> List[SearchResult]:
        """按相似度降序排列

        Args:
            results: 搜索结果列表

        Returns:
            排序后的结果列表
        """
        return sorted(results, key=lambda x: x.similarity_score, reverse=True)

    def rank_by_outcome(self, results: List[SearchResult],
                        preferred_outcomes: Optional[List[str]] = None) -> List[SearchResult]:
        """优先展示「处置成功」的历史案例

        Args:
            results: 搜索结果列表
            preferred_outcomes: 优先展示的转归列表（默认为痊愈、好转）

        Returns:
            按转归优先级排序的结果列表
        """
        if preferred_outcomes is None:
            preferred_outcomes = ["痊愈", "好转", "稳定", "未愈"]

        outcome_priority = {outcome: idx for idx, outcome in enumerate(preferred_outcomes)}

        def outcome_score(r: SearchResult) -> tuple:
            # 第一排序：转归优先级（数值小的优先）
            outcome_rank = outcome_priority.get(r.outcome, len(preferred_outcomes))
            # 第二排序：相似度
            return (outcome_rank, -r.similarity_score)

        return sorted(results, key=outcome_score)

    def rank_by_reaction_type(self, results: List[SearchResult]) -> List[SearchResult]:
        """按反应类型分组并保持相似度排序

        Args:
            results: 搜索结果列表

        Returns:
            按反应类型分组的列表（保持组内相似度降序）
        """
        # 先按反应类型分组
        groups: Dict[ReactionType, List[SearchResult]] = {}
        for r in results:
            if r.reaction_type not in groups:
                groups[r.reaction_type] = []
            groups[r.reaction_type].append(r)

        # 组内按相似度降序
        for rt in groups:
            groups[rt] = self.rank_by_similarity(groups[rt])

        # 按反应类型优先级顺序拼接
        priority_order = [
            ReactionType.HEMOLYTIC,
            ReactionType.ALLERGIC,
            ReactionType.FEBRILE,
            ReactionType.OTHER
        ]

        sorted_results = []
        for rt in priority_order:
            if rt in groups:
                sorted_results.extend(groups[rt])

        # 添加不在优先级列表中的类型
        for rt in groups:
            if rt not in priority_order:
                sorted_results.extend(groups[rt])

        return sorted_results

    def filter_by_reaction_type(self, results: List[SearchResult],
                               reaction_type: ReactionType) -> List[SearchResult]:
        """按反应类型过滤

        Args:
            results: 搜索结果列表
            reaction_type: 目标反应类型

        Returns:
            过滤后的结果列表
        """
        return [r for r in results if r.reaction_type == reaction_type]

    def filter_by_reaction_types(self, results: List[SearchResult],
                                 reaction_types: List[ReactionType]) -> List[SearchResult]:
        """按多个反应类型过滤

        Args:
            results: 搜索结果列表
            reaction_types: 目标反应类型列表

        Returns:
            过滤后的结果列表
        """
        type_set = set(reaction_types)
        return [r for r in results if r.reaction_type in type_set]

    def filter_by_min_similarity(self, results: List[SearchResult],
                                  min_similarity: float) -> List[SearchResult]:
        """按最低相似度过滤

        Args:
            results: 搜索结果列表
            min_similarity: 最低相似度阈值

        Returns:
            过滤后的结果列表
        """
        return [r for r in results if r.similarity_score >= min_similarity]

    def deduplicate(self, results: List[SearchResult]) -> List[SearchResult]:
        """按 case_id 去重

        Args:
            results: 搜索结果列表

        Returns:
            去重后的结果列表（保留相似度最高的）
        """
        seen: Dict[str, SearchResult] = {}
        for r in results:
            if r.case_id not in seen:
                seen[r.case_id] = r
            else:
                # 保留相似度更高的
                if r.similarity_score > seen[r.case_id].similarity_score:
                    seen[r.case_id] = r

        return list(seen.values())

    def aggregate_by_reaction_type(self, results: List[SearchResult]) -> Dict[ReactionType, List[SearchResult]]:
        """按反应类型聚合

        Args:
            results: 搜索结果列表

        Returns:
            {反应类型: [结果列表]} 的字典
        """
        groups: Dict[ReactionType, List[SearchResult]] = {}
        for r in results:
            if r.reaction_type not in groups:
                groups[r.reaction_type] = []
            groups[r.reaction_type].append(r)
        return groups

    def get_reaction_type_distribution(self, results: List[SearchResult]) -> Dict[str, int]:
        """获取搜索结果中反应类型的分布

        Args:
            results: 搜索结果列表

        Returns:
            {反应类型名称: 数量} 的字典
        """
        dist: Dict[str, int] = {}
        for r in results:
            rt_name = r.reaction_type.value
            dist[rt_name] = dist.get(rt_name, 0) + 1
        return dist

    def rerank_by_confidence(self, results: List[SearchResult],
                            weight_similarity: float = 0.6,
                            weight_confidence: float = 0.4) -> List[SearchResult]:
        """综合相似度和分类置信度重新排序

        Args:
            results: 搜索结果列表
            weight_similarity: 相似度权重
            weight_confidence: 置信度权重

        Returns:
            综合排序后的结果列表
        """
        def combined_score(r: SearchResult) -> float:
            confidence = r.predicted_confidence if r.predicted_confidence > 0 else r.similarity_score
            return (weight_similarity * r.similarity_score +
                    weight_confidence * confidence)

        return sorted(results, key=combined_score, reverse=True)
