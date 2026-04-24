#!/usr/bin/env python
"""评估 CBR 检索召回率 (Leave-One-Out 测试)"""

import argparse
import sys
from pathlib import Path
import random

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from data_adapter import DataAdapter
from symptom_vector_engine import SymptomVectorEngine
from cbr_engine import CBREngine
from symptom_types import ReactionType


def leave_one_out_recall(cases, engine, vector_engine, n_samples=20, threshold=0.7):
    """Leave-One-Out 召回率测试

    Args:
        cases: 案例列表
        engine: CBR引擎（已用所有案例拟合）
        vector_engine: 向量引擎
        n_samples: 测试样本数
        threshold: 相似度阈值

    Returns:
        (recall, details)
    """
    # 随机采样
    sample_size = min(n_samples, len(cases))
    sampled = random.sample(cases, sample_size)

    hits = 0
    total = 0
    details = []

    for case in sampled:
        # 构建查询向量（排除当前案例）
        query_vector = vector_engine.symptom_to_vector(
            list(case.symptoms),
            case.severities
        )

        # 搜索（排除自己）
        results = engine.search_with_exclusion(
            query_vector,
            exclude_case_ids=[case.case_id],
            top_k=5,
            threshold=threshold
        )

        # 检查是否找到同类反应类型的案例
        found_same_type = False
        for result_case, score in results:
            if result_case.reaction_type == case.reaction_type:
                found_same_type = True
                break

        total += 1
        if found_same_type:
            hits += 1

        details.append({
            'case_id': case.case_id,
            'true_type': case.reaction_type.value,
            'found_type': results[0][0].reaction_type.value if results else 'none',
            'hit': found_same_type,
            'top_score': results[0][1] if results else 0
        })

    recall = hits / total if total > 0 else 0
    return recall, details


def main():
    parser = argparse.ArgumentParser(
        description='评估 CBR 检索召回率',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python scripts/eval_recall.py
  python scripts/eval_recall.py --samples 50 --threshold 0.5
        '''
    )

    parser.add_argument('--samples', '-n', type=int, default=20,
                        help='测试样本数量 (默认: 20)')
    parser.add_argument('--threshold', '-t', type=float, default=0.7,
                        help='相似度阈值 (默认: 0.7)')
    parser.add_argument('--seed', '-s', type=int, default=42,
                        help='随机种子 (默认: 42)')

    args = parser.parse_args()

    random.seed(args.seed)

    # 加载数据
    print(f"[eval_recall] 加载案例数据...")
    adapter = DataAdapter()
    cases = adapter.load_reaction_cases()
    print(f"  加载了 {len(cases)} 条案例")

    # 初始化引擎
    vector_engine = SymptomVectorEngine()
    engine = CBREngine(vector_engine)
    engine.fit(cases)
    print(f"  CBR 引擎已拟合")

    # 执行评估
    print(f"\n[eval_recall] 执行 Leave-One-Out 测试 (samples={args.samples}, threshold={args.threshold})...")
    recall, details = leave_one_out_recall(
        cases, engine, vector_engine,
        n_samples=args.samples, threshold=args.threshold
    )

    # 输出结果
    print(f"\n{'='*50}")
    print(f"  召回率评估结果")
    print(f"{'='*50}")
    print(f"  样本数: {len(details)}")
    print(f"  阈值: {args.threshold}")
    print(f"  召回率 (Recall@5): {recall:.2%}")
    print(f"  命中数: {sum(1 for d in details if d['hit'])} / {len(details)}")

    # 按反应类型统计
    print(f"\n  各反应类型召回率:")
    for rt in ReactionType:
        rt_details = [d for d in details if d['true_type'] == rt.value]
        if rt_details:
            rt_hits = sum(1 for d in rt_details if d['hit'])
            rt_recall = rt_hits / len(rt_details)
            print(f"    - {rt.value}: {rt_recall:.2%} ({rt_hits}/{len(rt_details)})")

    # 显示部分详情
    print(f"\n  前 5 条详情:")
    for d in details[:5]:
        status = "✓" if d['hit'] else "✗"
        print(f"    {status} {d['case_id']}: true={d['true_type']}, found={d['found_type']}, score={d['top_score']:.4f}")


if __name__ == "__main__":
    main()
