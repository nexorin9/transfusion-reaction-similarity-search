"""数据适配层模块 - 历史输血反应案例数据的加载与模拟数据生成"""

import json
import random
from pathlib import Path
from typing import List, Dict, Optional, Set
from datetime import datetime, timedelta

from symptom_types import SymptomType, SeverityLevel, ReactionType
from models import ReactionCase
from logger import get_logger

# 获取日志记录器
logger = get_logger("DataAdapter")


class DataAdapter:
    """数据适配器 - 负责历史案例数据的加载和模拟数据生成"""

    # 各反应类型的典型症状组合
    REACTION_TYPICAL_SYMPTOMS = {
        ReactionType.HEMOLYTIC: {
            SymptomType.DARK_URINE,
            SymptomType.BP_CHANGE,
            SymptomType.CHILLS,
            SymptomType.FEVER,
        },
        ReactionType.ALLERGIC: {
            SymptomType.RASH,
            SymptomType.DYSPNEA,
            SymptomType.NAUSEA,
            SymptomType.HR_CHANGE,
        },
        ReactionType.FEBRILE: {
            SymptomType.FEVER,
            SymptomType.CHILLS,
            SymptomType.HR_CHANGE,
            SymptomType.NAUSEA,
        },
        ReactionType.OTHER: {
            SymptomType.NAUSEA,
            SymptomType.HR_CHANGE,
            SymptomType.BP_CHANGE,
        }
    }

    # 各反应类型的典型处置步骤
    REACTION_DISPOSAL_STEPS = {
        ReactionType.HEMOLYTIC: [
            "立即停止输血，更换输液管路",
            "保持静脉通路通畅",
            "重新配血并检测血清游离血红蛋白",
            "补充晶体液和胶体液维持血压",
            "密切监测尿量及颜色变化",
            "必要时给予碳酸氢钠碱化尿液",
            "通知输血科和主治医师",
            "保留血袋及患者血样送检"
        ],
        ReactionType.ALLERGIC: [
            "轻症：减慢输血速度，密切观察",
            "重症：立即停止输血",
            "肌注抗组胺药物（苯海拉明）",
            "静脉注射地塞米松",
            "喉头水肿时给予肾上腺素",
            "保持呼吸道通畅，备好气管插管",
            "密切监测生命体征",
            "通知输血科和主治医师"
        ],
        ReactionType.FEBRILE: [
            "减慢输血速度",
            "肌注地塞米松或异丙嗪",
            "物理降温",
            "密切监测体温变化",
            "排除溶血性反应可能",
            "如体温持续升高，停止输血",
            "将血袋及血样送输血科检测",
            "记录体温变化曲线"
        ],
        ReactionType.OTHER: [
            "减慢输血速度或暂停输血",
            "密切观察症状变化",
            "对症处理（如止吐、保暖等）",
            "排除其他输血反应类型",
            "必要时停止输血",
            "通知输血科会诊",
            "做好病情记录和交接"
        ]
    }

    # 血液制品类型
    BLOOD_PRODUCTS = [
        "红细胞悬液",
        "浓缩红细胞",
        "新鲜冰冻血浆",
        "普通冰冻血浆",
        "血小板",
        "冷沉淀",
        "全血"
    ]

    # 转归结果
    OUTCOMES = ["痊愈", "好转", "稳定", "未愈", "死亡"]

    def __init__(self, data_dir: str = "data"):
        """初始化数据适配器

        Args:
            data_dir: 数据目录路径（相对于项目根目录）
        """
        self.data_dir = Path(data_dir)
        self.reaction_cases: List[ReactionCase] = []
        self._cases_loaded = False

    def load_reaction_cases(self, filepath: Optional[str] = None) -> List[ReactionCase]:
        """从文件加载历史案例数据

        Args:
            filepath: 案例数据文件路径，若为None则使用默认路径

        Returns:
            ReactionCase对象列表
        """
        if filepath is None:
            filepath = self.data_dir / "reaction_cases.json"
        else:
            filepath = Path(filepath)

        if not filepath.exists():
            logger.warning(f"案例文件不存在: {filepath}")
            logger.info("将生成模拟数据...")
            self.generate_simulated_cases()
            return self.reaction_cases

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                cases_data = json.load(f)

            self.reaction_cases = []
            for case_dict in cases_data:
                try:
                    case = self._parse_case_dict(case_dict)
                    self.reaction_cases.append(case)
                except Exception as e:
                    logger.error(f"解析案例失败: {case_dict.get('case_id', 'unknown')}, 错误: {e}")
                    continue

            logger.info(f"成功加载 {len(self.reaction_cases)} 条历史案例")
            self._cases_loaded = True
            return self.reaction_cases

        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}")
            raise ValueError(f"案例文件格式错误: {filepath}")
        except Exception as e:
            logger.error(f"加载案例失败: {e}")
            raise

    def generate_simulated_cases(self, n: int = 100,
                                 output_path: Optional[str] = None) -> List[ReactionCase]:
        """生成模拟历史案例数据

        Args:
            n: 生成案例数量
            output_path: 输出文件路径，若为None则保存到默认路径

        Returns:
            ReactionCase对象列表
        """
        logger.info(f"开始生成 {n} 条模拟案例...")

        cases = []
        reaction_types = list(ReactionType)
        cases_per_type = n // len(reaction_types)

        for rt in reaction_types:
            for i in range(cases_per_type):
                case = self._generate_single_case(rt, i, cases_per_type)
                cases.append(case)

        # 处理余数，随机分配
        remainder = n - len(cases)
        for _ in range(remainder):
            rt = random.choice(reaction_types)
            case = self._generate_single_case(rt, random.randint(0, 9999), cases_per_type)
            cases.append(case)

        # 打乱顺序
        random.shuffle(cases)

        # 更新ID序号
        for idx, case in enumerate(cases):
            case.case_id = f"CASE{idx + 1:05d}"

        self.reaction_cases = cases

        # 保存到文件
        if output_path is None:
            output_path = self.data_dir / "reaction_cases.json"
        else:
            output_path = Path(output_path)

        self._save_cases_to_file(cases, output_path)

        logger.info(f"模拟数据生成完成: {len(cases)} 条案例")
        self._log_distribution()
        self._cases_loaded = True

        return cases

    def _generate_single_case(self, reaction_type: ReactionType,
                               index: int, base_count: int) -> ReactionCase:
        """生成单个模拟案例

        Args:
            reaction_type: 反应类型
            index: 案例索引
            base_count: 每种类型的基准数量

        Returns:
            ReactionCase对象
        """
        typical_symptoms = self.REACTION_TYPICAL_SYMPTOMS[reaction_type]

        # 随机选择症状（保留典型症状，随机添加或删除部分）
        symptoms: Set[SymptomType] = set()
        symptoms.add(random.choice(list(typical_symptoms)))  # 至少一个典型症状

        # 随机决定是否包含其他典型症状
        for sym in typical_symptoms:
            if random.random() > 0.3:  # 70%概率保留
                symptoms.add(sym)

        # 可能添加其他症状
        other_symptoms = [s for s in SymptomType if s not in symptoms]
        if other_symptoms and random.random() > 0.5:
            extra = random.choice(other_symptoms)
            symptoms.add(extra)

        # 生成严重程度
        severities: Dict[SymptomType, SeverityLevel] = {}
        for sym in symptoms:
            severities[sym] = random.choice(list(SeverityLevel))

        # 生成发病时间（分钟）
        if reaction_type == ReactionType.HEMOLYTIC:
            onset_minutes = random.randint(5, 60)  # 溶血性通常较快
        elif reaction_type == ReactionType.ALLERGIC:
            onset_minutes = random.randint(5, 30)  # 过敏性通常很快
        else:
            onset_minutes = random.randint(15, 120)

        # 选择处置步骤
        disposal_steps = random.sample(
            self.REACTION_DISPOSAL_STEPS[reaction_type],
            k=random.randint(3, len(self.REACTION_DISPOSAL_STEPS[reaction_type]))
        )

        # 转归结果（过敏性和发热性通常预后较好）
        if reaction_type in [ReactionType.ALLERGIC, ReactionType.FEBRILE]:
            outcome = random.choices(
                ["痊愈", "好转", "稳定"],
                weights=[0.5, 0.4, 0.1]
            )[0]
        else:
            outcome = random.choices(
                ["痊愈", "好转", "稳定", "未愈"],
                weights=[0.3, 0.4, 0.2, 0.1]
            )[0]

        # 血液制品和输血量
        blood_product = random.choice(self.BLOOD_PRODUCTS)
        transfusion_volume = random.choice([200, 300, 400, 450, 500, 600])

        return ReactionCase(
            case_id=f"TEMP_{reaction_type.value}_{index}",
            patient_id=f"P{base_count + index + 1:06d}",
            symptoms=symptoms,
            severities=severities,
            reaction_type=reaction_type,
            onset_minutes=onset_minutes,
            outcome=outcome,
            disposal_steps=disposal_steps,
            blood_product=blood_product,
            transfusion_volume=transfusion_volume,
            record_time=datetime.now() - timedelta(days=random.randint(1, 365))
        )

    def _parse_case_dict(self, case_dict: Dict) -> ReactionCase:
        """将字典解析为ReactionCase对象

        Args:
            case_dict: 案例字典

        Returns:
            ReactionCase对象
        """
        # 解析症状类型
        symptoms = set()
        for sym_name in case_dict.get("symptoms", []):
            try:
                symptoms.add(SymptomType(sym_name.lower()))
            except ValueError:
                pass  # 跳过未知症状

        # 解析严重程度
        severities = {}
        for sym_name, sev_name in case_dict.get("severities", {}).items():
            try:
                sym = SymptomType(sym_name.lower())
                severities[sym] = SeverityLevel(sev_name.lower())
            except ValueError:
                pass

        # 解析反应类型
        reaction_type = ReactionType(case_dict.get("reaction_type", "other").lower())

        # 解析记录时间
        record_time = None
        if case_dict.get("record_time"):
            try:
                record_time = datetime.fromisoformat(case_dict["record_time"])
            except (ValueError, TypeError):
                pass

        return ReactionCase(
            case_id=case_dict["case_id"],
            patient_id=case_dict["patient_id"],
            symptoms=symptoms,
            severities=severities,
            reaction_type=reaction_type,
            onset_minutes=case_dict.get("onset_minutes", 0),
            outcome=case_dict.get("outcome", ""),
            disposal_steps=case_dict.get("disposal_steps", []),
            blood_product=case_dict.get("blood_product", ""),
            transfusion_volume=case_dict.get("transfusion_volume", 0),
            record_time=record_time
        )

    def _save_cases_to_file(self, cases: List[ReactionCase], filepath: Path) -> None:
        """保存案例到JSON文件

        Args:
            cases: ReactionCase列表
            filepath: 输出文件路径
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)

        cases_data = [case.to_dict() for case in cases]

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(cases_data, f, ensure_ascii=False, indent=2)

        logger.info(f"案例数据已保存到: {filepath}")

    def _log_distribution(self) -> None:
        """记录各反应类型的分布情况"""
        if not self.reaction_cases:
            return

        distribution = {}
        for case in self.reaction_cases:
            rt = case.reaction_type.value
            distribution[rt] = distribution.get(rt, 0) + 1

        logger.info("案例分布:")
        for rt, count in sorted(distribution.items()):
            pct = count / len(self.reaction_cases) * 100
            logger.info(f"  - {rt}: {count} ({pct:.1f}%)")

    def get_cases(self) -> List[ReactionCase]:
        """获取已加载的案例列表"""
        if not self._cases_loaded:
            self.load_reaction_cases()
        return self.reaction_cases

    def get_cases_by_reaction_type(self, reaction_type: ReactionType) -> List[ReactionCase]:
        """按反应类型筛选案例

        Args:
            reaction_type: 反应类型

        Returns:
            符合条件的案例列表
        """
        if not self._cases_loaded:
            self.load_reaction_cases()
        return [c for c in self.reaction_cases if c.reaction_type == reaction_type]

    def get_statistics(self) -> Dict:
        """获取数据集统计信息

        Returns:
            包含统计信息的字典
        """
        if not self._cases_loaded:
            self.load_reaction_cases()

        total = len(self.reaction_cases)
        if total == 0:
            return {"total": 0}

        # 各反应类型分布
        type_dist = {}
        for case in self.reaction_cases:
            rt = case.reaction_type.value
            type_dist[rt] = type_dist.get(rt, 0) + 1

        # 平均症状数
        avg_symptoms = sum(len(c.symptoms) for c in self.reaction_cases) / total

        return {
            "total": total,
            "type_distribution": type_dist,
            "avg_symptoms_per_case": round(avg_symptoms, 2)
        }
