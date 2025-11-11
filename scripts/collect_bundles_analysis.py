#!/usr/bin/env python3
"""
Bundles数据专用分析工具

专门用于分析results/bundles/目录下的实验数据，
生成统计汇总和CSV报告。
"""

import json
import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional
import statistics

def load_jsonl_file(file_path: Path) -> List[Dict]:
    """加载JSONL格式的指标文件"""
    if not file_path.exists():
        return []

    data = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    data.append(json.loads(line))
    except Exception as e:
        print(f"Warning: Failed to load {file_path}: {e}")

    return data

def extract_experiment_config(bundle_manifest: Path, experiment_name: str) -> Dict:
    """从实验名称推断配置信息"""
    # 解析实验名称获取模块信息
    modules = []
    description = experiment_name

    if "baseline" in experiment_name:
        modules = ["baseline"]
        description = "Baseline experiment (no PPE modules)"
    elif "all_modules_complete" in experiment_name:
        modules = ["ram", "caes", "erl", "mmp"]
        description = "All PPE modules combined"
    elif "single" in experiment_name:
        if "ram_single" in experiment_name:
            modules = ["ram"]
            description = "RAM module only"
        elif "caes_single" in experiment_name:
            modules = ["caes"]
            description = "CAES module only"
        elif "erl_single" in experiment_name:
            modules = ["erl"]
            description = "ERL module only"
        elif "mmp_single" in experiment_name:
            modules = ["mmp"]
            description = "MMP module only"
    elif "combo" in experiment_name:
        if "ram_caes" in experiment_name:
            modules = ["ram", "caes"]
            description = "RAM + CAES modules"
        elif "ram_erl" in experiment_name:
            modules = ["ram", "erl"]
            description = "RAM + ERL modules"
        elif "ram_mmp" in experiment_name:
            modules = ["ram", "mmp"]
            description = "RAM + MMP modules"
        elif "caes_erl" in experiment_name:
            modules = ["caes", "erl"]
            description = "CAES + ERL modules"
        elif "caes_mmp" in experiment_name:
            modules = ["caes", "mmp"]
            description = "CAES + MMP modules"
        elif "erl_mmp" in experiment_name:
            modules = ["erl", "mmp"]
            description = "ERL + MMP modules"
    elif "triple" in experiment_name:
        if "ram_caes_erl" in experiment_name:
            modules = ["ram", "caes", "erl"]
            description = "RAM + CAES + ERL modules"
        elif "ram_caes_mmp" in experiment_name:
            modules = ["ram", "caes", "mmp"]
            description = "RAM + CAES + MMP modules"
        elif "ram_erl_mmp" in experiment_name:
            modules = ["ram", "erl", "mmp"]
            description = "RAM + ERL + MMP modules"
        elif "caes_erl_mmp" in experiment_name:
            modules = ["caes", "erl", "mmp"]
            description = "CAES + ERL + MMP modules"

    return {
        'name': experiment_name,
        'description': description,
        'modules': modules,
        'num_modules': len(modules)
    }

