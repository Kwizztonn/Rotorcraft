"""Empty-mass review: AFDD build-up against the team budget (SI units).

At the closed MGW the twelve groups are listed three ways: the Rev3 team
budget, the AFDD build-up with the root-sum-square of the equations' average
errors [Johnson2012NDARC, §19, Table 19-21], and the NDARC Table 19-20 ranges
of the fixed groups. Drive-system variants (shaft length) and the propulsion
fractions answer the instructor's ~25 % comment; the lecture transmission
regression W = 0.3507 P - 106.31 is the second check [UUM527E-Propulsion,
pp. 1, 9].
"""

import math
from dataclasses import replace
from typing import Any

from rotorcraft.common.constants import AFDD_FURNISHING_RANGE_LB, AFDD_SYSTEMS_RANGE_LB, TAIL_ARM_M
from rotorcraft.common.units import KG_PER_LB
from rotorcraft.core.airframe_weights import afdd_group_errors_kg, afdd_items, skin_extra_kg
from rotorcraft.core.layout import (
    body_length_m,
    body_wetted_area_m2,
    cowling_wetted_area_m2,
    sponson_wetted_area_m2,
)
from rotorcraft.core.mass import TEAM_GROUPS
from rotorcraft.core.sizing import SizedDesign, airframe_inputs, mass_groups
from rotorcraft.core.skin import body_skin_area_m2, cowling_skin_area_m2, sponson_skin_area_m2
from rotorcraft.core.weights import DriveInputs, drive_weights, lecture_transmission_kg

__all__ = ["mass_review"]

_DRIVE, _ENGINES = 3, 4
_RANGES_LB = {8: AFDD_SYSTEMS_RANGE_LB, 9: AFDD_FURNISHING_RANGE_LB}


def _drive_variants(sized: SizedDesign, items: dict[str, float]) -> dict[str, dict[str, float]]:
    inp = airframe_inputs(sized.design, sized.mgw_kg)
    out = {}
    hub = sized.design.aircraft.hub_height_m  # short-shaft variant: x_hub = hub height
    for label, length in (("x_hub_10_20", TAIL_ARM_M), ("x_hub_mast", hub)):
        w = drive_weights(
            DriveInputs(
                inp.drive_power_kw,
                inp.engine_rpm,
                inp.rotor_rpm,
                inp.tail_rpm,
                3,
                2,
                3.0,
                length,
                items["blades"],
                inp.tip_speed_m_s,
            )
        )
        out[label] = {
            "gearbox_kg": w.gearbox_and_rotor_shaft_kg,
            "shafts_kg": w.drive_shafts_kg,
            "brake_kg": w.rotor_brake_kg,
            "total_kg": w.total_kg,
        }
    return out


def _fractions(sized: SizedDesign, groups: list[Any], team: list[Any]) -> dict[str, Any]:
    mcp = sized.design.powerplant.ratings(0.0).mcp_aeo_kw
    team_empty = sum(t.mass_kg for t in team)  # each budget against its own empty mass
    rows = (
        ("team_drive", team[_DRIVE].mass_kg, team_empty),
        ("ndarc_drive", groups[_DRIVE].mass_kg, sized.empty_kg),
        ("team_propulsion", team[_DRIVE].mass_kg + team[_ENGINES].mass_kg, team_empty),
        ("ndarc_propulsion", groups[_DRIVE].mass_kg + groups[_ENGINES].mass_kg, sized.empty_kg),
        ("lecture_transmission", lecture_transmission_kg(mcp), sized.empty_kg),
    )
    return {
        name: {
            "kg": kg,
            "pct_empty": 100.0 * kg / empty,
            "pct_mgw": 100.0 * kg / sized.mgw_kg,
        }
        for name, kg, empty in rows
    }


def mass_review(sized: SizedDesign) -> dict[str, Any]:
    """Return groups (AFDD with error and range, team at the same MGW) and drive checks."""
    d, mgw = sized.design, sized.mgw_kg
    inp = airframe_inputs(d, mgw)
    items = afdd_items(inp)
    groups = mass_groups(d, mgw)
    team = mass_groups(replace(d, mass_budget="team"), mgw)
    errors = afdd_group_errors_kg(inp)
    rows = []
    for i, (g, t, e) in enumerate(zip(groups, team, errors, strict=True)):
        lo_hi = [b * KG_PER_LB for b in _RANGES_LB[i]] if i in _RANGES_LB else None
        rows.append({**g._asdict(), "team_kg": t.mass_kg, "error_kg": e, "range_kg": lo_hi})
    mcp = d.powerplant.ratings(0.0).mcp_aeo_kw
    return {
        "groups": rows,
        "group_sum_kg": sum(g.mass_kg for g in groups),
        "team_sum_kg": sum(t.mass_kg for t in team),
        "team_base_kg": sum(g.mass_kg for g in TEAM_GROUPS),
        "uncertainty_kg": math.sqrt(sum(e * e for e in errors)),
        "empty_kg": sized.empty_kg,
        "items": items,
        "drive": _drive_variants(sized, items),
        "fractions": _fractions(sized, groups, team),
        "afdd_blades_kg": items["blades"],
        "afdd_hub_kg": items["hub"],
        "lecture_gearbox_kg": 0.75 * lecture_transmission_kg(mcp),
        "inputs": {
            "body_wetted_m2": body_wetted_area_m2(),
            "sponson_wetted_m2": sponson_wetted_area_m2(),
            "cowling_wetted_m2": cowling_wetted_area_m2(),
            "body_skin_m2": body_skin_area_m2(),
            "sponson_skin_m2": sponson_skin_area_m2(),
            "cowling_skin_m2": cowling_skin_area_m2(),
            "skin_extra_kg": skin_extra_kg(items["body"] + items["body_crash"], items["cowling"]),
            "body_length_m": body_length_m(),
            "mean_chord_m": inp.mean_chord_m,
            "drive_power_kw": inp.drive_power_kw,
            "takeoff_flow_kg_h": inp.takeoff_flow_kg_h,
        },
    }
