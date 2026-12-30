"""Performance envelope of the sized design (SI, kW, ISA+15).

- Radius-payload: for each passenger count the aircraft takes off at MGW (fuel limited by the
  tank) and flies the full RFP mission rules (FPSO stop, alternate, final reserve)
  [RFP §2.3]; the radius is where the reserve margin is zero. The curve passes through the
  M1 sizing point by construction and through M2 with its tank margin.
- WAT hover ceiling: OGE hover ceiling against mass for the TOP and MCP ratings, energy method
  of the point-performance module [UUM527E-8; Johnson2013, §7.2.5], and the altitude where the
  usable tail-rotor thrust equals the calm-air torque demand.
- Speed-altitude envelope: power-limited V_max at MCP, the advancing-tip Mach limit
  V = 0.92 a - Omega R [Prouty1990, Ch. 10] and the fastest 1 g speed with no stalled disc
  area [Leishman2006, §6.4.3].
- Power curve: induced, profile, parasite and tail-rotor power of the trimmed rotor and the
  effective lift-to-drag ratio L/D_e = m g V / (P_i + P_0 + P_p) [Leishman2006, §5.5.3].
- Hover span loading: thrust per unit span, induced velocity and C_l / C_l,max of the BEMT
  hover solution [Leishman2006, §3.2].
"""

import math
from typing import Any

import numpy as np
from scipy.optimize import brentq

