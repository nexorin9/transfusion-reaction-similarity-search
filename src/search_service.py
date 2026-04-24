"""主搜索服务 - 整合所有模块，提供统一搜索接口"""

import time
from typing import List, Optional, Dict

from symptom_types import ReactionType
from models import CurrentPatient, SearchResult, SearchResponse
from data_adapter import DataAdapter
from symptom_vector_engine import SymptomVectorEngine
from cbr_engine import CBREngine
from reaction_classifier import ReactionClassifier
from match_explainer import MatchExplainer
from result_ranker import ResultRanker
from logger import get_logger

# 获取日志记录器
logger = get_logger("TransfusionSearchService")


class TransfusionSearchService:
    """输血反应相似性搜索服务 - 整合所有模块的主服务类"""

    def __init__(self, config_path: Optional[str] = None,
                 data_dir: str = "data"):
        """初始化搜索服务

        Args:
            config_path: 配置文件路径
            data_dir: 数据目录路径
        """
        self.config_path = config_path
        self.data_dir = data_dir
        self.data_adapter: Optional[DataAdapter] = None
        self.vector_engine: Optional[SymptomVectorEngine] = None
        self.cbr_engine: Optional[CBREngine] = None
        self.classifier: Optional[ReactionClassifier] = None
        self.explainer: Optional[MatchExplainer] = None
        self.ranker: Optional[ResultRanker] = None
        self._initialized = False

    def initialize(self) -> None:
        """初始化所有子模块"""
        if self._initialized:
            return

        # 初始化数据适配器
        self.data_adapter = DataAdapter(data_dir=self.data_dir)
        cases = self.data_adapter.load_reaction_cases()

        # 初始化向量引擎
        self.vector_engine = SymptomVectorEngine(config_path=self.config_path)

        # 初始化 CBR 引擎
        self.cbr_engine = CBREngine(vector_engine=self.vector_engine)
        self.cbr_engine.fit(cases)

        # 初始化分类器
        self.classifier = ReactionClassifier(config_path=self.config_path)

        # 初始化解释器
        self.explainer = MatchExplainer()

        # 初始化排序器
        self.ranker = ResultRanker()

        self._initialized = True
        logger.info(f"初始化完成，加载 {len(cases)} 条案例")

    def search(self, current_patient: CurrentPatient,
               top_k: int = 5,
               threshold: float = 0.7) -> SearchResponse:
        """主搜索流程

        Args:
            current_patient: 当前患者数据
            top_k: 返回前 K 个最相似案例
            threshold: 相似度阈值

        Returns:
            SearchResponse 搜索响应
        """
        if not self._initialized:
            self.initialize()

        start_time = time.time()

        # 步骤1：症状向量构建
        patient_vector = self.vector_engine.symptom_to_vector(
            list(current_patient.symptoms),
            current_patient.severities
        )

        # 步骤2：CBR 检索
        raw_results = self.cbr_engine.search(patient_vector, top_k=top_k, threshold=threshold)

        # 步骤3：构建 SearchResult 列表（包含匹配解释）
        search_results = []
        for case, similarity_score in raw_results:
            # 生成匹配解释
            explanation = self.explainer.explain(
                list(current_patient.symptoms),
                case.symptoms,
                current_patient.severities,
                case.severities
            )

            # 构建 SearchResult
            matched_symptoms = explanation.matched
            search_result = SearchResult(
                case_id=case.case_id,
                similarity_score=round(similarity_score, 4),
                reaction_type=case.reaction_type,
                predicted_reaction_type=None,
                predicted_confidence=0.0,
                matched_symptoms=matched_symptoms,
                unmatched_symptoms=explanation.unmatched_query,
                disposal_steps=case.disposal_steps,
                outcome=case.outcome,
                onset_minutes=case.onset_minutes,
                blood_product=case.blood_product,
            )
            search_results.append(search_result)

        # 步骤4：结果排序（按相似度降序）
        search_results = self.ranker.rank_by_similarity(search_results)

        # 步骤5：预测反应类型（基于 CBR 结果投票）
        predicted_type, predicted_confidence = self._predict_reaction_type(search_results)

        # 计算耗时
        search_time_ms = (time.time() - start_time) * 1000

        return SearchResponse(
            patient_id=current_patient.patient_id,
            predicted_reaction_type=predicted_type,
            predicted_confidence=predicted_confidence,
            results=search_results,
            total_cases=self.cbr_engine.get_case_count(),
            search_time_ms=round(search_time_ms, 2),
        )

    def _predict_reaction_type(self, results: List[SearchResult]) -> tuple:
        """基于搜索结果预测反应类型（简单投票）

        Args:
            results: 搜索结果列表

        Returns:
            (ReactionType, confidence)
        """
        if not results:
            return ReactionType.OTHER, 0.0

        # 统计各反应类型数量
        type_counts: Dict[ReactionType, float] = {}
        for r in results:
            rt = r.reaction_type
            weight = r.similarity_score  # 使用相似度作为权重
            type_counts[rt] = type_counts.get(rt, 0.0) + weight

        # 找出最高票类型
        best_type = max(type_counts, key=type_counts.get)
        total_weight = sum(type_counts.values())
        confidence = type_counts[best_type] / total_weight if total_weight > 0 else 0.0

        return best_type, round(confidence, 2)

    def get_statistics(self) -> Dict:
        """获取数据集统计信息

        Returns:
            统计信息字典
        """
        if not self._initialized:
            self.initialize()
        return self.data_adapter.get_statistics()

    def reload_data(self) -> None:
        """重新加载数据（用于数据更新后）"""
        if not self._initialized:
            self.initialize()

        cases = self.data_adapter.load_reaction_cases()
        self.cbr_engine.fit(cases)
        logger.info(f"数据已重新加载，共 {len(cases)} 条案例")
