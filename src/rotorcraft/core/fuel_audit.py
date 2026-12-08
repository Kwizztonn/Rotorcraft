"""Fuel-model audit: the team fuel law against independent sources (SI units).

Four Willans-line laws, all in referred form
m_dot = a delta sqrt(theta) + b P_inst (two engines, kg/h, kW):

* adopted CT7-family law: NDARC RPTEM shape with the selected engine's own MCP
  SFC (GE T700/T6A1 datasheet, closest published CT7 value), RFP §6
  [Johnson2012NDARC, §18-7; GE2004T700T6A];
* team calibration a = 95, b = 0.29 [Team3Rev2];
* lecture RTM322 chart: two read-off points (P_i, SFC_i) of one engine give
  b_e = (P_2 SFC_2 - P_1 SFC_1) / (P_2 - P_1), a = 2 (P_1 SFC_1 - b_e P_1),
  b = b_e / (1 - 0.045) as the chart power is engine power
  [UUM527E-Propulsion, slide 63];
* NDARC typical engine: sfc0C interpolated in log2(P) from Table 18-3 at the
  catalogue MCP, w = w0C (0.20 + 0.80 q) with q = P_q / P0C and
  P_q = P_inst / (1 - 0.045), so a = 2 x 0.20 sfc0C P0C and
  b = 0.80 sfc0C / (1 - 0.045) [Johnson2012NDARC, §18-7, Fig. 18-1, Tab. 18-3].

Each law re-closes the design; the mission sensitivities (cruise at the
Rev2 135 KTAS cap, descent relief without the anti-torque share, fuel flow
scaled so the M1 cruise SFC equals GE's part-power value) and checks
against the published S-92A+ average fuel flow and the GE part-power cruise
SFC of the CT7 class [Donohie1986ERF] complete the audit.
"""

import math
from dataclasses import replace
from typing import Any

from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    CT7_PART_POWER_SFC_KG_KWH,
    INSTALLATION_LOSS,
    KNOT_M_S,
    LECTURE_RTM322_SFC_POINTS,
    NDARC_SFC0_POINTS,
    NDARC_WILLANS_INTERCEPT,
    RESERVE_ALTITUDE_M,
    REV2_CRUISE_CAP_KT,
    TEAM_FUEL_FLOW_INTERCEPT_KG_H,
    TEAM_FUEL_FLOW_SLOPE_KG_KWH,
)
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.mission import Conditions
from rotorcraft.core.performance import power_grid
from rotorcraft.core.sizing import SizedDesign, size_design

__all__ = ["cruise_sfc_kg_kwh", "fuel_audit", "fuel_laws"]

_CHECK_MASSES_KG = (10300.0, 11000.0, 12000.0)
_CHECK_SPEED_KT = 135.0
_CURVE_POWERS_KW = tuple(float(p) for p in range(300, 3601, 150))


def fuel_laws(mcp_kw: float) -> dict[str, tuple[float, float]]:
    """Return (intercept kg/h, slope kg/kWh) of the four two-engine laws."""
    (p1, s1), (p2, s2) = LECTURE_RTM322_SFC_POINTS
    b_eng = (p2 * s2 - p1 * s1) / (p2 - p1)  # per kW of engine power
    a_lec = 2.0 * (p1 * s1 - b_eng * p1)
    b_lec = b_eng / (1.0 - INSTALLATION_LOSS)  # chart power is engine power, as NDARC's P_q
    (q1, f1), (q2, f2) = NDARC_SFC0_POINTS
    sfc0 = f1 + (f2 - f1) * math.log2(mcp_kw / q1) / math.log2(q2 / q1)
    a_nd = 2.0 * NDARC_WILLANS_INTERCEPT * sfc0 * mcp_kw
    b_nd = (1.0 - NDARC_WILLANS_INTERCEPT) * sfc0 / (1.0 - INSTALLATION_LOSS)
    adopted = Powerplant()
    return {
        "ct7_family": (adopted.flow_intercept_kg_h, adopted.flow_slope_kg_kwh),
        "team": (TEAM_FUEL_FLOW_INTERCEPT_KG_H, TEAM_FUEL_FLOW_SLOPE_KG_KWH),
        "lecture_rtm322": (a_lec, b_lec),
        "ndarc_typical": (a_nd, b_nd),
    }


def _summary(s: SizedDesign) -> dict[str, float]:
    return {
        "mgw_kg": s.mgw_kg,
        "m1_fuel_kg": s.m1.fuel_loaded_kg,
        "m1_trip_kg": s.m1.trip_fuel_kg,
        "tank_kg": s.usable_fuel_kg,
        "m2_pax": float(s.m2.pax),
        "m2_ten_margin_kg": s.m2_ten.reserve_margin_kg,
    }


def cruise_sfc_kg_kwh(sized: SizedDesign) -> float:
    """Engine SFC on the M1 V_LRC leg, kg/kWh (installed power referred to the engines)."""
    leg = next(s for s in sized.m1.segments if s.kind == "LRC")
    return leg.fuel_flow_kg_h / leg.power_kw * (1.0 - INSTALLATION_LOSS)


def fuel_audit(sized: SizedDesign) -> dict[str, Any]:
    """Re-close the design with each fuel law and mission sensitivity."""
    design = sized.design
    pp = design.powerplant
    ge_scale = CT7_PART_POWER_SFC_KG_KWH / cruise_sfc_kg_kwh(sized)
    laws = fuel_laws(pp.engine.mcp_kw)
    out: dict[str, Any] = {"laws": {}, "sensitivities": {}, "curves": {}}
    for name, (a, b) in laws.items():
        law = replace(pp, flow_intercept_kg_h=a, flow_slope_kg_kwh=b)
        out["laws"][name] = {
            "intercept_kg_h": a,
            "slope_kg_kwh": b,
            **_summary(size_design(replace(design, powerplant=law))),
        }
        out["curves"][name] = {
            f"{h:.0f}": [law.fuel_flow_kg_h(p, h) for p in _CURVE_POWERS_KW]
            for h in (0.0, RESERVE_ALTITUDE_M, CRUISE_ALTITUDE_M)
        }
    out["curve_powers_kw"] = list(_CURVE_POWERS_KW)
    out["ge_flow_scale"] = ge_scale
    for name, cond in (
        ("cruise_cap_135", Conditions(cruise_cap_m_s=REV2_CRUISE_CAP_KT * KNOT_M_S)),
        ("descent_relief_k1", Conditions(descent_relief_factor=1.0)),
        ("flow_plus_5pct", Conditions(flow_scale=1.05)),
        ("flow_ge_part_power", Conditions(flow_scale=ge_scale)),
    ):
        out["sensitivities"][name] = _summary(size_design(design, cond))
    grid = power_grid(design.aircraft, CRUISE_ALTITUDE_M)
    out["s92_check"] = [
        {
            "mass_kg": m,
            "power_kw": (p := grid.power_kw(m, _CHECK_SPEED_KT * KNOT_M_S)),
            "flow_kg_h": pp.fuel_flow_kg_h(p, CRUISE_ALTITUDE_M),
        }
        for m in _CHECK_MASSES_KG
    ]
    return out
