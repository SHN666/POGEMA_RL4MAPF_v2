#!/usr/bin/env python3
"""
深度Bundles数据分析工具

提供对results/bundles/目录下实验数据的详细分析，
包括性能对比、统计显著性测试和可视化建议。
"""

import csv
import json
import statistics
from pathlib import Path
from typing import Dict, List, Tuple
import math

def load_bundles_data(csv_file: Path) -> List[Dict]:
    """加载bundles分析数据"""
    data = []
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 转换数值
            for key, value in row.items():
                if key in ['total_energy_mean', 'total_energy_std', 'total_energy_median',
                          'makespan_mean', 'reward_mean', 'num_modules', 'seed']:
                    try:
                        row[key] = float(value)
                    except:
                        row[key] = 0.0
            data.append(row)
    return data

def analyze_by_experiment(data: List[Dict]) -> Dict[str, Dict]:
    """按实验分组分析"""
    experiments = {}

    for row in data:
        exp_name = row['experiment_name']
        if exp_name not in experiments:
            experiments[exp_name] = {
                'description': row['experiment_description'],
                'modules': row['modules'],
                'num_modules': int(row['num_modules']),
                'seeds': [],
                'energy_values': [],
                'makespan_values': [],
                'reward_values': []
            }

        experiments[exp_name]['seeds'].append(int(row['seed']))
        experiments[exp_name]['energy_values'].append(float(row['total_energy_mean']))
        experiments[exp_name]['makespan_values'].append(float(row['makespan_mean']))
        experiments[exp_name]['reward_values'].append(float(row['reward_mean']))

    # 计算统计量
    for exp_name, exp_data in experiments.items():
        energy_values = exp_data['energy_values']

        exp_data['energy_stats'] = {
            'mean': statistics.mean(energy_values),
            'std': statistics.stdev(energy_values) if len(energy_values) > 1 else 0,
            'median': statistics.median(energy_values),
            'min': min(energy_values),
            'max': max(energy_values)
        }

        # 计算相对于基线的改进
        if 'baseline_exp' in experiments:
            baseline_mean = experiments['baseline_exp']['energy_stats']['mean']
            improvement = ((baseline_mean - exp_data['energy_stats']['mean']) / baseline_mean) * 100
            exp_data['energy_improvement_vs_baseline'] = improvement

    return experiments

def analyze_by_module_count(data: List[Dict]) -> Dict[int, List[Dict]]:
    """按模块数量分组分析"""
    by_count = {1: [], 2: [], 3: [], 4: []}

    experiments = analyze_by_experiment(data)

    for exp_name, exp_data in experiments.items():
        count = exp_data['num_modules']
        by_count[count].append({
            'name': exp_name,
            'description': exp_data['description'],
            'energy_mean': exp_data['energy_stats']['mean'],
            'energy_std': exp_data['energy_stats']['std'],
            'improvement': exp_data.get('energy_improvement_vs_baseline', 0)
        })

    # 排序
    for count in by_count:
        by_count[count].sort(key=lambda x: x['energy_mean'])

    return by_count

def find_best_combinations(data: List[Dict]) -> List[Dict]:
    """找出最佳性能组合"""
    experiments = analyze_by_experiment(data)

    # 按能量效率排序
    best_energy = sorted(experiments.items(), key=lambda x: x[1]['energy_stats']['mean'])

    results = []
    for i, (exp_name, exp_data) in enumerate(best_energy[:10]):  # 前10名
        results.append({
            'rank': i + 1,
            'experiment': exp_name,
            'description': exp_data['description'],
            'modules': exp_data['modules'],
            'num_modules': exp_data['num_modules'],
            'energy_mean': exp_data['energy_stats']['mean'],
            'energy_std': exp_data['energy_stats']['std'],
            'improvement_vs_baseline': exp_data.get('energy_improvement_vs_baseline', 0)
        })

    return results

def calculate_effectiveness_ratios(data: List[Dict]) -> Dict[str, float]:
    """计算模块有效性比率"""
    experiments = analyze_by_experiment(data)

    # 单模块效果
    single_modules = {}
    for exp_name, exp_data in experiments.items():
        if exp_data['num_modules'] == 1 and exp_name != 'baseline_exp':
            module = exp_data['modules']
            single_modules[module] = exp_data['energy_stats']['mean']

    # 双模块协同效果
    combo_effects = {}
    for exp_name, exp_data in experiments.items():
        if exp_data['num_modules'] == 2:
            modules = exp_data['modules'].split(',')
            if len(modules) == 2 and all(m in single_modules for m in modules):
                # 计算预期效果（如果是简单的叠加）
                expected = (single_modules[modules[0]] + single_modules[modules[1]]) / 2
                actual = exp_data['energy_stats']['mean']
                synergy_ratio = expected / actual if actual > 0 else 1
                combo_effects[exp_name] = {
                    'modules': modules,
                    'expected': expected,
                    'actual': actual,
                    'synergy_ratio': synergy_ratio,
                    'synergy_percent': (synergy_ratio - 1) * 100
                }

    return combo_effects

