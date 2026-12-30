"""Advance ratio and Mach limits of the main rotor (SI units, angles in rad).

Definitions [Leishman2006, §5.4.3-5.4.4; Johnson2013, §8.4]: mu = V / (Omega R), local
Mach M = M_tip (r + mu sin psi) with M_tip = Omega R / a, advancing-tip Mach
M_AT = (1 + mu) M_tip. The rotor is caught between two limits: M_AT near the drag
divergence Mach number M_dd on the advancing side, and stall with reverse flow
(r < -mu sin psi, a circle of area mu^2 / 4 of the disc) on the retreating side.

The powers, stall ratio and local Mach field come from the trimmed blade-element
model; a swept tip is compared with M_dd through its normal Mach number M cos(Lambda).
"""

import math
from dataclasses import replace
from typing import Any, NamedTuple

import numpy as np
import numpy.typing as npt

from rotorcraft.common.constants import (
    ADVANCING_TIP_MACH_LIMIT,
    CRUISE_ALTITUDE_M,
    DELTA_ISA_K,
    G_M_S2,
    KNOT_M_S,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.core.aircraft import AircraftModel, LevelFlight, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.hover import RotorState
from rotorcraft.core.point_performance import tip_mach_speed_m_s
from rotorcraft.core.rotor import RotorDesign, blade_mesh
from rotorcraft.core.sizing import SizedDesign

__all__ = [
    "DivergenceCheck",
    "advance_ratio_review",
    "divergence_boundary",
    "divergence_check",
    "reverse_flow_area_ratio",
    "rotor_speeds_m_s",
]

FloatArray = npt.NDArray[np.float64]
_SWEEP_KT = range(20, 190, 10)  # and V_LRC, V_max
_RPM_SWEEP = (230.0, 238.0, 244.0, 248.0, 260.0, 270.0)  # no trim solution at V_LRC with 220 rpm
_COLD_DAY_OFFSET_K = -55.0  # -40 degC at sea level
_DAYS = (  # label, altitude m, ISA offset K
    ("Cruise 1830 m, ISA+15", CRUISE_ALTITUDE_M, DELTA_ISA_K),
    ("Sea level, ISA+15", 0.0, DELTA_ISA_K),
    ("Sea level, ISA", 0.0, 0.0),
    ("Sea level, -40 °C", 0.0, _COLD_DAY_OFFSET_K),
)


class DivergenceCheck(NamedTuple):
    """Distance of the disc from drag divergence.

    ``margin`` is the largest M_n - M_dd (positive: exceeded) at span ``radius_ratio``
    and azimuth ``azimuth_deg``, where the section has ``mdd``; ``area_fraction`` is the
    disc area beyond M_dd.
    """

    margin: float
    radius_ratio: float
    azimuth_deg: float
    area_fraction: float
    mdd: float


def reverse_flow_area_ratio(mu: float) -> float:
    """Reverse-flow circle area over disc area, mu^2 / 4 [Johnson2013, §6.1.1]."""
    if not 0.0 <= mu <= 1.0:
        raise ModelInputError(f"the reverse-flow circle needs 0 <= mu <= 1, got {mu}")
    return mu * mu / 4.0


def rotor_speeds_m_s(tip_mach_at: float, mu: float, sound_m_s: float) -> tuple[float, float]:
    """Flight and tip speed (V, Omega R) that give M_AT and mu together, m/s.

    Omega R = a M_AT / (1 + mu), V = mu Omega R [Johnson2013, Eqs. 8.4-8.5].
    """
    if not (tip_mach_at > 0.0 and mu >= 0.0 and sound_m_s > 0.0):
        raise ModelInputError(f"need M_AT, a > 0 and mu >= 0: {tip_mach_at}, {sound_m_s}, {mu}")
    tip = sound_m_s * tip_mach_at / (1.0 + mu)
    return mu * tip, tip


def divergence_boundary(
    psi_rad: FloatArray, mu: float, tip_mach: float, mdd: float, sweep_rad: float = 0.0
) -> FloatArray:
    """Radius ratio where the normal Mach number reaches M_dd (NaN outside the blade).

    r = M_dd / (M_tip cos Lambda) - mu sin psi [Leishman2006, Eqs. 5.36 and 5.40].
    """
    if not (mu >= 0.0 and tip_mach > 0.0 and mdd > 0.0 and 0.0 <= sweep_rad < math.pi / 2.0):
        raise ModelInputError(f"invalid drag-divergence input: {mu}, {tip_mach}, {mdd}")
    r = mdd / (tip_mach * math.cos(sweep_rad)) - mu * np.sin(psi_rad)
    return np.where((r >= 0.0) & (r <= 1.0), r, np.nan)


def _excess_mach(design: RotorDesign, state: RotorState) -> FloatArray:
    """Local M_n - M_dd over the span x azimuth mesh."""
    if "mach" not in state.fields:
        raise ModelInputError("the Mach map needs a forward trim made with retain=True")
    s = blade_mesh(design).sections
    out: FloatArray = state.fields["mach"] * s.mach_factor[:, None] - s.mdd[:, None]
    return out


def divergence_check(design: RotorDesign, state: RotorState) -> DivergenceCheck:
    """Compare the local normal Mach number with the section M_dd over the whole disc.

    The last unswept section, at the start of the swept tip, is read between the mesh
    stations (the local Mach number is linear in r), so the margin does not depend on the mesh.
    """
    mesh = blade_mesh(design)
    excess = _excess_mach(design, state)
    i, j = np.unravel_index(int(np.argmax(excess)), excess.shape)
    margin, x, mdd = float(excess[i, j]), float(mesh.x[i]), float(mesh.sections.mdd[i])
    if design.tip is not None:
        start = design.tip.start
        inboard = float(mesh.sections.mdd[np.searchsorted(mesh.x, start) - 1])
        at_start = float(np.interp(start, mesh.x, state.fields["mach"][:, j])) - inboard
        if at_start > margin:
            margin, x, mdd = at_start, start, inboard
    ring = 2.0 * mesh.x * mesh.weights  # d(r^2): share of the disc area at each station
    area = float(np.sum(ring * np.mean(excess > 0.0, axis=1)))
    return DivergenceCheck(margin, x, float(np.degrees(mesh.psi_rad[j])), area, mdd)


def _row(ac: AircraftModel, mass_kg: float, speed_m_s: float, s: LevelFlight) -> dict[str, Any]:
    if not s.rotor.converged:
        raise ConvergenceError(
            f"no rotor trim at {speed_m_s / KNOT_M_S:.0f} kt, "
            f"{ac.rotor.rpm:.0f} rpm, {mass_kg:.0f} kg"
        )
    mu = speed_m_s / ac.rotor.tip_speed_m_s
    return {
        "speed_kt": speed_m_s / KNOT_M_S,
        "mu": mu,
        "tip_mach": s.rotor.tip_mach,
        **divergence_check(ac.rotor, s.rotor)._asdict(),
        "stall_ratio": s.rotor.stall_ratio_max,
        "reverse_flow_area": reverse_flow_area_ratio(mu),
        "profile_kw": s.profile_kw,
        "installed_kw": s.installed_kw,
        "lift_to_drag": mass_kg * G_M_S2 * speed_m_s / (s.installed_kw * 1000.0),
    }


def _day(
    sized: SizedDesign, h: float, delta_k: float, speeds: tuple[float, float]
) -> dict[str, Any]:
    ac, m = sized.design.aircraft, sized.mgw_kg
    sound = hot_day(h, delta_k).sound_speed_m_s
    rows = [
        _row(ac, m, v, level_flight(ac, m, h, v, retain=True, delta_isa_k=delta_k)) for v in speeds
    ]
    return {
        "sound_m_s": sound,
        "lrc": rows[0],
        "vmax": rows[1],
        "tail_tip_mach": [(ac.tail.tip_speed_m_s + v) / sound for v in speeds],
        "speed_limit_kt": tip_mach_speed_m_s(ac, h, delta_k) / KNOT_M_S,
        "sonic_speed_kt": (sound - ac.rotor.tip_speed_m_s) / KNOT_M_S,
    }


def _tip_speed_trade(sized: SizedDesign, v_lrc: float) -> list[dict[str, Any]]:
    """Fly the same blade at other rotor speeds: V_LRC and hover at MGW, mass held."""
    rows = []
    for rpm in _RPM_SWEEP:
        ac = replace(sized.design.aircraft, rotor=replace(sized.design.aircraft.rotor, rpm=rpm))
        m = sized.mgw_kg
        cruise = level_flight(ac, m, CRUISE_ALTITUDE_M, v_lrc, retain=True)
        rows.append(
            {
                "rpm": rpm,
                "tip_speed_m_s": ac.rotor.tip_speed_m_s,
                "hover_kw": level_flight(ac, m, 0.0, 0.0).installed_kw,
                **_row(ac, m, v_lrc, cruise),
            }
        )
    return rows


def advance_ratio_review(
    sized: SizedDesign, v_max_sea_level_kt: float, v_max_cruise_kt: float
) -> dict[str, Any]:
    """Advance-ratio sweep, Mach check on four days, disc map and tip-speed trade at MGW.

    Each day is flown at V_LRC and at the V_max of its altitude (ISA+15 power limit).
    """
    ac, m = sized.design.aircraft, sized.mgw_kg
    v_lrc = next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s
    v_max = {0.0: v_max_sea_level_kt * KNOT_M_S, CRUISE_ALTITUDE_M: v_max_cruise_kt * KNOT_M_S}
    speeds = sorted({*(kt * KNOT_M_S for kt in _SWEEP_KT), v_lrc, v_max[CRUISE_ALTITUDE_M]})
    at_lrc = level_flight(ac, m, CRUISE_ALTITUDE_M, v_lrc, retain=True)
    mesh = blade_mesh(ac.rotor)
    return {
        "v_lrc_kt": v_lrc / KNOT_M_S,
        "tip_speed_m_s": ac.rotor.tip_speed_m_s,
        "mach_limit": ADVANCING_TIP_MACH_LIMIT,
        "sweep": [
            _row(ac, m, v, level_flight(ac, m, CRUISE_ALTITUDE_M, v, retain=True)) for v in speeds
        ],
        "days": {label: _day(sized, h, dt, (v_lrc, v_max[h])) for label, h, dt in _DAYS},
        "map": {
            "x": mesh.x.tolist(),
            "psi_deg": np.degrees(mesh.psi_rad).tolist(),
            "excess_mach": _excess_mach(ac.rotor, at_lrc.rotor).tolist(),
        },
        "tip_speed_trade": _tip_speed_trade(sized, v_lrc),
    }
