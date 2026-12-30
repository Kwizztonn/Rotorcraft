"""Rev3 trade studies: closure waterfall, yaw candidates, airfoil, selection.

* Waterfall: Rev2 geometry with the referred team fuel law and the team mass
  budget, then the Ø3.38 m tail (+35 kg), the -18 deg / 0.68 planform (AFDD
  blade + hub delta), all at the Rev2 135 KTAS cap, then cruise at V_LRC as the
  RFP requires (Rev3); then the CT7 MCP fuel flow (RFP §6), the Bousman
  airfoil data in the UH-60A layout (ADR 0005) and the AFDD group masses
  (Rev3.1, ADR 0004); then the hub raised 0.50 m for blade-fuselage clearance
  (Rev3.2, ADR 0007). Every step uses the frozen Rev3.3 assumptions (lecture
  power lapse, no tip masses, ADR 0008).
* Yaw: thrust margin eta T_max - T_TR over wind speed (worst heading, 10 deg
  steps) for the tail / rotor-speed candidates at both weights
  [BellVFS2026RFP, §2.4].
* Airfoil: C_l,max -5 % and C_d0 +0.001 against the nominal polar, a
  sensitivity bounded by the SC1095 / SC1094 R8 scatter [Bousman2003, Fig. 25].
* Selection: engine screen and reference helicopters (see ``selection``).
"""

from dataclasses import asdict, replace
from typing import Any

from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    DECK_MASS_LIMIT_KG,
    KNOT_M_S,
    REV2_CRUISE_CAP_KT,
    REV2_TAIL_DIAMETER_M,
    REV2_TAIL_INCREMENT_KG,
    REV2_TAPER_RATIO,
    REV2_TWIST_DEG,
    REV31_HUB_HEIGHT_M,
    REV39_RPM,
    TEAM_FUEL_FLOW_INTERCEPT_KG_H,
    TEAM_FUEL_FLOW_SLOPE_KG_KWH,
)
from rotorcraft.core.aircraft import AircraftModel, TailRotor, level_flight
from rotorcraft.core.mission import Conditions
from rotorcraft.core.oei import LandingProfile
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.rotor_sweep import rotor_sweep
from rotorcraft.core.selection import ENGINES, HELICOPTERS, screen_engine
from rotorcraft.core.sizing import Design, SizedDesign, size_design
from rotorcraft.core.yaw import yaw_sweep

__all__ = ["trade_studies"]

_YAW_WINDS_KT = (0.0, 0.5, 2.0, 5.0, 10.0, 15.0, 25.0, 35.0)
_LIFT_FACTOR = 0.95
_CD0_INCREMENT = 0.001


def _rev2_rotor(rotor: RotorDesign) -> RotorDesign:
    return replace(rotor, twist_deg=REV2_TWIST_DEG, taper=REV2_TAPER_RATIO, rpm=REV39_RPM)


def _waterfall(design: Design) -> list[dict[str, float | str]]:
    """Close the aircraft after each design step; every step has the airframe drag of the design."""
    rev2_tail = TailRotor(REV2_TAIL_DIAMETER_M, REV2_TAIL_INCREMENT_KG)
    rev39_rotor = replace(design.aircraft.rotor, rpm=REV39_RPM)
    straight = replace(rev39_rotor, tip=None)  # Rev2-Rev3.3 straight tip
    surrogate = replace(straight, airfoils=None)  # Rev2/Rev3 polar
    cap = Conditions(cruise_cap_m_s=REV2_CRUISE_CAP_KT * KNOT_M_S)
    team_law = replace(
        design.powerplant,
        flow_intercept_kg_h=TEAM_FUEL_FLOW_INTERCEPT_KG_H,
        flow_slope_kg_kwh=TEAM_FUEL_FLOW_SLOPE_KG_KWH,
    )
    low = REV31_HUB_HEIGHT_M
    rev32_ac = replace(design.aircraft, rotor=straight)
    rev31_ac = replace(rev32_ac, hub_height_m=low)
    rev3 = replace(
        design,
        aircraft=replace(rev31_ac, rotor=surrogate),
        powerplant=team_law,
        mass_budget="team",
    )
    ct7 = replace(rev3, powerplant=design.powerplant)
    rev31 = replace(design, aircraft=rev31_ac)
    steps = (
        (
            "Rev2 geometry, referred fuel law, airframe of the design",
            replace(rev3, aircraft=AircraftModel(_rev2_rotor(surrogate), rev2_tail, low)),
            cap,
        ),
        (
            "+ tail Ø3.38 m (+35 kg)",
            replace(rev3, aircraft=AircraftModel(_rev2_rotor(surrogate), rev31_ac.tail, low)),
            cap,
        ),
        ("+ blade -18° / 0.68", rev3, cap),
        ("+ cruise at V_LRC (Rev3)", rev3, Conditions()),
        ("+ CT7 fuel flow at MCP", ct7, Conditions()),
        ("+ Bousman airfoil data", replace(ct7, aircraft=rev31_ac), Conditions()),
        ("+ AFDD masses (Rev3.1)", rev31, Conditions()),
        (
            "+ hub +0.50 m for blade clearance (Rev3.2)",
            replace(design, aircraft=rev32_ac),
            Conditions(),
        ),
        (
            "+ 20° sweep, 20° anhedral tip (Rev3.4)",
            replace(design, aircraft=replace(design.aircraft, rotor=rev39_rotor)),
            Conditions(),
        ),
        ("+ rotor speed 248 -> 244 rpm (Rev4.0)", design, Conditions()),
    )
    out: list[dict[str, float | str]] = []
    for label, case, cond in steps:
        s = size_design(case, cond)
        out.append(
            {"label": label, "mgw_kg": s.mgw_kg, "m2_ten_margin_kg": s.m2_ten.reserve_margin_kg}
        )
    return out


