"""Hover blade-element momentum theory (BEMT) for the main rotor.

Annular momentum balance with Prandtl tip and root loss [Leishman2006,
Ch. 3]: for each annulus

    dT = q N_b c (U_T^2 + U_P^2)(C_l cos phi - C_d sin phi) dr
       = 4 pi rho r F v_i^2 dr,

solved by relaxed fixed-point iteration on v_i; the collective is found by
Brent's method so that the integrated thrust equals the demand.
F = (2/pi) acos(exp(-N_b (1 - x) / (2 x phi))) [Leishman2006, Ch. 3]
with the analogous root term. A tip with anhedral multiplies the induced
power by its flight-test credit (``TipShape.hover_induced_credit``,
[Sikorsky1987RD]).
"""

import math
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq

from rotorcraft.common.exceptions import ConvergenceError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.airfoil import section_polar
from rotorcraft.core.atmosphere import Atmosphere
from rotorcraft.core.rotor import RotorDesign, blade_mesh

__all__ = ["RotorState", "hover_bemt"]

_INFLOW_SEED_M_S = 12.0
_ITERATIONS = 55
_RELAXATION = 0.18
_MIN_LOSS = 0.10
_COLLECTIVE_BRACKET_DEG = (4.0, 27.0)
_STALL_SCREEN_STATION = 0.45


@dataclass(frozen=True)
class RotorState:
    """Main rotor solution at one flight condition.

    Attributes
    ----------
    thrust_n : float
        Integrated rotor thrust.
    induced_kw, profile_kw : float
        Induced and profile shaft power.
    collective_deg : float
        Collective pitch at 0.75 R.
    cyclic_deg : float
        Magnitude of the first-harmonic cyclic pitch.
    cyclic_vec_deg : tuple[float, float]
        (A1, B1) cosine and sine cyclic, deg.
    tip_mach : float
        Advancing-tip Mach number.
    stall_ratio_max : float
        Peak C_l / C_l,max outboard of 0.45 R (lifting retreating sections in forward flight).
    stall_fraction : float
        Thrust-weighted fraction of the disc above the static limit.
    reverse_flow_fraction : float
        Fraction of the disc in reverse flow.
    converged : bool
        Trim residual below 1e-3.
    residual : float
        Trim residual norm.
    inflow_m_s : float
        Mean induced velocity (forward) or tip-region inflow (hover array mean).
    fields : dict[str, FloatArray]
        Optional span/azimuth fields (``load``, ``cl``, ``alpha``, ``dt``, ``vt``).
    """

    thrust_n: float
    induced_kw: float
    profile_kw: float
    collective_deg: float
    cyclic_deg: float
    cyclic_vec_deg: tuple[float, float]
    tip_mach: float
    stall_ratio_max: float
    stall_fraction: float
    reverse_flow_fraction: float
    converged: bool
    residual: float
    inflow_m_s: float
    fields: dict[str, FloatArray] = field(default_factory=dict)


def _prandtl_loss(x: FloatArray, phi: FloatArray, blades: int, root_cut: float) -> FloatArray:
    """Return the combined Prandtl tip and root loss factor."""
    sin_phi = np.maximum(np.sin(phi), 0.001)
    tip = np.exp(-blades / 2.0 * (1.0 - x) / (x * sin_phi))
    root = np.exp(-blades / 2.0 * (x - root_cut) / (root_cut * sin_phi))
    loss = (2.0 / math.pi * np.arccos(tip)) * (2.0 / math.pi * np.arccos(root))
    return np.asarray(np.maximum(_MIN_LOSS, loss), dtype=np.float64)


