"""AFDD group-weight build-up of the empty mass (SI in, kg out).

The AFDD statistical equations of NDARC [Johnson2012NDARC, §19] are evaluated
in their native units (W lb, lengths ft, areas ft^2, P hp, V ft/s, C US gal,
F lb/h); inputs are converted at this boundary only. W = MGW (= W_SD).

* Body, AFDD84: 25.41 f_LGloc f_LGret (W/1000)^0.4879 (n_z W/1000)^0.2075
  S_body^0.1676 l^0.1512, f_LGloc = 1.1627, f_LGret = 1.1437; crashworthiness
  0.06 of basic (§19-4). n_z = 1.5 x 3.5 [EASACS29, CS 29.303, 29.337].
* Tails, AFDD82: W_ht = 0.7176 S^1.1881 A^0.3173, W_vt = 1.046 f_tr S^0.9441
  A^0.5332 with f_tr = 1.6311 (tail rotor on the fin) (§19-3).
* Tail rotor: 1.3778 R_tr^0.0897 (P_DS R / V_tip)^0.8951 (§19-3).
* Gear, parametric AFDD82: 0.4013 W^0.6662 N_LG^0.5360, + 8 % retraction,
  + 14 % crashworthiness (§19-5).
* Nacelle (AFDD82): support 0.0412 (1 - f_ai) (W_eng/N)^1.1433 N^1.3762,
  cowling 0.2315 S_nac^1.3476, induction 0.0412 f_ai (W_eng/N)^1.1433 N^1.3762.
* Accessories (AFDD82): 2.0088 f_lub (W_eng/N)^0.5919 N^0.7858, f_lub = 1
  (CT7 lubrication inside the engine) (§19-7.1).
* Fuel system (AFDD82): tanks 0.4341 C^0.7717 N_int^0.5897, plumbing
  K0 + K1 (0.01 N_plumb + 0.06 N_eng) (F/N_eng)^0.866 (§19-7.3).
* Rotary-wing controls (AFDD82): non-boosted 2.1785 W^0.3999,
  w_fc = 0.2873 N_b^0.6257 c^1.3286 (0.01 V_tip)^2.1129 f_red^0.8942, boost
  mechanisms (1 - f_hyd) w_fc, hydraulics f_hyd w_fc, boosted 0.02324
  N_b^1.0042 c^2.2296 (0.01 V_tip)^3.1877 (§19-8, §19-9); cockpit controls,
  AFCS and hydraulic equipment fixed at mid Table 19-20 values.
* Blades, hub and drive use ``weights.rotor_weights`` / ``drive_weights``
  with the mean geometric chord (Table 19-3).

The fixed groups (avionics and systems, furnishing, OGP kit, allowance) keep
the team values, bounded by the Table 19-20 ranges [Johnson2012NDARC, §19-11].
"""

import math
from dataclasses import dataclass

from rotorcraft.common.constants import (
    AFDD_AFCS_LB,
    AFDD_AIR_INDUCTION_FRACTION,
    AFDD_COCKPIT_CONTROLS_LB,
    AFDD_CRASHWORTHINESS_FRACTION,
    AFDD_FURNISHING_RANGE_LB,
    AFDD_GEAR_CRASH_FRACTION,
    AFDD_GEAR_RETRACTION_FRACTION,
    AFDD_HYDRAULIC_EQUIPMENT_LB,
    AFDD_HYDRAULIC_FRACTION,
    AFDD_PLUMBING_K0_LB,
    AFDD_PLUMBING_K1,
    AFDD_REDUNDANCY_FACTOR,
    AFDD_SYSTEMS_RANGE_LB,
    FUEL_TANK_COUNT,
    HORIZONTAL_TAIL_AREA_M2,
    HORIZONTAL_TAIL_ASPECT,
    LANDING_GEAR_COUNT,
    LIMIT_MANOEUVRE_LOAD_FACTOR,
    TANK_DESIGN_CAPACITY_L,
    ULTIMATE_FACTOR_OF_SAFETY,
    VERTICAL_TAIL_AREA_M2,
    VERTICAL_TAIL_ASPECT,
)
from rotorcraft.common.units import (
    KG_PER_LB,
    kg_to_lb,
    kgh_to_lbh,
    kw_to_hp,
    litre_to_us_gal,
    m2_to_ft2,
    m_to_ft,
)
from rotorcraft.core.layout import (
    body_length_m,
    body_wetted_area_m2,
    cowling_wetted_area_m2,
    mast_extension_kg,
    sponson_wetted_area_m2,
)
from rotorcraft.core.mass import TEAM_GROUPS, MassGroup
from rotorcraft.core.skin import body_skin_area_m2, cowling_skin_area_m2, sponson_skin_area_m2
from rotorcraft.core.weights import DriveInputs, drive_weights, rotor_weights

