from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MicroMotionPenalty:
    lambda_turn: float
    lambda_stop: float
    velocity_threshold: float

    def compute(
        self, velocity: float, angular_velocity: float, stop_delta: int
    ) -> float:
        penalty = self.lambda_turn * abs(angular_velocity)
        if abs(velocity) <= self.velocity_threshold:
            penalty += self.lambda_stop * stop_delta
        return penalty