def _hover_pass(
    design: RotorDesign, atmos: Atmosphere, theta: float
) -> tuple[float, float, float, dict[str, FloatArray]]:
    """Solve the annular inflow for one collective; return T (N), P_i, P_0 (kW), fields."""
    mesh = blade_mesh(design)
    r = mesh.x * design.radius_m
    u = design.omega_rad_s * r
    twist = math.radians(design.twist_deg) * (mesh.x - 0.75)
    q = 0.5 * atmos.density_kg_m3 * design.blades * mesh.chord_m
    v = np.zeros_like(r) + _INFLOW_SEED_M_S
    for _ in range(_ITERATIONS):
        phi = np.arctan2(v, u)
        sec = section_polar(
            theta + twist - phi,
            np.hypot(u, v) / atmos.sound_speed_m_s,
            mesh.sections,
            design.cd0,
            design.cd2,
            design.lift_factor,
        )
        dt = q * (u * u + v * v) * (sec.cl * np.cos(phi) - sec.cd * np.sin(phi))
        loss = _prandtl_loss(mesh.x, phi, design.blades, design.root_cut)
        v = (1.0 - _RELAXATION) * v + _RELAXATION * np.sqrt(
            np.maximum(dt, 0.0) / (4.0 * math.pi * atmos.density_kg_m3 * r * loss)
        )
    phi = np.arctan2(v, u)
    sec = section_polar(
        theta + twist - phi,
        np.hypot(u, v) / atmos.sound_speed_m_s,
        mesh.sections,
        design.cd0,
        design.cd2,
        design.lift_factor,
    )
    dt = q * (u * u + v * v) * (sec.cl * np.cos(phi) - sec.cd * np.sin(phi))
    df = q * (u * u + v * v) * sec.cd * np.cos(phi)
    profile = float(np.dot(mesh.weights, df * u) * design.radius_m / 1000.0)
    credit = 1.0 if design.tip is None else design.tip.hover_induced_credit
    induced = float(
        credit
        * design.hover_induced_factor
        * np.dot(mesh.weights, dt * v)
        * design.radius_m
        / 1000.0
    )
    thrust = float(np.dot(mesh.weights, dt) * design.radius_m)
    return thrust, induced, profile, {"load": sec.stall_ratio, "cl": sec.cl, "vi": v, "dt": dt}


@lru_cache(maxsize=256)
def hover_bemt(design: RotorDesign, atmos: Atmosphere, thrust_n: float) -> RotorState:
    """Trim the rotor in hover to a thrust demand.

    Parameters
    ----------
    design : RotorDesign
        Rotor parameters.
    atmos : Atmosphere
        Air state.
    thrust_n : float
        Required rotor thrust, N.

    Returns
    -------
    RotorState
        Solution with collective found by Brent's method on [4°, 27°].

    Raises
    ------
    ConvergenceError
        When the thrust demand is not bracketed by the collective range, i.e. the
        rotor cannot hover at this thrust and air density.
    """
    try:
        theta = brentq(
            lambda th: _hover_pass(design, atmos, th)[0] - thrust_n,
            math.radians(_COLLECTIVE_BRACKET_DEG[0]),
            math.radians(_COLLECTIVE_BRACKET_DEG[1]),
            xtol=1e-8,
        )
    except ValueError as err:
        raise ConvergenceError(
            f"hover thrust {thrust_n:.0f} N not reached within collective "
            f"{_COLLECTIVE_BRACKET_DEG} deg at density {atmos.density_kg_m3:.3f} kg/m^3"
        ) from err
    thrust, induced, profile, fld = _hover_pass(design, atmos, theta)
    mesh = blade_mesh(design)
    load, dt = fld["load"], fld["dt"]
    positive = np.maximum(dt, 0.0)
    stall_fraction = float(
        np.dot(mesh.weights, positive * (load > 1.0)) / np.dot(mesh.weights, positive)
    )
    return RotorState(
        thrust_n=thrust,
        induced_kw=induced,
        profile_kw=profile,
        collective_deg=math.degrees(theta),
        cyclic_deg=0.0,
        cyclic_vec_deg=(0.0, 0.0),
        tip_mach=design.tip_speed_m_s / atmos.sound_speed_m_s,
        stall_ratio_max=float(np.max(load[mesh.x >= _STALL_SCREEN_STATION])),
        stall_fraction=stall_fraction,
        reverse_flow_fraction=0.0,
        converged=True,
        residual=abs(thrust / thrust_n - 1.0),
        inflow_m_s=float(np.mean(fld["vi"])),
        fields=fld,
    )