def process_seed_directory(seed_dir: Path, exp_config: Dict) -> Optional[Dict]:
    """处理单个seed目录"""
    # 查找指标文件
    metrics_files = [
        seed_dir / "metrics_episode.jsonl",
        seed_dir / "eval_metrics_episode.jsonl"
    ]

    metrics_data = None
    eval_data = None
    for file_path in metrics_files:
        if file_path.exists():
            data = load_jsonl_file(file_path)
            if "eval" in file_path.name:
                eval_data = data
            else:
                metrics_data = data

    # 优先使用评估数据，如果没有则使用训练数据
    data_to_use = eval_data if eval_data else metrics_data
    if not data_to_use:
        return None

    # 提取seed编号
    try:
        seed = int(seed_dir.name)
    except ValueError:
        seed = 0

    # 计算关键指标
    total_energies = []
    makespans = []
    rewards = []
    extra_energies = []
    idle_energies = []
    moving_energies = []

    for episode in data_to_use:
        if 'total_energy' in episode:
            total_energies.append(episode['total_energy'])
        if 'makespan' in episode:
            makespans.append(episode['makespan'])
        if 'reward' in episode:
            rewards.append(episode['reward'])
        elif 'episode_reward' in episode:
            rewards.append(episode['episode_reward'])
        if 'extra_energy' in episode:
            extra_energies.append(episode['extra_energy'])
        if 'idle_energy' in episode:
            idle_energies.append(episode['idle_energy'])
        if 'moving_energy' in episode:
            moving_energies.append(episode['moving_energy'])

    if not total_energies and not makespans:
        return None

    result = {
        'experiment_name': exp_config['name'],
        'experiment_description': exp_config['description'],
        'modules': ','.join(exp_config['modules']),
        'num_modules': exp_config['num_modules'],
        'seed': seed,
        'num_episodes': len(data_to_use),
        'data_type': 'evaluation' if eval_data else 'training'
    }

    # 计算统计量
    def safe_stats(values):
        if not values:
            return {'mean': 0, 'std': 0, 'median': 0, 'min': 0, 'max': 0}
        return {
            'mean': statistics.mean(values),
            'std': statistics.stdev(values) if len(values) > 1 else 0,
            'median': statistics.median(values),
            'min': min(values),
            'max': max(values)
        }

    # 总能量统计
    energy_stats = safe_stats(total_energies)
    result.update({
        'total_energy_mean': energy_stats['mean'],
        'total_energy_std': energy_stats['std'],
        'total_energy_median': energy_stats['median'],
        'total_energy_min': energy_stats['min'],
        'total_energy_max': energy_stats['max']
    })

    # Makespan统计
    makespan_stats = safe_stats(makespans)
    result.update({
        'makespan_mean': makespan_stats['mean'],
        'makespan_std': makespan_stats['std'],
        'makespan_median': makespan_stats['median'],
        'makespan_min': makespan_stats['min'],
        'makespan_max': makespan_stats['max']
    })

    # 奖励统计
    reward_stats = safe_stats(rewards)
    result.update({
        'reward_mean': reward_stats['mean'],
        'reward_std': reward_stats['std'],
        'reward_median': reward_stats['median'],
        'reward_min': reward_stats['min'],
        'reward_max': reward_stats['max']
    })

    # 能量分解统计（如果可用）
    extra_stats = safe_stats(extra_energies)
    result.update({
        'extra_energy_mean': extra_stats['mean'],
        'extra_energy_std': extra_stats['std'],
        'extra_energy_median': extra_stats['median']
    })

    idle_stats = safe_stats(idle_energies)
    result.update({
        'idle_energy_mean': idle_stats['mean'],
        'idle_energy_std': idle_stats['std'],
        'idle_energy_median': idle_stats['median']
    })

    moving_stats = safe_stats(moving_energies)
    result.update({
        'moving_energy_mean': moving_stats['mean'],
        'moving_energy_std': moving_stats['std'],
        'moving_energy_median': moving_stats['median']
    })

    return result

