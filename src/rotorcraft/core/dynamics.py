"""Blade dynamics screens for the graduate rotor task [BellVFS2026RFP, §2.5].

Rigid articulated blade with hinge offset e = r_h / R and uniform mass:

* flap frequency  nu_beta = sqrt(1 + 3 e / (2 (1 - e)))   [per rev],
* lag frequency   nu_zeta = sqrt(3 e / (2 (1 - e)))       [per rev],

[Leishman2006, Ch. 4; Johnson2013]. Lock number
gamma = rho a c R^4 / I_b. Hub moment stiffness of an offset-hinge rotor,
K_beta = (N_b / 2) e R Omega^2 S_beta with S_beta = m_b (R - e R) / 2 (first
mass moment about the hinge). Elastic (bending, torsion) modes need the
section stiffness model and are not computed here.
"""

import math
from typing import NamedTuple

import numpy as np

from rotorcraft.common.types import FloatArray

__all__ = ["RigidModes", "fan_plot", "hub_stiffness_nm_rad", "lock_number", "rigid_modes"]


class RigidModes(NamedTuple):
    """Rigid flap and lag frequencies, per rev."""

    flap_per_rev: float
    lag_per_rev: float


def rigid_modes(hinge_offset: float) -> RigidModes:
    """Flap and lag natural frequencies of a uniform articulated blade, per rev."""
    term = 3.0 * hinge_offset / (2.0 * (1.0 - hinge_offset))
    return RigidModes(math.sqrt(1.0 + term), math.sqrt(term))


def lock_number(
    density: float, lift_slope: float, chord_m: float, radius_m: float, inertia_kg_m2: float
) -> float:
    """Lock number gamma = rho a c R^4 / I_b (aerodynamic over inertial flap moments)."""
    return density * lift_slope * chord_m * radius_m**4 / inertia_kg_m2


def hub_stiffness_nm_rad(
    blades: int, hinge_offset: float, radius_m: float, omega: float, blade_mass_kg: float
) -> float:
    """Hub moment per radian of cyclic flapping, K_beta = (N_b/2) e R Omega^2 S_beta, N m/rad."""
    s_beta = blade_mass_kg * radius_m * (1.0 - hinge_offset) / 2.0
    return blades / 2.0 * hinge_offset * radius_m * omega**2 * s_beta


def fan_plot(modes: RigidModes, rotor_hz: FloatArray) -> dict[str, FloatArray]:
    """Rotating frequencies (Hz) of the rigid modes over a rotor-speed range.

    The hinge-offset frequencies scale with Omega, so each mode is a ray of
    slope nu on the fan plot; per-rev excitation lines n Omega are added by
    the caller.
    """
    return {"flap": modes.flap_per_rev * rotor_hz, "lag": modes.lag_per_rev * rotor_hz}


def per_rev_lines(rotor_hz: FloatArray, harmonics: int) -> FloatArray:
    """Excitation frequencies n Omega for n = 1..harmonics, Hz (rows = n)."""
    return np.outer(np.arange(1, harmonics + 1), rotor_hz)
