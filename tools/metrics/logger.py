from __future__ import annotations

from datetime import datetime, timezone
UTC = timezone.utc
from pathlib import Path
from typing import Any, Dict, Iterable

from tools.metrics.writer import MetricsWriter


class EpisodeMetricsLogger:
    """Emit normalized metrics records to JSONL using the shared schema."""

    def __init__(self, path: str | Path):
        self._writer = MetricsWriter(path)

    def log(
        self,
        *,
        episode: int,
        seed: int,
        agent_id: int,
        total_energy: float,
        energy_target: float,
        reward_sum: float,
        collisions: int,
        wait_time: float,
        stops: int,
        ram_reserve_rate: float,
        ram_queue_avg: float,
        congestion_index: float,
        epsilon: float,
        mmp_penalty: float,
        residual_error: float = 0.0,
        experiment: str | None = None,
        notes: str | None = None,
    ) -> None:
        record = {
            "episode": episode,
            "seed": seed,
            "agent_id": agent_id,
            "total_energy": total_energy,
            "energy_target": energy_target,
            "reward_sum": reward_sum,
            "collisions": collisions,
            "wait_time": wait_time,
            "stops": stops,
            "ram_reserve_rate": ram_reserve_rate,
            "ram_queue_avg": ram_queue_avg,
            "congestion_index": congestion_index,
            "epsilon": epsilon,
            "mmp_penalty": mmp_penalty,
            "residual_error": residual_error,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        if experiment is not None:
            record["experiment"] = experiment
        if notes:
            record["notes"] = notes
        self._writer.write(record)

    def close(self) -> None:
        self._writer.close()

    def __enter__(self) -> "EpisodeMetricsLogger":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
