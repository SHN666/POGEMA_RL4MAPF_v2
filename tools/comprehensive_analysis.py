"""
高级实验结果分析工具

提供对PPE模块实验的全面统计分析，包括:
- 多维度性能对比
- 统计显著性检验
- 模块协同效应分析
- 优化建议
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# 设置绘图样式
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")


@dataclass
class ExperimentSummary:
    """实验摘要数据"""
    name: str
    description: str
    modules: List[str]
    seeds: List[int]
    total_energy_mean: float
    total_energy_std: float
    total_energy_median: float
    makespan_mean: float
    makespan_std: float
    makespan_median: float
    makespan_success_rate: float
    num_samples: int
    raw_data: pd.DataFrame = field(default=None, repr=False)


@dataclass
class ComparisonResult:
    """对比结果"""
    baseline: ExperimentSummary
    improved: ExperimentSummary
    energy_improvement: float
    makespan_improvement: float
    energy_significant: bool
    makespan_significant: bool
    energy_p_value: float
    makespan_p_value: float


class ComprehensiveAnalyzer:
    """综合实验分析器"""

    def __init__(self, results_dir: Union[str, Path]):
        self.results_dir = Path(results_dir)
        self.experiments: Dict[str, ExperimentSummary] = {}
        self.comparisons: List[ComparisonResult] = []

    def load_results(self, bundle_path: Union[str, Path] = None) -> None:
        """加载实验结果

        Args:
            bundle_path: 打包结果路径，如果为None则从results_dir自动查找
        """
        if bundle_path is None:
            # 查找最新的bundle
            bundle_dirs = list(self.results_dir.glob("results/bundles/bundle_*"))
            if not bundle_dirs:
                raise FileNotFoundError(f"No bundle directories found in {self.results_dir}")
            bundle_path = max(bundle_dirs, key=lambda x: x.stat().st_mtime)

        bundle_path = Path(bundle_path)

        # 加载summary.json
        summary_file = bundle_path / "summary.json"
        if not summary_file.exists():
            raise FileNotFoundError(f"Summary file not found: {summary_file}")

        summary_data = json.loads(summary_file.read_text(encoding='utf-8'))
        summary_df = pd.DataFrame(summary_data)

        # 加载详细数据
        experiments_dir = bundle_path / "experiments"
        if not experiments_dir.exists():
            experiments_dir = bundle_path  # 尝试直接在bundle_path查找

        for exp_data in summary_data:
            exp_name = exp_data['experiment']

            # 查找实验文件
            exp_files = list(experiments_dir.glob(f"{exp_name}*/metrics_episode.jsonl"))
            if not exp_files:
                # 尝试在父目录查找
                exp_files = list(self.results_dir.rglob(f"{exp_name}/*/metrics_episode.jsonl"))

            if exp_files:
                df = pd.concat([pd.read_json(f, lines=True) for f in exp_files], ignore_index=True)
            else:
                print(f"Warning: No data files found for experiment {exp_name}")
                df = pd.DataFrame()

            self.experiments[exp_name] = ExperimentSummary(
                name=exp_data['experiment'],
                description=exp_data.get('description', ''),
                modules=exp_data.get('modules', []),
                seeds=exp_data.get('seeds', []),
                total_energy_mean=exp_data['mean'],
                total_energy_std=exp_data['std'],
                total_energy_median=exp_data['median'],
                makespan_mean=exp_data.get('makespan_mean', 0),
                makespan_std=exp_data.get('makespan_std', 0),
                makespan_median=exp_data.get('makespan_median', 0),
                makespan_success_rate=exp_data.get('makespan_success_rate', 0),
                num_samples=exp_data['count'],
                raw_data=df
            )

        print(f"Loaded {len(self.experiments)} experiments")

    def analyze_module_synergy(self) -> Dict[str, Dict]:
        """分析模块协同效应"""
        synergy_results = {}

        # 获取基线实验
        baseline = self.experiments.get('baseline_exp')
        if not baseline:
            print("Warning: No baseline experiment found")
            return synergy_results

        # 分析单个模块效果
        single_modules = {}
        for exp_name, exp_summary in self.experiments.items():
            if exp_name.endswith('_single') and len(exp_summary.modules) == 1:
                module = exp_summary.modules[0]
                single_modules[module] = exp_summary

        # 分析双模块组合效果
        for exp_name, exp_summary in self.experiments.items():
            if exp_name.endswith('_double') and len(exp_summary.modules) == 2:
                module1, module2 = exp_summary.modules

                # 计算预期效果（单个模块效果叠加）
                expected_energy = None
                expected_makespan = None

                if module1 in single_modules and module2 in single_modules:
                    # 简单相加模型（可根据需要改进）
                    m1, m2 = single_modules[module1], single_modules[module2]
                    expected_energy = baseline.total_energy_mean - (baseline.total_energy_mean - m1.total_energy_mean) - (baseline.total_energy_mean - m2.total_energy_mean)
                    expected_makespan = baseline.makespan_mean - (baseline.makespan_mean - m1.makespan_mean) - (baseline.makespan_mean - m2.makespan_mean)

                # 计算实际协同效应
                if expected_energy is not None:
                    actual_energy = exp_summary.total_energy_mean
                    synergy_energy = (expected_energy - actual_energy) / expected_energy * 100

                    synergy_results[f"{module1}+{module2}"] = {
                        'modules': [module1, module2],
                        'expected_energy': expected_energy,
                        'actual_energy': actual_energy,
                        'energy_synergy_percent': synergy_energy,
                        'is_synergistic': synergy_energy > 5  # 5%阈值
                    }

        return synergy_results

    def statistical_significance_test(self) -> List[ComparisonResult]:
        """统计显著性检验"""
        baseline = self.experiments.get('baseline_exp')
        if not baseline:
            print("Warning: No baseline experiment found")
            return []

        comparisons = []

        for exp_name, exp_summary in self.experiments.items():
            if exp_name == 'baseline_exp':
                continue

            # 确保有原始数据进行统计检验
            if (baseline.raw_data is None or exp_summary.raw_data is None or
                len(baseline.raw_data) == 0 or len(exp_summary.raw_data) == 0):
                print(f"Warning: Insufficient data for statistical comparison with {exp_name}")
                continue

            # 能量消耗对比
            baseline_energy = baseline.raw_data['total_energy'].dropna()
            exp_energy = exp_summary.raw_data['total_energy'].dropna()

            if len(baseline_energy) > 0 and len(exp_energy) > 0:
                # 使用Mann-Whitney U检验（非参数检验）
                energy_stat, energy_p = stats.mannwhitneyu(
                    baseline_energy, exp_energy, alternative='two-sided'
                )

                energy_improvement = (baseline.total_energy_mean - exp_summary.total_energy_mean) / baseline.total_energy_mean * 100

                # Makespan对比
                baseline_makespan = baseline.raw_data['makespan'].dropna()
                exp_makespan = exp_summary.raw_data['makespan'].dropna()

                makespan_stat = makespan_p = 0.0
                makespan_improvement = 0.0

                if len(baseline_makespan) > 0 and len(exp_makespan) > 0:
                    makespan_stat, makespan_p = stats.mannwhitneyu(
                        baseline_makespan, exp_makespan, alternative='two-sided'
                    )

                    makespan_improvement = (baseline.makespan_mean - exp_summary.makespan_mean) / baseline.makespan_mean * 100

                comparisons.append(ComparisonResult(
                    baseline=baseline,
                    improved=exp_summary,
                    energy_improvement=energy_improvement,
                    makespan_improvement=makespan_improvement,
                    energy_significant=energy_p < 0.05,
                    makespan_significant=makespan_p < 0.05,
                    energy_p_value=energy_p,
                    makespan_p_value=makespan_p
                ))

        self.comparisons = comparisons
        return comparisons

    def generate_rankings(self) -> Dict[str, List[Tuple[str, float]]]:
        """生成性能排名"""
        rankings = {}

        # 按总能耗排名（越低越好）
        energy_ranking = sorted(
            [(name, exp.total_energy_mean) for name, exp in self.experiments.items()],
            key=lambda x: x[1]
        )
        rankings['total_energy'] = energy_ranking

        # 按makespan排名（越低越好）
        makespan_ranking = sorted(
            [(name, exp.makespan_mean) for name, exp in self.experiments.items()],
            key=lambda x: x[1]
        )
        rankings['makespan'] = makespan_ranking

        # 按稳定性排名（标准差越低越好）
        stability_ranking = sorted(
            [(name, exp.total_energy_std) for name, exp in self.experiments.items()],
            key=lambda x: x[1]
        )
        rankings['stability'] = stability_ranking

        # 综合排名（能耗60% + makespan40%）
        baseline_energy = self.experiments.get('baseline_exp', list(self.experiments.values())[0]).total_energy_mean
        baseline_makespan = self.experiments.get('baseline_exp', list(self.experiments.values())[0]).makespan_mean

        comprehensive_scores = []
        for name, exp in self.experiments.items():
            energy_score = (baseline_energy - exp.total_energy_mean) / baseline_energy
            makespan_score = (baseline_makespan - exp.makespan_mean) / baseline_makespan
            comprehensive_score = 0.6 * energy_score + 0.4 * makespan_score
            comprehensive_scores.append((name, comprehensive_score))

        rankings['comprehensive'] = sorted(comprehensive_scores, key=lambda x: x[1], reverse=True)

        return rankings

    def generate_optimization_recommendations(self) -> List[Dict]:
        """生成优化建议"""
        recommendations = []

        # 分析最佳模块组合
        rankings = self.generate_rankings()
        best_overall = rankings['comprehensive'][0][0]
        best_energy = rankings['total_energy'][0][0]
        best_makespan = rankings['makespan'][0][0]

        recommendations.append({
            'category': '最佳配置',
            'recommendation': f'综合性能最佳配置: {best_overall}',
            'reasoning': '基于综合评分（能耗权重60%，makespan权重40%）',
            'priority': 'high'
        })

        recommendations.append({
            'category': '能耗优化',
            'recommendation': f'最低能耗配置: {best_energy}',
            'reasoning': '在所有实验配置中实现最低平均总能耗',
            'priority': 'high'
        })

        recommendations.append({
            'category': '效率优化',
            'recommendation': f'最短任务时长配置: {best_makespan}',
            'reasoning': '在所有实验配置中实现最短平均任务完成时间',
            'priority': 'medium'
        })

        # 分析模块协同效应
        synergy = self.analyze_module_synergy()
        synergistic_combinations = [k for k, v in synergy.items() if v['is_synergistic']]

        if synergistic_combinations:
            recommendations.append({
                'category': '模块协同',
                'recommendation': f'优先使用协同组合: {", ".join(synergistic_combinations)}',
                'reasoning': '这些模块组合展现出超过预期性能的协同效应',
                'priority': 'high'
            })

        # 统计显著性分析
        if self.comparisons:
            significant_improvements = [
                comp.improved.name for comp in self.comparisons
                if comp.energy_significant and comp.energy_improvement > 5
            ]

            if significant_improvements:
                recommendations.append({
                    'category': '统计显著',
                    'recommendation': f'统计显著改进配置: {", ".join(significant_improvements)}',
                    'reasoning': '这些配置在能耗上显示出统计显著的改进（p<0.05且改进>5%）',
                    'priority': 'high'
                })

        return recommendations

    def save_analysis_report(self, output_path: Union[str, Path]) -> None:
        """保存完整分析报告"""
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        # 生成报告内容
        report = {
            'analysis_timestamp': pd.Timestamp.now().isoformat(),
            'total_experiments': len(self.experiments),
            'experiments_summary': {},
            'statistical_comparisons': [],
            'module_synergy': self.analyze_module_synergy(),
            'performance_rankings': self.generate_rankings(),
            'optimization_recommendations': self.generate_optimization_recommendations()
        }

        # 实验摘要
        for name, exp in self.experiments.items():
            report['experiments_summary'][name] = {
                'name': exp.name,
                'description': exp.description,
                'modules': exp.modules,
                'seeds': exp.seeds,
                'total_energy': {
                    'mean': exp.total_energy_mean,
                    'std': exp.total_energy_std,
                    'median': exp.total_energy_median,
                    'samples': exp.num_samples
                },
                'makespan': {
                    'mean': exp.makespan_mean,
                    'std': exp.makespan_std,
                    'median': exp.makespan_median,
                    'success_rate': exp.makespan_success_rate
                }
            }

        # 统计比较结果
        for comp in self.comparisons:
            report['statistical_comparisons'].append({
                'experiment': comp.improved.name,
                'energy_improvement_percent': comp.energy_improvement,
                'makespan_improvement_percent': comp.makespan_improvement,
                'energy_significant': comp.energy_significant,
                'makespan_significant': comp.makespan_significant,
                'energy_p_value': comp.energy_p_value,
                'makespan_p_value': comp.makespan_p_value
            })

        # 保存报告
        report_file = output_path / "comprehensive_analysis_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"Comprehensive analysis report saved to: {report_file}")

        # 保存CSV格式的实验摘要
        if self.experiments:
            summary_data = []
            for name, exp in self.experiments.items():
                summary_data.append({
                    'experiment': name,
                    'description': exp.description,
                    'modules': ','.join(exp.modules),
                    'total_energy_mean': exp.total_energy_mean,
                    'total_energy_std': exp.total_energy_std,
                    'makespan_mean': exp.makespan_mean,
                    'makespan_std': exp.makespan_std,
                    'num_samples': exp.num_samples
                })

            summary_df = pd.DataFrame(summary_data)
            summary_file = output_path / "experiments_summary.csv"
            summary_df.to_csv(summary_file, index=False)
            print(f"Experiments summary CSV saved to: {summary_file}")


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="Comprehensive analysis of POGEMA PPE experiments")
    parser.add_argument("--results-dir", type=str, default="results",
                       help="Results directory path")
    parser.add_argument("--bundle-path", type=str,
                       help="Specific bundle path to analyze")
    parser.add_argument("--output", type=str, default="analysis_output",
                       help="Output directory for analysis results")

    args = parser.parse_args()

    # 创建分析器
    analyzer = ComprehensiveAnalyzer(args.results_dir)

    # 加载结果
    analyzer.load_results(args.bundle_path)

    # 执行分析
    print("Performing statistical significance tests...")
    analyzer.statistical_significance_test()

    print("Analyzing module synergy...")
    analyzer.analyze_module_synergy()

    print("Generating rankings...")
    analyzer.generate_rankings()

    print("Generating optimization recommendations...")
    analyzer.generate_optimization_recommendations()

    # 保存报告
    analyzer.save_analysis_report(args.output)

    print("Analysis completed successfully!")


if __name__ == "__main__":
    main()