__all__ = [
    "AFDD_ERROR_PCT",
    "AirframeInputs",
    "afdd_group_errors_kg",
    "afdd_items",
    "afdd_mass_groups",
    "skin_extra_kg",
]

_LG_ON_BODY, _LG_RETRACTABLE, _TAIL_ON_FIN = 1.1627, 1.1437, 1.6311
_BODY_AREA_POWER = 0.1676  # exponent of the wetted area in the body equation
_COWLING_AREA_POWER = 1.3476  # and in the cowling equation
# Average errors of the AFDD equations, % [Johnson2012NDARC, §19, Table 19-21]
AFDD_ERROR_PCT = {
    "body": 6.5,
    "horizontal_tail": 22.4,
    "vertical_tail": 23.3,
    "tail_rotor": 16.7,
    "gear": 8.4,
    "engine_support": 11.0,
    "cowling": 17.9,
    "air_induction": 11.0,
    "accessories": 11.5,
    "fuel_tanks": 4.6,
    "blades": 7.7,
    "hub": 10.2,
    "gearbox_rotor_shaft": 7.7,
    "drive_shafts": 16.0,
    "rotor_brake": 25.1,
    "controls_nonboosted": 10.4,
    "controls_boost": 6.5,
    "controls_boosted": 9.7,
}


@dataclass(frozen=True)
class AirframeInputs:
    """Design quantities the AFDD equations need (SI).

    Attributes
    ----------
    mgw_kg : float
        Maximum (and structural design) gross mass.
    blades : int
        Main-rotor blade count.
    radius_m, mean_chord_m, tip_speed_m_s : float
        Main-rotor radius, mean geometric chord and hover tip speed.
    rotor_rpm, tail_rpm, engine_rpm : float
        Drive-system speeds.
    tail_radius_m, tail_arm_m : float
        Tail-rotor radius and main-to-tail shaft length.
    drive_power_kw : float
        Drive-system limit (AEO MCP, installed).
    engine_mass_kg, engines : float, int
        Dry mass of one engine and the engine count.
    takeoff_flow_kg_h : float
        Fuel flow of all engines at take-off rating, SLS.
    mast_extension_m : float
        Mast length above the Rev3.1 hub (steel tube, added to the drive group).
    """

    mgw_kg: float
    blades: int
    radius_m: float
    mean_chord_m: float
    tip_speed_m_s: float
    rotor_rpm: float
    tail_rpm: float
    engine_rpm: float
    tail_radius_m: float
    tail_arm_m: float
    drive_power_kw: float
    engine_mass_kg: float
    engines: int
    takeoff_flow_kg_h: float
    mast_extension_m: float


def skin_extra_kg(body_kg: float, cowling_kg: float) -> float:
    """Mass of the smooth skins beyond the booked body (with sponsons) and cowling masses, kg.

    Same body and cowling equations with the skin areas of ``core.skin`` in place of the wetted
    areas from the stations and boxes. Booked in the maturity allowance, so MGW does not change.
    """
    booked = body_wetted_area_m2() + sponson_wetted_area_m2()
    smooth = body_skin_area_m2() + sponson_skin_area_m2()
    body = (smooth / booked) ** _BODY_AREA_POWER - 1.0
    cowling = (cowling_skin_area_m2() / cowling_wetted_area_m2()) ** _COWLING_AREA_POWER - 1.0
    return float(body_kg * body + cowling_kg * cowling)


