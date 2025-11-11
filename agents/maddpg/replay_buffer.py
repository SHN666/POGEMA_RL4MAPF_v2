from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class Transition:
    observations: NDArray[np.float32]
    actions: NDArray[np.float32]
    rewards: NDArray[np.float32]
    next_observations: NDArray[np.float32]
    dones: NDArray[np.bool_]


class ReplayBuffer:
    """Centralized replay buffer for MADDPG with shared critic inputs."""

    def __init__(self, capacity: int, num_agents: int, observation_dim: int, action_dim: int):
        self._capacity = capacity
        self._num_agents = num_agents
        self._observation_dim = observation_dim
        self._action_dim = action_dim
        self._storage: list[Transition] = []
        self._position = 0

    def __len__(self) -> int:
        return len(self._storage)

    def add(
        self,
        observations: NDArray[np.float32],
        actions: NDArray[np.float32],
        rewards: NDArray[np.float32],
        next_observations: NDArray[np.float32],
        dones: NDArray[np.bool_],
    ) -> None:
        transition = Transition(
            observations=observations.astype(np.float32, copy=False),
            actions=actions.astype(np.float32, copy=False),
            rewards=rewards.astype(np.float32, copy=False),
            next_observations=next_observations.astype(np.float32, copy=False),
            dones=dones.astype(np.bool_, copy=False),
        )
        if len(self._storage) < self._capacity:
            self._storage.append(transition)
        else:
            self._storage[self._position] = transition
        self._position = (self._position + 1) % self._capacity

    def sample(self, batch_size: int) -> Transition:
        if len(self._storage) < batch_size:
            raise ValueError("not enough samples in replay buffer to draw batch")
        batch = random.sample(self._storage, batch_size)
        obs = np.stack([item.observations for item in batch])
        actions = np.stack([item.actions for item in batch])
        rewards = np.stack([item.rewards for item in batch])
        next_obs = np.stack([item.next_observations for item in batch])
        dones = np.stack([item.dones for item in batch])
        return Transition(obs, actions, rewards, next_obs, dones)
