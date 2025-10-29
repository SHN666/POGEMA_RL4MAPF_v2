from __future__ import annotations

from agents.maddpg.agent import MADDPGAgent


def apply_congestion_epsilon(agent: MADDPGAgent, new_value: float) -> None:
    agent.set_epsilon(new_value)
