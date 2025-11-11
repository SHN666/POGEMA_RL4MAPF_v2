#!/usr/bin/env python3
"""
高级模块对比分析脚本
专门用于深入分析不同PPE模块之间的性能差异和相互作用
"""

import json
import csv
import statistics
from pathlib import Path
from typing import Dict, List, Tuple, Any
import math

class AdvancedModuleAnalyzer:
    """高级模块分析器"""

    def __init__(self, results_dir: str = "results/simple_test"):
        self.results_dir = Path(results_dir)
        self.data = {}
        self.module_configs = {
            'pure_baseline_no_modules': [],
            'ram_single': ['RAM'],
            'caes_single': ['CAES'],
            'erl_single': ['ERL'],
            'mmp_single': ['MMP'],
            'ram_caes_combo': ['RAM', 'CAES'],
            'ram_erl_combo': ['RAM', 'ERL'],
            'ram_mmp_combo': ['RAM', 'MMP'],
            'caes_erl_combo': ['CAES', 'ERL'],
            'caes_mmp_combo': ['CAES', 'MMP'],
            'erl_mmp_combo': ['ERL', 'MMP'],
            'ram_caes_erl_triple': ['RAM', 'CAES', 'ERL'],
            'ram_caes_mmp_triple': ['RAM', 'CAES', 'MMP'],
            'ram_erl_mmp_triple': ['RAM', 'ERL', 'MMP'],
            'caes_erl_mmp_triple': ['CAES', 'ERL', 'MMP'],
            'all_modules_complete': ['RAM', 'CAES', 'ERL', 'MMP']
        }

    def load_data(self) -> None:
        """加载实验数据"""
        print("加载实验数据...")
        for exp_name in self.module_configs.keys():
            exp_dir = self.results_dir / exp_name
            if not exp_dir.exists():
                continue

            seed_dirs = [d for d in exp_dir.iterdir() if d.is_dir() and d.name.startswith('seed_')]
            self.data[exp_name] = {}

            for seed_dir in seed_dirs:
                seed_num = seed_dir.name.split('_')[1]
                metrics_file = seed_dir / "metrics_episode.jsonl"

                if metrics_file.exists():
                    records = []
                    with open(metrics_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            if line.strip():
                                records.append(json.loads(line))
                    self.data[exp_name][seed_num] = records

    def get_performance_metrics(self) -> List[Dict]:
        """获取性能指标"""
        results = []

        for exp_name, seeds_data in self.data.items():
            for seed_num, records in seeds_data.items():
                if not records:
                    continue

                final_episode = max(record['episode'] for record in records)
                final_records = [record for record in records if record['episode'] == final_episode]

                if final_records:
                    energies = [record['total_energy'] for record in final_records]
                    rewards = [record['reward_sum'] for record in final_records]
                    collisions = [record.get('collisions', 0) for record in final_records]
                    wait_times = [record.get('wait_time', 0) for record in final_records]
                    stops = [record.get('stops', 0) for record in final_records]

                    metrics = {
                        'experiment': exp_name,
                        'seed': seed_num,
                        'final_episode': final_episode,
                        'avg_energy': statistics.mean(energies),
                        'std_energy': statistics.stdev(energies) if len(energies) > 1 else 0,
                        'avg_reward': statistics.mean(rewards),
                        'std_reward': statistics.stdev(rewards) if len(rewards) > 1 else 0,
                        'avg_collisions': statistics.mean(collisions),
                        'avg_wait_time': statistics.mean(wait_times),
                        'avg_stops': statistics.mean(stops),
                        'modules': ','.join(self.module_configs[exp_name]) if self.module_configs[exp_name] else 'None',
                        'module_count': len(self.module_configs[exp_name])
                    }
                    results.append(metrics)

        return results

    def analyze_module_individual_effects(self, performance_df: List[Dict]) -> Dict:
        """分析各个模块的单独效果"""
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
        if not baseline_data:
            return {}

        baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])
        baseline_reward = statistics.mean([item['avg_reward'] for item in baseline_data])

        module_effects = {}
        single_modules = ['ram_single', 'caes_single', 'erl_single', 'mmp_single']

        for module_exp in single_modules:
            module_data = [item for item in performance_df if item['experiment'] == module_exp]
            if module_data:
                module_name = module_exp.replace('_single', '').upper()
                avg_energy = statistics.mean([item['avg_energy'] for item in module_data])
                avg_reward = statistics.mean([item['avg_reward'] for item in module_data])

                module_effects[module_name] = {
                    'energy_improvement_pct': ((baseline_energy - avg_energy) / baseline_energy) * 100,
                    'reward_improvement_pct': ((avg_reward - baseline_reward) / baseline_reward) * 100 if baseline_reward != 0 else 0,
                    'avg_energy': avg_energy,
                    'avg_reward': avg_reward,
                    'ranking': 0  # 将在后面设置
                }

        # 排序模块效果
        sorted_modules = sorted(module_effects.items(), key=lambda x: x[1]['energy_improvement_pct'], reverse=True)
        for i, (module_name, _) in enumerate(sorted_modules, 1):
            module_effects[module_name]['ranking'] = i

        return module_effects

    def analyze_pairwise_synergy(self, performance_df: List[Dict]) -> Dict:
        """分析模块间的两两协同效应"""
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
        if not baseline_data:
            return {}

        baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])

        # 获取单模块和双模块数据
        single_module_data = {}
        double_module_data = {}

        for exp_name, modules in self.module_configs.items():
            exp_data = [item for item in performance_df if item['experiment'] == exp_name]
            if exp_data:
                avg_energy = statistics.mean([item['avg_energy'] for item in exp_data])
                if len(modules) == 1:
                    single_module_data[modules[0]] = avg_energy
                elif len(modules) == 2:
                    double_module_data[tuple(modules)] = avg_energy

        synergy_analysis = {}

        # 分析所有双模块组合的协同效应
        for (module1, module2), combo_energy in double_module_data.items():
            if module1 in single_module_data and module2 in single_module_data:
                single1_energy = single_module_data[module1]
                single2_energy = single_module_data[module2]

                # 期望的能量（如果无协同效应）
                expected_energy = (single1_energy + single2_energy) / 2

                # 实际协同效应
                actual_synergy = ((expected_energy - combo_energy) / expected_energy) * 100

                # 相对于基线的改进
                baseline_improvement = ((baseline_energy - combo_energy) / baseline_energy) * 100

                synergy_analysis[f"{module1}+{module2}"] = {
                    'combo_energy': combo_energy,
                    'expected_energy': expected_energy,
                    'single1_energy': single1_energy,
                    'single2_energy': single2_energy,
                    'actual_synergy_pct': actual_synergy,
                    'baseline_improvement_pct': baseline_improvement,
                    'synergy_type': 'Positive' if actual_synergy > 0 else 'Negative' if actual_synergy < -1 else 'Neutral'
                }

        return synergy_analysis

    def analyze_module_contributions(self, performance_df: List[Dict]) -> Dict:
        """分析每个模块在组合中的贡献"""
        module_contributions = {module: [] for module in ['RAM', 'CAES', 'ERL', 'MMP']}

        # 分析包含每个模块的所有配置
        for module in module_contributions.keys():
            module_configs = [item for item in performance_df if module in item['modules']]
            if module_configs:
                energies = [item['avg_energy'] for item in module_configs]
                module_contributions[module] = {
                    'configs_count': len(module_configs),
                    'avg_energy_with_module': statistics.mean(energies),
                    'best_energy_with_module': min(energies),
                    'worst_energy_with_module': max(energies),
                    'configs': [item['experiment'] for item in module_configs]
                }

        # 计算每个模块的"贡献度"
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
        if baseline_data:
            baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])

            for module in module_contributions:
                if module_contributions[module]:
                    avg_with_module = module_contributions[module]['avg_energy_with_module']
                    module_contributions[module]['average_contribution_pct'] = ((baseline_energy - avg_with_module) / baseline_energy) * 100

        return module_contributions

    def analyze_optimal_configurations(self, performance_df: List[Dict]) -> Dict:
        """分析最优配置"""
        # 按不同标准排序
        sorted_by_energy = sorted(performance_df, key=lambda x: x['avg_energy'])
        sorted_by_reward = sorted(performance_df, key=lambda x: x['avg_reward'], reverse=True)

        # 按模块数量分组找出最佳
        best_by_module_count = {}
        for count in range(0, 5):
            count_data = [item for item in performance_df if item['module_count'] == count]
            if count_data:
                best_by_module_count[count] = min(count_data, key=lambda x: x['avg_energy'])

        # 分析稳定性（标准差最小的配置）
        most_stable = min(performance_df, key=lambda x: x['std_energy'])

        return {
            'best_overall_energy': sorted_by_energy[0],
            'best_overall_reward': sorted_by_reward[0],
            'best_by_module_count': best_by_module_count,
            'most_stable': most_stable,
            'top_5_energy_efficient': sorted_by_energy[:5]
        }

    def create_comparison_table(self, performance_df: List[Dict], module_effects: Dict,
                              synergy_analysis: Dict, contributions: Dict) -> str:
        """创建对比表格"""
        table = []
        table.append("# 详细模块对比分析")
        table.append("=" * 80)
        table.append("")

        # 单模块效果排名表
        table.append("## 1. 单模块效果排名")
        table.append("| 排名 | 模块 | 能耗改进率 | 奖励改进率 | 平均能耗 | 平均奖励 |")
        table.append("|------|------|------------|------------|----------|----------|")

        sorted_modules = sorted(module_effects.items(), key=lambda x: x[1]['ranking'])
        for module, effects in sorted_modules:
            table.append(f"| {effects['ranking']} | {module} | {effects['energy_improvement_pct']:.2f}% | "
                        f"{effects['reward_improvement_pct']:.2f}% | {effects['avg_energy']:.2f} | "
                        f"{effects['avg_reward']:.2f} |")
        table.append("")

        # 双模块协同效应表
        table.append("## 2. 双模块协同效应分析")
        table.append("| 模块组合 | 组合能耗 | 期望能耗 | 协同效应 | 基线改进 | 效应类型 |")
        table.append("|----------|----------|----------|----------|----------|----------|")

        sorted_synergy = sorted(synergy_analysis.items(), key=lambda x: x[1]['actual_synergy_pct'], reverse=True)
        for combo, data in sorted_synergy:
            table.append(f"| {combo} | {data['combo_energy']:.2f} | {data['expected_energy']:.2f} | "
                        f"{data['actual_synergy_pct']:.2f}% | {data['baseline_improvement_pct']:.2f}% | "
                        f"{data['synergy_type']} |")
        table.append("")

        # 模块贡献度分析
        table.append("## 3. 模块贡献度分析")
        table.append("| 模块 | 包含该模块的配置数 | 平均能耗 | 贡献度 | 最佳配置 |")
        table.append("|------|------------------|----------|--------|----------|")

        sorted_contributions = sorted(contributions.items(),
                                    key=lambda x: x[1].get('average_contribution_pct', 0), reverse=True)
        for module, data in sorted_contributions:
            if data:
                best_config_idx = data['configs'].index(min(data['configs'],
                    key=lambda x: next(item['avg_energy'] for item in performance_df if item['experiment'] == x)))
                best_config = data['configs'][best_config_idx]
                contribution = data.get('average_contribution_pct', 0)
                table.append(f"| {module} | {data['configs_count']} | {data['avg_energy_with_module']:.2f} | "
                            f"{contribution:.2f}% | {best_config} |")
        table.append("")

        return "\n".join(table)

    def generate_key_insights(self, module_effects: Dict, synergy_analysis: Dict,
                            optimal_configs: Dict) -> List[str]:
        """生成关键洞察"""
        insights = []

        # 最佳单模块
        if module_effects:
            best_module = max(module_effects.items(), key=lambda x: x[1]['energy_improvement_pct'])
            insights.append(f"[最佳] 单模块: {best_module[0]} 模块表现最优，能耗改进 {best_module[1]['energy_improvement_pct']:.2f}%")

        # 最佳模块组合
        if synergy_analysis:
            best_combo = max(synergy_analysis.items(), key=lambda x: x[1]['actual_synergy_pct'])
            if best_combo[1]['actual_synergy_pct'] > 2:
                insights.append(f"[协同] 最佳组合: {best_combo[0]} 显示最强的正向协同效应 ({best_combo[1]['actual_synergy_pct']:.2f}%)")

        # 最稳定配置
        if 'most_stable' in optimal_configs:
            stable = optimal_configs['most_stable']
            insights.append(f"[稳定] 配置: {stable['experiment']} (标准差: {stable['std_energy']:.2f})")

        # 性能提升总结
        if 'best_overall_energy' in optimal_configs:
            best = optimal_configs['best_overall_energy']
            insights.append(f"[最优] 总体: {best['experiment']} 以 {best['avg_energy']:.2f} 的平均能耗成为最优配置")

        # 负面协同效应
        negative_synergy = [(combo, data) for combo, data in synergy_analysis.items() if data['synergy_type'] == 'Negative']
        if negative_synergy:
            insights.append(f"[注意] {len(negative_synergy)} 个模块组合显示负协同效应")

        return insights

    def run_comprehensive_analysis(self) -> None:
        """运行全面分析"""
        print("开始高级模块对比分析...")
        print("=" * 60)

        # 加载数据
        self.load_data()
        if not self.data:
            print("错误: 无法加载数据")
            return

        # 获取性能指标
        performance_df = self.get_performance_metrics()
        if not performance_df:
            print("错误: 无法计算性能指标")
            return

        # 执行各种分析
        module_effects = self.analyze_module_individual_effects(performance_df)
        synergy_analysis = self.analyze_pairwise_synergy(performance_df)
        module_contributions = self.analyze_module_contributions(performance_df)
        optimal_configs = self.analyze_optimal_configurations(performance_df)

        # 生成对比表格
        comparison_table = self.create_comparison_table(performance_df, module_effects,
                                                      synergy_analysis, module_contributions)

        # 生成关键洞察
        insights = self.generate_key_insights(module_effects, synergy_analysis, optimal_configs)

        # 创建完整报告
        report = []
        report.append("# 高级模块对比分析报告")
        report.append("=" * 80)
        report.append("")
        report.append("## 关键洞察摘要")
        report.append("")
        for insight in insights:
            report.append(f"- {insight}")
        report.append("")
        report.append(comparison_table)

        # 详细的配置分析
        report.append("## 4. 最优配置详细分析")
        if 'top_5_energy_efficient' in optimal_configs:
            report.append("### Top 5 能效配置")
            for i, config in enumerate(optimal_configs['top_5_energy_efficient'], 1):
                report.append(f"{i}. **{config['experiment']}**")
                report.append(f"   - 能耗: {config['avg_energy']:.2f} (±{config['std_energy']:.2f})")
                report.append(f"   - 奖励: {config['avg_reward']:.2f}")
                report.append(f"   - 模块: {config['modules']}")
                report.append("")

        # 保存报告
        report_text = '\n'.join(report)
        from pathlib import Path
        report_path = Path("report") / "advanced_module_analysis_report.md"
        report_path.parent.mkdir(exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_text)

        print("详细分析报告已保存到 report/advanced_module_analysis_report.md")

        # 打印摘要
        print("\n" + "="*60)
        print("高级分析摘要:")
        print("="*60)
        for insight in insights:
            print(f"- {insight}")
        print("="*60)

def main():
    analyzer = AdvancedModuleAnalyzer()
    analyzer.run_comprehensive_analysis()

if __name__ == "__main__":
    main()