"""Blade planform, airfoil and tip comparison at equal mass and conditions (SI).

Stepwise, as the blade revision task asks: (1) airfoil distribution on the
Rev3 planform, (2) chord and twist with the adopted airfoil set, (3) tip
shapes; steps 1-2 fly the adopted tip. The thrust-weighted chord
c_e = 3 int c x^2 dx = 0.49 m is held fixed, so sigma_e and the disk
loading are equal across candidates. Conditions: SL ISA+15 OGE hover at
MGW; 1830 m ISA+15 at 135 and 145 KTAS and at the M1 V_LRC at its cruise
mass [BellVFS2026RFP, §2.3].

Model capability (reported with the results): the BEMT hover and BET forward
solvers resolve chord, twist and the static polar (C_l,max(M), wave drag with
the normal Mach number of a swept tip). They do not resolve 3-D tip relief,
shock structure, dynamic stall, the aerodynamic-centre shift and pitch-link
load of a swept tip, the vortex position change of anhedral, or BVI noise;
those candidates get geometry and mechanism only. Mesh convergence: radial
21/42/84 and azimuth 48/96/192 stations.
"""

import math
from dataclasses import replace
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    KNOT_M_S,
    REV2_TAPER_RATIO,
    REV2_TWIST_DEG,
)
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.blade_design import UH60A_LAYOUT, UH60A_TIP, AirfoilLayout, TipShape
from rotorcraft.core.forward import panel_stall_ratios
from rotorcraft.core.performance import GRID_SPEEDS_M_S
from rotorcraft.core.rotor import RotorDesign, blade_mesh, planform_geometry
from rotorcraft.core.sizing import SizedDesign

__all__ = ["CAPABILITY", "blade_study", "retreating_blade"]

CAPABILITY = {
    "resolved": (
        "chord, twist, airfoil C_l,max(M) and M_dd, normal-Mach effect of sweep, "
        "anhedral hover gain (flight-test credit)"
    ),
    "not_resolved": (
        "3-D tip relief, shock structure, dynamic stall, a.c. shift and pitch-link load, "
        "anhedral wake physics, BVI noise"
    ),
}
_SC1095 = AirfoilLayout(((0.0, 1.0, "SC1095"),))
_NACA0012 = AirfoilLayout(((0.0, 1.0, "NACA 0012"),))
_THIN_TIP = AirfoilLayout(
    (*UH60A_LAYOUT.segments[:2], (275.0 / 322.0, 0.93, "SC1095"), (0.95, 1.0, "Thin 8 %"))
)
_CRITICAL_STATION = 0.9
_RBS_MAX_KT = 185.0  # f passes 1 at 184 kt; faster, the peak sits in the tip-loss zone
_RADIAL = (21, 42, 84)
_AZIMUTH = (48, 96, 192)


def _candidates(base: RotorDesign) -> list[tuple[int, str, RotorDesign]]:
    rev2 = replace(base, twist_deg=REV2_TWIST_DEG, taper=REV2_TAPER_RATIO)
    return [
        (1, "Surrogate polar (Rev3)", replace(base, airfoils=None)),
        (1, "NACA 0012 only", replace(base, airfoils=_NACA0012)),
        (1, "SC1095 only", replace(base, airfoils=_SC1095)),
        (1, "Thin 8 % tip from 0.95R", replace(base, airfoils=_THIN_TIP)),
        (1, "UH-60A layout (adopted)", base),
        (2, "Rev2 -14° / 0.82", rev2),
        (2, "-16° / 0.75", replace(base, twist_deg=-16.0, taper=0.75)),
        (2, "Rev3 -18° / 0.68 (adopted)", base),
        (3, "Straight tip (Rev3.3)", replace(base, tip=None)),
        (3, "20° sweep from 0.929R (UH-60A)", replace(base, tip=UH60A_TIP)),
        (3, "30° sweep from 0.95R", replace(base, tip=TipShape(0.95, 30.0))),
        (3, "20° anhedral from 0.95R", replace(base, tip=TipShape(0.95, 0.0, 20.0))),
        (3, "20° sweep + 20° anhedral (adopted)", base),
    ]


def _evaluate(ac: AircraftModel, mgw: float, cruise: tuple[float, float]) -> dict[str, Any]:
    r = ac.rotor
    rho = hot_day(0.0).density_kg_m3
    hover = level_flight(ac, mgw, 0.0, 0.0)
    vi = math.sqrt(hover.thrust_n / (2.0 * rho * r.disk_area_m2))
    scale = rho * r.disk_area_m2 * r.tip_speed_m_s**2
    out = {
        "ct": hover.thrust_n / scale,
        "cp": hover.main_shaft_kw * 1000.0 / (scale * r.tip_speed_m_s),
        "fm": hover.thrust_n * vi / 1000.0 / hover.main_shaft_kw,
        "hover_kw": hover.installed_kw,
        "sigma_geo": planform_geometry(r).geometric_solidity,
        "sigma_e": r.equivalent_solidity,
        "droop_m": 0.0 if r.tip is None else r.tip.droop_m(r.radius_m),
    }
    cos_sweep = 1.0 if r.tip is None else math.cos(math.radians(r.tip.sweep_deg))
    tip_mdd = float(blade_mesh(r).sections.mdd[-1])
    mass, v_lrc = cruise
    for key, speed in (("135", 135 * KNOT_M_S), ("145", 145 * KNOT_M_S), ("lrc", v_lrc)):
        s = level_flight(ac, mass, CRUISE_ALTITUDE_M, speed)
        out |= {
            f"kw_{key}": s.installed_kw,
            f"stall_{key}": s.rotor.stall_ratio_max,
            f"mach_{key}": s.rotor.tip_mach,
            f"mach_n_{key}": s.rotor.tip_mach * cos_sweep,
            f"mdd_margin_{key}": tip_mdd - s.rotor.tip_mach * cos_sweep,
        }
    return out


