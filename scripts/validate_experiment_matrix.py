#!/usr/bin/env python3
"""
实验矩阵验证脚本
验证 experiments.yaml 配置文件的正确性并生成执行计划
"""

from __future__ import annotations

import json
import yaml
from pathlib import Path
from typing import Dict, List, Tuple
import argparse
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def load_experiment_matrix(config_path: Path) -> Dict:
    """加载实验矩阵配置"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"❌ 配置文件不存在: {config_path}")
        return {}
    except yaml.YAMLError as e:
        print(f"❌ YAML 解析错误: {e}")
        return {}

def validate_experiment_config(config: Dict) -> List[str]:
    """验证实验配置的正确性"""
    errors = []

    if 'experiments' not in config:
        errors.append("配置文件缺少 'experiments' 字段")
        return errors

    experiments = config['experiments']
    if not isinstance(experiments, list):
        errors.append("'experiments' 应该是一个列表")
        return errors

    if len(experiments) == 0:
        errors.append("实验列表为空")
        return errors

    # 验证每个实验配置
    for i, exp in enumerate(experiments):
        # 必需字段
        required_fields = ['name', 'enable', 'seeds']
        for field in required_fields:
            if field not in exp:
                errors.append(f"实验 {i+1} 缺少必需字段 '{field}'")

        # 验证名称
        if 'name' in exp:
            if not isinstance(exp['name'], str) or not exp['name']:
                errors.append(f"实验 {i+1} 名称无效")

        # 验证模块列表
        for field in ['enable', 'disable']:
            if field in exp and exp[field]:
                if not isinstance(exp[field], list):
                    errors.append(f"实验 {i+1} '{field}' 应该是列表")
                else:
                    # 验证模块名称
                    valid_modules = ['RAM', 'CAES', 'ERL', 'MMP']
                    for module in exp[field]:
                        if module not in valid_modules and module != 'ALL':
                            errors.append(f"实验 {i+1} 无效模块 '{module}'，支持模块: {valid_modules}")

        # 验证种子
        if 'seeds' in exp:
            if not isinstance(exp['seeds'], list):
                errors.append(f"实验 {i+1} 'seeds' 应该是列表")
            elif len(exp['seeds']) == 0:
                errors.append(f"实验 {i+1} 'seeds' 列表不能为空")
            else:
                # 验证种子值
                for seed in exp['seeds']:
                    if not isinstance(seed, int) or seed < 0:
                        errors.append(f"实验 {i+1} 种子值无效: {seed}")

    return errors

def analyze_experiment_matrix(config: Dict) -> Dict:
    """分析实验矩阵统计信息"""
    experiments = config['experiments']

    # 统计信息
    stats = {
        'total_experiments': len(experiments),
        'module_configs': {},
        'seed_configs': {},
        'experiments_by_category': {
            'baseline': [],
            'single_module': [],
            'double_module': [],
            'triple_module': [],
            'quad_module': []
        }
    }

    module_counts = {}
    total_seeds = 0

    for exp in experiments:
        if 'name' not in exp:
            continue

        name = exp['name']
        enable_modules = exp.get('enable', [])
        disable_modules = exp.get('disable', [])
        seeds = exp.get('seeds', [])

        # 统计模块使用
        module_count = len(enable_modules)
        module_key = f"{module_count}_modules"
        stats['module_configs'][module_key] = stats['module_configs'].get(module_key, 0) + 1

        # 统计种子配置
        seed_count = len(seeds)
        seed_key = f"{seed_count}_seeds"
        stats['seed_configs'][seed_key] = stats['seed_configs'].get(seed_key, 0) + 1
        total_seeds += seed_count

        # 分类实验
        if module_count == 0:
            stats['experiments_by_category']['baseline'].append(name)
        elif module_count == 1:
            stats['experiments_by_category']['single_module'].append(name)
        elif module_count == 2:
            stats['experiments_by_category']['double_module'].append(name)
        elif module_count == 3:
            stats['experiments_by_category']['triple_module'].append(name)
        elif module_count == 4:
            stats['experiments_by_category']['quad_module'].append(name)

    stats['total_seeds'] = total_seeds
    stats['avg_seeds_per_experiment'] = total_seeds / len(experiments) if experiments else 0

    return stats

def calculate_experiment_execution_plan(config: Dict) -> Dict:
    """计算实验执行计划"""
    experiments = config['experiments']

    plan = {
        'total_experiments': len(experiments),
        'total_runs': 0,
        'estimated_hours': 0,
        'estimated_hours_parallel_4': 0,
        'base_config': config.get('base_config', 'configs/baseline_maddpg.yaml'),
        'experiments': []
    }

    # 假设每个实验运行20分钟
    minutes_per_experiment = 20

    for exp in experiments:
        if 'name' not in exp:
            continue

        seed_count = len(exp.get('seeds', []))
        exp_info = {
            'name': exp['name'],
            'description': exp.get('description', ''),
            'enable_modules': exp.get('enable', []),
            'disable_modules': exp.get('disable', []),
            'seeds': exp.get('seeds', []),
            'seed_count': seed_count,
            'estimated_minutes': seed_count * minutes_per_experiment
        }

        plan['experiments'].append(exp_info)
        plan['total_runs'] += seed_count
        plan['estimated_hours'] += exp_info['estimated_minutes'] / 60

    # 并行执行估算
    plan['estimated_hours_parallel_4'] = plan['estimated_hours'] / 4

    return plan

def generate_execution_summary(config: Dict, plan: Dict, stats: Dict) -> str:
    """生成执行摘要"""
    lines = [
        "=== 实验矩阵验证报告 ===",
        "",
        f"✅ 配置文件: {config.get('base_config', '未知')}",
        f"📊 实验总数: {plan['total_experiments']}",
        f"🌱 总运行次数: {plan['total_runs']}",
        f"⏱️  预估时间: {plan['estimated_hours']:.1f} 小时 (单核)",
        f"⚡ 并行时间: {plan['estimated_hours_parallel_4']:.1f} 小时 (4核)",
        "",
        "=== 实验分类统计 ===",
    ]

    categories = stats['experiments_by_category']
    lines.append(f"📈 基线实验: {len(categories['baseline'])} 个")
    lines.append(f"🔧 单模块实验: {len(categories['single_module'])} 个")
    lines.append(f"🔀 双模块实验: {len(categories['double_module'])} 个")
    lines.append(f"🔗 三模块实验: {len(categories['triple_module'])} 个")
    lines.append(f"🎯 四模块实验: {len(categories['quad_module'])} 个")
    lines.append("")

    lines.append("=== 详细实验列表 ===")
    for exp_info in plan['experiments']:
        modules_str = " + ".join(exp_info['enable_modules']) if exp_info['enable_modules'] else "无模块"
        lines.append(f"📋 {exp_info['name']:25} | {modules_str:20} | {exp_info['seed_count']} 种子")
        if exp_info['description']:
            lines.append(f"    💡 {exp_info['description']}")

    lines.extend([
        "",
        "=== 建议执行步骤 ===",
        "",
        "1. 🧪 先运行基线实验验证环境",
        "   python scripts/run_experiment.py --config configs/baseline_maddpg.yaml --seed 0",
        "",
        "2. 🔄 运行单模块实验",
        "   python scripts/run_experiment_matrix.py --config configs/experiments.yaml --filter single",
        "",
        "3. ⚡ 执行完整矩阵 (建议分阶段)",
        "   python scripts/run_experiment_matrix.py --config configs/experiments.yaml",
        "",
        "4. 📊 分析结果",
        "   python scripts/analyze_experiment_results.py --results-dir results",
        "",
        "=== 注意事项 ===",
        "• 确保有足够的存储空间 (预计 10-20GB)",
        "• 建议使用 16GB+ 内存",
        "• 考虑使用 GPU 加速训练",
        "• 定期备份实验结果"
    ])

    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description="验证实验矩阵配置")
    parser.add_argument("config", help="实验配置文件路径")
    parser.add_argument("--output", "-o", help="输出报告文件路径", default=None)
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()
    config_path = Path(args.config)

    print(f"🔍 正在验证实验矩阵配置: {config_path}")

    # 加载配置
    config = load_experiment_matrix(config_path)
    if not config:
        sys.exit(1)

    # 验证配置
    errors = validate_experiment_config(config)
    if errors:
        print("❌ 配置验证失败:")
        for error in errors:
            print(f"  • {error}")
        sys.exit(1)

    print("✅ 配置验证通过")

    # 分析统计
    stats = analyze_experiment_matrix(config)
    if args.verbose:
        print("\n📊 统计信息:")
        for key, value in stats.items():
            if key != 'experiments_by_category':
                print(f"  {key}: {value}")

    # 生成执行计划
    plan = calculate_experiment_execution_plan(config)

    # 生成摘要报告
    summary = generate_execution_summary(config, plan, stats)
    print(summary)

    # 保存报告
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(summary)
        print(f"\n📄 详细报告已保存到: {output_path}")

    # 生成执行脚本
    script_path = Path("scripts/run_experiment_matrix.py")
    if not script_path.exists():
        print(f"\n🔧 提示: 您还需要创建执行脚本 {script_path}")

if __name__ == "__main__":
    main()