from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_baseline_pipeline_dry_run(tmp_path: Path) -> None:
    baseline_config = Path("configs/baseline_maddpg.yaml")
    assert (
        baseline_config.exists()
    ), "baseline configuration must exist before running pipeline"

    env = os.environ.copy()
    env.setdefault("PYTHONPATH", str(Path.cwd()))
    train_cmd = [
        sys.executable,
        "scripts/train.py",
        "--config",
        str(baseline_config),
        "--seed",
        "0",
        "--dry-run",
        "--results-dir",
        str(tmp_path / "train"),
    ]
    train_result = subprocess.run(
        train_cmd, check=False, capture_output=True, text=True, env=env
    )
    assert (
        train_result.returncode == 0
    ), f"train CLI failed: {train_result.stderr or train_result.stdout}"

    checkpoints = list((tmp_path / "train").rglob("final.pt"))
    assert checkpoints, "train dry run should create placeholder checkpoint"
    checkpoint = checkpoints[0]

    eval_cmd = [
        sys.executable,
        "scripts/eval.py",
        "--checkpoint",
        str(checkpoint),
        "--episodes",
        "1",
        "--deterministic",
        "--results-dir",
        str(tmp_path / "eval"),
    ]
    eval_result = subprocess.run(
        eval_cmd, check=False, capture_output=True, text=True, env=env
    )
    assert (
        eval_result.returncode == 0
    ), f"eval CLI failed: {eval_result.stderr or eval_result.stdout}"
