from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import typer
import yaml

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.reproduce.bundler import BundleBuilder, RunArtifact
from tools.reproduce.packaging import create_archive
# 强制使用简化版本的statistics模块以避免scipy依赖问题
from tools.statistics_simple import load_metrics, summarize_metrics

app = typer.Typer(help="Reproduce multi-episode baseline and PPE experiments with automated bundling.")


def _run_subprocess(cmd: List[str], workdir: Path) -> None:
    # Set PYTHONPATH for subprocess
    env = {'PYTHONPATH': str(workdir), **dict(os.environ)}
    result = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, env=env)
    if result.returncode != 0:
        typer.echo(result.stdout)
        typer.echo(result.stderr, err=True)
        raise typer.Exit(code=result.returncode)


def _latest_run_dir(results_root: Path, exp_name: str) -> Path:
    candidates = sorted((results_root / exp_name).glob("*/"))
    if not candidates:
        raise FileNotFoundError(f"No runs found for experiment {exp_name} in {results_root}")
    return candidates[-1]


@app.command()
def main(
    config: Path = typer.Argument(Path("configs/experiments.yaml"), help="Experiment matrix YAML"),
    base_config: Path = typer.Option(None, help="Base training config override"),
    results_dir: Path = typer.Option(Path("results"), help="Directory to store intermediate outputs"),
    out: Path = typer.Option(Path("results/bundles"), help="Directory to store bundled artefacts"),
    dry_run: bool = typer.Option(False, help="Forward --dry-run to training runs"),
    episodes: int = typer.Option(50, help="Number of episodes per experiment"),
) -> None:
    spec = yaml.safe_load(config.read_text(encoding='utf-8'))
    base_cfg_path = Path(base_config or spec.get("base_config", "configs/baseline_maddpg.yaml"))
    experiments = spec.get("experiments", [])
    results_dir.mkdir(parents=True, exist_ok=True)
    bundle_dir = out.resolve()
    builder = BundleBuilder(bundle_dir)
    all_metric_paths: list[Path] = []

    # Create a temporary config with desired episode count
    temp_config_path = results_dir / f"temp_config_{episodes}ep.yaml"

    # Load base config and modify episodes
    base_config_data = yaml.safe_load(base_cfg_path.read_text(encoding='utf-8'))
    if 'env' not in base_config_data:
        base_config_data['env'] = {}
    base_config_data['env']['episodes'] = episodes

    # Write temporary config
    with open(temp_config_path, 'w', encoding='utf-8') as f:
        yaml.dump(base_config_data, f, default_flow_style=False)

    typer.echo(f"🚀 Starting multi-episode experiment reproduction")
    typer.echo(f"📊 Total experiments: {len(experiments)}")
    typer.echo(f"🎯 Episodes per experiment: {episodes}")
    typer.echo(f"💾 Using temporary config: {temp_config_path}")
    typer.echo("=" * 80)

    for i, experiment in enumerate(experiments, 1):
        name = experiment["name"]
        seeds = experiment.get("seeds", [0])
        enable = experiment.get("enable", [])
        disable = experiment.get("disable", [])

        typer.echo(f"📋 Experiment {i}/{len(experiments)}: {name}")

        for seed in seeds:
            typer.echo(f"  🔄 Running {name} seed={seed}")
            train_cmd = [
                sys.executable,
                "scripts1/train.py",  # Use scripts1/train.py for multi-episode support
                "--config",
                str(temp_config_path),  # Use modified config with episode count
                "--seed",
                str(seed),
                "--exp-name",
                f"{name}_{episodes}ep",
                "--results-dir",
                str(results_dir),
            ]
            for module in enable:
                train_cmd += ["--enable", module]
            for module in disable:
                train_cmd += ["--disable", module]
            if dry_run:
                train_cmd.append("--dry-run")

            _run_subprocess(train_cmd, Path.cwd())

            run_dir = _latest_run_dir(results_dir, f"{name}_{episodes}ep")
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
                    f"{name}_{episodes}ep_seed{seed}",
                    "--episodes",
                    "1",
                ]
                try:
                    _run_subprocess(eval_cmd, Path.cwd())
                    candidates = sorted(eval_output.glob("**/metrics_episode.jsonl"))
                    if candidates:
                        eval_metrics_file = candidates[-1]
                        all_metric_paths.append(eval_metrics_file)
                except Exception as e:
                    typer.echo(f"⚠️  Evaluation failed for {name} seed={seed}: {e}")

            if metrics_file.exists():
                all_metric_paths.append(metrics_file)

            builder.add_run(
                RunArtifact(
                    experiment=f"{name}_{episodes}ep",
                    seed=seed,
                    run_dir=run_dir,
                    metrics_file=metrics_file,
                    manifest_file=manifest_file,
                    evaluation_dir=eval_output if eval_output.exists() else None,
                )
            )

    # Clean up temporary config
    if temp_config_path.exists():
        temp_config_path.unlink()

    manifest_path = builder.write_manifest()
    summary_df = load_metrics(all_metric_paths)
    summary_results = []
    if not summary_df.empty:
        summary_results = [sr.__dict__ for sr in summarize_metrics(summary_df, "total_energy", group_by="experiment")]

    summary_file = bundle_dir / f"summary_{episodes}ep.json"
    summary_file.write_text(json.dumps(summary_results, indent=2), encoding="utf-8")

    archive_name = f"{bundle_dir.name}_{episodes}ep_bundle"
    archive_path = create_archive(bundle_dir, archive_name=archive_name)

    typer.echo("=" * 80)
    typer.echo(f"✅ Multi-episode reproduction completed!")
    typer.echo(f"📁 Bundle manifest: {manifest_path}")
    typer.echo(f"📊 Summary written to {summary_file}")
    typer.echo(f"🗜️  Archive created at {archive_path}")
    typer.echo("=" * 80)


if __name__ == "__main__":
    app()