def _convergence(
    ac: AircraftModel, mgw: float, cruise: tuple[float, float]
) -> list[dict[str, Any]]:
    rows = []
    for nr, na in [(n, 96) for n in _RADIAL] + [(42, n) for n in _AZIMUTH if n != 96]:
        mesh_ac = replace(ac, rotor=replace(ac.rotor, radial_stations=nr, azimuth_stations=na))
        s = level_flight(mesh_ac, cruise[0], CRUISE_ALTITUDE_M, 145 * KNOT_M_S)
        rows.append(
            {
                "radial": nr,
                "azimuth": na,
                "hover_kw": level_flight(mesh_ac, mgw, 0.0, 0.0).installed_kw,
                "kw_145": s.installed_kw,
                "stall_145": s.rotor.stall_ratio_max,
            }
        )
    return rows


def _azimuth_trace(ac: AircraftModel, cruise: tuple[float, float]) -> dict[str, Any]:
    mass, v_lrc = cruise
    fields = level_flight(ac, mass, CRUISE_ALTITUDE_M, v_lrc, retain=True).rotor.fields
    mesh = blade_mesh(ac.rotor)
    i = int(np.argmin(np.abs(mesh.x - _CRITICAL_STATION)))
    return {
        "station": float(mesh.x[i]),
        "psi_deg": np.degrees(mesh.psi_rad).tolist(),
        "mach": fields["mach"][i].tolist(),
        "mach_tip": fields["mach"][-1].tolist(),
        "alpha_deg": fields["alpha"][i].tolist(),
        "stall_ratio": np.where(fields["vt"][i] > 0.0, fields["load"][i], 0.0).tolist(),
    }


def retreating_blade(sized: SizedDesign) -> dict[str, Any]:
    """Peak C_l / C_l,max per airfoil panel against speed, and the disc map at V_LRC.

    MGW, 1830 m, ISA+15, straight and level. The largest ratio on the disc moves from the
    inner SC1095 panel to the outer one near 125 kt, so the envelope over the whole disc has
    a kink that no single section has.
    """
    ac = sized.design.aircraft
    v_lrc = next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s
    speeds = GRID_SPEEDS_M_S[GRID_SPEEDS_M_S <= _RBS_MAX_KT * KNOT_M_S]
    rows = [
        panel_stall_ratios(
            ac.rotor, level_flight(ac, sized.mgw_kg, CRUISE_ALTITUDE_M, float(v), retain=True).rotor
        )
        for v in speeds
    ]
    mesh = blade_mesh(ac.rotor)
    at_lrc = level_flight(ac, sized.mgw_kg, CRUISE_ALTITUDE_M, v_lrc, retain=True).rotor
    fields = at_lrc.fields
    return {
        "mass_kg": sized.mgw_kg,
        "speeds_m_s": speeds.tolist(),
        "panels": [list(p) for p in zip(*rows, strict=True)],
        "panel_names": [name for _, _, name in UH60A_LAYOUT.segments],
        "v_lrc_m_s": v_lrc,
        "f_lrc": at_lrc.stall_ratio_max,
        "map": {
            "x": mesh.x.tolist(),
            "psi_deg": np.degrees(mesh.psi_rad).tolist(),
            "load": np.where(fields["vt"] > 0.0, fields["load"], 0.0).tolist(),
        },
    }


def blade_study(sized: SizedDesign) -> dict[str, Any]:
    """Return candidates, convergence, the M-alpha trace at 0.9R and the capability statement."""
    base_ac = sized.design.aircraft
    cruise_leg = next(s for s in sized.m1.segments if s.kind == "LRC")
    cruise = (cruise_leg.mass_start_kg, cruise_leg.tas_m_s)
    rows = []
    for step, label, rotor in _candidates(base_ac.rotor):
        ac = replace(base_ac, rotor=rotor)
        rows.append({"step": step, "label": label, **_evaluate(ac, sized.mgw_kg, cruise)})
    return {
        "candidates": rows,
        "cruise_mass_kg": cruise[0],
        "v_lrc_m_s": cruise[1],
        "convergence": _convergence(base_ac, sized.mgw_kg, cruise),
        "trace": _azimuth_trace(base_ac, cruise),
        "capability": CAPABILITY,
        "c_eq_m": base_ac.rotor.c_eq_m,
    }
