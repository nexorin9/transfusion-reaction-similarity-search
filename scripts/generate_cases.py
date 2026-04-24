#!/usr/bin/env python
"""生成模拟输血反应案例数据"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from data_adapter import DataAdapter


def main():
    parser = argparse.ArgumentParser(
        description='生成模拟输血反应案例数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python scripts/generate_cases.py
  python scripts/generate_cases.py --count 500
  python scripts/generate_cases.py --count 200 --output data/custom_cases.json
        '''
    )

    parser.add_argument('--count', '-n', type=int, default=100,
                        help='生成案例数量 (默认: 100)')
    parser.add_argument('--output', '-o', type=str,
                        help='输出文件路径 (默认: data/reaction_cases.json)')

    args = parser.parse_args()

    adapter = DataAdapter()

    print(f"[generate_cases] 开始生成 {args.count} 条模拟案例...")
    cases = adapter.generate_simulated_cases(n=args.count, output_path=args.output)

    print(f"\n[generate_cases] 生成完成!")
    print(f"  总数: {len(cases)}")

    stats = adapter.get_statistics()
    print(f"  反应类型分布:")
    for rt, count in stats['type_distribution'].items():
        print(f"    - {rt}: {count}")

    print(f"  平均症状数: {stats['avg_symptoms_per_case']}")


if __name__ == "__main__":
    main()
