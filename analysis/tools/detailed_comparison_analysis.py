#!/usr/bin/env python3
"""
详细对比分析脚本
生成类似 detailed_bundles_analysis.md 格式的报告，从奖励和能量两方面进行详细对比
"""

import json
import csv
import statistics
from pathlib import Path
from typing import Dict, List, Tuple, Any

class DetailedComparisonAnalyzer:
    """详细对比分析器"""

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
                        'modules': ','.join(self.module_configs[exp_name]) if self.module_configs[exp_name] else 'None',
                        'module_count': len(self.module_configs[exp_name])
                    }
                    results.append(metrics)

        return results

    def analyze_energy_efficiency(self, performance_df: List[Dict]) -> Dict:
        """分析能量效率"""
        # 获取基线数据
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
        baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])

        # 按能量排序
        energy_ranking = sorted(performance_df, key=lambda x: x['avg_energy'])

        # 计算相对基线的改进
        for item in energy_ranking:
            improvement = ((baseline_energy - item['avg_energy']) / baseline_energy) * 100
            item['energy_improvement'] = improvement

        # 单模块分析
        single_modules = {}
        for module_exp in ['ram_single', 'caes_single', 'erl_single', 'mmp_single']:
            module_data = [item for item in performance_df if item['experiment'] == module_exp]
            if module_data:
                avg_energy = statistics.mean([item['avg_energy'] for item in module_data])
                module_name = module_exp.replace('_single', '').upper()
                single_modules[module_name] = {
                    'avg_energy': avg_energy,
                    'improvement': ((baseline_energy - avg_energy) / baseline_energy) * 100
                }

        # 按模块数量分析
        module_count_analysis = {}
        for count in range(0, 5):
            count_data = [item for item in performance_df if item['module_count'] == count]
            if count_data:
                energies = [item['avg_energy'] for item in count_data]
                module_count_analysis[count] = {
                    'best': min(count_data, key=lambda x: x['avg_energy']),
                    'worst': max(count_data, key=lambda x: x['avg_energy']),
                    'avg': statistics.mean(energies),
                    'count': len(count_data)
                }

        return {
            'baseline_energy': baseline_energy,
            'energy_ranking': energy_ranking,
            'single_modules': single_modules,
            'module_count_analysis': module_count_analysis
        }

    def analyze_reward_performance(self, performance_df: List[Dict]) -> Dict:
        """分析奖励性能"""
        # 获取基线数据
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
        baseline_reward = statistics.mean([item['avg_reward'] for item in baseline_data])

        # 按奖励排序
        reward_ranking = sorted(performance_df, key=lambda x: x['avg_reward'], reverse=True)

        # 计算相对基线的改进
        for item in reward_ranking:
            improvement = ((item['avg_reward'] - baseline_reward) / baseline_reward) * 100
            item['reward_improvement'] = improvement

        # 单模块分析
        single_modules = {}
        for module_exp in ['ram_single', 'caes_single', 'erl_single', 'mmp_single']:
            module_data = [item for item in performance_df if item['experiment'] == module_exp]
            if module_data:
                avg_reward = statistics.mean([item['avg_reward'] for item in module_data])
                module_name = module_exp.replace('_single', '').upper()
                single_modules[module_name] = {
                    'avg_reward': avg_reward,
                    'improvement': ((avg_reward - baseline_reward) / baseline_reward) * 100
                }

        # 按模块数量分析
        module_count_analysis = {}
        for count in range(0, 5):
            count_data = [item for item in performance_df if item['module_count'] == count]
            if count_data:
                rewards = [item['avg_reward'] for item in count_data]
                module_count_analysis[count] = {
                    'best': max(count_data, key=lambda x: x['avg_reward']),
                    'worst': min(count_data, key=lambda x: x['avg_reward']),
                    'avg': statistics.mean(rewards),
                    'count': len(count_data)
                }

        return {
            'baseline_reward': baseline_reward,
            'reward_ranking': reward_ranking,
            'single_modules': single_modules,
            'module_count_analysis': module_count_analysis
        }

    def analyze_synergy_effects(self, performance_df: List[Dict]) -> Dict:
        """分析协同效应"""
        # 获取单模块数据
        single_module_data = {}
        for module_exp in ['ram_single', 'caes_single', 'erl_single', 'mmp_single']:
            module_data = [item for item in performance_df if item['experiment'] == module_exp]
            if module_data:
                module_name = module_exp.replace('_single', '').upper()
                single_module_data[module_name] = statistics.mean([item['avg_energy'] for item in module_data])

        # 分析双模块组合的协同效应
        synergy_effects = {}
        for exp_name, modules in self.module_configs.items():
            if len(modules) == 2:
                exp_data = [item for item in performance_df if item['experiment'] == exp_name]
                if exp_data:
                    combo_energy = statistics.mean([item['avg_energy'] for item in exp_data])

                    # 计算期望的能量（如果无协同效应）
                    if modules[0] in single_module_data and modules[1] in single_module_data:
                        expected_energy = (single_module_data[modules[0]] + single_module_data[modules[1]]) / 2
                        synergy_ratio = expected_energy / combo_energy
                        synergy_improvement = ((expected_energy - combo_energy) / expected_energy) * 100

                        combo_name = f"{modules[0].lower()}+{modules[1].lower()}"
                        synergy_effects[combo_name] = {
                            'combo_energy': combo_energy,
                            'expected_energy': expected_energy,
                            'synergy_ratio': synergy_ratio,
                            'synergy_improvement': synergy_improvement,
                            'modules': modules
                        }

        return synergy_effects

    def generate_detailed_report(self, performance_df: List[Dict], energy_analysis: Dict,
                                reward_analysis: Dict, synergy_effects: Dict) -> str:
        """生成详细的分析报告"""
        report = []
        report.append("# 📊 Simple_test 详细对比分析报告")
        report.append("================================================================================")
        report.append("")

        # 总体概览
        report.append("## 🔍 总体概览")
        report.append(f"- **实验总数**: {len(set(item['experiment'] for item in performance_df))}")
        report.append(f"- **数据点数**: {len(performance_df)}")
        report.append(f"- **模块配置**: 1-4个模块的不同组合")
        report.append("")

        # 能量效率排名
        report.append("## ⚡ 能量效率排名 (Top 10)")
        report.append("| 排名 | 实验名称             | 模块配置           | 平均能量 | 标准差 | 相对基线改进 |")
        report.append("|------|----------------------|--------------------|----------|--------|-------------|")

        energy_ranking = energy_analysis['energy_ranking']
        for i, item in enumerate(energy_ranking[:10], 1):
            modules_str = item['modules'] if item['modules'] != 'None' else 'baseline'
            improvement = item.get('energy_improvement', 0)
            report.append(f"| {i:4d} | {item['experiment']:20s} | {modules_str:18s} | {item['avg_energy']:8.2f} | {item['std_energy']:6.2f} | {improvement:+10.2f}% |")
        report.append("")

        # 奖励性能排名
        report.append("## 🏆 奖励性能排名 (Top 10)")
        report.append("| 排名 | 实验名称             | 模块配置           | 平均奖励 | 标准差 | 相对基线改进 |")
        report.append("|------|----------------------|--------------------|----------|--------|-------------|")

        reward_ranking = reward_analysis['reward_ranking']
        for i, item in enumerate(reward_ranking[:10], 1):
            modules_str = item['modules'] if item['modules'] != 'None' else 'baseline'
            improvement = item.get('reward_improvement', 0)
            report.append(f"| {i:4d} | {item['experiment']:20s} | {modules_str:18s} | {item['avg_reward']:8.2f} | {item['std_reward']:6.2f} | {improvement:+10.2f}% |")
        report.append("")

        # 按模块数量分析 - 能量
        report.append("## 📈 按模块数量分析 (能量)")
        for count in range(0, 5):
            if count in energy_analysis['module_count_analysis']:
                analysis = energy_analysis['module_count_analysis'][count]
                report.append(f"### {count}个模块 ({analysis['count']}个实验)")
                report.append(f"- **最佳**: {analysis['best']['experiment']} ({analysis['best']['avg_energy']:.2f})")
                report.append(f"- **最差**: {analysis['worst']['experiment']} ({analysis['worst']['avg_energy']:.2f})")
                report.append(f"- **平均**: {analysis['avg']:.2f}")
                report.append("")

        # 按模块数量分析 - 奖励
        report.append("## 📈 按模块数量分析 (奖励)")
        for count in range(0, 5):
            if count in reward_analysis['module_count_analysis']:
                analysis = reward_analysis['module_count_analysis'][count]
                report.append(f"### {count}个模块 ({analysis['count']}个实验)")
                report.append(f"- **最佳**: {analysis['best']['experiment']} ({analysis['best']['avg_reward']:.2f})")
                report.append(f"- **最差**: {analysis['worst']['experiment']} ({analysis['worst']['avg_reward']:.2f})")
                report.append(f"- **平均**: {analysis['avg']:.2f}")
                report.append("")

        # 单模块效果分析 - 能量
        report.append("## 🔧 单模块效果分析 (能量)")
        report.append("| 模块 | 平均能量 | 相对基线改进 | 排名 |")
        report.append("|------|----------|-------------|------|")

        single_energy = energy_analysis['single_modules']
        sorted_modules = sorted(single_energy.items(), key=lambda x: x[1]['avg_energy'])
        for i, (module, data) in enumerate(sorted_modules, 1):
            report.append(f"| {module:4s} | {data['avg_energy']:8.2f} | {data['improvement']:+10.2f}% | {i:4d} |")
        report.append("")

        # 单模块效果分析 - 奖励
        report.append("## 🔧 单模块效果分析 (奖励)")
        report.append("| 模块 | 平均奖励 | 相对基线改进 | 排名 |")
        report.append("|------|----------|-------------|------|")

        single_reward = reward_analysis['single_modules']
        sorted_modules = sorted(single_reward.items(), key=lambda x: x[1]['avg_reward'], reverse=True)
        for i, (module, data) in enumerate(sorted_modules, 1):
            report.append(f"| {module:4s} | {data['avg_reward']:8.2f} | {data['improvement']:+10.2f}% | {i:4d} |")
        report.append("")

        # 协同效应分析
        report.append("## 🤝 模块协同效应分析 (能量)")
        report.append("| 组合    | 实际能量 | 预期能量 | 协同比率 | 协同提升 |")
        report.append("|---------|----------|----------|----------|----------|")

        sorted_synergy = sorted(synergy_effects.items(), key=lambda x: x[1]['synergy_improvement'], reverse=True)
        for combo, data in sorted_synergy:
            report.append(f"| {combo:7s} | {data['combo_energy']:8.2f} | {data['expected_energy']:8.2f} | {data['synergy_ratio']:8.3f} | {data['synergy_improvement']:+8.2f}% |")
        report.append("")

        # 关键发现与建议
        report.append("## 💡 关键发现与建议")

        # 能量方面的发现
        best_energy = energy_analysis['energy_ranking'][0]
        report.append(f"1. **最佳能量效率**: {best_energy['experiment']} (能量: {best_energy['avg_energy']:.2f})")

        if single_energy:
            best_single_energy = min(single_energy.items(), key=lambda x: x[1]['avg_energy'])
            report.append(f"2. **最佳单模块**: {best_single_energy[0]} (能量: {best_single_energy[1]['avg_energy']:.2f})")

        # 奖励方面的发现
        best_reward = reward_analysis['reward_ranking'][0]
        report.append(f"3. **最佳奖励性能**: {best_reward['experiment']} (奖励: {best_reward['avg_reward']:.2f})")

        if single_reward:
            best_single_reward = max(single_reward.items(), key=lambda x: x[1]['avg_reward'])
            report.append(f"4. **最佳奖励单模块**: {best_single_reward[0]} (奖励: {best_single_reward[1]['avg_reward']:.2f})")

        # 协同效应发现
        if synergy_effects:
            best_synergy = max(synergy_effects.items(), key=lambda x: x[1]['synergy_improvement'])
            if best_synergy[1]['synergy_improvement'] > 1:
                report.append(f"5. **最佳协同效应**: {best_synergy[0]} (提升 {best_synergy[1]['synergy_improvement']:.2f}%)")
            else:
                report.append("5. **协同效应**: 多数模块组合未显示显著协同效应")

        # 综合建议
        report.append("")
        report.append("## 📝 综合建议")

        # 能量vs奖励的平衡分析
        energy_best = energy_analysis['energy_ranking'][0]
        reward_best = reward_analysis['reward_ranking'][0]

        if energy_best['experiment'] == reward_best['experiment']:
            report.append(f"1. **最优配置**: {energy_best['experiment']} 在能量和奖励方面都表现最佳")
        else:
            report.append(f"1. **权衡选择**:")
            report.append(f"   - 能量最优: {energy_best['experiment']} (能量: {energy_best['avg_energy']:.2f})")
            report.append(f"   - 奖励最优: {reward_best['experiment']} (奖励: {reward_best['avg_reward']:.2f})")

        if single_energy:
            best_module_energy = min(single_energy.items(), key=lambda x: x[1]['avg_energy'])
            report.append(f"2. **推荐基础模块**: {best_module_energy[0]} 模块作为能量优化的基础")

        report.append("3. **后续研究方向**: 深入分析RAM模块在能量优化中的作用机制")
        report.append("4. **实验设计**: 考虑增加更多RAM相关的参数调优实验")

        return '\n'.join(report)

    def run_analysis(self) -> None:
        """运行完整分析"""
        print("开始详细对比分析...")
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

        # 进行分析
        energy_analysis = self.analyze_energy_efficiency(performance_df)
        reward_analysis = self.analyze_reward_performance(performance_df)
        synergy_effects = self.analyze_synergy_effects(performance_df)

        # 生成报告
        report_content = self.generate_detailed_report(performance_df, energy_analysis, reward_analysis, synergy_effects)

        # 保存报告
        report_path = Path("report") / "detailed_comparison_analysis.md"
        report_path.parent.mkdir(exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        print(f"详细对比分析报告已保存到 {report_path}")

        # 打印摘要
        print("\n" + "="*60)
        print("分析摘要:")
        print("="*60)

        best_energy = energy_analysis['energy_ranking'][0]
        best_reward = reward_analysis['reward_ranking'][0]

        print(f"最佳能量效率: {best_energy['experiment']} (能量: {best_energy['avg_energy']:.2f})")
        print(f"最佳奖励性能: {best_reward['experiment']} (奖励: {best_reward['avg_reward']:.2f})")

        if synergy_effects:
            best_synergy = max(synergy_effects.items(), key=lambda x: x[1]['synergy_improvement'])
            print(f"最佳协同效应: {best_synergy[0]} (提升 {best_synergy[1]['synergy_improvement']:.2f}%)")

        print("="*60)

def main():
    analyzer = DetailedComparisonAnalyzer()
    analyzer.run_analysis()

if __name__ == "__main__":
    main()