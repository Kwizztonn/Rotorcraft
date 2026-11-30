"""Section polar surrogate for the main rotor blade (Rev2).

A piecewise analytic polar, not digitised wind-tunnel data. The static
maximum lift coefficient is anchored at M = 0.40 to the SC1095 mean
(C_l,max = 1.19) and, mid-span, to the SC1094 R8 mean (1.30)
[Bousman2003, Tables 7-10]. Lift slope uses the Prandtl-Glauert factor
[Leishman2006, Ch. 7], frozen above M = 0.62. Drag is C_d0 + C_d2 C_l^2 plus a
post-stall and a wave-drag term (M > M_dd).
"""

import math
from typing import NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    POLAR_CLMAX,
    POLAR_CLMAX_MACH,
    POLAR_DRAG_DIVERGENCE_MACH,
    POLAR_LIFT_SLOPE_PER_RAD,
    POLAR_MIDSPAN_CLMAX_BONUS,
    POLAR_NEGATIVE_STALL_RATIO,
    POLAR_PG_MACH_CAP,
    POLAR_POST_STALL_DRAG,
    POLAR_POST_STALL_LIFT_LOSS,
    POLAR_WAVE_DRAG_COEFF,
    POLAR_WAVE_DRAG_EXPONENT,
    POLAR_ZERO_LIFT_DEG,
)
from rotorcraft.common.types import FloatArray

__all__ = ["SectionCoefficients", "section_polar", "static_clmax"]


class SectionCoefficients(NamedTuple):
    """Section coefficients on the blade mesh.

    Attributes
    ----------
    cl, cd : FloatArray
        Lift and drag coefficients.
    stall_ratio : FloatArray
        Demanded |C_l| over the static limit, f = C_l / C_l,max(M).
    clmax : FloatArray
        Static maximum lift coefficient at the local Mach number.
    """

    cl: FloatArray
    cd: FloatArray
    stall_ratio: FloatArray
    clmax: FloatArray


def static_clmax(mach: FloatArray, radial: FloatArray, lift_factor: float = 1.0) -> FloatArray:
    """Return the static C_l,max(M, r/R) of the surrogate polar.

    Parameters
    ----------
    mach : FloatArray
        Local Mach number.
    radial : FloatArray
        Radial station r/R (same shape or broadcastable).
    lift_factor : float
        Multiplier for sensitivity studies (1 = nominal).
    """
    mid = np.clip((radial - 0.28) / 0.22, 0.0, 1.0) * (
        1.0 - 0.45 * np.clip((radial - 0.88) / 0.12, 0.0, 1.0)
    )
    base = np.interp(mach, POLAR_CLMAX_MACH, POLAR_CLMAX)
    return np.asarray((base + POLAR_MIDSPAN_CLMAX_BONUS * mid) * lift_factor, dtype=np.float64)


def section_polar(
    alpha_rad: FloatArray,
    mach: FloatArray,
    radial: FloatArray,
    cd0: float,
    cd2: float,
    lift_factor: float = 1.0,
) -> SectionCoefficients:
    """Evaluate the surrogate polar.

    Parameters
    ----------
    alpha_rad : FloatArray
        Section angle of attack, rad.
    mach : FloatArray
        Local Mach number.
    radial : FloatArray
        Radial station r/R.
    cd0, cd2 : float
        Profile drag constants, C_d = C_d0 + C_d2 C_l^2 below stall.
    lift_factor : float
        C_l,max multiplier.

    Returns
    -------
    SectionCoefficients
        C_l = a0 / sqrt(1 - M^2) (alpha - alpha0), clipped at the static limit.
    """
    slope = POLAR_LIFT_SLOPE_PER_RAD / np.sqrt(1.0 - np.minimum(mach, POLAR_PG_MACH_CAP) ** 2)
    clmax = static_clmax(mach, radial, lift_factor)
    cl_demand = slope * (alpha_rad - math.radians(POLAR_ZERO_LIFT_DEG))
    limit = np.where(cl_demand >= 0.0, clmax, POLAR_NEGATIVE_STALL_RATIO * clmax)
    ratio = np.abs(cl_demand) / limit
    excess = np.clip(ratio - 1.0, 0.0, 1.0)
    cl = np.clip(cl_demand, -POLAR_NEGATIVE_STALL_RATIO * clmax, clmax) * (
        1.0 - POLAR_POST_STALL_LIFT_LOSS * excess
    )
    cd = (
        cd0
        + cd2 * cl**2
        + POLAR_POST_STALL_DRAG * excess**2
        + POLAR_WAVE_DRAG_COEFF
        * np.maximum(mach - POLAR_DRAG_DIVERGENCE_MACH, 0.0) ** POLAR_WAVE_DRAG_EXPONENT
    )
    return SectionCoefficients(cl, cd, ratio, clmax)
