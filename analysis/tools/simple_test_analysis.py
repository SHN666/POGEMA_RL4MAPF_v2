#!/usr/bin/env python3
"""
Simple_test 数据分析脚本 - 模块对比分析
专门分析 simple_test 实验数据，重点关注不同PPE模块之间的性能对比
"""

import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Tuple, Any
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class SimpleTestAnalyzer:
    """Simple_test数据分析器"""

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
                    df = pd.read_json(metrics_file, lines=True)
                    self.data[exp_name][seed_num] = df
                    print(f"  加载 {exp_name} seed_{seed_num}: {len(df)} 条记录")

        # 加载汇总数据
        summary_file = self.results_dir / "summary.json"
        if summary_file.exists():
            self.summary_data = pd.read_json(summary_file)
            print(f"加载汇总数据: {len(self.summary_data)} 条记录")

    def calculate_performance_metrics(self) -> pd.DataFrame:
        """计算各实验配置的性能指标"""
        print("\n计算性能指标...")

        results = []

        for exp_name, seeds_data in self.data.items():
            for seed_num, df in seeds_data.items():
                if df.empty:
                    continue

                # 获取最后的episode数据（训练完成后的性能）
                final_episode = df['episode'].max()
                final_data = df[df['episode'] == final_episode]

                # 计算关键指标
                metrics = {
                    'experiment': exp_name,
                    'seed': seed_num,
                    'final_episode': final_episode,
                    'avg_energy': final_data['total_energy'].mean(),
                    'std_energy': final_data['total_energy'].std(),
                    'avg_reward': final_data['reward_sum'].mean(),
                    'std_reward': final_data['reward_sum'].std(),
                    'avg_collisions': final_data['collisions'].mean(),
                    'avg_wait_time': final_data['wait_time'].mean(),
                    'avg_stops': final_data['stops'].mean(),
                    'completion_rate': (final_data['energy_target'] > 0).mean(),
                    'num_agents': len(final_data),
                    'modules': ','.join(self.module_configs[exp_name]) if self.module_configs[exp_name] else 'None',
                    'module_count': len(self.module_configs[exp_name])
                }

                results.append(metrics)

        return pd.DataFrame(results)

    def analyze_single_modules(self, performance_df: pd.DataFrame) -> Dict[str, Any]:
        """分析单个模块效果"""
        print("\n分析单个模块效果...")

        # 获取单模块实验数据
        single_modules = ['ram_single', 'caes_single', 'erl_single', 'mmp_single']
        baseline_data = performance_df[performance_df['experiment'] == 'pure_baseline_no_modules']

        if baseline_data.empty:
            print("警告: 基线数据不存在")
            return {}

        baseline_energy = baseline_data['avg_energy'].mean()

        analysis = {}
        for module_exp in single_modules:
            module_data = performance_df[performance_df['experiment'] == module_exp]
            if not module_data.empty:
                module_name = module_exp.replace('_single', '').upper()
                avg_energy = module_data['avg_energy'].mean()

                analysis[module_name] = {
                    'avg_energy': avg_energy,
                    'energy_improvement': ((baseline_energy - avg_energy) / baseline_energy) * 100,
                    'avg_reward': module_data['avg_reward'].mean(),
                    'reward_improvement': ((module_data['avg_reward'].mean() - baseline_data['avg_reward'].mean()) / baseline_data['avg_reward'].mean()) * 100 if baseline_data['avg_reward'].mean() != 0 else 0
                }

        return analysis

    def analyze_module_combinations(self, performance_df: pd.DataFrame) -> Dict[str, Any]:
        """分析模块组合效果"""
        print("\n分析模块组合效果...")

        analysis = {
            'best_combinations': {},
            'synergy_effects': {},
            'module_count_analysis': {}
        }

        # 按模块数量分组
        for count in range(1, 5):
            count_data = performance_df[performance_df['module_count'] == count]
            if not count_data.empty:
                best_exp = count_data.loc[count_data['avg_energy'].idxmin()]
                analysis['best_combinations'][f'{count}_modules'] = {
                    'experiment': best_exp['experiment'],
                    'avg_energy': best_exp['avg_energy'],
                    'modules': best_exp['modules']
                }

                analysis['module_count_analysis'][f'{count}_modules'] = {
                    'count': len(count_data),
                    'avg_energy': count_data['avg_energy'].mean(),
                    'best_energy': count_data['avg_energy'].min(),
                    'worst_energy': count_data['avg_energy'].max()
                }

        # 分析协同效应（两模块组合 vs 单独使用）
        double_modules = performance_df[performance_df['module_count'] == 2]
        single_modules = performance_df[performance_df['module_count'] == 1]

        if not double_modules.empty and not single_modules.empty:
            baseline_single = single_modules['avg_energy'].mean()
            baseline_double = double_modules['avg_energy'].mean()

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
            all_data = []
            for seed_df in self.data[exp_name].values():
                all_data.append(seed_df)

            if all_data:
                combined_df = pd.concat(all_data, ignore_index=True)

                # 计算每个episode的平均性能
                episode_stats = combined_df.groupby('episode').agg({
                    'total_energy': ['mean', 'std'],
                    'reward_sum': ['mean', 'std'],
                    'collisions': 'mean'
                }).reset_index()

                episode_stats.columns = ['episode', 'energy_mean', 'energy_std', 'reward_mean', 'reward_std', 'collisions_mean']

                temporal_analysis[exp_name] = {
                    'final_energy': episode_stats['energy_mean'].iloc[-1],
                    'energy_reduction': ((episode_stats['energy_mean'].iloc[0] - episode_stats['energy_mean'].iloc[-1]) / episode_stats['energy_mean'].iloc[0]) * 100,
                    'final_reward': episode_stats['reward_mean'].iloc[-1],
                    'reward_improvement': ((episode_stats['reward_mean'].iloc[-1] - episode_stats['reward_mean'].iloc[0]) / episode_stats['reward_mean'].iloc[0]) * 100,
                    'episode_data': episode_stats
                }

        return temporal_analysis

    def create_visualizations(self, performance_df: pd.DataFrame, output_dir: str = "analysis_plots") -> None:
        """创建可视化图表"""
        print("\n生成可视化图表...")

        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        # 设置图表样式
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")

        # 1. 能量对比柱状图
        fig, ax = plt.subplots(figsize=(15, 8))
        energy_comparison = performance_df.groupby('experiment')['avg_energy'].mean().sort_values()

        bars = ax.bar(range(len(energy_comparison)), energy_comparison.values)
        ax.set_xlabel('实验配置')
        ax.set_ylabel('平均能耗')
        ax.set_title('不同模块配置的平均能耗对比')
        ax.set_xticks(range(len(energy_comparison)))
        ax.set_xticklabels(energy_comparison.index, rotation=45, ha='right')

        # 添加数值标签
        for i, bar in enumerate(bars):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.1f}', ha='center', va='bottom')

        plt.tight_layout()
        plt.savefig(output_path / "energy_comparison.png", dpi=300, bbox_inches='tight')
        plt.close()

        # 2. 模块数量 vs 能耗散点图
        fig, ax = plt.subplots(figsize=(10, 6))
        module_count_stats = performance_df.groupby('module_count')['avg_energy'].agg(['mean', 'std']).reset_index()

        ax.errorbar(module_count_stats['module_count'], module_count_stats['mean'],
                   yerr=module_count_stats['std'], marker='o', markersize=8, capsize=5)
        ax.set_xlabel('启用模块数量')
        ax.set_ylabel('平均能耗')
        ax.set_title('模块数量与能耗关系')
        ax.set_xticks([0, 1, 2, 3, 4])
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path / "module_count_vs_energy.png", dpi=300, bbox_inches='tight')
        plt.close()

        # 3. 单模块效果雷达图
        single_modules_data = performance_df[performance_df['experiment'].isin(['ram_single', 'caes_single', 'erl_single', 'mmp_single'])]
        baseline_data = performance_df[performance_df['experiment'] == 'pure_baseline_no_modules'].iloc[0]

        if not single_modules_data.empty:
            fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))

            # 准备雷达图数据
            metrics = ['avg_energy', 'avg_reward', 'avg_collisions', 'avg_wait_time']
            angles = np.linspace(0, 2*np.pi, len(metrics), endpoint=False).tolist()
            angles += angles[:1]  # 闭合图形

            # 基线
            baseline_values = [baseline_data[metric] for metric in metrics]
            baseline_values += baseline_values[:1]
            ax.plot(angles, baseline_values, 'o-', linewidth=2, label='基线')
            ax.fill(angles, baseline_values, alpha=0.25)

            # 各模块
            colors = ['red', 'green', 'blue', 'orange']
            module_names = ['RAM', 'CAES', 'ERL', 'MMP']

            for i, (exp_name, exp_data) in enumerate(single_modules_data.groupby('experiment')):
                values = [exp_data[metric].mean() for metric in metrics]
                values += values[:1]
                module_name = module_names[i]

                ax.plot(angles, values, 'o-', linewidth=2, label=module_name, color=colors[i])
                ax.fill(angles, values, alpha=0.25, color=colors[i])

            ax.set_xticks(angles[:-1])
            ax.set_xticklabels(['能耗', '奖励', '碰撞', '等待时间'])
            ax.set_ylim(0, max(baseline_values) * 1.2)
            ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
            ax.set_title('单模块效果雷达图对比', y=1.08)

            plt.tight_layout()
            plt.savefig(output_path / "single_modules_radar.png", dpi=300, bbox_inches='tight')
            plt.close()

        # 4. 时间序列性能变化
        temporal_data = self.analyze_temporal_performance()
        if temporal_data:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

            colors = ['blue', 'green', 'red']
            labels = ['基线', 'RAM单模块', '全模块']

            for i, (exp_name, data) in enumerate(temporal_data.items()):
                episode_data = data['episode_data']

                # 能耗变化
                ax1.plot(episode_data['episode'], episode_data['energy_mean'],
                        'o-', label=labels[i], color=colors[i], markersize=4)
                ax1.fill_between(episode_data['episode'],
                                episode_data['energy_mean'] - episode_data['energy_std'],
                                episode_data['energy_mean'] + episode_data['energy_std'],
                                alpha=0.2, color=colors[i])

                # 奖励变化
                ax2.plot(episode_data['episode'], episode_data['reward_mean'],
                        'o-', label=labels[i], color=colors[i], markersize=4)
                ax2.fill_between(episode_data['episode'],
                                episode_data['reward_mean'] - episode_data['reward_std'],
                                episode_data['reward_mean'] + episode_data['reward_std'],
                                alpha=0.2, color=colors[i])

            ax1.set_ylabel('平均能耗')
            ax1.set_title('训练过程能耗变化')
            ax1.legend()
            ax1.grid(True, alpha=0.3)

            ax2.set_xlabel('Episode')
            ax2.set_ylabel('平均奖励')
            ax2.set_title('训练过程奖励变化')
            ax2.legend()
            ax2.grid(True, alpha=0.3)

            plt.tight_layout()
            plt.savefig(output_path / "training_progress.png", dpi=300, bbox_inches='tight')
            plt.close()

        print(f"图表已保存到 {output_path}")

    def generate_report(self, performance_df: pd.DataFrame, single_analysis: Dict,
                       combination_analysis: Dict, temporal_analysis: Dict) -> None:
        """生成分析报告"""
        print("\n生成分析报告...")

        report = []
        report.append("# Simple_test 模块对比分析报告")
        report.append("=" * 50)
        report.append("")

        # 总体概览
        report.append("## 1. 实验概览")
        report.append(f"- 总实验配置数: {len(performance_df['experiment'].unique())}")
        report.append(f"- 总数据点数: {len(performance_df)}")
        report.append(f"- 测试模块: RAM, CAES, ERL, MMP")
        report.append("")

        # 单模块分析
        report.append("## 2. 单模块效果分析")
        if single_analysis:
            baseline_energy = performance_df[performance_df['experiment'] == 'pure_baseline_no_modules']['avg_energy'].mean()
            report.append(f"基线能耗: {baseline_energy:.2f}")
            report.append("")

            for module, metrics in single_analysis.items():
                report.append(f"### {module} 模块")
                report.append(f"- 平均能耗: {metrics['avg_energy']:.2f}")
                report.append(f"- 能耗改进: {metrics['energy_improvement']:.2f}%")
                report.append(f"- 平均奖励: {metrics['avg_reward']:.2f}")
                report.append("")

        # 模块组合分析
        report.append("## 3. 模块组合效果分析")
        if combination_analysis.get('best_combinations'):
            report.append("### 各模块数量下的最佳配置")
            for count_key, best in combination_analysis['best_combinations'].items():
                report.append(f"- {count_key}: {best['experiment']} (能耗: {best['avg_energy']:.2f})")
            report.append("")

        if combination_analysis.get('synergy_effects'):
            synergy = combination_analysis['synergy_effects']
            report.append("### 协同效应分析")
            report.append(f"- 单模块平均能耗: {synergy['single_module_avg']:.2f}")
            report.append(f"- 双模块平均能耗: {synergy['double_module_avg']:.2f}")
            report.append(f"- 组合改进效果: {synergy['combination_improvement']:.2f}%")
            report.append("")

        # 时间序列分析
        report.append("## 4. 训练过程分析")
        if temporal_analysis:
            for exp_name, data in temporal_analysis.items():
                report.append(f"### {exp_name}")
                report.append(f"- 最终能耗: {data['final_energy']:.2f}")
                report.append(f"- 能耗降低: {data['energy_reduction']:.2f}%")
                report.append(f"- 最终奖励: {data['final_reward']:.2f}")
                report.append(f"- 奖励提升: {data['reward_improvement']:.2f}%")
                report.append("")

        # 关键发现
        report.append("## 5. 关键发现")

        # 找出最佳和最差配置
        best_config = performance_df.loc[performance_df['avg_energy'].idxmin()]
        worst_config = performance_df.loc[performance_df['avg_energy'].idxmax()]

        report.append(f"- **最佳配置**: {best_config['experiment']} (能耗: {best_config['avg_energy']:.2f})")
        report.append(f"- **最差配置**: {worst_config['experiment']} (能耗: {worst_config['avg_energy']:.2f})")
        report.append("")

        # RAM模块效果
        ram_configs = performance_df[performance_df['experiment'].str.contains('ram')]
        if not ram_configs.empty:
            best_ram = ram_configs.loc[ram_configs['avg_energy'].idxmin()]
            report.append(f"- **RAM模块最佳配置**: {best_ram['experiment']} (能耗: {best_ram['avg_energy']:.2f})")
            report.append("")

        # 保存报告
        report_text = '\n'.join(report)
        with open("simple_test_analysis_report.md", "w", encoding="utf-8") as f:
            f.write(report_text)

        print("报告已保存到 simple_test_analysis_report.md")

        # 打印摘要
        print("\n" + "="*50)
        print("分析摘要:")
        print("="*50)
        print(f"最佳配置: {best_config['experiment']}")
        print(f"最低能耗: {best_config['avg_energy']:.2f}")
        print(f"相对于基线的改进: {((baseline_energy - best_config['avg_energy']) / baseline_energy * 100):.2f}%")
        print("="*50)

    def run_analysis(self) -> None:
        """运行完整分析"""
        print("开始 Simple_test 数据分析...")
        print("="*50)

        # 加载数据
        self.load_data()

        if not self.data:
            print("错误: 没有找到有效的实验数据")
            return

        # 计算性能指标
        performance_df = self.calculate_performance_metrics()

        # 保存性能指标
        performance_df.to_csv("performance_metrics.csv", index=False)
        print("性能指标已保存到 performance_metrics.csv")

        # 进行各种分析
        single_analysis = self.analyze_single_modules(performance_df)
        combination_analysis = self.analyze_module_combinations(performance_df)
        temporal_analysis = self.analyze_temporal_performance()

        # 生成可视化
        self.create_visualizations(performance_df)

        # 生成报告
        self.generate_report(performance_df, single_analysis, combination_analysis, temporal_analysis)

        print("\n分析完成!")

def main():
    """主函数"""
    analyzer = SimpleTestAnalyzer()
    analyzer.run_analysis()

if __name__ == "__main__":
    main()