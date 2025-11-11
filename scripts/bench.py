from __future__ import annotations

import random
import time
from pathlib import Path

import numpy as np
import typer

from configs import ExperimentConfig, load_experiment_config
from env.core import MultiAGVEnv, MultiAGVEnvConfig

app = typer.Typer(help="Benchmark environment step throughput and latency.")


def _init_env(config: ExperimentConfig) -> MultiAGVEnv:
    env_cfg = MultiAGVEnvConfig(
        map_path=config.env.map_path,
        task_path=config.env.task_path,
        num_agents=config.env.num_agents,
        episode_steps=config.env.episode_steps,
        delta_t=config.env.delta_t,
        agent_radius=config.env.agent_radius,
    )
    return MultiAGVEnv(env_cfg)


@app.command()
def main(
    config: Path = typer.Option(Path("configs/baseline_maddpg.yaml"), help="Benchmark configuration"),
    steps: int = typer.Option(128, min=1, help="Number of environment steps to simulate"),
) -> None:
    experiment_config = load_experiment_config(config)
    env = _init_env(experiment_config)
    observations = env.reset(seed=0)
    num_agents = experiment_config.env.num_agents
    rng = np.random.default_rng(0)
    start = time.perf_counter()
    for _ in range(steps):
        actions = {
            agent_id: (
                float(rng.uniform(-1.0, 1.0)),
                float(rng.uniform(-1.0, 1.0)),
            )
            for agent_id in range(num_agents)
        }
        observations, _, terminated, truncated, _ = env.step(actions)
        if terminated or truncated:
            observations = env.reset()
    duration = time.perf_counter() - start
    step_time = duration / steps
    throughput = steps / duration * 60.0
    typer.echo(f"Steps: {steps}")
    typer.echo(f"Duration: {duration:.4f}s")
    typer.echo(f"Average step time: {step_time * 1000:.2f} ms")
    typer.echo(f"Throughput: {throughput:.2f} env-steps/min")


if __name__ == "__main__":
    app()
