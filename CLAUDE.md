# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 中文说明 (Chinese Documentation)

### 项目概述
这是一个多AGV能效优化系统，实现了MADDPG基线和四个插拔式能效模块(PPEMS)：RAM、CAES、ERL和MMP。系统模拟30-AGV仓库场景，具备能效感知路径规划和集中训练分散执行(CTDE)能力。

### 开发命令

#### 环境设置
```bash
make setup                     # 安装Python依赖和pre-commit钩子
conda activate pogema-marl     # 激活conda环境
```

#### 核心开发流程
```bash
# 验证资产并生成参考渲染图
python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --output tmp/asset_report.json
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps

# 基线训练
python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name baseline_b0 --results-dir results

# 评估
python scripts/eval.py --checkpoint results/baseline_b0/*/checkpoints/final.pt --experiment-name baseline_b0 --results-dir results/baseline_b0_eval --deterministic --episodes 5
```

#### 测试和质量控制
```bash
make test                      # 运行pytest和覆盖率测试
make lint                      # 运行pre-commit钩子 (black, isort, ruff, mypy)
make format                    # 使用black和isort格式化代码
pytest -m integration          # 运行集成测试
```

#### 重现和性能测试
```bash
make reproduce                 # 运行完整实验矩阵
python scripts/bench.py --config configs/baseline_maddpg.yaml    # 性能基准测试
```

### 架构说明

#### 核心组件

1. **环境** ([env/core.py](env/core.py))
   - CTDE兼容的多AGV仿真，集成D* Lite路径规划
   - 能效模型包含物理运动组件和空闲成本
   - 结构化指标记录遵循 [tools/metrics/schema.json](tools/metrics/schema.json)

2. **智能体** ([agents/maddpg/agent.py](agents/maddpg/agent.py))
   - MADDPG基线：集中式评论家，每个智能体独立行动者
   - 提供Q学习对比智能体
   - 可配置缓冲区大小的经验回放

3. **PPE模块** ([ppe/](ppe/))
   - **RAM**: 冲突单元的预约板和队列统计
   - **CAES**: 拥堵感知的epsilon调度
   - **ERL**: 目标与实际能耗差异的残差学习器
   - **MMP**: 平滑轨迹的微操惩罚

4. **配置系统**
   - 基础配置: [configs/baseline_maddpg.yaml](configs/baseline_maddpg.yaml)
   - 实验矩阵: [configs/experiments.yaml](configs/experiments.yaml)
   - 通过CLI标志或配置文件启用/禁用模块

#### 关键设计模式

- **能效治理**: 混合物理模型 + 残差学习 (ADR-001)
- **奖励结构**: 五组件加权奖励(距离、对齐、能耗、拥堵、障碍物)
- **模块化PPE**: 每个模块可独立启用/禁用，具有隔离指标
- **结构化日志**: 所有指标遵循JSONL模式以保证可重现性

### 地图和任务系统

地图 ([maps/](maps/)) 和任务 ([tasks/](tasks/)) 在YAML文件中定义：
- 地图指定grid_size、障碍物、区域(停车/充电)和关键点
- 任务定义配送/运输目标及装卸坐标
- 所有坐标必须引用可行走单元格(使用`validate_assets.py`验证)

### 结果和输出结构

训练运行产生：
- `results/<exp_name>/<timestamp>/metrics_episode.jsonl` - 每回合指标
- `results/<exp_name>/<timestamp>/manifest.json` - 配置哈希 + 模块状态
- `results/<exp_name>/<timestamp>/checkpoints/` - 模型检查点
- `results/<exp_name>/<timestamp>/eval/` - 评估结果(运行时)

### 重要实现说明

- 环境使用1米网格分辨率，delta_t可配置
- 能效模型包含30%空闲功率消耗以保证连续性
- D* Lite规划器提供ERL可精炼的能耗估计
- 所有CLI工具基于Typer构建，使用`--help`查看完整选项
- 集成测试确保跨模块管道稳定性

## Project Overview

