# Baseline Reproduction Quickstart

This minimal working example reproduces the MADDPG(+ε) vs Q-Learning baseline on the 82×66 m warehouse map with 30 concurrent AGVs and static task set.

## 1. Environment Setup

```bash
# Option A: Conda (recommended)
conda env create -f conda/environment.yml
conda activate pogema-marl
pip install -r requirements/requirements.txt

# Option B: Docker
docker build -f docker/Dockerfile.cpu -t pogema-marl .
```

## 2. Asset Validation & Visualization

```bash
python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps/
```

Successful runs confirm asset integrity and produce PNG/SVG/GIF renders for quick inspection.

## 3. Dry-Run Sanity Check

```bash
python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --dry-run --results-dir tmp/train_dry_run
python scripts/eval.py --checkpoint tmp/train_dry_run/baseline/*/checkpoints/final.pt --results-dir tmp/eval_dry_run --deterministic
```

The dry-run verifies CLI wiring, generates placeholder artefacts, and leaves manifest + checkpoint files without executing a full training loop.

## 4. Full Baseline Execution

```bash
python scripts/train.py --config configs/baseline_maddpg.yaml --seed 0 --exp-name baseline_b0
python scripts/eval.py --checkpoint results/baseline_b0/*/checkpoints/final.pt --deterministic --episodes 10
```

Outputs:

- `results/baseline_b0/<timestamp>/metrics_episode.jsonl`
- `results/baseline_b0/<timestamp>/checkpoints/final.pt`
- Evaluation trajectories in `results/eval/<timestamp>/trajectories.jsonl`

## 5. Troubleshooting

| Symptom | Likely Cause | Remedy |
|---------|--------------|--------|
| `AssetValidationError` when training starts | Task coordinates overlap obstacles | Run `scripts/validate_assets.py` and adjust offending coordinates (see report) |
| `ModuleNotFoundError: agents` | `PYTHONPATH` not set | Run commands from repo root or export `PYTHONPATH=$(pwd)` |
| `numpy` ABI warning from PyTorch | System numpy version mismatch | Install dependencies via provided conda env or pin numpy<=1.26 |
| High wait time / zero progress | Agents trapped by initial placement | Review parking zone coordinates in `maps/base_82x66.yaml` and reposition |

For reproducibility across modules (RAM/CAES/ERL/MMP) and statistical reporting, run:

```bash
python scripts/reproduce.py --config configs/experiments.yaml --dry-run
```

See `docs/faq.md` for tuning tips and troubleshooting.
