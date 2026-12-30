"""Point performance at MGW, ISA+15: climb, ceilings, maximum speed, autorotation (SI, kW).

Energy method on the trimmed level-flight power [UUM527E-8; Johnson2013, §7.2.3].
The climb rate is the excess installed power through the driveline over the
weight, V_c = (P_av - P_req) eta / (k m g), with the mission climb factor k
(climb efficiency about 0.9 [Prouty1990, Ch. 3]). In autorotation C_P = 0, so
the descent rate is the main- plus tail-rotor shaft power over the weight,
V_d = (P_req - P_acc) eta / (m g) [UUM527E-8; Johnson2013, §7.2.3]. The service
ceiling is the altitude where the best climb rate falls to 0.3 m/s, the OGE
hover ceiling where a rating equals the hover power [UUM527E-8; Johnson2013,
§7.2.5]; both are power limits. The tail rotor has its own hover ceiling, where the
torque demand in calm air reaches the usable thrust. The maximum speed is
power-limited (MCP is the drive limit); the turn
check flies 1.15 g and reports the fastest speed without retreating-blade stall
[Leishman2006, §6.4.3]; at V_LRC it reports the largest stall-free load
factor n and the bank angle acos(1/n) of a level turn. The advancing-tip Mach
limit 0.92 [Prouty1990, Ch. 10] caps the speed at V = 0.92 a - Omega R.
"""

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    ACCESSORY_POWER_KW,
    ADVANCING_TIP_MACH_LIMIT,
    CEILING_SEARCH_TOP_M,
    CEILING_TOLERANCE_M,
    CLIMB_POWER_FACTOR,
    CRUISE_ALTITUDE_M,
    DELTA_ISA_K,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    KNOT_M_S,
    SERVICE_CEILING_CLIMB_M_S,
    TAIL_WIND_EFFECTIVENESS,
    TURN_LOAD_FACTOR,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.sizing import SizedDesign

__all__ = [
    "autorotation_descent_m_s",
    "ceiling_m",
    "climb_rate_m_s",
    "max_speed_m_s",
    "point_performance_review",
    "tail_hover_margin",
    "tip_mach_speed_m_s",
]

_CURVE_KT = np.arange(20.0, 215.0, 5.0)  # forward flight only: the energy method fails in VRS
_SERVICE_KT = np.arange(50.0, 111.0, 10.0)  # minimum-power band searched at each altitude
_TURN_KT = np.arange(120.0, 172.0, 2.0)
_LOAD_FACTOR_TOLERANCE = 0.002


def climb_rate_m_s(available_kw: float, required_kw: FloatArray, mass_kg: float) -> FloatArray:
    """Climb rate from the excess installed power, m/s (negative: cannot hold level)."""
    excess = available_kw - np.asarray(required_kw, dtype=np.float64)
    return excess * DRIVELINE_EFFICIENCY * 1000.0 / (CLIMB_POWER_FACTOR * mass_kg * G_M_S2)


def autorotation_descent_m_s(required_kw: FloatArray, mass_kg: float) -> FloatArray:
    """Power-off descent rate with C_P = 0: rotor shaft power over the weight, m/s."""
    shaft = (np.asarray(required_kw, dtype=np.float64) - ACCESSORY_POWER_KW) * DRIVELINE_EFFICIENCY
    return shaft * 1000.0 / (mass_kg * G_M_S2)


def ceiling_m(margin: Callable[[float], float]) -> float | None:
    """Highest altitude with ``margin(h) >= 0`` by bisection, m; None above the search top.

    Raises ModelInputError when there is no margin at sea level.
    """
    if margin(CEILING_SEARCH_TOP_M) >= 0.0:
        return None
    if margin(0.0) < 0.0:
        raise ModelInputError("no performance margin at sea level")
    lo, hi = 0.0, CEILING_SEARCH_TOP_M
    while hi - lo > CEILING_TOLERANCE_M:
        mid = 0.5 * (lo + hi)
        if margin(mid) >= 0.0:
            lo = mid
        else:
            hi = mid
    return lo


def tail_hover_margin(ac: AircraftModel, mass_kg: float) -> Callable[[float], float]:
    """Usable minus required tail-rotor thrust in a calm OGE hover against altitude, N.

    Usable thrust is TAIL_WIND_EFFECTIVENESS (0.75) times the C_T/sigma limit; both are team values
    that the Tail Rotor Design Guide supports [WiesnerKohler1974, Figs. 8-1, 14-3, 14-4].
    """

    def margin(h: float) -> float:
        usable = TAIL_WIND_EFFECTIVENESS * ac.tail.capacity_n(hot_day(h).density_kg_m3)
        try:
            required = level_flight(ac, mass_kg, h, 0.0).tail_thrust_n
        except ConvergenceError:
            return -math.inf  # the main rotor cannot produce this thrust here: no hover
        return usable - required

    return margin


def max_speed_m_s(
    speed_m_s: FloatArray, required_kw: FloatArray, available_kw: float
) -> float | None:
    """Fastest speed where the required power meets the available (linear crossing), m/s.

    ``required_kw`` is NaN where the rotor has no trim solution. None when the curve, or its
    solved part, ends with power to spare; ModelInputError when no point has.
    """
    excess = available_kw - np.asarray(required_kw, dtype=np.float64)
    ok = np.nonzero(excess >= 0.0)[0]
    if ok.size == 0:
        raise ModelInputError("required power exceeds the available power at every speed")
    i = int(ok[-1])
    if i + 1 == excess.size or np.isnan(excess[i + 1]):
        return None
    frac = excess[i] / (excess[i] - excess[i + 1])
    return float(speed_m_s[i] + frac * (speed_m_s[i + 1] - speed_m_s[i]))


