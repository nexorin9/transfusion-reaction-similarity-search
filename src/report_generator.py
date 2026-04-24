"""HTML 报告生成器 - 使用 Jinja2 模板生成可视化 HTML 报告"""

from pathlib import Path
from typing import Optional
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape
from models import SearchResponse
from symptom_types import REACTION_TYPE_NAMES, SYMPTOM_TYPE_NAMES
from logger import get_logger

logger = get_logger("HTMLReportGenerator")


class HTMLReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, template_dir: Optional[str] = None):
        """初始化报告生成器

        Args:
            template_dir: 模板目录路径
        """
        if template_dir is None:
            template_dir = Path(__file__).parent.parent / "templates"
        else:
            template_dir = Path(template_dir)

        self.template_dir = template_dir
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def generate_html_report(self, response: SearchResponse,
                              output_path: str,
                              title: str = "输血反应相似性搜索报告") -> None:
        """生成 HTML 报告

        Args:
            response: 搜索响应
            output_path: 输出文件路径
            title: 报告标题
        """
        template = self.env.get_template("report_template.html")

        # 准备数据
        data = self._prepare_report_data(response, title)

        # 渲染模板
        html_content = template.render(**data)

        # 写入文件
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"报告已生成: {output_path}")

    def _prepare_report_data(self, response: SearchResponse, title: str) -> dict:
        """准备报告数据

        Args:
            response: 搜索响应
            title: 报告标题

        Returns:
            模板数据字典
        """
        # 反应类型分布
        reaction_dist = {}
        for r in response.results:
            rt_name = REACTION_TYPE_NAMES.get(r.reaction_type, r.reaction_type.value)
            reaction_dist[rt_name] = reaction_dist.get(rt_name, 0) + 1

        # 症状匹配热力图数据
        symptom_matrix = self._build_symptom_matrix(response.results)

        # 相似案例数据
        case_data = []
        for r in response.results:
            matched_names = [
                SYMPTOM_TYPE_NAMES.get(m.symptom_type, m.symptom_type.value)
                for m in r.matched_symptoms if m.is_matched
            ]
            unmatched_names = [
                SYMPTOM_TYPE_NAMES.get(s, s.value) for s in r.unmatched_symptoms
            ]
            case_data.append({
                'case_id': r.case_id,
                'similarity': r.similarity_score,
                'reaction_type': REACTION_TYPE_NAMES.get(r.reaction_type, r.reaction_type.value),
                'outcome': r.outcome,
                'onset_minutes': r.onset_minutes,
                'blood_product': r.blood_product,
                'matched_symptoms': matched_names,
                'unmatched_symptoms': unmatched_names,
                'disposal_steps': r.disposal_steps,
                'match_rate': len(matched_names) / (len(matched_names) + len(unmatched_names))
                                if (matched_names or unmatched_names) else 0
            })

        # 相似度条形图数据
        similarity_data = [r.similarity_score for r in response.results]

        return {
            'title': title,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'patient_id': response.patient_id,
            'predicted_type': REACTION_TYPE_NAMES.get(
                response.predicted_reaction_type,
                response.predicted_reaction_type.value
            ),
            'predicted_confidence': response.predicted_confidence,
            'search_time_ms': response.search_time_ms,
            'total_cases': response.total_cases,
            'result_count': len(response.results),
            'case_data': case_data,
            'reaction_dist': reaction_dist,
            'symptom_matrix': symptom_matrix,
            'similarity_data': similarity_data,
        }

    def _build_symptom_matrix(self, results: list) -> dict:
        """构建症状匹配热力图矩阵

        Args:
            results: 搜索结果列表

        Returns:
            热力图数据 {symptom_name: [match_score per case]}
        """
        from symptom_types import SymptomType

        matrix = {}
        for st in SymptomType:
            symptom_name = SYMPTOM_TYPE_NAMES.get(st, st.value)
            scores = []
            for r in results:
                # 检查该症状是否匹配
                matched = [m for m in r.matched_symptoms if m.symptom_type == st and m.is_matched]
                if matched:
                    scores.append(1.0)  # 完全匹配
                elif st in r.unmatched_symptoms:
                    scores.append(0.0)  # 不匹配
                else:
                    scores.append(-1)  # 不相关（案例或查询中都没有）
            matrix[symptom_name] = scores

        return matrix
