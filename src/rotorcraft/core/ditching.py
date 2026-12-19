"""Emergency float sizing for the ditching case (SI: kg, m, m^3).

Static equilibrium in calm water [BellVFS2026RFP, §2.4]: the floats alone
carry the aircraft mass plus a reserve r, V = (1 + r) m / rho_sw, with r = 25 %
excess buoyancy (FAA AC 29-2C guidance, secondary quote, UNVERIFIED); the hull
buoyancy comes on top. The float pairs share V so that the centre of buoyancy
lies under the CG,

    V_nose x_nose + V_sponson x_sponson = V x_cg,

with x the float-centre stations. Each float is a cylinder of the bay length
L, so its diameter is sqrt(4 V_side / (pi L)) (Archimedes; moment balance).
"""

import math
from typing import NamedTuple

from rotorcraft.common.constants import (
    FLOAT_RESERVE_BUOYANCY,
    NOSE_FLOAT_X_M,
    SEAWATER_DENSITY_KG_M3,
    SPONSON_FLOAT_X_M,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["FloatSizing", "size_floats"]


class FloatSizing(NamedTuple):
    """Float volumes (both sides of a pair) and per-float diameters."""

    total_m3: float
    nose_m3: float
    sponson_m3: float
    nose_diameter_m: float
    sponson_diameter_m: float


def size_floats(mass_kg: float, x_cg_m: float) -> FloatSizing:
    """Split the displaced volume between the nose and sponson float pairs."""
    x_n, x_s = (sum(NOSE_FLOAT_X_M) / 2.0, sum(SPONSON_FLOAT_X_M) / 2.0)
    if mass_kg <= 0.0 or not x_n < x_cg_m < x_s:
        raise ModelInputError(f"floats need m > 0 and the CG between them: {mass_kg}, {x_cg_m}")
    total = (1.0 + FLOAT_RESERVE_BUOYANCY) * mass_kg / SEAWATER_DENSITY_KG_M3
    sponson = total * (x_cg_m - x_n) / (x_s - x_n)
    nose = total - sponson

    def diameter(pair_m3: float, bay: tuple[float, float]) -> float:
        return math.sqrt(4.0 * pair_m3 / 2.0 / (math.pi * (bay[1] - bay[0])))

    return FloatSizing(
        total, nose, sponson, diameter(nose, NOSE_FLOAT_X_M), diameter(sponson, SPONSON_FLOAT_X_M)
    )
