from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_reproduce_pipeline_dry_run(tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    bundle_dir = tmp_path / "bundle"
    config_path = tmp_path / "experiments.yaml"
    config_path.write_text(
        """
base_config: configs/baseline_maddpg.yaml
experiments:
  - name: test_baseline
    enable: []
    disable: []
    seeds: [0]
  - name: test_ram
    enable: [RAM]
    disable: []
    seeds: [0]
""",
        encoding="utf-8",
    )
    cmd = [
        sys.executable,
        "scripts/reproduce.py",
        "--config",
        str(config_path),
        "--results-dir",
        str(results_dir),
        "--out",
        str(bundle_dir),
        "--dry-run",
    ]
    env = os.environ.copy()
    env.setdefault("PYTHONPATH", str(Path.cwd()))
    result = subprocess.run(
        cmd, capture_output=True, text=True, env=env, cwd=Path.cwd()
    )
    assert result.returncode == 0, result.stderr or result.stdout
    manifest = bundle_dir / "bundle_manifest.json"
    assert manifest.exists(), "Bundle manifest should be created"
    data = json.loads(manifest.read_text())
    assert len(data) == 2, "Two experiment runs expected"
