from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Tuple

import torch
from torch import nn
from torch.optim import Adam


class ResidualNetwork(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.net(features)


@dataclass
class EnergyResidual:
    hidden_size: int
    lr: float
    device: torch.device = torch.device("cpu")

    def __post_init__(self) -> None:
        self.model = ResidualNetwork(input_dim=6, hidden_dim=self.hidden_size).to(
            self.device
        )
        self.optimizer = Adam(self.model.parameters(), lr=self.lr)
        self.loss_fn = nn.MSELoss()

    def predict(self, features: Dict[str, float]) -> float:
        tensor = self._tensorize(features).to(self.device)
        with torch.no_grad():
            residual = self.model(tensor)
        return float(residual.item())

    def update(self, batch: Iterable[Dict[str, float]]) -> Dict[str, float]:
        features, targets = self._build_batch(batch)
        if features.size(0) == 0:
            return {"loss": 0.0}
        preds = self.model(features)
        loss = self.loss_fn(preds, targets)
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
        self.optimizer.step()
        return {"loss": float(loss.item())}

    def _tensorize(self, features: Dict[str, float]) -> torch.Tensor:
        vector = torch.tensor(
            [
                features.get("path_length", 0.0),
                features.get("turn_count", 0.0),
                features.get("wait_time_est", 0.0),
                features.get("historical_residual", 0.0),
                features.get("stops", 0.0),
                features.get("velocity_variance", 0.0),
            ],
            dtype=torch.float32,
        )
        return vector.unsqueeze(0)

    def _build_batch(
        self, batch: Iterable[Dict[str, float]]
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        features_list = []
        targets_list = []
        for record in batch:
            target = record.get("residual", 0.0)
            features_list.append(
                [
                    record.get("path_length", 0.0),
                    record.get("turn_count", 0.0),
                    record.get("wait_time_est", 0.0),
                    record.get("historical_residual", 0.0),
                    record.get("stops", 0.0),
                    record.get("velocity_variance", 0.0),
                ]
            )
            targets_list.append([target])
        if not features_list:
            return torch.empty(0, 6, dtype=torch.float32), torch.empty(
                0, 1, dtype=torch.float32
            )
        features_tensor = torch.tensor(features_list, dtype=torch.float32).to(
            self.device
        )
        targets_tensor = torch.tensor(targets_list, dtype=torch.float32).to(self.device)
        return features_tensor, targets_tensor
