"""CLI 主入口 - 命令行接口实现"""

import argparse
import json
import sys
from typing import List

from symptom_types import SymptomType, SeverityLevel, get_symptom_by_name, get_severity_by_name, REACTION_TYPE_NAMES
from models import CurrentPatient
from search_service import TransfusionSearchService
from report_generator import HTMLReportGenerator
from error_handler import (
    TransfusionSearchError,
    DataLoadError,
    DataParseError,
    PatientValidationError,
    error_handler
)


@error_handler
def parse_symptom_list(symptoms_str: str) -> List[SymptomType]:
    """解析症状字符串列表"""
    if not symptoms_str:
        return []
    symptoms = []
    unknown_symptoms = []
    for name in symptoms_str.split(','):
        name = name.strip()
        if name:
            try:
                symptoms.append(get_symptom_by_name(name))
            except ValueError:
                unknown_symptoms.append(name)
    if unknown_symptoms:
        raise PatientValidationError(
            f"未知症状类型: {', '.join(unknown_symptoms)}",
            "请使用有效的症状类型，可用症状: chills, fever, rash, bp_change, hr_change, dyspnea, nausea, dark_urine"
        )
    return symptoms


@error_handler
def parse_severity_dict(severities_str: str) -> dict:
    """解析严重程度字符串，格式: symptom:level,symptom:level"""
    if not severities_str:
        return {}
    severities = {}
    unknown_items = []
    for item in severities_str.split(','):
        item = item.strip()
        if ':' in item:
            sym_name, sev_name = item.split(':', 1)
            sym_name = sym_name.strip()
            sev_name = sev_name.strip()
            try:
                sym = get_symptom_by_name(sym_name)
                sev = get_severity_by_name(sev_name)
                severities[sym] = sev
            except ValueError:
                unknown_items.append(f"{sym_name}:{sev_name}")
    if unknown_items:
        raise PatientValidationError(
            f"未知症状或严重程度: {', '.join(unknown_items)}",
            "请使用有效的症状:严重程度组合，可用症状: chills, fever, rash, bp_change, hr_change, dyspnea, nausea, dark_urine，严重程度: light, moderate, severe"
        )
    return severities


@error_handler
def interactive_input() -> CurrentPatient:
    """交互式输入患者信息"""
    print("\n=== 输血反应相似性搜索 - 交互式输入 ===")
    print("可用症状: chills, fever, rash, bp_change, hr_change, dyspnea, nausea, dark_urine")
    print("严重程度: light, moderate, severe")
    print("输入格式示例: fever,chills,rash (症状用逗号分隔)")
    print()

    patient_id = input("患者ID [默认: INTERACTIVE001]: ").strip() or "INTERACTIVE001"

    symptoms_input = input("症状列表 (用逗号分隔): ").strip()
    symptoms = parse_symptom_list(symptoms_input)

    severities_input = input("严重程度 (格式: symptom:level, 用逗号分隔，可选): ").strip()
    severities = parse_severity_dict(severities_input)

    # 如果用户没有指定严重程度，默认设为 MODERATE
    for sym in symptoms:
        if sym not in severities:
            severities[sym] = SeverityLevel.MODERATE

    blood_product = input("血液制品 [默认: 红细胞悬液]: ").strip() or "红细胞悬液"

    volume_input = input("输血量(ml) [默认: 300]: ").strip()
    try:
        transfusion_volume = float(volume_input) if volume_input else 300.0
    except ValueError:
        transfusion_volume = 300.0

    return CurrentPatient(
        patient_id=patient_id,
        symptoms=set(symptoms),
        severities=severities,
        blood_product=blood_product,
        transfusion_volume=transfusion_volume,
    )


