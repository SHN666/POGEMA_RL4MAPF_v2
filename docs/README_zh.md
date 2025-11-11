# 多 AGV 能耗基线 + PPEMS 使用说明

本文档介绍项目原理、主要入口、地图设计方法、动画生成与完整复现流程。

---

## 1. 核心理念：从 POGEMA 到 AGV 能效仿真

为了更好地理解本项目的设计，新人需要先了解 POGEMA 的基本原理以及我们为什么要在其基础上进行深度定制。

### 1.1. POGEMA 基础知识原理

POGEMA (Partially Observable Grid Environment for Multiple Agents) 是一个为**多智能体路径规划 (MAPF)** 问题设计的、开源的、标准化的仿真环境。其核心特点如下：

*   **目标驱动：** 每个智能体的目标是在一个基于网格的地图上，从起点移动到终点。
*   **部分可观：** 每个智能体只能观测到自己周围的一小块区域。
*   **冲突避免：** 核心挑战是在移动过程中避免与其他智能体或障碍物发生碰撞。
*   **离散时空：** POGEMA 的世界是离散的，动作通常是“上、下、左、右、停留”，智能体从一个格子瞬移到另一个格子。

它是一个优秀的算法测试平台，尤其适合验证各种在离散空间中解决路径规划和冲突避免问题的算法。

### 1.2. 本项目的实现细节与定制化

官方 POGEMA 库无法满足本项目对**能源效率**和**真实物理模拟**的研究需求，因此我们没有直接使用它，而是在 `env/` 目录下构建了一个遵循其设计思想但深度定制化的新环境。主要区别和实现细节如下：

*   **从离散到连续：** 这是最核心的改变。为了精确模拟能耗，我们的环境放弃了离散网格移动，转而采用**连续的状态与动作空间**。智能体拥有连续的位置、朝向和速度；其动作也是连续的线速度和角速度指令。这使得环境更接近真实世界的 AGV 物理模型。
*   **以能耗为中心：** 本项目的奖励机制和状态评估都与“能源”紧密相关。环境内置了精细的**能耗模型**，它会根据 AGV 的行驶速度、转弯、启停等状态实时计算能量消耗。这是我们评估算法性能的核心指标，也是官方 POGEMA 所不具备的。
*   **为 AGV 定制：** 整个环境是为 AGV 场景量身打造的，包含了任务分配、D* Lite 路径规划、以及与本项目独有的 PPE 模块（如 RAM 预约、ERL 残差学习）的无缝集成。

**一言蔽之：** 本项目借鉴了 POGEMA “多智能体在地图上协同完成任务”的核心思想，但为了研究能效这一特定问题，我们构建了一个更贴近物理现实的、以连续时空和能耗为中心的全新仿真环境。

---

## 2. 系统原理概览

| 模块 | 位置 | 作用 |
|------|------|------|
| 环境 (`env/`) | `env/core.py`, `env/entities.py`, `env/planners/dstar_lite.py` | 提供 30 台 AGV 同步仿真，支持 CTDE 训练；D* Lite 估计能耗目标，输出结构化指标 |
| 算法 (`agents/`) | `agents/maddpg/agent.py`, `agents/q_learning/agent.py` | MADDPG 连续控制基线（集中 critic + 多 actor）与 Q-Learning 离散对照 |
| PPE 模块 (`ppe/`) | `ppe/ram`, `ppe/caes`, `ppe/erl`, `ppe/mmp`, `ppe/context.py` | RAM 预约、CAES 拥堵自适应 ε、ERL 能耗残差、MMP 微操惩罚 |
| 工具脚本 (`scripts/`) | `train.py`, `eval.py`, `reproduce.py`, `plot.py`, `bench.py` | 训练、评测、批量复现、指标绘制、性能测试 |
| 配置 (`configs/`) | `baseline_maddpg.yaml`, `experiments.yaml` | Baseline 超参及模块开关矩阵 |

运行时每个实验都会产出 `results/<exp_name>/<timestamp>/` 目录，包含 `metrics_episode.jsonl`（指标）、`manifest.json`（模块/配置哈希）、`checkpoints/`（模型）。

### 能耗与奖励机制

- **能耗模型**：线速度 + 角速度的线性组合，空闲能耗为行驶功率的 30%。
- **ERL 模块**：对 D* Lite 预测能耗做残差学习，自动修正目标能耗。
- **奖励结构**：距离推进、能耗差、拥堵缓解、障碍惩罚、微操惩罚及碰撞处理的加权组合。
- **日志指标**：`ram_reserve_rate`、`ram_queue_avg`、`congestion_index`、`residual_error` 等，便于统计分析与调优。

## 3. 主要入口命令

