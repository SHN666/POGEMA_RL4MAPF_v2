from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu


@dataclass(frozen=True)
class SummaryResult:
    experiment: str
    metric: str
    mean: float
    std: float
    median: float
    count: int


def load_metrics(paths: Iterable[str | Path]) -> pd.DataFrame:
    frames = []
    for path in paths:
        p = Path(path)
        if not p.exists():
            continue
        frames.append(pd.read_json(p, lines=True))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def summarize_metrics(
    df: pd.DataFrame, metric: str, group_by: str = "experiment"
) -> list[SummaryResult]:
    if df.empty:
        return []
    results: list[SummaryResult] = []
    for experiment, group in df.groupby(group_by):
        values = group[metric].dropna().to_numpy()
        if values.size == 0:
            continue
        results.append(
            SummaryResult(
                experiment=str(experiment),
                metric=metric,
                mean=float(np.mean(values)),
                std=float(np.std(values, ddof=1)) if values.size > 1 else 0.0,
                median=float(np.median(values)),
                count=int(values.size),
            )
        )
    return results


def mann_whitney_test(
    series_a: Sequence[float], series_b: Sequence[float]
) -> dict[str, float]:
    if not series_a or not series_b:
        return {"u_statistic": 0.0, "p_value": 1.0}
    statistic, p_value = mannwhitneyu(series_a, series_b, alternative="two-sided")
    return {"u_statistic": float(statistic), "p_value": float(p_value)}