def _curve(ac: AircraftModel, pp: Powerplant, mass: float, h: float) -> dict[str, Any]:
    speed = _CURVE_KT * KNOT_M_S
    flights = [level_flight(ac, mass, h, v) for v in speed]
    unsolved = [kt for kt, f in zip(_CURVE_KT, flights, strict=True) if not f.rotor.converged]
    if unsolved:
        raise ConvergenceError(f"no rotor trim at {unsolved[0]:.0f} kt, {h:.0f} m, {mass:.0f} kg")
    req = np.array([f.installed_kw for f in flights])
    mcp = pp.ratings(h).mcp_aeo_kw
    roc = climb_rate_m_s(mcp, req, mass)
    rod = autorotation_descent_m_s(req, mass)
    vmax = max_speed_m_s(speed, req, mcp)
    return {
        "speeds_kt": _CURVE_KT.tolist(),
        "required_kw": req.tolist(),
        "mcp_kw": mcp,
        "climb_m_s": roc.tolist(),
        "autorotation_m_s": rod.tolist(),
        "best_climb_m_s": float(roc.max()),
        "best_climb_kt": float(_CURVE_KT[np.argmax(roc)]),
        "min_descent_m_s": float(rod.min()),
        "min_descent_kt": float(_CURVE_KT[np.argmin(rod)]),
        "vmax_kt": None if vmax is None else vmax / KNOT_M_S,
    }


def _turn_stall_free_kt(ac: AircraftModel, mass: float, h: float) -> float:
    """Fastest speed of the turn grid with no stalled disc area at 1.15 g, kt."""
    clean = [
        kt
        for kt in _TURN_KT
        if level_flight(ac, TURN_LOAD_FACTOR * mass, h, kt * KNOT_M_S).rotor.stall_fraction == 0.0
    ]
    if not clean:
        raise ModelInputError(f"stall at {TURN_LOAD_FACTOR} g on the whole turn grid")
    return float(max(clean))


def tip_mach_speed_m_s(
    ac: AircraftModel, altitude_m: float, delta_isa_k: float = DELTA_ISA_K
) -> float:
    """Airspeed at which the advancing tip reaches the Mach limit, 0.92 a - Omega R, m/s."""
    sound = hot_day(altitude_m, delta_isa_k).sound_speed_m_s
    return ADVANCING_TIP_MACH_LIMIT * sound - ac.rotor.tip_speed_m_s


def _stall_free_load_factor(ac: AircraftModel, mass: float, h: float, speed: float) -> float:
    """Largest load factor in [1, 1.15] with no stalled disc area, by bisection."""

    def clean(n: float) -> bool:
        return level_flight(ac, n * mass, h, speed).rotor.stall_fraction == 0.0

    if not clean(1.0):
        raise ModelInputError(f"stall in level flight at {speed:.1f} m/s")
    if clean(TURN_LOAD_FACTOR):
        return TURN_LOAD_FACTOR
    lo, hi = 1.0, TURN_LOAD_FACTOR
    while hi - lo > _LOAD_FACTOR_TOLERANCE:
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if clean(mid) else (lo, mid)
    return lo


def point_performance_review(sized: SizedDesign) -> dict[str, Any]:
    """Climb, ceilings, V_max, tip-Mach speed, autorotation and the turn limits at MGW (ISA+15)."""
    ac, pp, m = sized.design.aircraft, sized.design.powerplant, sized.mgw_kg
    v_lrc = next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s
    n_lrc = _stall_free_load_factor(ac, m, CRUISE_ALTITUDE_M, v_lrc)

    def hover_margin(rating: str) -> Callable[[float], float]:
        def margin(h: float) -> float:
            available: float = getattr(pp.ratings(h), rating)
            return available - level_flight(ac, m, h, 0.0).installed_kw

        return margin

    def service_margin(h: float) -> float:
        req = np.array([level_flight(ac, m, h, kt * KNOT_M_S).installed_kw for kt in _SERVICE_KT])
        best = float(climb_rate_m_s(pp.ratings(h).mcp_aeo_kw, req, m).max())
        return best - SERVICE_CEILING_CLIMB_M_S

    return {
        "mass_kg": m,
        "sea_level": _curve(ac, pp, m, 0.0),
        "cruise": _curve(ac, pp, m, CRUISE_ALTITUDE_M),
        "hover_ceiling_top_m": ceiling_m(hover_margin("top_aeo_kw")),
        "hover_ceiling_mcp_m": ceiling_m(hover_margin("mcp_aeo_kw")),
        "hover_ceiling_tail_m": ceiling_m(tail_hover_margin(ac, m)),
        "service_ceiling_m": ceiling_m(service_margin),
        "turn_stall_free_kt": _turn_stall_free_kt(ac, m, CRUISE_ALTITUDE_M),
        "turn_vlrc": {
            "kt": v_lrc / KNOT_M_S,
            "load_factor": n_lrc,
            "bank_deg": float(np.degrees(np.arccos(1.0 / n_lrc))),
        },
        "tip_mach_speed_kt": {
            "sea_level": tip_mach_speed_m_s(ac, 0.0) / KNOT_M_S,
            "cruise": tip_mach_speed_m_s(ac, CRUISE_ALTITUDE_M) / KNOT_M_S,
        },
    }