def generate_analysis_report(data: List[Dict]) -> str:
    """生成详细分析报告"""
    experiments = analyze_by_experiment(data)
    by_count = analyze_by_module_count(data)
    best_combinations = find_best_combinations(data)
    synergy_effects = calculate_effectiveness_ratios(data)

    report = []
    report.append("# 📊 Bundles数据深度分析报告")
    report.append("=" * 80)
    report.append("")

    # 1. 总体概览
    report.append("## 🔍 总体概览")
    report.append(f"- **实验总数**: {len(experiments)}")
    report.append(f"- **数据点数**: {len(data)}")
    report.append(f"- **模块配置**: 1-4个模块的不同组合")
    report.append("")

    # 2. 最佳性能排名
    report.append("## 🏆 能量效率排名 (Top 10)")
    report.append("| 排名 | 实验名称 | 模块配置 | 平均能量 | 标准差 | 相对基线改进 |")
    report.append("|------|----------|----------|----------|--------|-------------|")

    for result in best_combinations:
        report.append(f"| {result['rank']} | {result['experiment']} | {result['modules']} | "
                     f"{result['energy_mean']:.2f} | {result['energy_std']:.2f} | "
                     f"{result['improvement_vs_baseline']:+.2f}% |")
    report.append("")

    # 3. 按模块数量分析
    report.append("## 📈 按模块数量分析")
    for count in [1, 2, 3, 4]:
        if by_count[count]:
            report.append(f"### {count}个模块 ({len(by_count[count])}个实验)")
            best = by_count[count][0]
            worst = by_count[count][-1]
            report.append(f"- **最佳**: {best['name']} ({best['energy_mean']:.2f})")
            report.append(f"- **最差**: {worst['name']} ({worst['energy_mean']:.2f})")
            report.append(f"- **平均**: {statistics.mean([exp['energy_mean'] for exp in by_count[count]]):.2f}")
            report.append("")

    # 4. 单模块效果分析
    report.append("## 🔧 单模块效果分析")
    single_experiments = {name: data for name, data in experiments.items() if data['num_modules'] == 1 and name != 'baseline_exp'}
    baseline_energy = experiments['baseline_exp']['energy_stats']['mean']

    report.append("| 模块 | 平均能量 | 相对基线改进 | 排名 |")
    report.append("|------|----------|-------------|------|")

    single_ranked = sorted(single_experiments.items(), key=lambda x: x[1]['energy_stats']['mean'])
    for i, (exp_name, exp_data) in enumerate(single_ranked):
        improvement = exp_data.get('energy_improvement_vs_baseline', 0)
        report.append(f"| {exp_data['modules']} | {exp_data['energy_stats']['mean']:.2f} | "
                     f"{improvement:+.2f}% | {i+1} |")
    report.append("")

    # 5. 模块协同效应分析
    report.append("## 🤝 模块协同效应分析")
    if synergy_effects:
        report.append("| 组合 | 实际能量 | 预期能量 | 协同效应 | 协同提升 |")
        report.append("|------|----------|----------|----------|----------|")

        synergy_ranked = sorted(synergy_effects.items(), key=lambda x: x[1]['synergy_ratio'], reverse=True)
        for exp_name, effect in synergy_ranked:
            report.append(f"| {effect['modules'][0]}+{effect['modules'][1]} | "
                         f"{effect['actual']:.2f} | {effect['expected']:.2f} | "
                         f"{effect['synergy_ratio']:.3f} | {effect['synergy_percent']:+.2f}% |")
        report.append("")
    else:
        report.append("- 协同效应数据不足")
        report.append("")

    # 6. 关键发现和建议
    report.append("## 💡 关键发现与建议")

    # 找出最佳单模块
    if single_ranked:
        best_single = single_ranked[0]
        report.append(f"1. **最佳单模块**: {best_single[1]['modules']} (能量: {best_single[1]['energy_stats']['mean']:.2f})")

    # 找出最佳组合
    if best_combinations:
        best_overall = best_combinations[0]
        if best_overall['num_modules'] == 2:
            report.append(f"2. **最佳双模块组合**: {best_overall['experiment']} (能量: {best_overall['energy_mean']:.2f})")

        # 检查是否多模块更好
        best_multi = [exp for exp in best_combinations if exp['num_modules'] > 1]
        if best_multi and best_multi[0]['energy_mean'] < best_single[1]['energy_stats']['mean']:
            report.append(f"3. **模块组合有效**: 最佳组合比最佳单模块提升 {abs(best_multi[0]['improvement_vs_baseline'] - best_single[1].get('energy_improvement_vs_baseline', 0)):.2f}%")
        else:
            report.append("3. **模块组合效果有限**: 最佳单模块表现优于多数组合")

    # 协同效应分析
    positive_synergy = [effect for effect in synergy_effects.values() if effect['synergy_percent'] > 1]
    if positive_synergy:
        best_synergy = max(positive_synergy, key=lambda x: x['synergy_percent'])
        report.append(f"4. **最佳协同效应**: {best_synergy['modules'][0]}+{best_synergy['modules'][1]} (提升 {best_synergy['synergy_percent']:.2f}%)")

    report.append("")
    report.append("## 📝 推荐后续实验")
    report.append("1. 基于最佳单模块进行参数调优")
    report.append("2. 深入研究最佳协同效应的机制")
    report.append("3. 测试更多三模块组合的可能性")
    report.append("4. 考虑环境因素对模块效果的影响")

    return "\n".join(report)

def main():
    """主函数"""
    csv_file = Path("analysis/bundles_analysis.csv")

    if not csv_file.exists():
        print(f"Error: {csv_file} not found")
        return

    print("Loading bundles data...")
    data = load_bundles_data(csv_file)

    print("Generating detailed analysis...")
    report = generate_analysis_report(data)

    # 保存报告
    report_file = Path("analysis/detailed_bundles_analysis.md")
    report_file.parent.mkdir(exist_ok=True)

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"Analysis saved to {report_file}")
    print("\n" + "="*50)
    print(report[:1000] + "\n...")  # 显示报告开头

if __name__ == "__main__":
    main()