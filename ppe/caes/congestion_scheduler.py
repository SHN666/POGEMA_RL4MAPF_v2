from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CongestionScheduler:
    epsilon_min: float
    epsilon_max: float
    alpha: float
    beta: float
    kappa: float

    def update(
        self, congestion_index: float, ram_fail_rate: float, current_epsilon: float
    ) -> float:
        congestion_index = max(0.0, congestion_index)
        ram_fail_rate = max(0.0, min(1.0, ram_fail_rate))
        new_epsilon = self.epsilon_min + self.kappa * (
            self.alpha * congestion_index + self.beta * ram_fail_rate
        )
        return max(self.epsilon_min, min(self.epsilon_max, new_epsilon))
