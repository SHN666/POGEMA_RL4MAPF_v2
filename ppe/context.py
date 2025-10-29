from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from env.wrappers.ram import RAMController
from ppe.caes.congestion_scheduler import CongestionScheduler
from ppe.erl.energy_residual import EnergyResidual
from ppe.mmp.penalty import MicroMotionPenalty


@dataclass
class PPEModules:
    ram: Optional[RAMController] = None
    caes: Optional[CongestionScheduler] = None
    erl: Optional[EnergyResidual] = None
    mmp: Optional[MicroMotionPenalty] = None
