from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from ppe.ram.reservation_board import ReservationBoard

CELL_STRATEGY = st.tuples(st.integers(0, 10), st.integers(0, 10))
TIME_STRATEGY = st.integers(0, 120)
AGENT_STRATEGY = st.integers(1, 32)


@given(cell=CELL_STRATEGY, timestep=TIME_STRATEGY, first_agent=AGENT_STRATEGY)
def test_reservation_board_prevents_double_booking(cell, timestep, first_agent) -> None:
    board = ReservationBoard(reservation_horizon=64)
    assert board.reserve(cell, timestep, first_agent)
    second_agent = (first_agent % 32) + 1
    assert not board.reserve(cell, timestep, second_agent)
    board.release(cell, timestep, first_agent)
    assert board.reserve(cell, timestep, second_agent)


@given(
    cell=CELL_STRATEGY,
    timestep=TIME_STRATEGY,
    agents=st.lists(AGENT_STRATEGY, min_size=2, max_size=5, unique=True),
)
def test_reservation_board_maintains_queue_fifo(cell, timestep, agents) -> None:
    board = ReservationBoard(reservation_horizon=64)
    leader, *followers = agents
    assert board.reserve(cell, timestep, leader)
    for agent_id in followers:
        assert not board.reserve(cell, timestep, agent_id)
    snapshot = board.query(cell, timestep)
    assert snapshot["reserved_by"] == leader
    assert snapshot["queue"] == followers
    board.release(cell, timestep, leader)
    snapshot_after = board.query(cell, timestep)
    if followers:
        assert snapshot_after["reserved_by"] == followers[0]
        assert snapshot_after["queue"] == followers[1:]
