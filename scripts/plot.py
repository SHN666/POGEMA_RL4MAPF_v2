from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import typer

from tools.statistics import load_metrics

app = typer.Typer(help="Plot reward and energy metrics from experiment results.")


def _gather_metric_paths(
    results_dir: Path, pattern: str = "metrics_episode.jsonl"
) -> list[Path]:
    return sorted(results_dir.glob(f"**/{pattern}"))


def _plot_reward_curve(df: pd.DataFrame, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    for experiment, group in df.groupby("experiment"):
        grouped = group.groupby("episode")["reward_sum"].mean()
        grouped.plot(ax=ax, label=experiment)
    ax.set_title("Reward Sum per Episode")
    ax.set_xlabel("Episode")
    ax.set_ylabel("Reward Sum")
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def _plot_energy_bar(df: pd.DataFrame, out_path: Path) -> None:
    summaries = df.groupby("experiment")["total_energy"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(10, 6))
    summaries.plot(kind="bar", ax=ax, color="#1f77b4")
    ax.set_title("Average Total Energy per Episode")
    ax.set_xlabel("Experiment")
    ax.set_ylabel("Energy (mean)")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


@app.command()
def main(
    results: Path = typer.Option(
        Path("results"), help="Root directory containing experiment outputs."
    ),
    out: Path = typer.Option(
        Path("results/plots"), help="Output directory for generated plots."
    ),
) -> None:
    metric_paths = _gather_metric_paths(results)
    if not metric_paths:
        typer.echo("No metrics_episode.jsonl files found; nothing to plot.")
        raise typer.Exit(code=1)
    df = load_metrics(metric_paths)
    if df.empty:
        typer.echo("Metrics files are empty; nothing to plot.")
        raise typer.Exit(code=1)
    if "experiment" not in df.columns:
        if "exp_name" in df.columns:
            df["experiment"] = df["exp_name"]
        else:
            df["experiment"] = "unknown"
    out.mkdir(parents=True, exist_ok=True)
    _plot_reward_curve(df, out / "reward_curves.png")
    _plot_energy_bar(df, out / "energy_bar.png")
    typer.echo(f"Saved plots to {out}")


if __name__ == "__main__":
    app()
