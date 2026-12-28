"""Energy check of the landing-gear stroke (SI units: m; loads over the static load).

Drop test rule [CFR14Part29, 29.725]: the gear takes the energy of a free drop
from height h while the rotor carries L times the weight. With the vertical
travel d and the strut efficiency eta,

    W h + (1 - L) W d = eta n_g W d,   so   n_g = (h / d + 1 - L) / eta,

n_g the peak ground load over the static load. The limit inertia load factor is
n = n_g + L. The tyre deflection is left out, which gives a higher load.
"""

from typing import NamedTuple

from rotorcraft.common.constants import (
    DROP_HEIGHT_M,
    DROP_ROTOR_LIFT_RATIO,
    MAIN_GEAR_STROKE_M,
    OLEO_EFFICIENCY,
    RESERVE_DROP_FACTOR,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["GearDrop", "gear_drop", "ground_load_factor"]


class GearDrop(NamedTuple):
    """Peak ground load over static load in both drops, and the inertia load factor."""

    limit: float
    reserve: float
    inertia: float


def ground_load_factor(drop_m: float, lift_ratio: float, stroke_m: float) -> float:
    """Peak ground load over the static load that absorbs the drop within the stroke."""
    if not (drop_m >= 0.0 and 0.0 <= lift_ratio <= 1.0 and stroke_m > 0.0):
        raise ModelInputError(f"invalid drop: {drop_m} m, lift {lift_ratio}, stroke {stroke_m} m")
    return (drop_m / stroke_m + 1.0 - lift_ratio) / OLEO_EFFICIENCY


def gear_drop() -> GearDrop:
    """Limit and reserve-energy drop of the main gear at the team stroke."""
    limit = ground_load_factor(DROP_HEIGHT_M, DROP_ROTOR_LIFT_RATIO, MAIN_GEAR_STROKE_M)
    reserve = ground_load_factor(
        RESERVE_DROP_FACTOR * DROP_HEIGHT_M,
        min(1.0, RESERVE_DROP_FACTOR * DROP_ROTOR_LIFT_RATIO),
        MAIN_GEAR_STROKE_M,
    )
    return GearDrop(limit, reserve, limit + DROP_ROTOR_LIFT_RATIO)
