from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from scripts.train import app

runner = CliRunner()


def test_train_cli_accepts_module_flags(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "--config",
            "configs/baseline_maddpg.yaml",
            "--seed",
            "0",
            "--dry-run",
            "--results-dir",
            str(tmp_path),
            "--enable",
            "RAM",
            "--enable",
            "CAES",
            "--disable",
            "ERL",
        ],
    )
    assert result.exit_code == 0, result.stdout or result.stderr
    manifest_files = list(tmp_path.rglob("manifest.json"))
    assert manifest_files, "dry-run should generate manifest.json"
    payload = json.loads(manifest_files[0].read_text())
    assert sorted(payload["enabled_modules"]) == ["CAES", "RAM"]
    assert sorted(payload["disabled_modules"]) == ["ERL"]
