from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from env import energy

VELOCITY_STRATEGY = st.floats(
    min_value=-1.5, max_value=1.5, allow_nan=False, allow_infinity=False
)
ANGULAR_STRATEGY = st.floats(
    min_value=-1.5, max_value=1.5, allow_nan=False, allow_infinity=False
)


@given(velocity=VELOCITY_STRATEGY, omega=ANGULAR_STRATEGY)
def test_step_energy_non_negative_and_bounded(velocity: float, omega: float) -> None:
    step_energy = energy.compute_step_energy(
        velocity=velocity, angular_velocity=omega, delta_t=1.0
    )
    assert step_energy >= 0.0, "step energy must never be negative"
    assert (
        step_energy <= energy.MAX_STEP_ENERGY
    ), "step energy should respect configured upper bound"


@given(
    path_length=st.floats(min_value=0.0, max_value=200.0),
    turns=st.integers(min_value=0, max_value=200),
)
def test_target_energy_monotonic(path_length: float, turns: int) -> None:
    base = energy.estimate_target_energy(path_length=path_length, turn_count=turns)
    longer = energy.estimate_target_energy(
        path_length=path_length + 1.0, turn_count=turns
    )
    more_turns = energy.estimate_target_energy(
        path_length=path_length, turn_count=turns + 1
    )
    assert longer >= base, "longer paths should not reduce target energy"
    assert more_turns >= base, "additional turns should not reduce target energy"
