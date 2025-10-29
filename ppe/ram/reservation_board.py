from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Iterable, Tuple

Cell = Tuple[int, int]


@dataclass
class ReservationMetrics:
    requests: int = 0
    successes: int = 0
    queue_lengths: list[int] = field(default_factory=list)

    def observe(self, queue_length: int, success: bool) -> None:
        self.requests += 1
        if success:
            self.successes += 1
        self.queue_lengths.append(queue_length)

    def snapshot(self) -> dict[str, float]:
        avg_queue = (
            sum(self.queue_lengths) / len(self.queue_lengths)
            if self.queue_lengths
            else 0.0
        )
        success_rate = self.successes / self.requests if self.requests else 0.0
        return {
            "requests": self.requests,
            "success_rate": success_rate,
            "avg_queue_length": avg_queue,
        }


class ReservationBoard:
    """Time-expanded reservation table to avoid AGV conflicts on critical cells."""

    def __init__(
        self,
        monitored_cells: Iterable[Cell] | None = None,
        reservation_horizon: int = 32,
    ):
        self._horizon = reservation_horizon
        self._reservations: Dict[tuple[Cell, int], int] = {}
        self._queues: Dict[tuple[Cell, int], Deque[int]] = {}
        self._metrics = ReservationMetrics()
        self._monitored = set(monitored_cells or [])

    def reserve(self, cell: Cell, timestep: int, agent_id: int) -> bool:
        key = self._normalize(cell, timestep)
        current = self._reservations.get(key)
        queue = self._queues.setdefault(key, deque())
        if current is None:
            self._reservations[key] = agent_id
            self._metrics.observe(len(queue), True)
            return True
        if current == agent_id:
            self._metrics.observe(len(queue), True)
            return True
        if agent_id not in queue:
            queue.append(agent_id)
        self._metrics.observe(len(queue), False)
        return False

    def release(self, cell: Cell, timestep: int, agent_id: int) -> None:
        key = self._normalize(cell, timestep)
        current = self._reservations.get(key)
        if current != agent_id:
            queue = self._queues.get(key)
            if queue and agent_id in queue:
                try:
                    queue.remove(agent_id)
                except ValueError:
                    pass
            return
        queue = self._queues.get(key, deque())
        if queue:
            next_agent = queue.popleft()
            self._reservations[key] = next_agent
        else:
            self._reservations.pop(key, None)

    def query(self, cell: Cell, timestep: int) -> dict[str, object]:
        key = self._normalize(cell, timestep)
        queue = list(self._queues.get(key, deque()))
        return {
            "reserved_by": self._reservations.get(key),
            "queue": queue,
            "queue_length": len(queue),
        }

    def metrics(self) -> dict[str, float]:
        return self._metrics.snapshot()

    def _normalize(self, cell: Cell, timestep: int) -> tuple[Cell, int]:
        if self._monitored and cell not in self._monitored:
            return cell, timestep
        clipped_time = max(0, min(timestep, self._horizon))
        return cell, clipped_time