| 命令 | 功能 | 关键参数 |
|------|------|---------|
| `python scripts/train.py` | 训练基线或 PPE 组合 | `--config`, `--seed`, `--exp-name`, `--enable`, `--disable`, `--dry-run`, `--results-dir` |
| `python scripts/eval.py` | 确定性评测，导出轨迹 | `--checkpoint`, `--experiment-name`, `--episodes`, `--results-dir` |
| `python scripts/reproduce.py` | 读取实验矩阵，一键跑完并打包 | `--config`, `--results-dir`, `--out`, `--dry-run` |
| `python scripts/plot.py` | 根据 JSONL 指标绘制能耗/奖励图 | `--results`, `--out` |
| `python scripts/bench.py` | 输出步长耗时和吞吐，守住性能 SLA | `--config`, `--steps` |

所有 CLI 都基于 Typer，可通过 `--help` 查看详细参数说明。

## 4. 完整运行流程

1. **依赖安装**

   ```bash
   make setup
   conda activate rl
   ```

2. **校验地图 / 任务并生成示意图**

   ```bash
   python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --output tmp/asset_report.json
   python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps
   ```

3. **基线训练与评测**

   ```bash
   python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name baseline_b0
   python scripts/eval.py --checkpoint results/baseline_b0/*/checkpoints/final.pt --experiment-name baseline_b0 --results-dir results/baseline_b0_eval --deterministic
   ```

4. **PPE 模块切换**

   ```bash
   python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name ram_only --enable RAM
   python scripts.train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name all_modules --enable ALL
   ```

5. **一键复现 / 打包**

   ```bash
   python scripts/reproduce.py --config configs/experiments.yaml --results-dir results --out results/bundles --dry-run
   ```

   该命令按矩阵运行实验、生成 `bundle_manifest.json`、`summary.json` 和 ZIP 归档，可去掉 `--dry-run` 执行完整训练。

6. **性能基准**

   ```bash
   python scripts/bench.py --config configs/baseline_maddpg.yaml --steps 256
   ```

   核对平均步长耗时 < 10 ms、吞吐 ≥ 2000 env-steps/min。

## 5. 地图设计与新增地图

### 地图 (`maps/*.yaml`)

```yaml
name: my_map
grid_size: [82, 66]
resolution: 1.0
obstacles:
  - [12, 10]
  - [13, 10]
zones:
  parking:
    - [5, 5]
  charging:
    - [78, 58]
key_points:
  A01: [4, 24]
```

- `obstacles`：障碍单元；
- `zones`：功能区，影响初始化和调度策略；
- `key_points`：可选锚点，便于脚本或可视化。

### 任务 (`tasks/*.yaml`)

```yaml
tasks:
  - id: 1
    type: deliver
    load: [4, 8]
    unload: [70, 8]
    priority: rush
```

确保 `load` / `unload` 在可达网格，使用 `scripts/validate_assets.py` 检查。

### 添加步骤

1. 克隆现有 YAML 为模板，修改障碍、功能区；
2. 新建任务文件，匹配地图坐标；
3. 运行校验与绘图脚本，观察报告与图像；
4. 更新配置 `configs/baseline_maddpg.yaml` 中的 `env.map_path`、`env.task_path`；
5. 重新训练/评测，确认输出指标。

## 6. 生成动画与载入地图

- **静态渲染**：`plot_map.py` 会导出 PNG/SVG/GIF（单帧，可作为热力图或示意图）。
- **轨迹动画**：当前 CLI 以指标 JSONL 为主，可结合 `trajectories.jsonl` 自行制作动画。
- **切换地图**：修改配置文件中的地图/任务路径后，重新运行训练脚本即可自动载入。

## 7. 结果文件结构

- `metrics_episode.jsonl`：能耗、奖励、`ram_reserve_rate`、`ram_queue_avg`、`congestion_index`、`residual_error` 等；
- `manifest.json`：记录启用模块与配置哈希；
- `checkpoints/`：保存 MADDPG 模型；
- `eval/`：评测指标与轨迹（若执行 `scripts/eval.py`）。

所有指标遵循 `tools/metrics/schema.json`，方便 pandas/pyarrow 导入分析。

## 8. 测试与质量门禁

```bash
make lint
make test
pytest -m integration
python scripts/bench.py
```

发布前请对照 `docs/release_checklist.md` 全量执行。

## 9. 常见问题

- **奖励/能耗发散**：降低 `configs/baseline_maddpg.yaml` 的学习率、`tau` 或调小 MMP 惩罚。
- **RAM 队列过长或死锁**：缩短 `ppe.ram.timeout_steps`，或减少 `monitored_cells`；检查日志中 `ram_success`/`ram_queue_avg`。
- **CAES ε 过高**：调低 `ppe.caes.kappa`、`epsilon_max`。
- **ERL 不收敛**：调整 `ppe.erl.lr`、`update_interval`，关注 `residual_error` 变化。
- **性能退化**：运行 `scripts/bench.py`，与基线结果比较是否满足 SLA。

更多细节可参考：

- `docs/mwe.md` — 最小工作示例：从校验、干跑到完整训练。
- `docs/faq.md` — 调参与排错建议、复现流程说明。
- `docs/adr/001-energy-governance.md` — 能耗、奖励及 PPE 模块的设计决策。