def analyze_bundles_data(bundles_dir: Path, output_file: Path, verbose: bool = False) -> bool:
    """分析bundles数据"""
    results = []

    # 检查bundles目录结构
    if not bundles_dir.exists():
        print(f"Error: Bundles directory {bundles_dir} does not exist")
        return False

    # 读取bundle manifest
    bundle_manifest = bundles_dir / "bundle_manifest.json"
    if not bundle_manifest.exists():
        print(f"Error: bundle_manifest.json not found in {bundles_dir}")
        return False

    try:
        with open(bundle_manifest, 'r', encoding='utf-8') as f:
            manifest_data = json.load(f)
    except Exception as e:
        print(f"Error: Failed to load bundle manifest: {e}")
        return False

    print(f"Found {len(manifest_data)} bundles in manifest")

    # 按实验分组
    experiments_by_name = {}
    for bundle in manifest_data:
        exp_name = bundle['experiment']
        if exp_name not in experiments_by_name:
            experiments_by_name[exp_name] = []
        experiments_by_name[exp_name].append(bundle)

    print(f"Found {len(experiments_by_name)} experiments")

    # 处理每个实验
    for exp_name, bundles in experiments_by_name.items():
        if verbose:
            print(f"\nProcessing experiment: {exp_name}")
            print(f"  Found {len(bundles)} seeds")

        # 获取实验配置
        exp_config = extract_experiment_config(bundle_manifest, exp_name)

        # 处理每个seed
        for bundle in bundles:
            seed = bundle['seed']
            bundle_path = Path(bundle['bundle_path'])

            if not bundle_path.exists():
                if verbose:
                    print(f"  Warning: Bundle path does not exist: {bundle_path}")
                continue

            # 处理seed目录
            result = process_seed_directory(bundle_path, exp_config)
            if result:
                results.append(result)
                if verbose:
                    print(f"  Seed {seed}: energy={result['total_energy_mean']:.2f}, makespan={result['makespan_mean']:.2f}")
            else:
                if verbose:
                    print(f"  Warning: Failed to process seed {seed}")

    if not results:
        print("No valid results found")
        return False

    # 保存CSV
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # 定义CSV列顺序
    fieldnames = [
        'experiment_name', 'experiment_description', 'modules', 'num_modules',
        'seed', 'num_episodes', 'data_type',
        'total_energy_mean', 'total_energy_std', 'total_energy_median', 'total_energy_min', 'total_energy_max',
        'makespan_mean', 'makespan_std', 'makespan_median', 'makespan_min', 'makespan_max',
        'reward_mean', 'reward_std', 'reward_median', 'reward_min', 'reward_max',
        'extra_energy_mean', 'extra_energy_std', 'extra_energy_median',
        'idle_energy_mean', 'idle_energy_std', 'idle_energy_median',
        'moving_energy_mean', 'moving_energy_std', 'moving_energy_median'
    ]

    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSaved {len(results)} results to {output_file}")

    # 生成汇总统计
    print(f"\nExperiment Summary:")
    print("-" * 80)

    # 按实验分组统计
    exp_stats = {}
    for result in results:
        exp_name = result['experiment_name']
        if exp_name not in exp_stats:
            exp_stats[exp_name] = []
        exp_stats[exp_name].append(result)

    # 按模块数量分组
    by_module_count = {1: [], 2: [], 3: [], 4: []}
    for exp_name, exp_results in exp_stats.items():
        num_modules = exp_results[0]['num_modules']
        avg_energy = sum(r['total_energy_mean'] for r in exp_results) / len(exp_results)
        avg_makespan = sum(r['makespan_mean'] for r in exp_results) / len(exp_results)
        by_module_count[num_modules].append({
            'experiment': exp_name,
            'avg_energy': avg_energy,
            'avg_makespan': avg_makespan,
            'description': exp_results[0]['experiment_description']
        })

    print(f"Total experiments: {len(exp_stats)}")
    print(f"Total data points: {len(results)}")

    for num_modules, experiments in sorted(by_module_count.items()):
        if experiments:
            print(f"\n{num_modules} module(s) ({len(experiments)} experiments):")
            for exp in experiments:
                modules = exp['experiment'].replace('_', ' ').title()
                print(f"  {exp['description']}: Energy={exp['avg_energy']:.2f}, Makespan={exp['avg_makespan']:.2f}")

    # 找出最佳性能
    best_energy = min(exp_stats.items(),
                     key=lambda x: sum(r['total_energy_mean'] for r in x[1]) / len(x[1]))
    best_makespan = min(exp_stats.items(),
                       key=lambda x: sum(r['makespan_mean'] for r in x[1]) / len(x[1]))

    print(f"\nBest energy efficiency: {best_energy[0]} (avg: {sum(r['total_energy_mean'] for r in best_energy[1])/len(best_energy[1]):.2f})")
    print(f"Best makespan: {best_makespan[0]} (avg: {sum(r['makespan_mean'] for r in best_makespan[1])/len(best_makespan[1]):.2f})")

    return True

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Analyze bundles data from results/bundles/")
    parser.add_argument("--bundles-dir", type=Path, default=Path("results/bundles"),
                       help="Bundles directory path (default: results/bundles)")
    parser.add_argument("--output", type=Path, default=Path("analysis/bundles_analysis.csv"),
                       help="Output CSV file path (default: analysis/bundles_analysis.csv)")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Enable verbose output")

    args = parser.parse_args()

    success = analyze_bundles_data(args.bundles_dir, args.output, args.verbose)

    if not success:
        sys.exit(1)

if __name__ == "__main__":
    import argparse
    main()