def _structure_lb(inp: AirframeInputs) -> dict[str, float]:
    w = kg_to_lb(inp.mgw_kg)
    n_z = ULTIMATE_FACTOR_OF_SAFETY * LIMIT_MANOEUVRE_LOAD_FACTOR
    s_body = m2_to_ft2(body_wetted_area_m2() + sponson_wetted_area_m2())
    body = (
        25.41
        * _LG_ON_BODY
        * _LG_RETRACTABLE
        * (w / 1000.0) ** 0.4879
        * (n_z * w / 1000.0) ** 0.2075
        * s_body**_BODY_AREA_POWER
        * m_to_ft(body_length_m()) ** 0.1512
    )
    s_ht, s_vt = m2_to_ft2(HORIZONTAL_TAIL_AREA_M2), m2_to_ft2(VERTICAL_TAIL_AREA_M2)
    p_r_v = kw_to_hp(inp.drive_power_kw) * m_to_ft(inp.radius_m) / m_to_ft(inp.tip_speed_m_s)
    gear = 0.4013 * w**0.6662 * LANDING_GEAR_COUNT**0.5360
    return {
        "body": body,
        "body_crash": AFDD_CRASHWORTHINESS_FRACTION * body,
        "horizontal_tail": 0.7176 * s_ht**1.1881 * HORIZONTAL_TAIL_ASPECT**0.3173,
        "vertical_tail": 1.046 * _TAIL_ON_FIN * s_vt**0.9441 * VERTICAL_TAIL_ASPECT**0.5332,
        "tail_rotor": 1.3778 * m_to_ft(inp.tail_radius_m) ** 0.0897 * p_r_v**0.8951,
        "gear": gear,
        "gear_retraction": AFDD_GEAR_RETRACTION_FRACTION * gear,
        "gear_crash": AFDD_GEAR_CRASH_FRACTION * (1.0 + AFDD_GEAR_RETRACTION_FRACTION) * gear,
    }


def _propulsion_lb(inp: AirframeInputs) -> dict[str, float]:
    n = inp.engines
    per = kg_to_lb(inp.engine_mass_kg)
    nacelle = 0.0412 * per**1.1433 * n**1.3762
    flow = kgh_to_lbh(inp.takeoff_flow_kg_h) / n
    return {
        "engines": per * n,
        "accessories": 2.0088 * per**0.5919 * n**0.7858,
        "engine_support": (1.0 - AFDD_AIR_INDUCTION_FRACTION) * nacelle,
        "air_induction": AFDD_AIR_INDUCTION_FRACTION * nacelle,
        "cowling": 0.2315 * m2_to_ft2(cowling_wetted_area_m2()) ** _COWLING_AREA_POWER,
        "fuel_tanks": 0.4341
        * litre_to_us_gal(TANK_DESIGN_CAPACITY_L) ** 0.7717
        * FUEL_TANK_COUNT**0.5897,
        "fuel_plumbing": AFDD_PLUMBING_K0_LB
        + AFDD_PLUMBING_K1 * (0.01 * FUEL_TANK_COUNT + 0.06 * n) * flow**0.866,
    }


def _controls_lb(inp: AirframeInputs) -> dict[str, float]:
    c = m_to_ft(inp.mean_chord_m)
    v = 0.01 * m_to_ft(inp.tip_speed_m_s)
    w_fc = 0.2873 * inp.blades**0.6257 * c**1.3286 * v**2.1129 * AFDD_REDUNDANCY_FACTOR**0.8942
    return {
        "controls_nonboosted": 2.1785 * kg_to_lb(inp.mgw_kg) ** 0.3999,
        "controls_boost": (1.0 - AFDD_HYDRAULIC_FRACTION) * w_fc,
        "controls_hydraulics": AFDD_HYDRAULIC_FRACTION * w_fc,
        "controls_boosted": 0.02324 * inp.blades**1.0042 * c**2.2296 * v**3.1877,
        "cockpit_controls": AFDD_COCKPIT_CONTROLS_LB,
        "afcs": AFDD_AFCS_LB,
        "hydraulic_equipment": AFDD_HYDRAULIC_EQUIPMENT_LB,
    }


