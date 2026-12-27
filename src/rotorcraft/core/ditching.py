"""Emergency float sizing for the ditching case (SI: kg, m, m^3).

Static equilibrium in calm water [BellVFS2026RFP, §2.4]: the floats alone
carry the aircraft mass plus a reserve r, V = (1 + r) m / rho_fw, with r = 25 %
excess buoyancy in fresh water at maximum weight [FAAAC29-2C, MG 10-4, item 5];
the lighter fresh water needs 2.5 % more volume than the sea. The hull
buoyancy comes on top. The float pairs share V so that the centre of buoyancy
lies under the CG,

    V_nose x_nose + V_sponson x_sponson = V x_cg,

with x the float-centre stations. Each float is a cylinder of the bay length
L, so its diameter is sqrt(4 V_side / (pi L)) (Archimedes; moment balance).
"""

import math
from typing import NamedTuple

from rotorcraft.common.constants import (
    FLOAT_BOTTLE_FILL_K,
    FLOAT_BOTTLE_PRESSURE_PA,
    FLOAT_GAS_COLD_K,
    FLOAT_PACK_RATIO,
    FLOAT_PRESSURE_PA,
    FLOAT_RESERVE_BUOYANCY,
    FRESH_WATER_DENSITY_KG_M3,
    NITROGEN_Z_BOTTLE,
    NOSE_FLOAT_X_M,
    SPONSON_FLOAT_X_M,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["FloatSizing", "bottle_gas_m3", "size_floats", "stowed_float_pack_m3"]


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
    total = (1.0 + FLOAT_RESERVE_BUOYANCY) * mass_kg / FRESH_WATER_DENSITY_KG_M3
    sponson = total * (x_cg_m - x_n) / (x_s - x_n)
    nose = total - sponson

    def diameter(pair_m3: float, bay: tuple[float, float]) -> float:
        return math.sqrt(4.0 * pair_m3 / 2.0 / (math.pi * (bay[1] - bay[0])))

    return FloatSizing(
        total, nose, sponson, diameter(nose, NOSE_FLOAT_X_M), diameter(sponson, SPONSON_FLOAT_X_M)
    )


def stowed_float_pack_m3(volume_m3: float) -> float:
    """Stowed volume of one float in its pod, without the bottles, m^3.

    Inflated volume times the CH-46 pod-envelope ratio of 0.0294 [Boeing1981HEFS].
    """
    if not volume_m3 > 0.0:
        raise ModelInputError(f"float volume must be positive: {volume_m3}")
    return volume_m3 * FLOAT_PACK_RATIO


def bottle_gas_m3(volume_m3: float) -> float:
    """Gas volume of the bottle that inflates one float on a cold day, m^3.

    Nitrogen mass balance: the bottle, filled at 21 degC with density rho_b = p_b / (Z R T),
    ends at the float density rho_f = p_f / (R T_cold), so V_b = V rho_f / (rho_b - rho_f).
    Z of nitrogen from [Bell2014]; the gas is assumed to reach the cold ambient temperature.
    """
    if not volume_m3 > 0.0:
        raise ModelInputError(f"float volume must be positive: {volume_m3}")
    ratio = (FLOAT_PRESSURE_PA / FLOAT_GAS_COLD_K) / (
        FLOAT_BOTTLE_PRESSURE_PA / (NITROGEN_Z_BOTTLE * FLOAT_BOTTLE_FILL_K)
    )
    return volume_m3 * ratio / (1.0 - ratio)
