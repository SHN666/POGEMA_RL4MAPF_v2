#!/usr/bin/env python3
"""
Simple_test 数据分析脚本 - 简化版本
专门分析 simple_test 实验数据，重点关注不同PPE模块之间的性能对比
使用Python标准库，无需额外依赖
"""

import json
import csv
import statistics
from pathlib import Path
from typing import Dict, List, Tuple, Any
import math

class SimpleTestAnalyzer:
    """Simple_test数据分析器 - 简化版本"""

    def __init__(self, results_dir: str = "results/simple_test"):
        """
        初始化分析器

        Args:
            results_dir: simple_test结果目录
        """
        self.results_dir = Path(results_dir)
        self.data = {}
        self.summary_data = None

        # 定义模块组合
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
        """加载所有实验数据"""
        print("正在加载实验数据...")

        for exp_name in self.module_configs.keys():
            exp_dir = self.results_dir / exp_name
            if not exp_dir.exists():
                print(f"警告: 实验目录不存在 {exp_dir}")
                continue

            # 获取所有种子目录
            seed_dirs = [d for d in exp_dir.iterdir() if d.is_dir() and d.name.startswith('seed_')]

            self.data[exp_name] = {}

            for seed_dir in seed_dirs:
                seed_num = seed_dir.name.split('_')[1]
                metrics_file = seed_dir / "metrics_episode.jsonl"

                if metrics_file.exists():
                    records = []
                    try:
                        with open(metrics_file, 'r', encoding='utf-8') as f:
                            for line in f:
                                if line.strip():
                                    records.append(json.loads(line))
                        self.data[exp_name][seed_num] = records
                        print(f"  加载 {exp_name} seed_{seed_num}: {len(records)} 条记录")
                    except Exception as e:
                        print(f"  错误: 无法加载 {metrics_file}: {e}")

        # 加载汇总数据
        summary_file = self.results_dir / "summary.json"
        if summary_file.exists():
            try:
                with open(summary_file, 'r', encoding='utf-8') as f:
                    self.summary_data = json.load(f)
                print(f"加载汇总数据: {len(self.summary_data)} 条记录")
            except Exception as e:
                print(f"警告: 无法加载汇总数据: {e}")

    def calculate_performance_metrics(self) -> List[Dict]:
        """计算各实验配置的性能指标"""
        print("\n计算性能指标...")

        results = []

        for exp_name, seeds_data in self.data.items():
            for seed_num, records in seeds_data.items():
                if not records:
                    continue

                # 获取最后的episode数据（训练完成后的性能）
                final_episode = max(record['episode'] for record in records)
                final_records = [record for record in records if record['episode'] == final_episode]

                if not final_records:
                    continue

                # 计算关键指标
                energies = [record['total_energy'] for record in final_records]
                rewards = [record['reward_sum'] for record in final_records]
                collisions = [record.get('collisions', 0) for record in final_records]
                wait_times = [record.get('wait_time', 0) for record in final_records]
                stops = [record.get('stops', 0) for record in final_records]
                energy_targets = [record.get('energy_target', 0) for record in final_records]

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
                    'completion_rate': sum(1 for target in energy_targets if target > 0) / len(energy_targets),
                    'num_agents': len(final_records),
                    'modules': ','.join(self.module_configs[exp_name]) if self.module_configs[exp_name] else 'None',
                    'module_count': len(self.module_configs[exp_name])
                }

                results.append(metrics)

        return results

    def analyze_single_modules(self, performance_df: List[Dict]) -> Dict[str, Any]:
        """分析单个模块效果"""
        print("\n分析单个模块效果...")

        # 获取单模块实验数据
        single_modules = ['ram_single', 'caes_single', 'erl_single', 'mmp_single']
        baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']

        if not baseline_data:
            print("警告: 基线数据不存在")
            return {}

        baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])
        baseline_reward = statistics.mean([item['avg_reward'] for item in baseline_data])

        analysis = {}
        for module_exp in single_modules:
            module_data = [item for item in performance_df if item['experiment'] == module_exp]
            if module_data:
                module_name = module_exp.replace('_single', '').upper()
                avg_energy = statistics.mean([item['avg_energy'] for item in module_data])
                avg_reward = statistics.mean([item['avg_reward'] for item in module_data])

                analysis[module_name] = {
                    'avg_energy': avg_energy,
                    'energy_improvement': ((baseline_energy - avg_energy) / baseline_energy) * 100,
                    'avg_reward': avg_reward,
                    'reward_improvement': ((avg_reward - baseline_reward) / baseline_reward * 100) if baseline_reward != 0 else 0,
                    'experiment': module_exp
                }

        return analysis

    def analyze_module_combinations(self, performance_df: List[Dict]) -> Dict[str, Any]:
        """分析模块组合效果"""
        print("\n分析模块组合效果...")

        analysis = {
            'best_combinations': {},
            'synergy_effects': {},
            'module_count_analysis': {}
        }

        # 按模块数量分组
        for count in range(1, 5):
            count_data = [item for item in performance_df if item['module_count'] == count]
            if count_data:
                best_exp = min(count_data, key=lambda x: x['avg_energy'])
                energies = [item['avg_energy'] for item in count_data]

                analysis['best_combinations'][f'{count}_modules'] = {
                    'experiment': best_exp['experiment'],
                    'avg_energy': best_exp['avg_energy'],
                    'modules': best_exp['modules']
                }

                analysis['module_count_analysis'][f'{count}_modules'] = {
                    'count': len(count_data),
                    'avg_energy': statistics.mean(energies),
                    'best_energy': min(energies),
                    'worst_energy': max(energies)
                }

        # 分析协同效应（两模块组合 vs 单独使用）
        double_modules = [item for item in performance_df if item['module_count'] == 2]
        single_modules = [item for item in performance_df if item['module_count'] == 1]

        if double_modules and single_modules:
            baseline_single = statistics.mean([item['avg_energy'] for item in single_modules])
            baseline_double = statistics.mean([item['avg_energy'] for item in double_modules])

            analysis['synergy_effects'] = {
                'single_module_avg': baseline_single,
                'double_module_avg': baseline_double,
                'combination_improvement': ((baseline_single - baseline_double) / baseline_single) * 100
            }

        return analysis

    def analyze_temporal_performance(self) -> Dict[str, Any]:
        """分析性能随时间变化"""
        print("\n分析时间序列性能...")

        temporal_analysis = {}

        # 选择几个代表性实验进行时间序列分析
        key_experiments = ['pure_baseline_no_modules', 'ram_single', 'all_modules_complete']

        for exp_name in key_experiments:
            if exp_name not in self.data:
                continue

            # 合并所有种子的数据
            all_records = []
            for records in self.data[exp_name].values():
                all_records.extend(records)

            if all_records:
                # 按episode分组计算平均性能
                episodes = {}
                for record in all_records:
                    episode = record['episode']
                    if episode not in episodes:
                        episodes[episode] = []
                    episodes[episode].append(record)

                episode_stats = []
                for episode, records in sorted(episodes.items()):
                    energies = [r['total_energy'] for r in records]
                    rewards = [r['reward_sum'] for r in records]
                    collisions = [r.get('collisions', 0) for r in records]

                    episode_stats.append({
                        'episode': episode,
                        'energy_mean': statistics.mean(energies),
                        'energy_std': statistics.stdev(energies) if len(energies) > 1 else 0,
                        'reward_mean': statistics.mean(rewards),
                        'reward_std': statistics.stdev(rewards) if len(rewards) > 1 else 0,
                        'collisions_mean': statistics.mean(collisions)
                    })

                if episode_stats:
                    first_energy = episode_stats[0]['energy_mean']
                    last_energy = episode_stats[-1]['energy_mean']
                    first_reward = episode_stats[0]['reward_mean']
                    last_reward = episode_stats[-1]['reward_mean']

                    temporal_analysis[exp_name] = {
                        'final_energy': last_energy,
                        'energy_reduction': ((first_energy - last_energy) / first_energy) * 100 if first_energy != 0 else 0,
                        'final_reward': last_reward,
                        'reward_improvement': ((last_reward - first_reward) / first_reward) * 100 if first_reward != 0 else 0,
                        'episode_count': len(episode_stats),
                        'episode_data': episode_stats
                    }

        return temporal_analysis

    def save_results_to_csv(self, performance_df: List[Dict], filename: str = "performance_metrics.csv") -> None:
        """保存性能指标到CSV文件"""
        if not performance_df:
            return

        fieldnames = performance_df[0].keys()
        report_dir = Path("report")
        report_dir.mkdir(exist_ok=True)
        csv_path = report_dir / filename

        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(performance_df)

        print(f"性能指标已保存到 report/{filename}")

    def generate_detailed_report(self, performance_df: List[Dict], single_analysis: Dict,
                               combination_analysis: Dict, temporal_analysis: Dict) -> None:
        """生成详细的分析报告"""
        print("\n生成详细分析报告...")

        report = []
        report.append("# Simple_test 模块对比分析报告")
        report.append("=" * 60)
        report.append("")

        # 总体概览
        report.append("## 1. 实验概览")
        report.append(f"- 总实验配置数: {len(set(item['experiment'] for item in performance_df))}")
        report.append(f"- 总数据点数: {len(performance_df)}")
        report.append(f"- 测试模块: RAM, CAES, ERL, MMP")
        report.append("")

        # 所有配置的详细结果
        report.append("## 2. 所有实验配置详细结果")
        report.append("| 实验配置 | 启用模块 | 平均能耗 | 标准差 | 平均奖励 | 完成率 |")
        report.append("|----------|----------|----------|--------|----------|--------|")

        # 按能耗排序
        sorted_results = sorted(performance_df, key=lambda x: x['avg_energy'])

        for result in sorted_results:
            modules_str = result['modules'] if result['modules'] != 'None' else '无'
            report.append(f"| {result['experiment']} | {modules_str} | {result['avg_energy']:.2f} | "
                         f"{result['std_energy']:.2f} | {result['avg_reward']:.2f} | {result['completion_rate']:.2%} |")
        report.append("")

        # 单模块分析
        report.append("## 3. 单模块效果分析")
        if single_analysis:
            baseline_data = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
            if baseline_data:
                baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_data])
                baseline_reward = statistics.mean([item['avg_reward'] for item in baseline_data])

                report.append(f"**基线性能**: 能耗={baseline_energy:.2f}, 奖励={baseline_reward:.2f}")
                report.append("")

                # 按能量改进排序
                sorted_modules = sorted(single_analysis.items(), key=lambda x: x[1]['energy_improvement'], reverse=True)

                for module, metrics in sorted_modules:
                    report.append(f"### {module} 模块")
                    report.append(f"- 实验名称: {metrics['experiment']}")
                    report.append(f"- 平均能耗: {metrics['avg_energy']:.2f}")
                    report.append(f"- 能耗改进: {metrics['energy_improvement']:.2f}%")
                    report.append(f"- 平均奖励: {metrics['avg_reward']:.2f}")
                    report.append(f"- 奖励改进: {metrics['reward_improvement']:.2f}%")
                    report.append("")

        # 模块组合分析
        report.append("## 4. 模块组合效果分析")
        if combination_analysis.get('best_combinations'):
            report.append("### 各模块数量下的最佳配置")
            for count_key, best in combination_analysis['best_combinations'].items():
                module_count = count_key.split('_')[0]
                report.append(f"- **{module_count}个模块**: {best['experiment']} (能耗: {best['avg_energy']:.2f})")
                report.append(f"  - 启用模块: {best['modules']}")
            report.append("")

        if combination_analysis.get('module_count_analysis'):
            report.append("### 模块数量统计分析")
            for count_key, stats in combination_analysis['module_count_analysis'].items():
                module_count = count_key.split('_')[0]
                report.append(f"- **{module_count}个模块**:")
                report.append(f"  - 配置数量: {stats['count']}")
                report.append(f"  - 平均能耗: {stats['avg_energy']:.2f}")
                report.append(f"  - 最佳能耗: {stats['best_energy']:.2f}")
                report.append(f"  - 最差能耗: {stats['worst_energy']:.2f}")
            report.append("")

        if combination_analysis.get('synergy_effects'):
            synergy = combination_analysis['synergy_effects']
            report.append("### 协同效应分析")
            report.append(f"- 单模块平均能耗: {synergy['single_module_avg']:.2f}")
            report.append(f"- 双模块平均能耗: {synergy['double_module_avg']:.2f}")
            report.append(f"- 组合改进效果: {synergy['combination_improvement']:.2f}%")

            if synergy['combination_improvement'] > 0:
                report.append("- **结论**: 模块组合显示出正向协同效应")
            else:
                report.append("- **结论**: 模块组合未显示明显的协同效应")
            report.append("")

        # 时间序列分析
        report.append("## 5. 训练过程分析")
        if temporal_analysis:
            for exp_name, data in temporal_analysis.items():
                report.append(f"### {exp_name}")
                report.append(f"- Episode数量: {data['episode_count']}")
                report.append(f"- 初始能耗: {data['episode_data'][0]['energy_mean']:.2f}")
                report.append(f"- 最终能耗: {data['final_energy']:.2f}")
                report.append(f"- 能耗降低: {data['energy_reduction']:.2f}%")
                report.append(f"- 初始奖励: {data['episode_data'][0]['reward_mean']:.2f}")
                report.append(f"- 最终奖励: {data['final_reward']:.2f}")
                report.append(f"- 奖励提升: {data['reward_improvement']:.2f}%")
                report.append("")

        # 关键发现和结论
        report.append("## 6. 关键发现和结论")

        if performance_df:
            # 找出最佳和最差配置
            best_config = min(performance_df, key=lambda x: x['avg_energy'])
            worst_config = max(performance_df, key=lambda x: x['avg_energy'])

            report.append("### 性能排名")
            report.append(f"🥇 **最佳配置**: {best_config['experiment']}")
            report.append(f"   - 能耗: {best_config['avg_energy']:.2f}")
            report.append(f"   - 启用模块: {best_config['modules']}")
            report.append(f"   - 奖励: {best_config['avg_reward']:.2f}")
            report.append("")

            report.append(f"🔴 **最差配置**: {worst_config['experiment']}")
            report.append(f"   - 能耗: {worst_config['avg_energy']:.2f}")
            report.append(f"   - 启用模块: {worst_config['modules']}")
            report.append(f"   - 奖励: {worst_config['avg_reward']:.2f}")
            report.append("")

            # 基线比较
            baseline_configs = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']
            if baseline_configs:
                baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_configs])
                improvement = ((baseline_energy - best_config['avg_energy']) / baseline_energy) * 100

                report.append("### 与基线对比")
                report.append(f"- 基线能耗: {baseline_energy:.2f}")
                report.append(f"- 最佳配置能耗: {best_config['avg_energy']:.2f}")
                report.append(f"- **性能提升**: {improvement:.2f}%")
                report.append("")

            # 模块效果排名
            if single_analysis:
                report.append("### 单模块效果排名")
                sorted_modules = sorted(single_analysis.items(), key=lambda x: x[1]['energy_improvement'], reverse=True)
                for i, (module, metrics) in enumerate(sorted_modules, 1):
                    medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
                    report.append(f"{medal} **{module}**: 改进 {metrics['energy_improvement']:.2f}%")
                report.append("")

            # RAM模块分析
            ram_configs = [item for item in performance_df if 'ram' in item['experiment'].lower()]
            if ram_configs:
                best_ram = min(ram_configs, key=lambda x: x['avg_energy'])
                report.append("### RAM模块分析")
                report.append(f"- **最佳RAM配置**: {best_ram['experiment']}")
                report.append(f"- 能耗: {best_ram['avg_energy']:.2f}")
                report.append(f"- 相对于基线的改进: {((baseline_energy - best_ram['avg_energy']) / baseline_energy * 100):.2f}%")
                report.append("")

        # 建议和结论
        report.append("## 7. 建议和结论")

        if single_analysis:
            # 找出最佳单模块
            best_single_module = max(single_analysis.items(), key=lambda x: x[1]['energy_improvement'])
            report.append(f"1. **最佳单模块**: {best_single_module[0]} 模块表现出最好的能量优化效果")
            report.append(f"   - 能耗改进: {best_single_module[1]['energy_improvement']:.2f}%")
            report.append("")

        if combination_analysis.get('best_combinations'):
            best_combination = combination_analysis['best_combinations'].get('4_modules')
            if best_combination:
                report.append("2. **模块组合建议**:")
                report.append(f"   - 全模块配置 {best_combination['experiment']} 表现最佳")
                report.append(f"   - 建议在实际应用中考虑使用完整的模块组合")
                report.append("")

        # 保存报告
        report_text = '\n'.join(report)
        report_path = Path("report") / "simple_test_detailed_analysis_report.md"
        report_path.parent.mkdir(exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_text)

        print("详细报告已保存到 report/simple_test_detailed_analysis_report.md")

        # 打印摘要
        print("\n" + "="*60)
        print("分析摘要:")
        print("="*60)
        if performance_df:
            best_config = min(performance_df, key=lambda x: x['avg_energy'])
            baseline_configs = [item for item in performance_df if item['experiment'] == 'pure_baseline_no_modules']

            if baseline_configs:
                baseline_energy = statistics.mean([item['avg_energy'] for item in baseline_configs])
                improvement = ((baseline_energy - best_config['avg_energy']) / baseline_energy) * 100

                print(f"最佳配置: {best_config['experiment']}")
                print(f"最低能耗: {best_config['avg_energy']:.2f}")
                print(f"相对于基线的改进: {improvement:.2f}%")
                print(f"启用模块: {best_config['modules']}")
            else:
                print(f"最佳配置: {best_config['experiment']}")
                print(f"最低能耗: {best_config['avg_energy']:.2f}")
        print("="*60)

    def run_analysis(self) -> None:
        """运行完整分析"""
        print("开始 Simple_test 数据分析...")
        print("="*60)

        # 加载数据
        self.load_data()

        if not self.data:
            print("错误: 没有找到有效的实验数据")
            return

        # 计算性能指标
        performance_df = self.calculate_performance_metrics()

        if not performance_df:
            print("错误: 无法计算性能指标")
            return

        # 保存性能指标
        self.save_results_to_csv(performance_df)

        # 进行各种分析
        single_analysis = self.analyze_single_modules(performance_df)
        combination_analysis = self.analyze_module_combinations(performance_df)
        temporal_analysis = self.analyze_temporal_performance()

        # 生成详细报告
        self.generate_detailed_report(performance_df, single_analysis, combination_analysis, temporal_analysis)

        print("\n分析完成!")

def main():
    """主函数"""
    analyzer = SimpleTestAnalyzer()
    analyzer.run_analysis()

if __name__ == "__main__":
    main()