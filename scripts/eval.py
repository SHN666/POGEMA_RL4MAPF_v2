from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Optional

import numpy as np
import torch
import typer

from agents.maddpg.agent import MADDPGAgent
from configs import ExperimentConfig, load_experiment_config
from env.core import MultiAGVEnv, MultiAGVEnvConfig
from tools.metrics.writer import MetricsWriter

app = typer.Typer(help="Evaluate trained checkpoints with deterministic policies.")


def _init_env(config: ExperimentConfig) -> MultiAGVEnv:
    return MultiAGVEnv(
        MultiAGVEnvConfig(
            map_path=config.env.map_path,
            task_path=config.env.task_path,
            num_agents=config.env.num_agents,
            episode_steps=config.env.episode_steps,
            delta_t=config.env.delta_t,
            agent_radius=config.env.agent_radius,
        )
    )


def _flatten_observations(observations: dict[int, dict[str, object]]) -> np.ndarray:
    vectors = []
    for agent_id in sorted(observations):
        obs = observations[agent_id]
        vectors.append(
            [
                float(obs.get("position", (0.0, 0.0))[0]),
                float(obs.get("position", (0.0, 0.0))[1]),
                float(obs.get("heading", 0.0)),
                float(obs.get("velocity", 0.0)),
                float(obs.get("distance_remaining", 0.0)),
                float(obs.get("target_energy", 0.0)),
            ]
        )
    return np.asarray(vectors, dtype=np.float32)


@app.command()
def main(
    checkpoint: Path = typer.Option(
        ..., exists=True, readable=True, help="Checkpoint file to evaluate"
    ),
    config: Path = typer.Option(
        Path("configs/eval.yaml"),
        exists=True,
        readable=True,
        help="Evaluation config YAML",
    ),
    episodes: int = typer.Option(1, min=1, help="Number of evaluation episodes"),
    deterministic: bool = typer.Option(
        True, help="Use deterministic policies during evaluation"
    ),
    results_dir: Optional[Path] = typer.Option(
        None, help="Directory to store evaluation outputs"
    ),
    experiment_name: Optional[str] = typer.Option(
        None, help="Experiment name for reporting"
    ),
) -> None:
    experiment_config = load_experiment_config(config)
    env = _init_env(experiment_config)
    results_path = (
        Path(results_dir) if results_dir else Path(experiment_config.output.results_dir)
    )
    eval_dir = results_path / "eval" / datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    eval_dir.mkdir(parents=True, exist_ok=True)
    metrics_writer = MetricsWriter(eval_dir / "metrics_episode.jsonl")
    trajectories_path = eval_dir / "trajectories.jsonl"

    checkpoint_payload = torch.load(checkpoint, map_location="cpu")
    agent: MADDPGAgent | None = None
    placeholder_mode = isinstance(checkpoint_payload, dict) and checkpoint_payload.get(
        "dry_run", False
    )
    if not placeholder_mode:
        observations = env.reset()
        obs_matrix = _flatten_observations(observations)
        agent = MADDPGAgent(
            num_agents=experiment_config.env.num_agents,
            observation_dim=obs_matrix.shape[1],
            action_dim=2,
            config=experiment_config.agents.maddpg,
        )
        agent.load(checkpoint)

    with trajectories_path.open("w", encoding="utf-8") as trajectory_file:
        for episode in range(episodes):
            observations = env.reset()
            done = False
            step = 0
            while not done and step < experiment_config.env.episode_steps:
                obs_matrix = _flatten_observations(observations)
                actions = {}
                if placeholder_mode or agent is None:
                    for agent_id in range(experiment_config.env.num_agents):
                        actions[agent_id] = (0.0, 0.0)
                else:
                    for agent_id in range(experiment_config.env.num_agents):
                        action = agent.select_action(
                            obs_matrix[agent_id], explore=not deterministic
                        )
                        actions[agent_id] = tuple(float(x) for x in action)
                next_obs, rewards, terminated, truncated, info = env.step(actions)
                metrics_writer.write(
                    {
                        "episode": episode,
                        "seed": 0,
                        "agent_id": 0,
                        "total_energy": info["metrics"]
                        .get(0, {})
                        .get("energy_consumed", 0.0),
                        "energy_target": info["metrics"]
                        .get(0, {})
                        .get("target_energy", 0.0),
                        "reward_sum": float(sum(rewards.values())),
                        "collisions": 0,
                        "wait_time": 0.0,
                        "stops": info["metrics"].get(0, {}).get("stops", 0),
                        "ram_reserve_rate": 0.0,
                        "ram_queue_avg": 0.0,
                        "congestion_index": 0.0,
                        "epsilon": 0.0,
                        "mmp_penalty": 0.0,
                        "timestamp": datetime.now(UTC).isoformat(),
                        "experiment": experiment_name or eval_dir.name,
                    }
                )
                trajectory_file.write(
                    json.dumps(
                        {
                            "episode": episode,
                            "step": step,
                            "actions": actions,
                            "reward": rewards,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                observations = next_obs
                done = terminated or truncated
                step += 1

    metrics_writer.close()


if __name__ == "__main__":
    app()
