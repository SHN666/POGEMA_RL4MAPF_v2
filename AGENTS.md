# Repository Guidelines

## Project Structure & Module Organization
Core agent policies live in `agents/`, environment mechanics in `env/`, and PPE modules in `ppe/`. CLI entry points (`train.py`, `eval.py`, `reproduce.py`, `bench.py`) sit under `scripts/`. Experiment configs are in `configs/*.yaml`, reusable assets in `maps/` and `tasks/`, and reference material in `docs/`. Tests reside in `tests/`; do not commit scratch artefacts or caches.

## Build, Test, and Development Commands
- `make setup` — upgrade pip, install `requirements/requirements.txt`, and register pre-commit hooks.
- `make test` — run `pytest` with coverage over `env`, `agents`, `ppe`, `scripts`, and `tools`.
- `make lint` / `make format` — enforce Black, isort, and Ruff before pushing.
- `python scripts/train.py --config configs/baseline_maddpg.yaml --exp-name <name>` — start a baseline or PPE-enabled run.
- `python scripts/eval.py --checkpoint <pt> --results-dir results/<name>_eval` — confirm checkpoints and capture trajectories.
- `python scripts/reproduce.py --config configs/experiments.yaml --out results/bundles` — package experiment bundles for sharing.

## Coding Style & Naming Conventions
Target Python 3.12 with 4-space indentation and explicit type hints. Run pre-commit so Black, isort, and Ruff fix imports and formatting automatically. Keep `mypy --strict` passing for `env`, `agents`, and `ppe` by adding annotations as interfaces evolve. Name configs in `snake_case.yaml`, end agent classes with `Agent`, and follow the `results/<exp_name>/<timestamp>/` layout.

## Testing Guidelines
Mirror module paths when adding tests (e.g., `tests/env/test_core.py`). Mark end-to-end or CLI validation with `@pytest.mark.integration` to keep default `pytest` runs fast. Maintain the coverage footprint enforced by `make test`, adding fixtures for new maps or tasks. When altering reward shaping or planner behaviour, assert against energy use, collisions, or queue metrics. Prefer short seeded runs (`--episodes 1`) inside tests.

## Commit & Pull Request Guidelines
Current history uses concise sentence-case subjects (`Initial commit from Specify template`); continue the one-line imperative style such as `Add RAM queue telemetry`. Group related work per commit, run `make lint` and `make test` beforehand, and avoid committing generated bundles. PRs should explain motivation, call out changed configs or assets, and link any issues. Include impact evidence (metrics snippets or config diffs) when behaviour shifts and request review from an agent or environment maintainer.

## Experiment Artefacts & Agent Notes
Persist long runs in `results/` and prune temporary diagnostics before opening a PR. Place new agent families in `agents/<name>/` with an exported factory used by `scripts/train.py`. Document noteworthy flags or workflows in `docs/` or extend the README tables so collaborators can reproduce runs quickly.
