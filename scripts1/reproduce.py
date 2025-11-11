from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC
from pathlib import Path
from typing import List

import typer
import yaml

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.reproduce.bundler import BundleBuilder, RunArtifact
from tools.reproduce.packaging import create_archive
# Use simplified statistics module to avoid dependency issues
from tools.statistics_simple import load_metrics, summarize_metrics

app = typer.Typer(help="Reproduce baseline and PPE experiments with automated bundling.")


def _run_subprocess(cmd: List[str], workdir: Path, show_output: bool = True) -> None:
    if show_output:
        # 实时显示输出，同时打印到控制台确保能看到
        typer.echo(f"Running command: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=workdir, encoding='utf-8', errors='replace')
        typer.echo(f"Command completed with return code: {result.returncode}")
    else:
        # 捕获输出（用于调试）
        result = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            typer.echo(f"STDOUT: {result.stdout}")
            typer.echo(f"STDERR: {result.stderr}")
            raise typer.Exit(code=result.returncode)

    if result.returncode != 0:
        raise typer.Exit(code=result.returncode)


def _latest_run_dir(results_root: Path, exp_name: str) -> Path:
    candidates = sorted((results_root / exp_name).glob("*/"))
    if not candidates:
        raise FileNotFoundError(f"No runs found for experiment {exp_name} in {results_root}")
    return candidates[-1]


@app.command()
def main(
    config: Path = typer.Option(Path("configs/experiments.yaml"), help="Experiment matrix YAML"),
    base_config: Path = typer.Option(None, help="Base training config override"),
    results_dir: Path = typer.Option(Path("results"), help="Directory to store intermediate outputs"),
    out: Path = typer.Option(Path("results/bundles"), help="Directory to store bundled artefacts"),
    dry_run: bool = typer.Option(False, help="Forward --dry-run to training runs"),
) -> None:
    with open(config, 'r', encoding='utf-8') as f:
        spec = yaml.safe_load(f.read())
    base_cfg_path = Path(base_config or spec.get("base_config", "configs/baseline_maddpg.yaml"))
    experiments = spec.get("experiments", [])
    results_dir.mkdir(parents=True, exist_ok=True)
    bundle_dir = out.resolve()
    builder = BundleBuilder(bundle_dir)
    all_metric_paths: list[Path] = []

    for experiment in experiments:
        name = experiment["name"]
        seeds = experiment.get("seeds", [0])
        enable = experiment.get("enable", [])
        disable = experiment.get("disable", [])
        for seed in seeds:
            typer.echo(f"Running experiment {name} seed={seed}")
            train_cmd = [
                sys.executable,
                "scripts1/train.py",
                "--config",
                str(base_cfg_path),
                "--seed",
                str(seed),
                "--exp-name",
                name,
                "--results-dir",
                str(results_dir),
            ]
            for module in enable:
                train_cmd += ["--enable", module]
            for module in disable:
                train_cmd += ["--disable", module]
            if dry_run:
                train_cmd.append("--dry-run")
            _run_subprocess(train_cmd, Path.cwd(), show_output=True)

            run_dir = _latest_run_dir(results_dir, name)
            manifest_file = run_dir / "manifest.json"
            metrics_file = run_dir / "metrics_episode.jsonl"
            checkpoint = run_dir / "checkpoints" / "final.pt"
            eval_output = run_dir / "eval"
            eval_metrics_file = None
            if not dry_run:
                eval_cmd = [
                    sys.executable,
                    "scripts1/eval.py",
                    "--checkpoint",
                    str(checkpoint),
                    "--config",
                    "configs/eval.yaml",
                    "--results-dir",
                    str(eval_output),
                    "--experiment-name",
                    f"{name}_seed{seed}",
                    "--episodes",
                    "1",
                ]
                _run_subprocess(eval_cmd, Path.cwd())
                candidates = sorted(eval_output.glob("**/metrics_episode.jsonl"))
                if candidates:
                    eval_metrics_file = candidates[-1]
                    all_metric_paths.append(eval_metrics_file)
            if metrics_file.exists():
                all_metric_paths.append(metrics_file)
            builder.add_run(
                RunArtifact(
                    experiment=name,
                    seed=seed,
                    run_dir=run_dir,
                    metrics_file=metrics_file,
                    manifest_file=manifest_file,
                    evaluation_dir=eval_output if eval_output.exists() else None,
                )
            )

    manifest_path = builder.write_manifest()
    summary_df = load_metrics(all_metric_paths)
    summary_results = []
    if not summary_df.empty:
        summary_results = [sr.__dict__ for sr in summarize_metrics(summary_df, "total_energy", group_by="experiment")]
    summary_file = bundle_dir / "summary.json"
    summary_file.write_text(json.dumps(summary_results, indent=2), encoding="utf-8")
    archive_path = create_archive(bundle_dir, archive_name=bundle_dir.name + "_bundle")
    typer.echo(f"Bundle manifest: {manifest_path}")
    typer.echo(f"Summary written to {summary_file}")
    typer.echo(f"Archive created at {archive_path}")


if __name__ == "__main__":
    app()
