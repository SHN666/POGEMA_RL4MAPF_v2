# Multi-AGV Energy-Efficiency Baseline + PPEMS

This repository delivers a reproducible training and evaluation stack for a 30-AGV warehouse scenario. It includes the MADDPG(+ε) baseline and four plug-in PPEMS modules (RAM, CAES, ERL, MMP), as well as tooling for analytics, plotting, benchmarking, and reproduction.

---

## System Overview

| Component | Location | Responsibility |
|-----------|----------|----------------|
| Environment | `env/core.py`, `env/entities.py`, `env/planners/dstar_lite.py` | CTDE-compatible Multi-AGV simulation with D* Lite energy estimates and structured metrics |
| Agents | `agents/maddpg/agent.py`, `agents/q_learning/agent.py` | Continuous MADDPG baseline (central critic, per-agent actors) and tabular Q-Learning comparison |
| PPE Modules | `ppe/ram`, `ppe/caes`, `ppe/erl`, `ppe/mmp`, `ppe/context.py` | Reservation board & queue stats, congestion-based ε scheduling, residual energy learner, micro-motion penalties |
| Tooling | `scripts/train.py`, `scripts/eval.py`, `scripts/reproduce.py`, `scripts/plot.py`, `scripts/bench.py` | CLI entry points for training, evaluation, reproduction, analytics, and benchmarking |
| Experiments | `configs/baseline_maddpg.yaml`, `configs/experiments.yaml` | Baseline hyperparameters and module enable/disable matrix |
| Docs | `docs/README.md` | Complete documentation center with guides for users, researchers, and developers |

Key runtime artefacts are written under `results/<exp_name>/<timestamp>/`, each containing a manifest (config hash + modules), metrics JSONL, and checkpoints.

---

## 📚 完整文档

**🎯 文档中心**: [docs/README.md](docs/README.md) - 包含所有项目文档的导航中心

### 📖 核心文档
- [🔧 技术实现说明](docs/POGEMA实现说明.md) - POGEMA架构和定制化设计
- [🛠️ 完整工作流程](docs/COMPLETE_WORKFLOW_GUIDE.md) - GPU训练和实验矩阵
- [📊 分析工具指南](docs/ANALYSIS_TOOLS_GUIDE.md) - 数据分析工具使用
- [🖥️ 服务器部署](docs/DEPLOYMENT_SUMMARY.md) - 项目优化和部署

### 🎯 按角色导航
- **🔰 新用户**: 从本文档的Quick Start开始
- **🧪 研究人员**: 查看 [项目目标](target.md) 和 [技术实现说明](docs/POGEMA实现说明.md)
- **👨‍💻 开发者**: 遵循 [开发指南](docs/DEVELOPMENT_GUIDE.md)
- **🚀 运维部署**: 使用 [服务器部署指南](docs/DEPLOYMENT_SUMMARY.md)

---

## 🚀 Quick Start

```bash
make setup                     # install Python deps + pre-commit
conda activate pogema-marl

# Validate base assets and generate reference renders
python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --output tmp/asset_report.json
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps

# Baseline training (MADDPG + ε-greedy)
python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name baseline_b0 --results-dir results

# Deterministic evaluation
python scripts/eval.py --checkpoint results/baseline_b0/*/checkpoints/final.pt --experiment-name baseline_b0 --results-dir results/baseline_b0_eval --deterministic --episodes 5
```

---

## Entry Points

| Command | Purpose | Notable Flags |
|---------|---------|---------------|
| `scripts/train.py` | Train baseline or PPE variants | `--enable`, `--disable`, `--dry-run`, `--exp-name`, `--results-dir` |
| `scripts/eval.py` | Deterministic evaluation, optional animation | `--experiment-name`, `--results-dir`, `--episodes`, `--deterministic` |
| `scripts/reproduce.py` | Run experiment matrix + bundling | `--config`, `--results-dir`, `--out`, `--dry-run` |
| `scripts/plot.py` | Produce reward/energy plots from JSONL metrics | `--results`, `--out` |
| `scripts/bench.py` | Benchmark environment step latency/throughput | `--config`, `--steps` |

All CLIs are built with Typer; use `--help` for full option lists.

