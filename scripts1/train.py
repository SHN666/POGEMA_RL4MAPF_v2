from __future__ import annotations

import json
import random
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import List, Optional

# Add project root to Python path for imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import numpy as np
import torch
import typer

from agents.maddpg.agent import MADDPGAgent
from agents.maddpg.epsilon_adapter import apply_congestion_epsilon
from agents.q_learning.agent import QLearningAgent
from configs import (
    CAESConfig,
    ERLConfig,
    ExperimentConfig,
    MMPConfig,
    PPEConfig,
    RAMConfig,
    load_experiment_config,
)
from env.core import MultiAGVEnv, MultiAGVEnvConfig
from env.wrappers.ram import RAMController
from ppe.caes.congestion_scheduler import CongestionScheduler
from ppe.context import PPEModules
from ppe.erl.energy_residual import EnergyResidual
from ppe.mmp.penalty import MicroMotionPenalty
from ppe.ram.reservation_board import ReservationBoard
from tools.metrics.logger import EpisodeMetricsLogger

app = typer.Typer(help="Train baseline MADDPG and Q-Learning agents for the Multi-AGV environment.")

DiscreteAction = tuple[float, float]
_PPE_MODULES = {"RAM", "CAES", "ERL", "MMP"}


def _normalize_modules(
    enable: List[str], disable: List[str], base: frozenset[str] | None = None
) -> tuple[list[str], list[str]]:
    enabled = set(base or [])
    disable_set: set[str] = set()
    for raw in enable:
        name = raw.upper()
        if name == "ALL":
            enabled.update(_PPE_MODULES)
        elif name in _PPE_MODULES:
            enabled.add(name)
        else:
            raise typer.BadParameter("Unknown module '{raw}'. Valid options: RAM, CAES, ERL, MMP, ALL.".format(raw=raw))
    for raw in disable:
        name = raw.upper()
        if name == "ALL":
            disable_set.update(_PPE_MODULES)
        elif name in _PPE_MODULES:
            disable_set.add(name)
        else:
            raise typer.BadParameter("Unknown module '{raw}'. Valid options: RAM, CAES, ERL, MMP, ALL.".format(raw=raw))
    enabled = enabled - disable_set
    final_enable = sorted(enabled)
    final_disable = sorted(disable_set)
    return final_enable, final_disable


