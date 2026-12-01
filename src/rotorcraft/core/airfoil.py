"""Section polar surrogate for the main rotor blade (Rev2).

A piecewise analytic polar, not digitised wind-tunnel data. The static
maximum lift coefficient is anchored at M = 0.40 to the SC1095 mean
(C_l,max = 1.19); each station adds its airfoil's offset (SC1094 R8: 1.30)
[Bousman2003, Tables 7-10]. Lift slope uses the Prandtl-Glauert factor
[Leishman2006, Ch. 7], frozen above M = 0.62. Drag is C_d0 + C_d2 C_l^2 plus a
post-stall and a wave-drag term (M_n > M_dd). Per-station properties
(``Sections``) come from the blade mesh: C_l,max offset, drag-divergence Mach
and the normal-Mach factor cos(Lambda) of a swept tip (``blade_design``);
every compressibility term uses M_n = M cos(Lambda).
"""

import math
from typing import NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    POLAR_CLMAX,
    POLAR_CLMAX_MACH,
    POLAR_LIFT_SLOPE_PER_RAD,
    POLAR_NEGATIVE_STALL_RATIO,
    POLAR_PG_MACH_CAP,
    POLAR_POST_STALL_DRAG,
    POLAR_POST_STALL_LIFT_LOSS,
    POLAR_WAVE_DRAG_COEFF,
    POLAR_WAVE_DRAG_EXPONENT,
    POLAR_ZERO_LIFT_DEG,
)
from rotorcraft.common.types import FloatArray

__all__ = ["SectionCoefficients", "Sections", "section_polar", "static_clmax"]


class Sections(NamedTuple):
    """Per-station section properties (arrays broadcastable to the solver grid).

    Attributes
    ----------
    clmax_offset : FloatArray
        C_l,max(M) shift against the SC1095 curve.
    mdd : FloatArray
        Drag-divergence Mach number.
    mach_factor : FloatArray
        Normal-Mach factor cos(Lambda) (1 where unswept).
    """

    clmax_offset: FloatArray
    mdd: FloatArray
    mach_factor: FloatArray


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


def static_clmax(mach: FloatArray, offset: FloatArray, lift_factor: float = 1.0) -> FloatArray:
    """Return the static C_l,max(M) of the surrogate polar plus the station offset.

    Parameters
    ----------
    mach : FloatArray
        Normal Mach number.
    offset : FloatArray
        Airfoil C_l,max offset against the SC1095 curve (broadcastable).
    lift_factor : float
        Multiplier for sensitivity studies (1 = nominal).
    """
    base = np.interp(mach, POLAR_CLMAX_MACH, POLAR_CLMAX)
    return np.asarray((base + offset) * lift_factor, dtype=np.float64)


def section_polar(
    alpha_rad: FloatArray,
    mach: FloatArray,
    sections: Sections,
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
    sections : Sections
        Per-station C_l,max offset, M_dd and normal-Mach factor.
    cd0, cd2 : float
        Profile drag constants, C_d = C_d0 + C_d2 C_l^2 below stall.
    lift_factor : float
        C_l,max multiplier.

    Returns
    -------
    SectionCoefficients
        C_l = a0 / sqrt(1 - M_n^2) (alpha - alpha0), clipped at the static limit.
    """
    m_n = mach * sections.mach_factor
    slope = POLAR_LIFT_SLOPE_PER_RAD / np.sqrt(1.0 - np.minimum(m_n, POLAR_PG_MACH_CAP) ** 2)
    clmax = static_clmax(m_n, sections.clmax_offset, lift_factor)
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
        + POLAR_WAVE_DRAG_COEFF * np.maximum(m_n - sections.mdd, 0.0) ** POLAR_WAVE_DRAG_EXPONENT
    )
    return SectionCoefficients(cl, cd, ratio, clmax)