def afdd_items(inp: AirframeInputs) -> dict[str, float]:
    """Every AFDD item of the build-up, kg (blades, hub and drive from ``weights``)."""
    items = {
        k: v * KG_PER_LB
        for part in (_structure_lb(inp), _propulsion_lb(inp), _controls_lb(inp))
        for k, v in part.items()
    }
    rotor = rotor_weights(inp.blades, inp.radius_m, inp.mean_chord_m, inp.tip_speed_m_s)
    drive = drive_weights(
        DriveInputs(
            inp.drive_power_kw,
            inp.engine_rpm,
            inp.rotor_rpm,
            inp.tail_rpm,
            3,
            2,
            3.0,
            inp.tail_arm_m,
            rotor.blades_kg,
            inp.tip_speed_m_s,
        )
    )
    items |= {
        "blades": rotor.blades_kg,
        "hub": rotor.hub_kg,
        "gearbox_rotor_shaft": drive.gearbox_and_rotor_shaft_kg,
        "drive_shafts": drive.drive_shafts_kg,
        "rotor_brake": drive.rotor_brake_kg,
        "mast_extension": mast_extension_kg(inp.mast_extension_m),
    }
    return items


_GROUP_ITEMS = (
    ("body", "body_crash", "horizontal_tail", "vertical_tail"),
    ("blades", "hub"),
    ("tail_rotor",),
    ("gearbox_rotor_shaft", "drive_shafts", "rotor_brake", "mast_extension"),
    ("engines", "accessories", "engine_support", "air_induction", "cowling"),
    ("gear", "gear_retraction", "gear_crash"),
    ("fuel_tanks", "fuel_plumbing"),
    (
        "controls_nonboosted",
        "controls_boost",
        "controls_hydraulics",
        "controls_boosted",
        "cockpit_controls",
        "afcs",
        "hydraulic_equipment",
    ),
)
_FIXED_BOUNDS_LB = {8: AFDD_SYSTEMS_RANGE_LB, 9: AFDD_FURNISHING_RANGE_LB}
_AFDD_NAMES = {  # AFDD puts the mast (rotor shaft) and the rotor brake in the drive group
    1: "Main rotor blades and hub",
    3: "MGB, IGB, TGB, rotor shaft, drive shafts and brake",
}


def afdd_mass_groups(inp: AirframeInputs) -> list[MassGroup]:
    """Return the twelve empty-mass groups with AFDD masses at the team CG stations.

    Groups 1-8 sum the AFDD items; avionics/systems and furnishing keep the
    team values clipped to the NDARC Table 19-20 range; OGP kit and maturity
    allowance keep the team values.
    """
    items = afdd_items(inp)
    out = []
    for i, team in enumerate(TEAM_GROUPS):
        if i < len(_GROUP_ITEMS):
            mass = sum(items[k] for k in _GROUP_ITEMS[i])
        elif i in _FIXED_BOUNDS_LB:
            lo, hi = (b * KG_PER_LB for b in _FIXED_BOUNDS_LB[i])
            mass = min(max(team.mass_kg, lo), hi)
        else:
            mass = team.mass_kg
        out.append(team._replace(name=_AFDD_NAMES.get(i, team.name), mass_kg=mass))
    return out


def afdd_group_errors_kg(inp: AirframeInputs) -> list[float]:
    """Root-sum-square of the AFDD average errors per group (0 for fixed groups), kg."""
    items = afdd_items(inp)
    errors = [
        math.sqrt(sum((AFDD_ERROR_PCT.get(k, 0.0) / 100.0 * items[k]) ** 2 for k in keys))
        for keys in _GROUP_ITEMS
    ]
    return errors + [0.0] * (len(TEAM_GROUPS) - len(errors))