def _yaw_candidates(design: Design, masses: tuple[float, float]) -> dict[str, Any]:
    rotor, tail = design.aircraft.rotor, design.aircraft.tail
    rev2_tail = TailRotor(REV2_TAIL_DIAMETER_M, REV2_TAIL_INCREMENT_KG)
    cases = {
        "Rev2 rotor, Ø3.30": AircraftModel(_rev2_rotor(rotor), rev2_tail),
        "Rev3 rotor, Ø3.30": AircraftModel(rotor, rev2_tail),
        "Rev3 rotor, Ø3.38": design.aircraft,
        "Rev3 248 rpm, Ø3.38": AircraftModel(replace(rotor, rpm=REV39_RPM), tail),
        "Rev3 238 rpm, Ø3.38": AircraftModel(replace(rotor, rpm=238.0), tail),
    }
    winds = tuple(w * KNOT_M_S for w in _YAW_WINDS_KT)
    out: dict[str, Any] = {"winds_kt": list(_YAW_WINDS_KT), "masses_kg": list(masses), "cases": {}}
    for name, ac in cases.items():
        rows = []
        for mass in masses:
            pts = yaw_sweep(ac, mass, winds, 10.0)
            rows.append([min(p.margin_n(ac.tail) for p in pts if p.wind_m_s == w) for w in winds])
        out["cases"][name] = rows
    return out


def _airfoil(design: Design, mass_kg: float) -> dict[str, dict[str, float]]:
    rotor = design.aircraft.rotor
    out = {}
    for name, rd in (("Rev2", _rev2_rotor(rotor)), ("Rev3", rotor)):
        for tag, r in (
            ("nominal", rd),
            ("degraded", replace(rd, lift_factor=_LIFT_FACTOR, cd0=rd.cd0 + _CD0_INCREMENT)),
        ):
            ac = replace(design.aircraft, rotor=r)
            c135 = level_flight(ac, mass_kg, CRUISE_ALTITUDE_M, 135 * KNOT_M_S)
            c145 = level_flight(ac, mass_kg, CRUISE_ALTITUDE_M, 145 * KNOT_M_S)
            out[f"{name}_{tag}"] = {
                "cruise135_kw": c135.installed_kw,
                "stall135": c135.rotor.stall_ratio_max,
                "stall145": c145.rotor.stall_ratio_max,
            }
    return out


def trade_studies(sized: SizedDesign, low_mass_kg: float) -> dict[str, Any]:
    """Run the Rev3 trade studies for a closed design (a few minutes)."""
    design = sized.design
    ldp = LandingProfile().speed_m_s
    engines = [
        screen_engine(
            e, design.aircraft, sized.mgw_kg, sized.m1.approach_mass_kg, DECK_MASS_LIMIT_KG, ldp
        )
        for e in ENGINES
    ]
    return {
        "waterfall": _waterfall(design),
        "yaw_candidates": _yaw_candidates(design, (sized.mgw_kg, low_mass_kg)),
        "airfoil": _airfoil(design, sized.mgw_kg),
        "sweep": [asdict(p) for p in rotor_sweep(design.aircraft, sized.mgw_kg)],
        "engines": [
            {**asdict(e.entry), **{k: v for k, v in asdict(e).items() if k != "entry"}}
            for e in engines
        ],
        "helicopters": [
            {**asdict(h), "disk_loading_kg_m2": h.disk_loading_kg_m2, "d_ratio": h.d_ratio}
            for h in HELICOPTERS
        ],
    }