---

## Map & Task Authoring

Maps and tasks live in YAML files under `maps/` and `tasks/`.

### Map Schema (`maps/base_82x66.yaml`)

```yaml
name: base_82x66
grid_size: [82, 66]
resolution: 1.0
obstacles:
  - [12, 6]      # list of blocked cells
zones:
  parking:
    - [5, 5]
    - [6, 5]
  charging:
    - [78, 58]
key_points:
  A24: [4, 24]
```

- `grid_size`: width × height (1 m per cell).
- `obstacles`: any number of blocked coordinates.
- `zones`: named regions (parking, charging, etc.) used for spawn logic.
- `key_points`: optional reference coordinates for scripting/tools.

### Task Schema (`tasks/base_30.yaml`)

```yaml
tasks:
  - id: 1
    type: deliver | transport | relocate
    load: [x_load, y_load]
    unload: [x_unload, y_unload]
    priority: normal | rush      # optional
```

Tasks must reference walkable cells. Use `scripts/validate_assets.py` to catch invalid coordinates (e.g., overlap with obstacles or out-of-bounds).

### Creating a New Map/Task Set

1. Copy an existing file as template (e.g., `maps/base_82x66.yaml`).
2. Edit zones/obstacles/points as needed (ensure connectivity).
3. Update tasks referencing new coordinates.
4. Run validation + render:

   ```bash
   python scripts/validate_assets.py --map maps/new_map.yaml --tasks tasks/new_tasks.yaml --output tmp/report.json
   python scripts/plot_map.py --map maps/new_map.yaml --tasks tasks/new_tasks.yaml --out renders/maps
   ```

5. Reference the new map/task in your config (`configs/baseline_maddpg.yaml`).

---

## Workflow Summary

1. **Setup & Assets**  
   `make setup` → `validate_assets.py` → `plot_map.py`

2. **Baseline Run**  
   `scripts/train.py` (`--exp-name baseline_b0`) → `scripts/eval.py`

3. **Ablation / PPE Modules**  
   Use `--enable RAM|CAES|ERL|MMP|ALL` or configure `configs/experiments.yaml`. Example single-run:

   ```bash
   python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name ram_only --enable RAM
   ```

4. **Reproduction Bundle**  
   ```bash
   python scripts/reproduce.py --config configs/experiments.yaml --results-dir results --out results/bundles
   ```

   Produces `bundle_manifest.json`, `summary.json` (energy stats + Mann-Whitney U), and a ZIP archive.

5. **Benchmark & QA**  
   - `python scripts/bench.py` for step-time/throughput.  
   - `pytest -m integration` ensures pipeline stability.  
   - `docs/release_checklist.md` enumerates mandatory gates.

---

## Generating Animations

While `scripts/eval.py` focuses on metrics, you can generate map animations via:

```bash
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps --basename demo
```

For trajectory-based animations, extend the evaluation CLI (or post-process `trajectories.jsonl`) to drive your preferred renderer.

---

## Logging & Outputs

Each training run emits:

- `metrics_episode.jsonl` — per-episode metrics (energy, reward, collisions, RAM stats, congestion index, ERL residuals, etc.).
- `manifest.json` — config hash + enabled/disabled modules.
- `checkpoints/` — actor/critic checkpoints (final + intermediates if desired).
- `eval/` subfolder (when evaluation executed) — evaluation metrics and trajectories.

All metrics conform to `tools/metrics/schema.json`.

---

## Testing & Quality Gates

- Unit/property tests: `make test`
- Integration tests (train/eval/reproduce pipelines): `pytest -m integration`
- Style/type: `make lint`
- Performance guard: `python scripts/bench.py`
- Full checklist: `docs/release_checklist.md`

---

## Further Reading

- `docs/mwe.md` — minimal working example covering validation, dry-run, full run, and evaluation.
- `docs/faq.md` — common issues (energy divergence, RAM deadlock, performance tuning).
- `docs/adr/001-energy-governance.md` — rationale behind reward/energy/PPE design.
- `docs/release_checklist.md` — pre-release verifications.

中文版说明请参见 [`docs/README_zh.md`](docs/README_zh.md)。
