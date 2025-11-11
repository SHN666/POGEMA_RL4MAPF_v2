#!/usr/bin/env python3
"""
实验结果收集工具

收集实验目录中的所有结果，并生成汇总的CSV文件。
支持从多个实验中提取关键指标并进行初步统计分析。
"""

from __future__ import annotations

import json
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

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

def extract_experiment_info(exp_dir: Path) -> Optional[Dict]:
    """从实验目录提取基本信息"""
    # 尝试从目录名解析实验信息
    name = exp_dir.name

    # 查找配置文件获取更多信息
    config_files = list(exp_dir.glob("**/*.json")) + list(exp_dir.glob("**/*.yaml")) + list(exp_dir.glob("**/*.yml"))

    modules = []
    description = name

    for config_file in config_files:
        try:
            if config_file.suffix == '.json':
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:  # YAML
                import yaml
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)

            # 提取模块信息
            if 'modules' in config:
                modules = config['modules']
            elif 'ppe_modules' in config:
                modules = config['ppe_modules']
            elif 'algorithm' in config:
                if isinstance(config['algorithm'], dict) and 'modules' in config['algorithm']:
                    modules = config['algorithm']['modules']
                else:
                    modules = [str(config['algorithm'])]

            # 提取描述信息
            if 'description' in config:
                description = config['description']
            elif 'name' in config:
                description = config['name']

            break  # 使用找到的第一个配置文件
        except Exception as e:
            print(f"Warning: Failed to parse config {config_file}: {e}")

    return {
        'name': name,
        'description': description,
        'modules': modules if modules else ['unknown'],
        'seed': None  # 将在后续处理中确定
    }

def process_seed_directory(seed_dir: Path, exp_info: Dict) -> Optional[Dict]:
    """处理单个seed目录"""
    # 查找指标文件
    metrics_files = [
        seed_dir / "metrics_episode.jsonl",
        seed_dir / "metrics.jsonl",
        seed_dir / "results.jsonl"
    ]

    metrics_data = None
    for file_path in metrics_files:
        if file_path.exists():
            metrics_data = load_jsonl_file(file_path)
            if metrics_data:
                break

    if not metrics_data:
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

    for episode in metrics_data:
        if 'total_energy' in episode:
            total_energies.append(episode['total_energy'])
        if 'makespan' in episode:
            makespans.append(episode['makespan'])
        if 'reward' in episode:
            rewards.append(episode['reward'])
        elif 'episode_reward' in episode:
            rewards.append(episode['episode_reward'])

    if not total_energies and not makespans:
        return None

    result = {
        'experiment_name': exp_info['name'],
        'experiment_description': exp_info['description'],
        'modules': ','.join(exp_info['modules']),
        'num_modules': len(exp_info['modules']),
        'seed': seed,
        'num_episodes': len(metrics_data)
    }

    # 计算统计量
    if total_energies:
        result.update({
            'total_energy_mean': sum(total_energies) / len(total_energies),
            'total_energy_std': pd.Series(total_energies).std(),
            'total_energy_median': sorted(total_energies)[len(total_energies)//2],
            'total_energy_min': min(total_energies),
            'total_energy_max': max(total_energies)
        })
    else:
        result.update({
            'total_energy_mean': 0,
            'total_energy_std': 0,
            'total_energy_median': 0,
            'total_energy_min': 0,
            'total_energy_max': 0
        })

    if makespans:
        result.update({
            'makespan_mean': sum(makespans) / len(makespans),
            'makespan_std': pd.Series(makespans).std(),
            'makespan_median': sorted(makespans)[len(makespans)//2],
            'makespan_min': min(makespans),
            'makespan_max': max(makespans)
        })
    else:
        result.update({
            'makespan_mean': 0,
            'makespan_std': 0,
            'makespan_median': 0,
            'makespan_min': 0,
            'makespan_max': 0
        })

    if rewards:
        result.update({
            'reward_mean': sum(rewards) / len(rewards),
            'reward_std': pd.Series(rewards).std(),
            'reward_median': sorted(rewards)[len(rewards)//2],
            'reward_min': min(rewards),
            'reward_max': max(rewards)
        })
    else:
        result.update({
            'reward_mean': 0,
            'reward_std': 0,
            'reward_median': 0,
            'reward_min': 0,
            'reward_max': 0
        })

    return result

def collect_results(results_dir: Path, output_file: Path, verbose: bool = False) -> bool:
    """收集所有实验结果"""
    results = []

    if not results_dir.exists():
        print(f"Error: Results directory {results_dir} does not exist")
        return False

    # 遍历所有实验目录
    exp_dirs = [d for d in results_dir.iterdir() if d.is_dir()]

    if not exp_dirs:
        print(f"No experiment directories found in {results_dir}")
        return False

    print(f"Found {len(exp_dirs)} experiment directories")

    for exp_dir in exp_dirs:
        if verbose:
            print(f"Processing experiment: {exp_dir.name}")

        # 获取实验信息
        exp_info = extract_experiment_info(exp_dir)
        if not exp_info:
            if verbose:
                print(f"  Could not extract experiment info, skipping...")
            continue

        # 查找seed目录
        seed_dirs = []
        for item in exp_dir.iterdir():
            if item.is_dir():
                # 检查是否是seed目录（包含数字）
                try:
                    int(item.name)
                    seed_dirs.append(item)
                except ValueError:
                    # 也可能是直接包含结果文件的目录
                    if any(item.glob("*.jsonl")):
                        seed_dirs.append(item)

        if not seed_dirs:
            # 如果没有seed目录，尝试直接在实验目录中查找结果文件
            if any(exp_dir.glob("*.jsonl")):
                seed_dirs = [exp_dir]

        if not seed_dirs:
            if verbose:
                print(f"  No seed directories or result files found, skipping...")
            continue

        # 处理每个seed目录
        for seed_dir in seed_dirs:
            result = process_seed_directory(seed_dir, exp_info)
            if result:
                results.append(result)
                if verbose:
                    print(f"  Processed seed {seed_dir.name}: energy={result['total_energy_mean']:.2f}, makespan={result['makespan_mean']:.2f}")

    if not results:
        print("No valid results found")
        return False

    # 创建DataFrame并保存
    df = pd.DataFrame(results)

    # 确保输出目录存在
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # 保存CSV
    df.to_csv(output_file, index=False)
    print(f"Saved {len(results)} results to {output_file}")

    # 打印汇总信息
    print(f"\nSummary:")
    print(f"  Experiments: {df['experiment_name'].nunique()}")
    print(f"  Total seeds: {len(df)}")
    print(f"  Avg energy: {df['total_energy_mean'].mean():.2f}")
    print(f"  Avg makespan: {df['makespan_mean'].mean():.2f}")

    return True

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Collect experiment results from results directory")
    parser.add_argument("--results-dir", type=Path, default=Path("results"),
                       help="Directory containing experiment results (default: results)")
    parser.add_argument("--output", type=Path, default=Path("analysis/experiment_summary.csv"),
                       help="Output CSV file path (default: analysis/experiment_summary.csv)")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Enable verbose output")

    args = parser.parse_args()

    success = collect_results(args.results_dir, args.output, args.verbose)

    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()