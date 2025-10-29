from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_ablation_dry_run_generates_manifests(tmp_path: Path) -> None:
    baseline_config = Path("configs/baseline_maddpg.yaml")
    assert baseline_config.exists()

    env = os.environ.copy()
    env.setdefault("PYTHONPATH", str(Path.cwd()))

    modules = ["RAM", "CAES", "ERL", "MMP", "ALL"]
    for module in modules:
        out_dir = tmp_path / module.lower()
        cmd = [
            sys.executable,
            "scripts/train.py",
            "--config",
            str(baseline_config),
            "--seed",
            "0",
            "--dry-run",
            "--results-dir",
            str(out_dir),
            "--enable",
            module,
        ]
        result = subprocess.run(
            cmd, check=False, capture_output=True, text=True, env=env
        )
        assert result.returncode == 0, result.stderr or result.stdout
        manifest_files = list(out_dir.rglob("manifest.json"))
        assert manifest_files, f"manifest not found for module {module}"
        payload = json.loads(manifest_files[0].read_text())
        expected = {"RAM", "CAES", "ERL", "MMP"} if module == "ALL" else {module}
        assert set(payload["enabled_modules"]) == expected
