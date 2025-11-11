from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping

import yaml


@dataclass(frozen=True)
class EnvironmentConfig:
    map_path: str
    task_path: str
    num_agents: int
    episodes: int = 50
    episode_steps: int = 512
    delta_t: float = 1.0
    agent_radius: float = 0.5


@dataclass(frozen=True)
class MADDPGConfig:
    actor_lr: float
    critic_lr: float
    gamma: float
    tau: float
    buffer_size: int
    batch_size: int
    epsilon_start: float
    epsilon_final: float
    epsilon_decay_steps: int


@dataclass(frozen=True)
class QLearningConfig:
    lr: float
    gamma: float
    epsilon_start: float
    epsilon_final: float
    epsilon_decay_steps: int


@dataclass(frozen=True)
class AgentsConfig:
    maddpg: MADDPGConfig
    q_learning: QLearningConfig


@dataclass(frozen=True)
class RAMConfig:
    monitored_cells: list[tuple[int, int]]
    reservation_horizon: int
    timeout_steps: int


@dataclass(frozen=True)
class CAESConfig:
    epsilon_min: float
    epsilon_max: float
    alpha: float
    beta: float
    kappa: float


@dataclass(frozen=True)
class ERLConfig:
    hidden_size: int
    lr: float
    update_interval: int


@dataclass(frozen=True)
class MMPConfig:
    lambda_turn: float
    lambda_stop: float
    velocity_threshold: float


@dataclass(frozen=True)
class PPEConfig:
    enable_ram: bool = False
    enable_caes: bool = False
    enable_erl: bool = False
    enable_mmp: bool = False
    ram: RAMConfig | None = None
    caes: CAESConfig | None = None
    erl: ERLConfig | None = None
    mmp: MMPConfig | None = None


@dataclass(frozen=True)
class OutputConfig:
    results_dir: str
    logs_dir: str
    render: bool


@dataclass(frozen=True)
class ExperimentConfig:
    config_path: str
    config_hash: str
    seed: int
    env: EnvironmentConfig
    agents: AgentsConfig
    ppe: PPEConfig
    output: OutputConfig


def load_experiment_config(path: str | Path) -> ExperimentConfig:
    path = Path(path)
    with open(path, 'r', encoding='utf-8') as f:
        raw = yaml.safe_load(f.read())
    env_cfg = _parse_env(raw["env"])
    agents_cfg = _parse_agents(raw["agents"])
    ppe_cfg = _parse_ppe(raw.get("ppe", {}))
    output_cfg = _parse_output(raw["output"])
    seed = int(raw.get("seed", 0))
    config_hash = _hash_file(path)
    return ExperimentConfig(
        config_path=str(path),
        config_hash=config_hash,
        seed=seed,
        env=env_cfg,
        agents=agents_cfg,
        ppe=ppe_cfg,
        output=output_cfg,
    )


def _parse_env(payload: Mapping[str, Any]) -> EnvironmentConfig:
    return EnvironmentConfig(
        map_path=str(payload["map_path"]),
        task_path=str(payload["task_path"]),
        num_agents=int(payload["num_agents"]),
        episodes=int(payload.get("episodes", 50)),
        episode_steps=int(payload.get("episode_steps", 512)),
        delta_t=float(payload.get("delta_t", 1.0)),
        agent_radius=float(payload.get("agent_radius", 0.5)),
    )


def _parse_agents(payload: Mapping[str, Any]) -> AgentsConfig:
    maddpg = payload["maddpg"]
    q_learning = payload["q_learning"]
    return AgentsConfig(
        maddpg=MADDPGConfig(
            actor_lr=float(maddpg["actor_lr"]),
            critic_lr=float(maddpg["critic_lr"]),
            gamma=float(maddpg["gamma"]),
            tau=float(maddpg["tau"]),
            buffer_size=int(maddpg["buffer_size"]),
            batch_size=int(maddpg["batch_size"]),
            epsilon_start=float(maddpg["epsilon_start"]),
            epsilon_final=float(maddpg["epsilon_final"]),
            epsilon_decay_steps=int(maddpg["epsilon_decay_steps"]),
        ),
        q_learning=QLearningConfig(
            lr=float(q_learning["lr"]),
            gamma=float(q_learning["gamma"]),
            epsilon_start=float(q_learning["epsilon_start"]),
            epsilon_final=float(q_learning["epsilon_final"]),
            epsilon_decay_steps=int(q_learning["epsilon_decay_steps"]),
        ),
    )


def _parse_ppe(payload: Mapping[str, Any]) -> PPEConfig:
    enable_ram = bool(payload.get("enable_ram", False))
    enable_caes = bool(payload.get("enable_caes", False))
    enable_erl = bool(payload.get("enable_erl", False))
    enable_mmp = bool(payload.get("enable_mmp", False))
    ram_cfg = payload.get("ram")
    caes_cfg = payload.get("caes")
    erl_cfg = payload.get("erl")
    mmp_cfg = payload.get("mmp")
    return PPEConfig(
        enable_ram=enable_ram,
        enable_caes=enable_caes,
        enable_erl=enable_erl,
        enable_mmp=enable_mmp,
        ram=RAMConfig(
            monitored_cells=[tuple(cell) for cell in ram_cfg.get("monitored_cells", [])],
            reservation_horizon=int(ram_cfg.get("reservation_horizon", 10)),
            timeout_steps=int(ram_cfg.get("timeout_steps", 5)),
        )
        if ram_cfg
        else None,
        caes=CAESConfig(
            epsilon_min=float(caes_cfg.get("epsilon_min", 0.01)),
            epsilon_max=float(caes_cfg.get("epsilon_max", 0.1)),
            alpha=float(caes_cfg.get("alpha", 0.5)),
            beta=float(caes_cfg.get("beta", 0.5)),
            kappa=float(caes_cfg.get("kappa", 0.05)),
        )
        if caes_cfg
        else None,
        erl=ERLConfig(
            hidden_size=int(erl_cfg.get("hidden_size", 64)),
            lr=float(erl_cfg.get("lr", 1e-3)),
            update_interval=int(erl_cfg.get("update_interval", 10)),
        )
        if erl_cfg
        else None,
        mmp=MMPConfig(
            lambda_turn=float(mmp_cfg.get("lambda_turn", 0.01)),
            lambda_stop=float(mmp_cfg.get("lambda_stop", 0.05)),
            velocity_threshold=float(mmp_cfg.get("velocity_threshold", 0.1)),
        )
        if mmp_cfg
        else None,
    )


def _parse_output(payload: Mapping[str, Any]) -> OutputConfig:
    return OutputConfig(
        results_dir=str(payload["results_dir"]),
        logs_dir=str(payload.get("logs_dir", "logs")),
        render=bool(payload.get("render", False)),
    )


def _hash_file(path: Path) -> str:
    hasher = hashlib.sha256()
    hasher.update(path.read_bytes())
    return hasher.hexdigest()
