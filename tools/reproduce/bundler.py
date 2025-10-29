from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunArtifact:
    experiment: str
    seed: int
    run_dir: Path
    metrics_file: Path
    manifest_file: Path
    evaluation_dir: Path | None = None


class BundleBuilder:
    def __init__(self, output_dir: Path):
        self._output = output_dir
        self._records: list[dict[str, object]] = []
        self._output.mkdir(parents=True, exist_ok=True)

    def add_run(self, artifact: RunArtifact) -> None:
        target_dir = self._output / artifact.experiment / f"seed_{artifact.seed}"
        target_dir.mkdir(parents=True, exist_ok=True)
        files_to_copy = [
            (artifact.metrics_file, target_dir / artifact.metrics_file.name),
            (artifact.manifest_file, target_dir / artifact.manifest_file.name),
        ]
        if artifact.evaluation_dir:
            for file in artifact.evaluation_dir.glob("**/*.jsonl"):
                renamed = (
                    f"eval_{file.name}"
                    if file.name == artifact.metrics_file.name
                    else file.name
                )
                files_to_copy.append((file, target_dir / renamed))
        for src, dst in files_to_copy:
            if src.exists():
                shutil.copy2(src, dst)
        self._records.append(
            {
                "experiment": artifact.experiment,
                "seed": artifact.seed,
                "run_dir": str(artifact.run_dir),
                "bundle_path": str(target_dir),
                "files": [str(dst) for _, dst in files_to_copy if (dst).exists()],
            }
        )

    def manifest(self) -> list[dict[str, object]]:
        return self._records

    def write_manifest(self) -> Path:
        manifest_path = self._output / "bundle_manifest.json"
        manifest_path.write_text(json.dumps(self._records, indent=2), encoding="utf-8")
        return manifest_path
