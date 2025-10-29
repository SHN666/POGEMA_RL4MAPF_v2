from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Tuple

import numpy as np

from configs import QLearningConfig

Action = Tuple[float, float]
StateKey = Tuple[int, int]


@dataclass
class EpsilonState:
    value: float
    step: int = 0


class QLearningAgent:
    def __init__(self, config: QLearningConfig, actions: Iterable[Action]):
        self._config = config
        self._actions = list(actions)
        if not self._actions:
            raise ValueError("actions list must not be empty")
        self._q_table: Dict[tuple[StateKey, int], float] = {}
        self._epsilon_state = EpsilonState(config.epsilon_start)

    def select_action(self, state: np.ndarray, explore: bool = True) -> Action:
        key = self._state_to_key(state)
        if explore and random.random() < self._epsilon_state.value:
            action = random.choice(self._actions)
        else:
            action = max(self._actions, key=lambda act: self._get_q_value(key, act))
        self._decay_epsilon()
        return action

    def update(
        self,
        state: np.ndarray,
        action: Action,
        reward: float,
        next_state: np.ndarray,
        done: bool,
    ) -> None:
        state_key = self._state_to_key(state)
        action_index = self._actions.index(action)
        current_q = self._q_table.get((state_key, action_index), 0.0)
        next_key = self._state_to_key(next_state)
        if done:
            target = reward
        else:
            next_values = [self._get_q_value(next_key, act) for act in self._actions]
            target = reward + self._config.gamma * max(next_values)
        updated = current_q + self._config.lr * (target - current_q)
        self._q_table[(state_key, action_index)] = updated

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "q_table": {
                self._serialize_key(key): value for key, value in self._q_table.items()
            },
            "epsilon": self._epsilon_state.value,
            "step": self._epsilon_state.step,
        }
        np.save(path, payload, allow_pickle=True)

    def load(self, path: str | Path) -> None:
        payload = np.load(path, allow_pickle=True).item()
        self._q_table = {
            self._deserialize_key(key): val for key, val in payload["q_table"].items()
        }
        self._epsilon_state.value = float(
            payload.get("epsilon", self._config.epsilon_final)
        )
        self._epsilon_state.step = int(payload.get("step", 0))

    def _state_to_key(self, state: np.ndarray) -> StateKey:
        x, y = state[:2]
        return int(round(x)), int(round(y))

    def _get_q_value(self, key: StateKey, action: Action) -> float:
        action_index = self._actions.index(action)
        return self._q_table.get((key, action_index), 0.0)

    def _decay_epsilon(self) -> None:
        self._epsilon_state.step += 1
        decay = (self._config.epsilon_start - self._config.epsilon_final) / max(
            1, self._config.epsilon_decay_steps
        )
        self._epsilon_state.value = max(
            self._config.epsilon_final, self._epsilon_state.value - decay
        )

    def _serialize_key(self, key: tuple[StateKey, int]) -> tuple[int, int, int]:
        (x, y), action_index = key
        return x, y, action_index

    def _deserialize_key(self, key: tuple[int, int, int]) -> tuple[StateKey, int]:
        x, y, action_index = key
        return (x, y), action_index