@error_handler
def load_patient_from_file(filepath: str) -> CurrentPatient:
    """从 JSON 文件加载患者数据"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        raise DataLoadError(f"文件不存在: {filepath}", "请检查文件路径是否正确")
    except json.JSONDecodeError as e:
        raise DataParseError(f"JSON 解析失败: {e}", "请检查文件内容是否为有效的 JSON 格式")

    # 支持单患者和多患者格式
    if isinstance(data, list):
        data = data[0]  # 取第一个患者

    # 验证必填字段
    if 'patient_id' not in data:
        raise PatientValidationError("缺少必填字段: patient_id", "请检查输入数据是否包含 patient_id 字段")

    symptoms = []
    unknown_symptoms = []
    for sym_name in data.get('symptoms', []):
        try:
            symptoms.append(get_symptom_by_name(sym_name))
        except ValueError:
            unknown_symptoms.append(sym_name)

    if unknown_symptoms:
        raise PatientValidationError(
            f"未知症状类型: {', '.join(unknown_symptoms)}",
            "请使用有效的症状类型，可用症状: chills, fever, rash, bp_change, hr_change, dyspnea, nausea, dark_urine"
        )

    severities = {}
    unknown_severities = []
    for sym_name, sev_name in data.get('severities', {}).items():
        try:
            sym = get_symptom_by_name(sym_name)
            severities[sym] = get_severity_by_name(sev_name)
        except ValueError:
            unknown_severities.append(f"{sym_name}:{sev_name}")

    if unknown_severities:
        raise PatientValidationError(
            f"未知症状或严重程度: {', '.join(unknown_severities)}",
            "请使用有效的症状:严重程度组合"
        )

    return CurrentPatient(
        patient_id=data.get('patient_id', 'UNKNOWN'),
        symptoms=set(symptoms),
        severities=severities,
        blood_product=data.get('blood_product', ''),
        transfusion_volume=data.get('transfusion_volume', 0),
    )


def main():
    """CLI 主函数"""
    parser = argparse.ArgumentParser(
        description='输血反应相似性搜索系统 - 根据患者症状检索相似历史案例',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python -m src.cli --input data/sample_patient.json
  python -m src.cli --interactive
  python -m src.cli --input data/sample_patient.json --top-k 10 --threshold 0.8
  python -m src.cli --input data/sample_patient.json --format json --output result.json
        '''
    )

    parser.add_argument('--input', '-i', type=str,
                        help='患者数据 JSON 文件路径')
    parser.add_argument('--interactive', action='store_true',
                        help='交互式输入患者症状')
    parser.add_argument('--top-k', '-k', type=int, default=5,
                        help='返回相似案例数量 (默认: 5)')
    parser.add_argument('--threshold', '-t', type=float, default=0.7,
                        help='相似度阈值 (默认: 0.7)')
    parser.add_argument('--output', '-o', type=str,
                        help='输出文件路径 (JSON 格式)')
    parser.add_argument('--format', '-f', choices=['text', 'json'], default='text',
                        help='输出格式 (默认: text)')
    parser.add_argument('--html', action='store_true',
                        help='生成 HTML 可视化报告')
    parser.add_argument('--config', '-c', type=str, default='config.yaml',
                        help='配置文件路径 (默认: config.yaml)')

    args = parser.parse_args()

    # 检查参数
    if not args.input and not args.interactive:
        parser.error('需要指定 --input 或 --interactive')

    # 初始化服务
    try:
        service = TransfusionSearchService(config_path=args.config)
        service.initialize()
    except TransfusionSearchError as e:
        print(f"\033[91m错误: {e.message}\033[0m", file=sys.stderr)
        print(f"\033[93m建议: {e.suggestion}\033[0m", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\033[91m系统错误: 服务初始化失败 - {e}\033[0m", file=sys.stderr)
        print("\033[93m建议: 请联系系统开发者\033[0m", file=sys.stderr)
        sys.exit(1)

    # 获取患者数据
    try:
        if args.interactive:
            patient = interactive_input()
        else:
            patient = load_patient_from_file(args.input)
    except TransfusionSearchError as e:
        print(f"\033[91m错误: {e.message}\033[0m", file=sys.stderr)
        print(f"\033[93m建议: {e.suggestion}\033[0m", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\033[91m系统错误: 数据加载失败 - {e}\033[0m", file=sys.stderr)
        print("\033[93m建议: 请联系系统开发者\033[0m", file=sys.stderr)
        sys.exit(1)

    # 执行搜索
    try:
        response = service.search(patient, top_k=args.top_k, threshold=args.threshold)
    except TransfusionSearchError as e:
        print(f"\033[91m错误: {e.message}\033[0m", file=sys.stderr)
        print(f"\033[93m建议: {e.suggestion}\033[0m", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\033[91m系统错误: 搜索失败 - {e}\033[0m", file=sys.stderr)
        print("\033[93m建议: 请联系系统开发者\033[0m", file=sys.stderr)
        sys.exit(1)

    # 输出结果
    if args.format == 'json':
        output_data = response.to_dict()
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            print(f"[CLI] 结果已保存到: {args.output}")
        else:
            print(json.dumps(output_data, ensure_ascii=False, indent=2))
    else:
        # 彩色文本输出
        print("\n" + "=" * 60)
        print("  输血反应相似性搜索结果")
        print("=" * 60)

        print(f"\n患者ID: {response.patient_id}")
        print(f"预测反应类型: {REACTION_TYPE_NAMES.get(response.predicted_reaction_type, response.predicted_reaction_type.value)}")
        print(f"预测置信度: {response.predicted_confidence:.2f}")
        print(f"搜索耗时: {response.search_time_ms:.2f}ms")
        print(f"案例库总案例数: {response.total_cases}")
        print(f"找到相似案例: {len(response.results)} 个")

        if response.results:
            print("\n" + "-" * 60)
            print(f"  Top-{len(response.results)} 相似案例")
            print("-" * 60)

            for i, r in enumerate(response.results, 1):
                print(f"\n  【案例 {i}】 {r.case_id}")
                print(f"  相似度: \033[92m{r.similarity_score:.4f}\033[0m")
                print(f"  反应类型: {REACTION_TYPE_NAMES.get(r.reaction_type, r.reaction_type.value)}")
                print(f"  转归: {r.outcome}")
                print(f"  发病时间: 输血后 {r.onset_minutes} 分钟")
                print(f"  血液制品: {r.blood_product}")

                matched_names = [m.symptom_type.value for m in r.matched_symptoms]
                unmatched_names = [s.value for s in r.unmatched_symptoms]
                print(f"  匹配症状: {', '.join(matched_names) if matched_names else '无'}")
                print(f"  不匹配症状: {', '.join(unmatched_names) if unmatched_names else '无'}")

                if r.disposal_steps:
                    print("  处置建议:")
                    for step in r.disposal_steps[:3]:
                        print(f"    - {step}")
                    if len(r.disposal_steps) > 3:
                        print(f"    ... (共 {len(r.disposal_steps)} 步)")

        print("\n" + "=" * 60)

    # 生成 HTML 报告
    if args.html:
        try:
            html_generator = HTMLReportGenerator()
            output_path = args.output if args.output else "report.html"
            html_generator.generate_html_report(response, output_path)
            print(f"[CLI] HTML 报告已生成: {output_path}")
        except TransfusionSearchError as e:
            print(f"\033[91m错误: {e.message}\033[0m", file=sys.stderr)
            print(f"\033[93m建议: {e.suggestion}\033[0m", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"\033[91m系统错误: HTML 报告生成失败 - {e}\033[0m", file=sys.stderr)
            print("\033[93m建议: 请联系系统开发者\033[0m", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
