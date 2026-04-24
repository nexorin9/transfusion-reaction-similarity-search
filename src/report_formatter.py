"""CLI 彩色报告格式化器"""

from typing import List, Optional
from models import SearchResponse, SearchResult
from symptom_types import REACTION_TYPE_NAMES, SYMPTOM_TYPE_NAMES


class ReportFormatter:
    """报告格式化器 - 生成彩色 CLI 文本报告"""

    # ANSI 颜色码
    COLOR_RESET = "\033[0m"
    COLOR_RED = "\033[91m"
    COLOR_GREEN = "\033[92m"
    COLOR_YELLOW = "\033[93m"
    COLOR_BLUE = "\033[94m"
    COLOR_MAGENTA = "\033[95m"
    COLOR_CYAN = "\033[96m"
    COLOR_WHITE = "\033[97m"
    COLOR_BOLD = "\033[1m"
    COLOR_DIM = "\033[2m"

    def __init__(self, use_color: bool = True):
        """初始化格式化器

        Args:
            use_color: 是否使用彩色输出（Windows 环境可设为 False）
        """
        self.use_color = use_color

    def _color(self, text: str, color: str) -> str:
        """给文本添加颜色"""
        if not self.use_color:
            return text
        return f"{color}{text}{self.COLOR_RESET}"

    def _bold(self, text: str) -> str:
        """加粗文本"""
        if not self.use_color:
            return text
        return f"{self.COLOR_BOLD}{text}{self.COLOR_RESET}"

    def format_text_report(self, response: SearchResponse,
                          patient_info: Optional[dict] = None) -> str:
        """生成彩色 CLI 文本报告

        Args:
            response: 搜索响应
            patient_info: 患者附加信息（可选）

        Returns:
            格式化的报告文本
        """
        lines = []

        # 标题栏
        lines.append("")
        lines.append(self._color("=" * 64, self.COLOR_CYAN))
        lines.append(self._color(f"  {'输血反应相似性搜索报告':^56}", self.COLOR_CYAN))
        lines.append(self._color("=" * 64, self.COLOR_CYAN))

        # 患者信息
        lines.append("")
        lines.append(self._bold("【患者信息】"))
        lines.append(f"  患者ID: {self._color(response.patient_id, self.COLOR_YELLOW)}")
        if patient_info:
            for key, value in patient_info.items():
                lines.append(f"  {key}: {value}")

        # 预测结果
        lines.append("")
        lines.append(self._bold("【反应类型预测】"))
        reaction_name = REACTION_TYPE_NAMES.get(
            response.predicted_reaction_type,
            response.predicted_reaction_type.value
        )
        lines.append(f"  预测类型: {self._color(reaction_name, self.COLOR_GREEN)}")
        lines.append(f"  置信度: {self._color(f'{response.predicted_confidence:.2f}', self.COLOR_GREEN)}")

        # 搜索统计
        lines.append("")
        lines.append(self._bold("【搜索统计】"))
        lines.append(f"  案例库总量: {response.total_cases}")
        lines.append(f"  相似案例数: {len(response.results)}")
        lines.append(f"  搜索耗时: {self._color(f'{response.search_time_ms:.2f}ms', self.COLOR_DIM)}")

        # 相似案例列表
        if response.results:
            lines.append("")
            lines.append(self._color("-" * 64, self.COLOR_CYAN))
            lines.append(self._bold(f"【Top-{len(response.results)} 相似案例】"))
            lines.append(self._color("-" * 64, self.COLOR_CYAN))

            for i, r in enumerate(response.results, 1):
                lines.extend(self._format_single_result(r, i))

        # 页脚
        lines.append("")
        lines.append(self._color("=" * 64, self.COLOR_CYAN))
        lines.append(self._color("  报告生成时间: " + self._get_timestamp(), self.COLOR_DIM))
        lines.append(self._color("=" * 64, self.COLOR_CYAN))

        return "\n".join(lines)

    def _format_single_result(self, result: SearchResult, index: int) -> List[str]:
        """格式化单个搜索结果

        Args:
            result: 搜索结果
            index: 结果索引

        Returns:
            格式化后的行列表
        """
        lines = []

        # 案例标题
        lines.append("")
        lines.append(self._bold(f"  案例 {index}: {result.case_id}"))

        # 基本信息行
        sim_color = self._get_similarity_color(result.similarity_score)
        lines.append(f"    相似度: {self._color(f'{result.similarity_score:.4f}', sim_color)}")
        lines.append(f"    反应类型: {REACTION_TYPE_NAMES.get(result.reaction_type, result.reaction_type.value)}")
        lines.append(f"    转归结果: {result.outcome}")
        lines.append(f"    发病时间: 输血后 {result.onset_minutes} 分钟")
        lines.append(f"    血液制品: {result.blood_product}")

        # 匹配症状
        matched = [m for m in result.matched_symptoms if m.is_matched]
        unmatched = result.unmatched_symptoms

        if matched:
            matched_str = ", ".join([
                f"{SYMPTOM_TYPE_NAMES.get(m.symptom_type, m.symptom_type.value)}"
                for m in matched
            ])
            lines.append(f"    匹配症状: {self._color(matched_str, self.COLOR_GREEN)}")

        if unmatched:
            unmatched_str = ", ".join([
                SYMPTOM_TYPE_NAMES.get(s, s.value) for s in unmatched
            ])
            lines.append(f"    不匹配: {self._color(unmatched_str, self.COLOR_RED)}")

        # 处置建议
        if result.disposal_steps:
            lines.append(f"    处置建议 ({len(result.disposal_steps)} 步):")
            for step in result.disposal_steps[:4]:
                lines.append(f"      {self._color('▶', self.COLOR_MAGENTA)} {step}")
            if len(result.disposal_steps) > 4:
                lines.append(f"      ... (共 {len(result.disposal_steps)} 步)")

        return lines

    def _get_similarity_color(self, score: float) -> str:
        """根据相似度分数返回颜色"""
        if score >= 0.9:
            return self.COLOR_GREEN
        elif score >= 0.7:
            return self.COLOR_CYAN
        elif score >= 0.5:
            return self.COLOR_YELLOW
        else:
            return self.COLOR_RED

    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def format_summary(self, response: SearchResponse) -> str:
        """生成简短摘要（单行）"""
        reaction_name = REACTION_TYPE_NAMES.get(
            response.predicted_reaction_type,
            response.predicted_reaction_type.value
        )
        return (f"[{response.patient_id}] "
                f"预测: {reaction_name} (置信{response.predicted_confidence:.0%}), "
                f"找到 {len(response.results)} 个相似案例")
