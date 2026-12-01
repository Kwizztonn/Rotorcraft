"""Blade dynamics screens for the graduate rotor task [BellVFS2026RFP, §2.5].

Rigid articulated blade with hinge offset e = r_h / R and uniform mass:

* flap frequency  nu_beta = sqrt(1 + 3 e / (2 (1 - e)))   [per rev],
* lag frequency   nu_zeta = sqrt(3 e / (2 (1 - e)))       [per rev],

[Leishman2006, Ch. 4; Johnson2013]. Lock number
gamma = rho a c R^4 / I_b. Hub moment stiffness of an offset-hinge rotor,
K_beta = (N_b / 2) e R Omega^2 S_beta with S_beta = m_b (R - e R) / 2 (first
mass moment about the hinge). Elastic (bending, torsion) modes need the
section stiffness model and are not computed here.

Trim attitude and flapping: the fuselage hangs below the hub and rotates until
the moment of the rotor force about the CG is balanced by the hub moment,
linearised in the attitude [Johnson2013, §6.21 and Fig. 6.28; Leishman2006,
Ch. 4]. With pendulum stiffness K_p = h F_z (h = hub height above the CG),
mast tilt tau (forward), thrust tilt alpha_T (forward) and the moment M_0 of
the rotor force at zero attitude (nose-up positive),

    theta = (M_0 + K_beta (tau - alpha_T)) / (K_beta + K_p),
    beta_aft = tau - alpha_T - theta,

and laterally phi = (M_0,roll + K_beta phi_T) / (K_beta + K_p),
beta_stbd = phi_T - phi (no lateral mast tilt). Fuselage and empennage
aerodynamic moments are neglected (exact in hover, an upper bound in cruise).
"""

import math
from typing import NamedTuple

from rotorcraft.core.aircraft import LevelFlight

__all__ = [
    "FlappingTrim",
    "RigidModes",
    "flapping_trim",
    "hub_stiffness_nm_rad",
    "lock_number",
    "rigid_modes",
]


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


class FlappingTrim(NamedTuple):
    """Fuselage attitude and flapping relative to the shaft, degrees.

    Attributes
    ----------
    pitch_deg : float
        Fuselage pitch attitude, nose up positive.
    roll_deg : float
        Fuselage roll attitude, starboard down positive.
    flap_aft_deg : float
        Tip-path plane tilted aft of the shaft (negative = forward).
    flap_starboard_deg : float
        Tip-path plane tilted to starboard of the shaft.
    """

    pitch_deg: float
    roll_deg: float
    flap_aft_deg: float
    flap_starboard_deg: float


def flapping_trim(
    state: LevelFlight, mast_tilt_deg: float, hub_stiffness: float, hub_above_cg_m: float
) -> FlappingTrim:
    """Solve the linearised hub-moment equilibrium for attitude and flapping.

    Parameters
    ----------
    state : LevelFlight
        Trimmed forces and the hub moments at zero attitude.
    mast_tilt_deg : float
        Forward shaft tilt relative to the fuselage vertical.
    hub_stiffness : float
        Hub moment per radian of flapping K_beta, N m/rad.
    hub_above_cg_m : float
        Hub height above the CG, m.
    """
    f_z = state.thrust_n * math.cos(math.radians(state.tilt_deg))
    den = hub_stiffness + hub_above_cg_m * f_z
    tau, a_t, p_t = (math.radians(x) for x in (mast_tilt_deg, state.pitch_deg, state.roll_deg))
    theta = (state.hub_pitch_moment_nm + hub_stiffness * (tau - a_t)) / den
    phi = (state.hub_roll_moment_nm + hub_stiffness * p_t) / den
    return FlappingTrim(
        math.degrees(theta),
        math.degrees(phi),
        math.degrees(tau - a_t - theta),
        math.degrees(p_t - phi),
    )