This is a Multi-AGV Energy-Efficiency system implementing MADDPG baseline with four Plug-in Energy Efficiency Modules (PPEMS): RAM, CAES, ERL, and MMP. The system simulates a 30-AGV warehouse scenario with energy-aware path planning and centralized training with decentralized execution (CTDE).

## Development Commands

### Setup
```bash
make setup                     # Install Python dependencies + pre-commit hooks
conda activate pogema-marl     # Activate the conda environment
```

### Core Development Workflow
```bash
# Validate assets and generate reference renders
python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --output tmp/asset_report.json
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps

# Baseline training
python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name baseline_b0 --results-dir results

# Evaluation
python scripts/eval.py --checkpoint results/baseline_b0/*/checkpoints/final.pt --experiment-name baseline_b0 --results-dir results/baseline_b0_eval --deterministic --episodes 5
```

### Testing and Quality
```bash
make test                      # Run pytest with coverage
make lint                      # Run pre-commit hooks (black, isort, ruff, mypy)
make format                    # Format code with black and isort
pytest -m integration          # Run integration tests
```

### Reproduction and Benchmarking
```bash
make reproduce                 # Run full experiment matrix
python scripts/bench.py --config configs/baseline_maddpg.yaml    # Performance benchmark
```

## Architecture

### Core Components

1. **Environment** ([env/core.py](env/core.py))
   - CTDE-compatible Multi-AGV simulation with D* Lite pathfinding
   - Energy model with physical motion components and idle costs
   - Structured metrics logging following [tools/metrics/schema.json](tools/metrics/schema.json)

2. **Agents** ([agents/maddpg/agent.py](agents/maddpg/agent.py))
   - MADDPG baseline: centralized critic, per-agent actors
   - Q-learning comparison agent available
   - Experience replay with configurable buffer size

3. **PPE Modules** ([ppe/](ppe/))
   - **RAM**: Reservation board with queue statistics for conflict cells
   - **CAES**: Congestion-aware epsilon scheduling
   - **ERL**: Residual energy learner for target vs actual energy differences
   - **MMP**: Micro-motion penalties for smooth trajectories

4. **Configuration System**
   - Base config: [configs/baseline_maddpg.yaml](configs/baseline_maddpg.yaml)
   - Experiment matrix: [configs/experiments.yaml](configs/experiments.yaml)
   - Module enable/disable via CLI flags or config files

### Key Design Patterns

- **Energy Governance**: Hybrid physical model + residual learning (ADR-001)
- **Reward Structure**: Five-component weighted reward (distance, alignment, energy, congestion, obstacles)
- **Modular PPE**: Each module can be independently enabled/disabled with isolated metrics
- **Structured Logging**: All metrics follow JSONL schema for reproducibility

## Map and Task System

Maps ([maps/](maps/)) and tasks ([tasks/](tasks/)) are defined in YAML files:
- Maps specify grid_size, obstacles, zones (parking/charging), and key_points
- Tasks define delivery/transport objectives with load/unload coordinates
- All coordinates must reference walkable cells (validate with `validate_assets.py`)

## Results and Output Structure

Training runs produce:
- `results/<exp_name>/<timestamp>/metrics_episode.jsonl` - Per-episode metrics
- `results/<exp_name>/<timestamp>/manifest.json` - Config hash + module status
- `results/<exp_name>/<timestamp>/checkpoints/` - Model checkpoints
- `results/<exp_name>/<timestamp>/eval/` - Evaluation results (when run)

## Important Implementation Notes

- Environment uses 1m grid resolution with configurable delta_t
- Energy model includes 30% idle power consumption for continuity
- D* Lite planner provides energy estimates that ERL can refine
- All CLI tools built with Typer, use `--help` for full options
- Integration tests ensure pipeline stability across modules

## Additional Documentation

- [docs/mwe.md](docs/mwe.md) - Minimal working example with validation and dry-run
- [docs/faq.md](docs/faq.md) - Common issues and troubleshooting
- [docs/README_zh.md](docs/README_zh.md) - Chinese documentation
- [docs/adr/001-energy-governance.md](docs/adr/001-energy-governance.md) - Architecture decision on energy/reward/PPE design