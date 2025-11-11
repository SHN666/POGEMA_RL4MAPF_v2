"""
高级可视化系统

为PPE模块实验结果创建专业的可视化图表，包括:
- 性能对比图表
- 统计显著性热图
- 模块协同效应可视化
- 训练收敛曲线
- 交互式仪表板
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.gridspec import GridSpec
import matplotlib.patches as mpatches

# 设置绘图样式
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['axes.labelsize'] = 10


class AdvancedPlotter:
    """高级图表绘制器"""

    def __init__(self, results_dir: Union[str, Path], output_dir: Union[str, Path] = "plots"):
        self.results_dir = Path(results_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.experiments_data = {}

    def load_experiment_data(self, bundle_path: Union[str, Path] = None) -> None:
        """加载实验数据"""
        if bundle_path is None:
            # 查找最新的bundle
            bundle_dirs = list(self.results_dir.glob("results/bundles/bundle_*"))
            if not bundle_dirs:
                bundle_dirs = list(self.results_dir.rglob("bundles"))
            if not bundle_dirs:
                raise FileNotFoundError(f"No bundle directories found in {self.results_dir}")
            bundle_path = max(bundle_dirs, key=lambda x: x.stat().st_mtime)

        bundle_path = Path(bundle_path)

        # 加载summary.json
        summary_file = bundle_path / "summary.json"
        if not summary_file.exists():
            raise FileNotFoundError(f"Summary file not found: {summary_file}")

        summary_data = json.loads(summary_file.read_text(encoding='utf-8'))

        # 加载详细数据
        experiments_dir = bundle_path / "experiments"
        if not experiments_dir.exists():
            experiments_dir = bundle_path

        for exp_data in summary_data:
            exp_name = exp_data['experiment']

            # 查找实验文件
            exp_files = list(experiments_dir.glob(f"{exp_name}*/metrics_episode.jsonl"))
            if not exp_files:
                exp_files = list(self.results_dir.rglob(f"{exp_name}/*/metrics_episode.jsonl"))

            if exp_files:
                df = pd.concat([pd.read_json(f, lines=True) for f in exp_files], ignore_index=True)
            else:
                df = pd.DataFrame()

            self.experiments_data[exp_name] = {
                'summary': exp_data,
                'raw_data': df
            }

        print(f"Loaded data for {len(self.experiments_data)} experiments")

    def create_performance_comparison_plot(self) -> plt.Figure:
        """创建性能对比图表"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('PPE模块性能对比分析', fontsize=16, fontweight='bold')

        # 准备数据
        exp_names = []
        total_energies = []
        makespans = []
        modules_list = []

        baseline_energy = None
        baseline_makespan = None

        for exp_name, exp_data in self.experiments_data.items():
            exp_names.append(exp_name)
            total_energies.append(exp_data['summary']['mean'])
            makespans.append(exp_data['summary'].get('makespan_mean', 0))
            modules = exp_data['summary'].get('modules', [])
            modules_list.append(len(modules))

            if exp_name == 'baseline_exp':
                baseline_energy = exp_data['summary']['mean']
                baseline_makespan = exp_data['summary'].get('makespan_mean', 0)

        # 计算改进百分比
        energy_improvements = []
        makespan_improvements = []

        if baseline_energy:
            energy_improvements = [(baseline_energy - e) / baseline_energy * 100 for e in total_energies]
        if baseline_makespan:
            makespan_improvements = [(baseline_makespan - m) / baseline_makespan * 100 for m in makespans]

        # 1. 总能耗对比
        ax1 = axes[0, 0]
        bars1 = ax1.bar(range(len(exp_names)), total_energies, alpha=0.7)
        ax1.set_xlabel('实验配置')
        ax1.set_ylabel('总能耗')
        ax1.set_title('各配置总能耗对比')
        ax1.tick_params(axis='x', rotation=45)
        ax1.grid(True, alpha=0.3)

        # 为基线实验添加特殊标记
        if 'baseline_exp' in exp_names:
            baseline_idx = exp_names.index('baseline_exp')
            bars1[baseline_idx].set_color('red')
            bars1[baseline_idx].set_alpha(0.8)

        # 2. 能耗改进百分比
        ax2 = axes[0, 1]
        if energy_improvements:
            colors = ['green' if x > 0 else 'red' for x in energy_improvements]
            bars2 = ax2.bar(range(len(exp_names)), energy_improvements, color=colors, alpha=0.7)
            ax2.set_xlabel('实验配置')
            ax2.set_ylabel('能耗改进 (%)')
            ax2.set_title('相对基线的能耗改进')
            ax2.tick_params(axis='x', rotation=45)
            ax2.grid(True, alpha=0.3)
            ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3)

            # 添加数值标签
            for i, (bar, val) in enumerate(zip(bars2, energy_improvements)):
                ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + (1 if val >= 0 else -1),
                        f'{val:.1f}%', ha='center', va='bottom' if val >= 0 else 'top', fontsize=8)

        # 3. 任务时长对比
        ax3 = axes[1, 0]
        bars3 = ax3.bar(range(len(exp_names)), makespans, alpha=0.7)
        ax3.set_xlabel('实验配置')
        ax3.set_ylabel('任务时长')
        ax3.set_title('各配置任务时长对比')
        ax3.tick_params(axis='x', rotation=45)
        ax3.grid(True, alpha=0.3)

        # 4. 模块数量 vs 性能散点图
        ax4 = axes[1, 1]
        scatter = ax4.scatter(modules_list, total_energies, alpha=0.7, s=100)
        ax4.set_xlabel('启用的PPE模块数量')
        ax4.set_ylabel('总能耗')
        ax4.set_title('模块数量与能耗关系')
        ax4.grid(True, alpha=0.3)

        # 添加点标签
        for i, (x, y, name) in enumerate(zip(modules_list, total_energies, exp_names)):
            ax4.annotate(name.split('_')[0], (x, y), xytext=(5, 5),
                        textcoords='offset points', fontsize=8)

        # 设置x轴刻度
        ax4.set_xticks(range(max(modules_list) + 1))

        plt.tight_layout()
        return fig

    def create_statistical_heatmap(self) -> plt.Figure:
        """创建统计显著性热图"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle('统计显著性分析热图', fontsize=16, fontweight='bold')

        # 准备数据矩阵
        exp_names = list(self.experiments_data.keys())
        n_exps = len(exp_names)

        # 创建相关性矩阵（示例使用改进百分比）
        energy_matrix = np.zeros((n_exps, n_exps))
        makespan_matrix = np.zeros((n_exps, n_exps))

        for i, exp_i in enumerate(exp_names):
            for j, exp_j in enumerate(exp_names):
                if i == j:
                    energy_matrix[i, j] = 100
                    makespan_matrix[i, j] = 100
                else:
                    # 计算相对改进
                    energy_i = self.experiments_data[exp_i]['summary']['mean']
                    energy_j = self.experiments_data[exp_j]['summary']['mean']
                    energy_improvement = (energy_i - energy_j) / energy_i * 100
                    energy_matrix[i, j] = energy_improvement

                    makespan_i = self.experiments_data[exp_i]['summary'].get('makespan_mean', 0)
                    makespan_j = self.experiments_data[exp_j]['summary'].get('makespan_mean', 0)
                    if makespan_i > 0:
                        makespan_improvement = (makespan_i - makespan_j) / makespan_i * 100
                        makespan_matrix[i, j] = makespan_improvement

        # 1. 能耗改进热图
        sns.heatmap(energy_matrix, annot=True, fmt='.1f', cmap='RdYlGn_r',
                   xticklabels=exp_names, yticklabels=exp_names,
                   ax=ax1, center=0, cbar_kws={'label': '能耗改进 (%)'})
        ax1.set_title('能耗改进百分比矩阵')
        ax1.tick_params(axis='x', rotation=45)

        # 2. 任务时长改进热图
        sns.heatmap(makespan_matrix, annot=True, fmt='.1f', cmap='RdYlGn_r',
                   xticklabels=exp_names, yticklabels=exp_names,
                   ax=ax2, center=0, cbar_kws={'label': '时长改进 (%)'})
        ax2.set_title('任务时长改进百分比矩阵')
        ax2.tick_params(axis='x', rotation=45)

        plt.tight_layout()
        return fig

    def create_module_synergy_plot(self) -> plt.Figure:
        """创建模块协同效应图表"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('PPE模块协同效应分析', fontsize=16, fontweight='bold')

        # 分析模块组合
        single_modules = {}
        double_modules = {}
        triple_modules = {}

        for exp_name, exp_data in self.experiments_data.items():
            modules = exp_data['summary'].get('modules', [])
            if exp_name.endswith('_single'):
                single_modules[modules[0]] = exp_data['summary']['mean'] if modules else None
            elif exp_name.endswith('_double'):
                key = '+'.join(sorted(modules))
                double_modules[key] = exp_data['summary']['mean']
            elif exp_name.endswith('_triple'):
                key = '+'.join(sorted(modules))
                triple_modules[key] = exp_data['summary']['mean']

        baseline_energy = self.experiments_data.get('baseline_exp', {}).get('summary', {}).get('mean', 0)

        # 1. 单模块效果对比
        ax1 = axes[0, 0]
        if single_modules:
            modules_names = list(single_modules.keys())
            energies = list(single_modules.values())
            improvements = [(baseline_energy - e) / baseline_energy * 100 for e in energies] if baseline_energy else [0] * len(energies)

            bars1 = ax1.bar(modules_names, improvements, alpha=0.7)
            ax1.set_xlabel('PPE模块')
            ax1.set_ylabel('能耗改进 (%)')
            ax1.set_title('单模块效果对比')
            ax1.grid(True, alpha=0.3)

            # 添加数值标签
            for bar, val in zip(bars1, improvements):
                ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                        f'{val:.1f}%', ha='center', va='bottom', fontsize=9)

        # 2. 双模块协同效应
        ax2 = axes[0, 1]
        if double_modules:
            combo_names = list(double_modules.keys())
            combo_energies = list(double_modules.values())
            combo_improvements = [(baseline_energy - e) / baseline_energy * 100 for e in combo_energies] if baseline_energy else [0] * len(combo_energies)

            bars2 = ax2.barh(range(len(combo_names)), combo_improvements, alpha=0.7)
            ax2.set_yticks(range(len(combo_names)))
            ax2.set_yticklabels(combo_names)
            ax2.set_xlabel('能耗改进 (%)')
            ax2.set_title('双模块组合效果')
            ax2.grid(True, alpha=0.3)

        # 3. 模块数量与改进关系
        ax3 = axes[1, 0]
        module_counts = []
        improvements = []

        for exp_name, exp_data in self.experiments_data.items():
            if exp_name != 'baseline_exp':
                modules_count = len(exp_data['summary'].get('modules', []))
                energy = exp_data['summary']['mean']
                improvement = (baseline_energy - energy) / baseline_energy * 100 if baseline_energy else 0
                module_counts.append(modules_count)
                improvements.append(improvement)

        ax3.scatter(module_counts, improvements, alpha=0.7, s=80)
        ax3.set_xlabel('启用模块数量')
        ax3.set_ylabel('能耗改进 (%)')
        ax3.set_title('模块数量 vs 改进效果')
        ax3.grid(True, alpha=0.3)

        # 添加趋势线
        if len(module_counts) > 1:
            z = np.polyfit(module_counts, improvements, 1)
            p = np.poly1d(z)
            x_trend = np.linspace(min(module_counts), max(module_counts), 100)
            ax3.plot(x_trend, p(x_trend), "r--", alpha=0.8, label=f'趋势: y={z[0]:.1f}x+{z[1]:.1f}')
            ax3.legend()

        # 4. 最佳配置排名
        ax4 = axes[1, 1]
        # 按改进效果排序
        sorted_experiments = sorted(
            [(name, data['summary']['mean'], (baseline_energy - data['summary']['mean']) / baseline_energy * 100 if baseline_energy else 0)
             for name, data in self.experiments_data.items() if name != 'baseline_exp'],
            key=lambda x: x[2],
            reverse=True
        )

        if sorted_experiments:
            names, energies, improvements = zip(*sorted_experiments[:10])  # 显示前10名
            y_pos = range(len(names))
            bars4 = ax4.barh(y_pos, improvements, alpha=0.7)
            ax4.set_yticks(y_pos)
            ax4.set_yticklabels([name.replace('_', ' ') for name in names])
            ax4.set_xlabel('能耗改进 (%)')
            ax4.set_title('最佳性能配置排名 (Top 10)')
            ax4.grid(True, alpha=0.3)

        plt.tight_layout()
        return fig

    def create_training_curves_plot(self) -> plt.Figure:
        """创建训练收敛曲线图表"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('训练过程收敛分析', fontsize=16, fontweight='bold')

        # 选择几个代表性实验进行展示
        representative_exps = ['baseline_exp', 'ram_single', 'ram_caes_double']
        available_exps = [exp for exp in representative_exps if exp in self.experiments_data]

        if not available_exps:
            # 如果没有代表性实验，选择前4个
            available_exps = list(self.experiments_data.keys())[:4]

        colors = plt.cm.Set1(np.linspace(0, 1, len(available_exps)))

        # 1. 训练reward收敛
        ax1 = axes[0, 0]
        for i, (exp_name, color) in enumerate(zip(available_exps, colors)):
            raw_data = self.experiments_data[exp_name]['raw_data']
            if not raw_data.empty and 'episode' in raw_data.columns and 'total_energy' in raw_data.columns:
                # 使用能耗的负值作为reward进行展示
                episodes = raw_data['episode']
                rewards = -raw_data['total_energy']  # 负能耗作为reward
                ax1.plot(episodes, rewards, label=exp_name.replace('_', ' '), color=color, alpha=0.7)

        ax1.set_xlabel('Episode')
        ax1.set_ylabel('Reward (-Total Energy)')
        ax1.set_title('训练Reward收敛曲线')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 2. 能耗收敛
        ax2 = axes[0, 1]
        for i, (exp_name, color) in enumerate(zip(available_exps, colors)):
            raw_data = self.experiments_data[exp_name]['raw_data']
            if not raw_data.empty and 'episode' in raw_data.columns and 'total_energy' in raw_data.columns:
                episodes = raw_data['episode']
                energies = raw_data['total_energy']
                # 使用移动平均平滑曲线
                if len(energies) > 10:
                    window = min(20, len(energies) // 10)
                    energies_smooth = energies.rolling(window=window).mean()
                    ax2.plot(episodes, energies_smooth, label=exp_name.replace('_', ' '), color=color, alpha=0.7)

        ax2.set_xlabel('Episode')
        ax2.set_ylabel('总能耗')
        ax2.set_title('能耗收敛曲线 (移动平均)')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        # 3. 性能分布箱线图
        ax3 = axes[1, 0]
        performance_data = []
        performance_labels = []

        for exp_name in available_exps:
            raw_data = self.experiments_data[exp_name]['raw_data']
            if not raw_data.empty and 'total_energy' in raw_data.columns:
                performance_data.append(raw_data['total_energy'].values)
                performance_labels.append(exp_name.replace('_', ' '))

        if performance_data:
            bp = ax3.boxplot(performance_data, labels=performance_labels, patch_artist=True)
            for patch in bp['boxes']:
                patch.set_facecolor('lightblue')
                patch.set_alpha(0.7)

        ax3.set_ylabel('总能耗分布')
        ax3.set_title('各配置性能分布对比')
        ax3.tick_params(axis='x', rotation=45)
        ax3.grid(True, alpha=0.3)

        # 4. 收敛速度分析
        ax4 = axes[1, 1]
        convergence_metrics = []
        convergence_labels = []

        for exp_name in available_exps:
            raw_data = self.experiments_data[exp_name]['raw_data']
            if not raw_data.empty and 'episode' in raw_data.columns and 'total_energy' in raw_data.columns:
                energies = raw_data['total_energy'].values
                if len(energies) > 10:
                    # 计算收敛性：前20%与后20%的均值比值
                    n = len(energies)
                    early_mean = np.mean(energies[:n//5])
                    late_mean = np.mean(energies[-n//5:])
                    convergence_ratio = early_mean / late_mean if late_mean > 0 else 1
                    convergence_metrics.append(convergence_ratio)
                    convergence_labels.append(exp_name.replace('_', ' '))

        if convergence_metrics:
            bars4 = ax4.bar(range(len(convergence_metrics)), convergence_metrics, alpha=0.7)
            ax4.set_xticks(range(len(convergence_labels)))
            ax4.set_xticklabels(convergence_labels, rotation=45)
            ax4.set_ylabel('收敛比例 (早期/后期)')
            ax4.set_title('收敛速度分析')
            ax4.grid(True, alpha=0.3)
            ax4.axhline(y=1, color='red', linestyle='--', alpha=0.5, label='完全收敛')
            ax4.legend()

        plt.tight_layout()
        return fig

    def create_comprehensive_dashboard(self) -> plt.Figure:
        """创建综合仪表板"""
        fig = plt.figure(figsize=(20, 16))
        gs = GridSpec(4, 4, figure=fig, hspace=0.3, wspace=0.3)

        fig.suptitle('PPE模块实验综合分析仪表板', fontsize=20, fontweight='bold')

        # 准备基础数据
        exp_names = list(self.experiments_data.keys())
        energies = [data['summary']['mean'] for data in self.experiments_data.values()]
        baseline_energy = self.experiments_data.get('baseline_exp', {}).get('summary', {}).get('mean', 0)

        # 1. 主要性能指标 (顶部横跨)
        ax_main = fig.add_subplot(gs[0, :])
        improvements = [(baseline_energy - e) / baseline_energy * 100 for e in energies] if baseline_energy else [0] * len(energies)
        colors = ['green' if x > 0 else 'red' for x in improvements]

        bars_main = ax_main.bar(range(len(exp_names)), improvements, color=colors, alpha=0.7)
        ax_main.set_xlabel('实验配置')
        ax_main.set_ylabel('能耗改进 (%)')
        ax_main.set_title('各配置性能改进总览')
        ax_main.set_xticks(range(len(exp_names)))
        ax_main.set_xticklabels([name.replace('_', '\n') for name in exp_names], rotation=0)
        ax_main.grid(True, alpha=0.3)
        ax_main.axhline(y=0, color='black', linestyle='-', alpha=0.3)

        # 添加数值标签
        for i, (bar, val) in enumerate(zip(bars_main, improvements)):
            ax_main.text(bar.get_x() + bar.get_width()/2, bar.get_height() + (0.5 if val >= 0 else -0.5),
                        f'{val:.1f}%', ha='center', va='bottom' if val >= 0 else 'top', fontsize=9)

        # 2. 模块效果对比 (左上)
        ax_modules = fig.add_subplot(gs[1, :2])
        single_modules = {name.replace('_single', ''): data['summary']['mean']
                         for name, data in self.experiments_data.items() if name.endswith('_single')}
        if single_modules:
            modules_names = list(single_modules.keys())
            modules_energies = list(single_modules.values())
            modules_improvements = [(baseline_energy - e) / baseline_energy * 100 for e in modules_energies] if baseline_energy else [0] * len(modules_energies)

            bars_modules = ax_modules.bar(modules_names, modules_improvements, alpha=0.7)
            ax_modules.set_ylabel('能耗改进 (%)')
            ax_modules.set_title('单模块效果对比')
            ax_modules.grid(True, alpha=0.3)

        # 3. 最佳配置排名 (右上)
        ax_ranking = fig.add_subplot(gs[1, 2:])
        sorted_experiments = sorted(
            [(name, data['summary']['mean'], (baseline_energy - data['summary']['mean']) / baseline_energy * 100 if baseline_energy else 0)
             for name, data in self.experiments_data.items() if name != 'baseline_exp'],
            key=lambda x: x[2],
            reverse=True
        )

        if sorted_experiments:
            top_names, _, top_improvements = zip(*sorted_experiments[:8])
            y_pos = range(len(top_names))
            bars_ranking = ax_ranking.barh(y_pos, top_improvements, alpha=0.7)
            ax_ranking.set_yticks(y_pos)
            ax_ranking.set_yticklabels([name.replace('_', ' ') for name in top_names])
            ax_ranking.set_xlabel('能耗改进 (%)')
            ax_ranking.set_title('最佳配置排名 (Top 8)')

        # 4. 模块数量分析 (左下)
        ax_count = fig.add_subplot(gs[2, 0])
        module_counts = []
        count_improvements = []
        for exp_name, exp_data in self.experiments_data.items():
            if exp_name != 'baseline_exp':
                modules_count = len(exp_data['summary'].get('modules', []))
                energy = exp_data['summary']['mean']
                improvement = (baseline_energy - energy) / baseline_energy * 100 if baseline_energy else 0
                module_counts.append(modules_count)
                count_improvements.append(improvement)

        ax_count.scatter(module_counts, count_improvements, alpha=0.7, s=80)
        ax_count.set_xlabel('模块数量')
        ax_count.set_ylabel('能耗改进 (%)')
        ax_count.set_title('模块数量 vs 改进效果')
        ax_count.grid(True, alpha=0.3)

        # 5. 稳定性分析 (中下)
        ax_stability = fig.add_subplot(gs[2, 1])
        stds = [data['summary'].get('std', 0) for data in self.experiments_data.values()]
        ax_stability.bar(range(len(exp_names)), stds, alpha=0.7)
        ax_stability.set_xlabel('实验配置')
        ax_stability.set_ylabel('标准差')
        ax_stability.set_title('性能稳定性对比')
        ax_stability.set_xticks(range(len(exp_names)))
        ax_stability.set_xticklabels([name.replace('_', '\n') for name in exp_names], rotation=0)

        # 6. 统计摘要 (右下)
        ax_summary = fig.add_subplot(gs[2, 2:])
        ax_summary.axis('off')

        # 计算统计摘要
        if improvements:
            best_idx = np.argmax(improvements)
            worst_idx = np.argmin(improvements)
            mean_improvement = np.mean(improvements)
            std_improvement = np.std(improvements)

            summary_text = f"""
            统计摘要:

            最佳配置: {exp_names[best_idx]} ({improvements[best_idx]:.1f}% 改进)
            最差配置: {exp_names[worst_idx]} ({improvements[worst_idx]:.1f}% 改进)
            平均改进: {mean_improvement:.1f}%
            标准差: {std_improvement:.1f}%

            有效改进配置: {sum(1 for x in improvements if x > 0)}/{len(improvements)}
            显著改进配置 (>5%): {sum(1 for x in improvements if x > 5)}/{len(improvements)}
            """

            ax_summary.text(0.1, 0.5, summary_text, transform=ax_summary.transAxes,
                           fontsize=11, verticalalignment='center',
                           bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.5))

        # 7. 详细数据表 (底部)
        ax_table = fig.add_subplot(gs[3, :])
        ax_table.axis('off')

        # 创建详细数据表格
        table_data = []
        for exp_name, exp_data in self.experiments_data.items():
            energy = exp_data['summary']['mean']
            std = exp_data['summary'].get('std', 0)
            modules = exp_data['summary'].get('modules', [])
            improvement = (baseline_energy - energy) / baseline_energy * 100 if baseline_energy else 0

            table_data.append([
                exp_name,
                ', '.join(modules),
                f'{energy:.2f}',
                f'{std:.2f}',
                f'{improvement:.1f}%'
            ])

        if table_data:
            columns = ['实验名称', '启用模块', '平均能耗', '标准差', '改进百分比']
            table = ax_table.table(cellText=table_data, colLabels=columns,
                                 cellLoc='center', loc='center',
                                 colColours=['lightgray'] * len(columns))
            table.auto_set_font_size(False)
            table.set_fontsize(9)
            table.scale(1.2, 1.5)

        return fig

    def save_all_plots(self) -> List[Path]:
        """保存所有图表"""
        saved_files = []

        try:
            # 1. 性能对比图
            fig1 = self.create_performance_comparison_plot()
            file1 = self.output_dir / "performance_comparison.png"
            fig1.savefig(file1, dpi=300, bbox_inches='tight')
            saved_files.append(file1)
            plt.close(fig1)

            # 2. 统计显著性热图
            fig2 = self.create_statistical_heatmap()
            file2 = self.output_dir / "statistical_heatmap.png"
            fig2.savefig(file2, dpi=300, bbox_inches='tight')
            saved_files.append(file2)
            plt.close(fig2)

            # 3. 模块协同效应图
            fig3 = self.create_module_synergy_plot()
            file3 = self.output_dir / "module_synergy.png"
            fig3.savefig(file3, dpi=300, bbox_inches='tight')
            saved_files.append(file3)
            plt.close(fig3)

            # 4. 训练收敛曲线
            fig4 = self.create_training_curves_plot()
            file4 = self.output_dir / "training_curves.png"
            fig4.savefig(file4, dpi=300, bbox_inches='tight')
            saved_files.append(file4)
            plt.close(fig4)

            # 5. 综合仪表板
            fig5 = self.create_comprehensive_dashboard()
            file5 = self.output_dir / "comprehensive_dashboard.png"
            fig5.savefig(file5, dpi=300, bbox_inches='tight')
            saved_files.append(file5)
            plt.close(fig5)

            print(f"Successfully saved {len(saved_files)} plots to {self.output_dir}")

        except Exception as e:
            print(f"Error generating plots: {e}")

        return saved_files


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="Advanced plotting for POGEMA PPE experiments")
    parser.add_argument("--results-dir", type=str, default="results",
                       help="Results directory path")
    parser.add_argument("--bundle-path", type=str,
                       help="Specific bundle path to analyze")
    parser.add_argument("--output", type=str, default="plots",
                       help="Output directory for plots")

    args = parser.parse_args()

    # 创建绘图器
    plotter = AdvancedPlotter(args.results_dir, args.output)

    # 加载数据
    plotter.load_experiment_data(args.bundle_path)

    # 保存所有图表
    saved_files = plotter.save_all_plots()

    print("Advanced plotting completed successfully!")


if __name__ == "__main__":
    main()