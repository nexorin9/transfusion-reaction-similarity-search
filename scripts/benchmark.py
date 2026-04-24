#!/usr/bin/env python3
"""性能基准测试脚本 - 测试 CBR 引擎在不同数据规模下的搜索性能"""

import sys
import time
import json
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from data_adapter import DataAdapter
from symptom_vector_engine import SymptomVectorEngine
from cbr_engine import CBREngine
from models import CurrentPatient
from symptom_types import SymptomType, SeverityLevel


def benchmark_search(cases, patient_vector, engine, iterations=10):
    """基准测试搜索性能

    Args:
        cases: 案例列表
        patient_vector: 患者症状向量
        engine: CBR引擎
        iterations: 迭代次数（用于计算平均值）

    Returns:
        (avg_time_ms, min_time_ms, max_time_ms)
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        engine.search(patient_vector, top_k=5, threshold=0.5)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # 转换为毫秒

    return {
        'avg_ms': sum(times) / len(times),
        'min_ms': min(times),
        'max_ms': max(times),
        'iterations': iterations
    }


def run_benchmark():
    """运行完整基准测试"""
    print("=" * 60)
    print("输血反应相似性搜索 - 性能基准测试")
    print("=" * 60)

    # 创建测试患者（固定症状，确保可比性）
    patient_symptoms = [SymptomType.CHILLS, SymptomType.FEVER, SymptomType.BP_CHANGE]
    patient_severities = {
        SymptomType.CHILLS: SeverityLevel.MODERATE,
        SymptomType.FEVER: SeverityLevel.SEVERE,
        SymptomType.BP_CHANGE: SeverityLevel.LIGHT,
    }

    # 初始化组件
    adapter = DataAdapter()
    vector_engine = SymptomVectorEngine()
    engine = CBREngine(vector_engine=vector_engine)

    # 构建患者向量（只构建一次）
    patient_vector = vector_engine.symptom_to_vector(patient_symptoms, patient_severities)

    # 测试不同规模
    test_sizes = [100, 500, 1000]
    results = {}

    for size in test_sizes:
        print(f"\n[基准测试] 生成 {size} 条模拟案例...")
        cases = adapter.generate_simulated_cases(n=size)

        # 重新构建引擎
        engine = CBREngine(vector_engine=vector_engine)
        engine.fit(cases)

        # 预热（避免首次查询的初始化开销）
        engine.search(patient_vector, top_k=5, threshold=0.5)

        # 运行基准测试
        print(f"[基准测试] 运行 {size} 条案例的搜索测试（10次迭代）...")
        result = benchmark_search(cases, patient_vector, engine, iterations=10)
        results[size] = result

        print(f"  平均耗时: {result['avg_ms']:.2f} ms")
        print(f"  最小耗时: {result['min_ms']:.2f} ms")
        print(f"  最大耗时: {result['max_ms']:.2f} ms")

    # 输出总结
    print("\n" + "=" * 60)
    print("基准测试总结")
    print("=" * 60)
    print(f"{'案例数量':<12} {'平均耗时':<12} {'最小耗时':<12} {'最大耗时':<12} {'是否达标':<10}")
    print("-" * 60)

    for size in test_sizes:
        r = results[size]
        passed = "✓ 通过" if (size == 1000 and r['avg_ms'] < 1000) or size < 1000 else "✗ 未通过"
        print(f"{size:<12} {r['avg_ms']:<12.2f} {r['min_ms']:<12.2f} {r['max_ms']:<12.2f} {passed:<10}")

    # 最终验证
    print("\n" + "=" * 60)
    final_result = results[1000]
    if final_result['avg_ms'] < 1000:
        print(f"✓ 性能测试通过: 1000条案例搜索平均耗时 {final_result['avg_ms']:.2f}ms < 1000ms")
        return True
    else:
        print(f"✗ 性能测试未通过: 1000条案例搜索平均耗时 {final_result['avg_ms']:.2f}ms >= 1000ms")
        return False


if __name__ == "__main__":
    success = run_benchmark()
    sys.exit(0 if success else 1)