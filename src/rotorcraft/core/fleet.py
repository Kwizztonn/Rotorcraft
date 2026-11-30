"""Daily fleet size and mission cost factors [BellVFS2026RFP, §2.4].

Each aircraft flies at most 12 h per day; every sortie also spends 40 min
at the airport. M1 needs ceil(200 / 16) sorties and M2 ceil(200 / n_M2).
The fleet is the smallest number of aircraft whose daily plans (i M1 and j M2
sorties with i t_1 + j t_2 <= 12 h) cover all sorties, found by a breadth-
first search over aircraft count [Team3Rev2].
"""

import math
from dataclasses import dataclass
from itertools import product

from rotorcraft.common.constants import (
    AIRPORT_TURN_S,
    DAILY_PAX_PER_MISSION,
    FPSO_IDLE_S,
    OPERATING_DAY_S,
)
from rotorcraft.common.exceptions import SizingError

__all__ = ["FleetPlan", "plan_fleet"]

_MAX_SORTIES_PER_TYPE = 6


@dataclass(frozen=True)
class FleetPlan:
    """Daily operation summary."""

    sorties: tuple[int, int]
    cycle_s: tuple[float, float]
    aircraft: int
    plans: tuple[tuple[int, int], ...]
    fuel_per_day_kg: float
    flight_hours_per_day: float


def plan_fleet(
    trip_s: tuple[float, float], trip_fuel_kg: tuple[float, float], m2_pax: int
) -> FleetPlan:
    """Minimum fleet for 200 passengers per day on each mission.

    Parameters
    ----------
    trip_s : tuple[float, float]
        Block time of one M1 and one M2 sortie (including the 15 min on deck), s.
    trip_fuel_kg : tuple[float, float]
        Trip fuel of one M1 and one M2 sortie (reserves not burnt), kg.
    m2_pax : int
        Mission 2 passengers per sortie.
    """
    if m2_pax <= 0:
        raise SizingError("Mission 2 carries no passengers")
    need = (math.ceil(DAILY_PAX_PER_MISSION / 16), math.ceil(DAILY_PAX_PER_MISSION / m2_pax))
    cycle = (trip_s[0] + AIRPORT_TURN_S, trip_s[1] + AIRPORT_TURN_S)
    plans = [
        (i, j)
        for i, j in product(range(_MAX_SORTIES_PER_TYPE + 1), repeat=2)
        if i + j > 0 and i * cycle[0] + j * cycle[1] <= OPERATING_DAY_S
    ]
    states: dict[tuple[int, int], list[tuple[int, int]]] = {(0, 0): []}
    for _ in range(sum(need)):
        nxt: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for (a, b), used in states.items():
            for i, j in plans:
                nxt.setdefault((min(a + i, need[0]), min(b + j, need[1])), [*used, (i, j)])
        if need in nxt:
            chosen = nxt[need]
            return FleetPlan(
                need,
                cycle,
                len(chosen),
                tuple(chosen),
                need[0] * trip_fuel_kg[0] + need[1] * trip_fuel_kg[1],
                sum(n * (t - FPSO_IDLE_S) for n, t in zip(need, trip_s, strict=True)) / 3600.0,
            )
        states = nxt
    raise SizingError("no fleet plan covers the daily sorties")