from rotorcraft.common.constants import (
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    G_M_S2,
    KNOT_M_S,
    PAX_MASS_KG,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.core.aircraft import level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.closed_form import forward_power_components
from rotorcraft.core.drag import forward_drag_area_m2
from rotorcraft.core.layout import mast_extension_drag_m2
from rotorcraft.core.mission import fly_mission
from rotorcraft.core.point_performance import (
    ceiling_m,
    max_speed_m_s,
    tail_hover_margin,
    tip_mach_speed_m_s,
)
from rotorcraft.core.rotor import blade_mesh
from rotorcraft.core.sizing import SizedDesign, mission_model

__all__ = [
    "envelope_review",
    "hover_ceiling_vs_mass",
    "hover_span_loading",
    "power_curve",
    "radius_payload",
    "speed_altitude_envelope",
]

_RADIUS_STEP_M = 25_000.0  # outward step that brackets the zero-margin radius
_RADIUS_TOLERANCE_M = 10.0
_RADIUS_MIN_M = 75_000.0  # first whole step beyond the climb and the descent (50 km at MGW)
_ENVELOPE_KT = np.arange(40.0, 222.0, 2.0)  # level-flight grid for V_max and the stall limit


def radius_payload(sized: SizedDesign, pax_values: list[int]) -> list[dict[str, float]]:
    """Mission radius at zero reserve margin for each passenger count, take-off at MGW.

    Fuel = min(tank, MGW - empty - crew - pax); the zero reserve margin is bracketed by
    25 km steps from 75 km and found by Brent's method (the margin falls with the radius).
    SizingError when the fuel does not reach 75 km.
    """
    model = mission_model(sized.design, sized.mgw_kg)
    tank = sized.usable_fuel_kg
    rows = []
    for pax in pax_values:
        free = sized.mgw_kg - model.empty_kg - CREW_COUNT * CREW_MEMBER_MASS_KG - PAX_MASS_KG * pax
        if free <= 0.0:
            raise ModelInputError(f"{pax} passengers leave no fuel at MGW {sized.mgw_kg:.1f} kg")
        fuel = min(tank, free)

        def margin(radius: float, pax: int = pax, fuel: float = fuel) -> float:
            return fly_mission(model, radius, pax, fuel, sized.conditions).reserve_margin_kg

        # Step out until the margin turns negative; a fixed far bracket would burn the tank dry.
        if margin(_RADIUS_MIN_M) <= 0.0:
            raise SizingError(f"{pax} passengers do not reach {_RADIUS_MIN_M / 1000.0:.0f} km")
        hi = _RADIUS_MIN_M + _RADIUS_STEP_M
        while margin(hi) > 0.0:
            hi += _RADIUS_STEP_M
        radius = brentq(margin, hi - _RADIUS_STEP_M, hi, xtol=_RADIUS_TOLERANCE_M)
        rows.append(
            {
                "pax": float(pax),
                "fuel_kg": fuel,
                "takeoff_kg": sized.mgw_kg - free + fuel,
                "radius_km": radius / 1000.0,
            }
        )
    return rows


def hover_ceiling_vs_mass(sized: SizedDesign, masses_kg: list[float]) -> list[dict[str, Any]]:
    """OGE hover ceiling (m) at each mass: TOP power, MCP power and tail-rotor thrust in calm air.

    The two power ceilings do not check the tail rotor. None: above the search top, or no hover at
    sea level.
    """
    ac, pp = sized.design.aircraft, sized.design.powerplant
    rows = []
    for m in masses_kg:
        row: dict[str, Any] = {"mass_kg": m}
        for key, rating in (("top_m", "top_aeo_kw"), ("mcp_m", "mcp_aeo_kw")):

            def margin(h: float, m: float = m, rating: str = rating) -> float:
                available: float = getattr(pp.ratings(h), rating)
                try:
                    required = level_flight(ac, m, h, 0.0).installed_kw
                except ConvergenceError:
                    return -math.inf  # the rotor cannot produce this thrust here: no hover
                return available - required

            row[key] = ceiling_m(margin) if margin(0.0) >= 0.0 else None
        tail_margin = tail_hover_margin(ac, m)
        row["tail_m"] = ceiling_m(tail_margin) if tail_margin(0.0) >= 0.0 else None
        rows.append(row)
    return rows


def speed_altitude_envelope(sized: SizedDesign, altitudes_m: list[float]) -> list[dict[str, Any]]:
    """V_max (MCP), tip-Mach and 1 g stall speed limits at MGW against altitude, kt.

    ``trim_kt`` is the fastest grid speed below the first one without a rotor trim solution
    (the grid top when every speed is solved). ``vmax_power_kt`` is None when there is still
    power to spare there: the rotor thrust ends the flight before the engines do.
    """
    ac, pp, m = sized.design.aircraft, sized.design.powerplant, sized.mgw_kg
    speed = _ENVELOPE_KT * KNOT_M_S
    rows = []
    for h in altitudes_m:
        flights = [level_flight(ac, m, h, v) for v in speed]
        solved = np.array([f.rotor.converged for f in flights])
        required = np.where(solved, [f.installed_kw for f in flights], np.nan)
        vmax = max_speed_m_s(speed, required, pp.ratings(h).mcp_aeo_kw)
        trim = speed.size if solved.all() else int(np.argmin(solved))
        clean = [
            kt for kt, f in zip(_ENVELOPE_KT, flights, strict=True) if f.rotor.stall_fraction == 0.0
        ]
        rows.append(
            {
                "altitude_m": h,
                "vmax_power_kt": None if vmax is None else vmax / KNOT_M_S,
                "trim_kt": float(_ENVELOPE_KT[trim - 1]),
                "tip_mach_kt": tip_mach_speed_m_s(ac, h) / KNOT_M_S,
                "stall_kt": float(max(clean)) if clean else None,
            }
        )
    return rows


def hover_span_loading(sized: SizedDesign, altitude_m: float = 0.0) -> dict[str, Any]:
    """Radial thrust per span (N/m), induced velocity (m/s) and C_l/C_l,max of the hover BEMT."""
    ac = sized.design.aircraft
    state = level_flight(ac, sized.mgw_kg, altitude_m, 0.0).rotor
    mesh = blade_mesh(ac.rotor)
    return {
        "x": np.asarray(mesh.x).tolist(),
        "thrust_n_per_m": state.fields["dt"].tolist(),  # dT/dr of all blades, T = R ∫ dT/dr dx
        "vi_m_s": state.fields["vi"].tolist(),
        "load": state.fields["load"].tolist(),
        "rotor_thrust_n": state.thrust_n,
    }


def power_curve(sized: SizedDesign) -> dict[str, Any]:
    """Power components, stall ratio, pitch and L/D_e at MGW, 0-155 kt, sea level and cruise.

    Each row also holds the closed-form lecture terms (``notes``, kW) for the same trim thrust,
    drag area, density and solidity as the rotor model at that speed [Leishman2006, §5.5.3].
    """
    ac = sized.design.aircraft
    drag_area = forward_drag_area_m2() + mast_extension_drag_m2(ac.mast_extension_m)
    rows = []
    for h in (0.0, CRUISE_ALTITUDE_M):
        density = hot_day(h).density_kg_m3
        for kt in range(0, 160, 5):
            speed = kt * KNOT_M_S
            s = level_flight(ac, sized.mgw_kg, h, speed)
            notes = forward_power_components(
                s.thrust_n,
                density,
                ac.rotor.disk_area_m2,
                ac.rotor.tip_speed_m_s,
                ac.rotor.equivalent_solidity,
                drag_area,
                np.array(speed),
            )
            rows.append(
                {
                    "h": h,
                    "kt": kt,
                    "installed": s.installed_kw,
                    "induced": s.induced_kw,
                    "profile": s.profile_kw,
                    "parasite": s.parasite_kw,
                    "tail": s.tail_kw,
                    "notes": {key: float(value) for key, value in notes.items()},
                    "stall": s.rotor.stall_ratio_max,
                    "pitch_deg": s.pitch_deg,
                    # L/D_e = m g V / (P_i + P_0 + P_p) [Leishman2006, §5.5.3]
                    "lift_drag_e": sized.mgw_kg
                    * G_M_S2
                    * speed
                    / (1e3 * (s.induced_kw + s.profile_kw + s.parasite_kw)),
                }
            )
    return {"rows": rows}


def envelope_review(sized: SizedDesign) -> dict[str, Any]:
    """Envelope data set for the review: radius-payload, WAT, V-h and hover span loading."""
    return {
        "radius_payload": radius_payload(sized, list(range(0, 17, 2))),
        "wat": hover_ceiling_vs_mass(sized, [*np.arange(7500.0, 12001.0, 500.0), sized.mgw_kg]),
        "speed_altitude": speed_altitude_envelope(sized, list(np.arange(0.0, 4501.0, 500.0))),
        "span_loading": hover_span_loading(sized),
    }