def _write_manifest(
    run_dir: Path,
    config_hash: str,
    enabled_modules: list[str],
    disabled_modules: list[str],
    dry_run: bool,
) -> None:
    manifest = {
        "config_hash": config_hash,
        "enabled_modules": enabled_modules,
        "disabled_modules": disabled_modules,
        "dry_run": dry_run,
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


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


def _init_env(config: ExperimentConfig, modules: PPEModules) -> MultiAGVEnv:
    env_config = MultiAGVEnvConfig(
        map_path=config.env.map_path,
        task_path=config.env.task_path,
        num_agents=config.env.num_agents,
        episode_steps=config.env.episode_steps,
        delta_t=config.env.delta_t,
        agent_radius=config.env.agent_radius,
    )
    return MultiAGVEnv(env_config, ppe_modules=modules)


def _init_agents(
    experiment_config: ExperimentConfig,
    observation_dim: int,
    action_dim: int,
) -> tuple[MADDPGAgent, QLearningAgent]:
    # Use GPU if available, otherwise CPU
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    maddpg_agent = MADDPGAgent(
        num_agents=experiment_config.env.num_agents,
        observation_dim=observation_dim,
        action_dim=action_dim,
        config=experiment_config.agents.maddpg,
        device=device,
    )
    discrete_actions: List[DiscreteAction] = [
        (0.0, 0.0),
        (1.0, 0.0),
        (-1.0, 0.0),
        (0.0, 1.0),
        (0.0, -1.0),
    ]
    q_agent = QLearningAgent(experiment_config.agents.q_learning, discrete_actions)
    return maddpg_agent, q_agent


def _build_ppe_modules(ppe_config: PPEConfig, enabled_modules: list[str]) -> PPEModules:
    modules = PPEModules()
    enabled = {name.upper() for name in enabled_modules}
    if "RAM" in enabled and ppe_config.ram:
        ram_settings = ppe_config.ram or RAMConfig(monitored_cells=[], reservation_horizon=16, timeout_steps=0)
        board = ReservationBoard(
            monitored_cells=[tuple(cell) for cell in ram_settings.monitored_cells],
            reservation_horizon=ram_settings.reservation_horizon,
        )
        modules.ram = RAMController(board, timeout_steps=ram_settings.timeout_steps)
    if "CAES" in enabled:
        caes_settings = ppe_config.caes or CAESConfig(
            epsilon_min=0.01,
            epsilon_max=0.2,
            alpha=0.4,
            beta=0.6,
            kappa=0.05,
        )
        modules.caes = CongestionScheduler(
            epsilon_min=caes_settings.epsilon_min,
            epsilon_max=caes_settings.epsilon_max,
            alpha=caes_settings.alpha,
            beta=caes_settings.beta,
            kappa=caes_settings.kappa,
        )
    if "ERL" in enabled:
        erl_settings = ppe_config.erl or ERLConfig(hidden_size=128, lr=1e-3, update_interval=10)
        modules.erl = EnergyResidual(
            hidden_size=erl_settings.hidden_size,
            lr=erl_settings.lr,
        )
    if "MMP" in enabled:
        mmp_settings = ppe_config.mmp or MMPConfig(lambda_turn=0.02, lambda_stop=0.05, velocity_threshold=0.1)
        modules.mmp = MicroMotionPenalty(
            lambda_turn=mmp_settings.lambda_turn,
            lambda_stop=mmp_settings.lambda_stop,
            velocity_threshold=mmp_settings.velocity_threshold,
        )
    return modules


@app.command()
def main(
    config: Path = typer.Option(..., exists=True, readable=True, help="Path to experiment YAML config"),
    seed: int = typer.Option(0, help="Random seed for reproducibility"),
    enable: List[str] = typer.Option(
        [], "--enable", help="Enable PPE modules (RAM, CAES, ERL, MMP)", show_default=False
    ),
    disable: List[str] = typer.Option(
        [], "--disable", help="Disable PPE modules", show_default=False
    ),
    exp_name: str = typer.Option("baseline", help="Experiment name for results directory"),
    dry_run: bool = typer.Option(False, help="Skip full training and create placeholder outputs"),
    results_dir: Optional[Path] = typer.Option(None, help="Override results directory"),
) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    experiment_config = load_experiment_config(config)
    base_enabled = {
        name
        for name, flag in [
            ("RAM", experiment_config.ppe.enable_ram),
            ("CAES", experiment_config.ppe.enable_caes),
            ("ERL", experiment_config.ppe.enable_erl),
            ("MMP", experiment_config.ppe.enable_mmp),
        ]
        if flag
    }
    enable_modules, disable_modules = _normalize_modules(enable, disable, frozenset(base_enabled))
    ppe_modules = _build_ppe_modules(experiment_config.ppe, enable_modules)
    output_dir = Path(results_dir) if results_dir else Path(experiment_config.output.results_dir)
    run_dir = output_dir / exp_name / datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    checkpoints_dir = run_dir / "checkpoints"
    metrics_path = run_dir / "metrics_episode.jsonl"
    run_dir.mkdir(parents=True, exist_ok=True)
    checkpoints_dir.mkdir(parents=True, exist_ok=True)

    if dry_run:
        placeholder_checkpoint = checkpoints_dir / "final.pt"
        torch.save({"dry_run": True}, placeholder_checkpoint)
        _write_manifest(run_dir, experiment_config.config_hash, enable_modules, disable_modules, True)
        return

    env = _init_env(experiment_config, ppe_modules)
    observations = env.reset(seed=seed)
    obs_matrix = _flatten_observations(observations)
    maddpg_agent, q_agent = _init_agents(experiment_config, observation_dim=obs_matrix.shape[1], action_dim=2)

    metrics_logger = EpisodeMetricsLogger(metrics_path)
    total_episodes = experiment_config.env.episodes
    total_steps = experiment_config.env.episode_steps

    print(f"Starting training: {total_episodes} episodes, {total_steps} steps per episode")
    print(f"Experiment: {exp_name} | Seed: {seed} | Agents: {experiment_config.env.num_agents}")
    print("=" * 80)

    for episode in range(total_episodes):
        observations = env.reset(seed=seed + episode)  # Use different seed for each episode
        episode_reward_sum = {agent_id: 0.0 for agent_id in range(experiment_config.env.num_agents)}

        # Initialize episode-level variables
        current_step = 0
        last_info = {}
        last_ram_summary = {}
        last_congestion_index = 0.0

        for step in range(total_steps):
            obs_matrix = _flatten_observations(observations)
            actions = []
            for agent_id in range(experiment_config.env.num_agents):
                agent_obs = obs_matrix[agent_id]
                q_agent.select_action(agent_obs, explore=True)
                action = maddpg_agent.select_action(agent_obs)
                actions.append(action)
            action_dict = {agent_id: tuple(actions[agent_id]) for agent_id in range(experiment_config.env.num_agents)}
            next_obs, rewards, terminated, truncated, info = env.step(action_dict)
            next_obs_matrix = _flatten_observations(next_obs)
            reward_array = np.array(list(rewards.values()), dtype=np.float32)
            done_array = np.array([terminated or truncated] * experiment_config.env.num_agents, dtype=np.bool_)
            maddpg_agent.store_transition(
                obs_matrix, np.array(actions, dtype=np.float32), reward_array, next_obs_matrix, done_array
            )
            update_stats = maddpg_agent.update(experiment_config.agents.maddpg.batch_size)
            ram_summary = info.get("ram_metrics", {})
            congestion_index = float(info.get("congestion_index", 0.0))
            if ppe_modules.caes:
                fail_rate = float(info.get("ram_fail_rate", 0.0))
                new_epsilon = ppe_modules.caes.update(congestion_index, fail_rate, maddpg_agent.epsilon)
                apply_congestion_epsilon(maddpg_agent, new_epsilon)

            # Accumulate rewards for this episode
            for agent_id, reward in rewards.items():
                episode_reward_sum[agent_id] += float(reward)

            for agent_id, agent_metrics in info["metrics"].items():
                metrics_logger.log(
                    episode=episode,
                    seed=seed,
                    agent_id=int(agent_id),
                    total_energy=float(agent_metrics.get("energy_consumed", 0.0)),
                    energy_target=float(agent_metrics.get("target_energy", 0.0)),
                    reward_sum=episode_reward_sum[int(agent_id)],  # Use accumulated episode reward
                    collisions=0,
                    wait_time=0.0,
                    stops=int(agent_metrics.get("stops", 0)),
                    ram_reserve_rate=float(ram_summary.get("success_rate", 0.0)),
                    ram_queue_avg=float(ram_summary.get("avg_queue_length", 0.0)),
                    congestion_index=congestion_index,
                    epsilon=float(maddpg_agent.epsilon),
                    mmp_penalty=float(agent_metrics.get("mmp_penalty", 0.0)),
                    residual_error=float(agent_metrics.get("residual_error", 0.0)),
                    experiment=exp_name,
                )

            # Update episode-level tracking variables
            current_step = step
            last_info = info.copy()
            last_ram_summary = ram_summary.copy()
            last_congestion_index = congestion_index

            observations = next_obs
            if terminated:
                break

        # Episode completed - print detailed summary
        avg_reward = sum(episode_reward_sum.values()) / len(episode_reward_sum)
        total_energy = sum(last_info["metrics"].get(agent_id, {}).get("energy_consumed", 0.0)
                         for agent_id in range(experiment_config.env.num_agents))

        # Calculate additional metrics
        total_target_energy = sum(last_info["metrics"].get(agent_id, {}).get("target_energy", 0.0)
                                 for agent_id in range(experiment_config.env.num_agents))
        total_stops = sum(last_info["metrics"].get(agent_id, {}).get("stops", 0)
                          for agent_id in range(experiment_config.env.num_agents))
        total_wait_time = sum(last_info["metrics"].get(agent_id, {}).get("wait_time", 0.0)
                              for agent_id in range(experiment_config.env.num_agents))

        # Calculate collision info (0 in current implementation, but keeping for completeness)
        total_collisions = sum(last_info["metrics"].get(agent_id, {}).get("collisions", 0)
                                for agent_id in range(experiment_config.env.num_agents))

        # Energy efficiency metrics
        energy_efficiency = (total_target_energy / total_energy * 100) if total_energy > 0 else 0.0

        # Task completion metrics
        completed_tasks = sum(1 for agent_id in range(experiment_config.env.num_agents)
                            if last_info["metrics"].get(agent_id, {}).get("target_energy", 0) > 0)
        task_completion_rate = (completed_tasks / experiment_config.env.num_agents * 100)

        # Format the output with better spacing and alignment
        print(f"\n{'='*20} EPISODE {episode + 1}/{total_episodes} COMPLETED {'='*20}")
        print(f"{'Duration:':<15} {current_step + 1} steps (max: {total_steps})")
        print(f"{'Performance:':<15} Avg Reward: {avg_reward:8.2f} | Epsilon: {maddpg_agent.epsilon:5.3f}")
        print(f"{'Energy:':<15} Consumed: {total_energy:8.2f} | Target: {total_target_energy:8.2f}")
        print(f"{'Efficiency:':<15} Rate: {energy_efficiency:6.1f}% | Completion: {task_completion_rate:6.1f}%")
        print(f"{'Agents:':<15} Active: {completed_tasks:2d}/{experiment_config.env.num_agents} | Stops: {total_stops:3d}")
        print(f"{'Congestion:':<15} Index: {last_congestion_index:6.3f} | Collisions: {total_collisions:3d}")

        # Show RAM metrics if RAM module is enabled
        if ppe_modules.ram and last_ram_summary:
            ram_success_rate = last_ram_summary.get("success_rate", 0.0) * 100
            ram_queue_avg = last_ram_summary.get("avg_queue_length", 0.0)
            print(f"{'RAM Module:':<15} Success: {ram_success_rate:5.1f}% | Queue: {ram_queue_avg:5.2f}")

        # Show CAES metrics if CAES module is enabled
        if ppe_modules.caes:
            # Get CAES epsilon from the scheduler
            try:
                caes_epsilon = ppe_modules.caes.epsilon
                print(f"{'CAES Module:':<15} Epsilon: {caes_epsilon:5.3f}")
            except:
                print(f"{'CAES Module:':<15} Active: Yes")

        # Progress indicator
        progress = (episode + 1) / total_episodes * 100
        print(f"{'Progress:':<15} {progress:5.1f}% ({episode + 1}/{total_episodes} episodes)")
        print("="*70)

    print("=" * 80)
    print(f"Training completed! {total_episodes} episodes finished")
    print(f"Results saved to: {run_dir}")
    print(f"Checkpoint: {checkpoints_dir / 'final.pt'}")
    print("=" * 80)

    metrics_logger.close()
    maddpg_agent.save(checkpoints_dir / "final.pt")
    _write_manifest(run_dir, experiment_config.config_hash, enable_modules, disable_modules, False)


if __name__ == "__main__":
    app()
