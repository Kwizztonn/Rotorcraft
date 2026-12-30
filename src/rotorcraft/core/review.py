"""Design-review calculation set: every number the deck shows (SI, plain data).

Runs the baseline sizing, the Rev2 checks and the analyses added for the
30 Nov review (propulsion fraction, fuel and cruise-speed study, Table XX,
powerplant data, yaw at minimum/maximum weight, OEI/CAT A, rotor inertia,
blade dynamics, fleet). Returns nested dicts of floats for the I/O layer.
"""

from dataclasses import replace
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    D_VALUE_LIMIT_M,
    DAILY_PAX_PER_MISSION,
    FLAPPING_STOP_DEG,
    FUEL_DENSITY_KG_L,
    KNOT_M_S,
    M1_PAX,
    M1_RADIUS_M,
    M2_RADIUS_M,
    MAIN_GEAR_X_M,
    MAX_STATIC_PITCH_DEG,
    MIN_TIP_GAP_M,
    PAX_MASS_KG,
    RESERVE_ALTITUDE_M,
    REV2_CRUISE_CAP_KT,
    REV2_MGW_KG,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_RPM,
    TAILDRAGGER_MAIN_ANGLE_DEG,
    TOP_TO_MCP,
    WHEELBASE_M,
)
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.advance_ratio import advance_ratio_review
from rotorcraft.core.aircraft import d_value_m, level_flight, tip_gap_m
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.blade_study import blade_study, retreating_blade
from rotorcraft.core.closed_form import hover_cp
from rotorcraft.core.cost import cost_review
from rotorcraft.core.ditching import bottle_gas_m3, size_floats, stowed_float_pack_m3
from rotorcraft.core.door_surround import door_surround
from rotorcraft.core.drag import drag_build_up, fineness_ratio, frontal_area_m2
from rotorcraft.core.engine_options import engine_options_review
from rotorcraft.core.envelope import envelope_review, power_curve
from rotorcraft.core.fleet import ctm_maintenance_usd_per_fh, plan_fleet
from rotorcraft.core.fuel_audit import fuel_audit
from rotorcraft.core.gear_drop import gear_drop
from rotorcraft.core.gear_options import taildragger, tricycle
from rotorcraft.core.hover_validation import hover_validation
from rotorcraft.core.layout import (
    belly_upsweep_deg,
    fin_area_m2,
    principal_dimensions,
    stabiliser_planform_m,
    tail_rotor_gaps_m,
)
from rotorcraft.core.mass import cg_envelope
from rotorcraft.core.mass_review import mass_review
from rotorcraft.core.mission import Conditions, MissionResult
from rotorcraft.core.oei import (
    net_shaft_kw,
)
from rotorcraft.core.ops_limits import hover_induced_velocity_m_s, ops_limits
from rotorcraft.core.packaging import (
    fit_table,
    fuel_cell_usable_l,
    main_wheel_stowed_box_m,
    nose_wheel_stowed_box_m,
    tail_shaft_path_m,
)
from rotorcraft.core.performance import GRID_SPEEDS_M_S, SpeedSchedule, power_grid
from rotorcraft.core.point_performance import point_performance_review
from rotorcraft.core.reference_rotors import PROUTY_CARDS
from rotorcraft.core.rotor import blade_mesh, planform_geometry
from rotorcraft.core.rotor_review import (
    cat_a_review,
    clearance_review,
    dynamics_review,
    flapping_review,
    oei_review,
    yaw_review,
)
from rotorcraft.core.sizing import (
    Design,
    SizedDesign,
    closure_history,
    mass_groups,
    size_design,
    with_extra_empty,
)
from rotorcraft.core.static_stability import stability_review
from rotorcraft.core.trade_studies import trade_studies
from rotorcraft.core.weights import torque_nm

__all__ = ["mission_dict", "run_review"]

# One-parameter trades around the design rotor; another design replaces them (scripts/design_b.py)
_TRADE_RADII_M = (7.8, 8.0, 8.2, 8.4, 8.6)
_TRADE_BLADES = ((4, 0.49), (5, 0.49), (6, 0.49), (7, 0.49), (5, 0.588), (4, 0.735))  # N_b, c_e (m)
_TRADE_TWISTS_DEG = (0.0, -8.0, -14.0, -18.0, -20.0)
_TRADE_RPMS = (230.0, 238.0, 244.0, 248.0, 255.0, 262.0)


def mission_dict(res: MissionResult) -> dict[str, Any]:
    """Flatten a mission result for JSON output."""
    return {
        "pax": res.pax,
        "fuel_kg": res.fuel_loaded_kg,
        "takeoff_kg": res.takeoff_mass_kg,
        "approach_kg": res.approach_mass_kg,
        "deck_kg": res.deck_mass_kg,
        "trip_kg": res.trip_fuel_kg,
        "alternate_kg": res.alternate_fuel_kg,
        "final_kg": res.final_reserve_fuel_kg,
        "margin_kg": res.reserve_margin_kg,
        "trip_time_s": res.trip_time_s,
        "segments": [s.__dict__ for s in res.segments],
    }


def _hover(sized: SizedDesign) -> dict[str, Any]:
    ac = sized.design.aircraft
    rho = hot_day(0.0).density_kg_m3
    s = level_flight(ac, sized.mgw_kg, 0.0, 0.0)
    r = ac.rotor
    vi = hover_induced_velocity_m_s(s.thrust_n, rho, r.disk_area_m2)
    ideal = s.thrust_n * vi / 1000.0
    shaft = s.induced_kw + s.profile_kw
    geo = planform_geometry(r)
    return {
        "thrust_n": s.thrust_n,
        "installed_kw": s.installed_kw,
        "induced_kw": s.induced_kw,
        "profile_kw": s.profile_kw,
        "shaft_kw": shaft,
        "tail_kw": s.tail_kw,
        "ideal_kw": ideal,
        "ct": s.thrust_n / (rho * r.disk_area_m2 * r.tip_speed_m_s**2),
        "cp": shaft * 1000.0 / (rho * r.disk_area_m2 * r.tip_speed_m_s**3),
        "fm": ideal / shaft,
        "collective_deg": s.rotor.collective_deg,
        "vi_m_s": vi,
        "sigma_geo": geo.geometric_solidity,
        "sigma_e": geo.equivalent_solidity,
        "root_chord_m": geo.root_chord_m,
        "tip_chord_m": geo.tip_chord_m,
        "c_e_m": geo.thrust_weighted_chord_m,
        "torque_nm": s.torque_nm,
        "tail_thrust_n": s.tail_thrust_n,
        "ct_sigma": s.ct_sigma,
        "disk_loading_kg_m2": sized.mgw_kg / r.disk_area_m2,
        "density": rho,
        "tip_speed_m_s": r.tip_speed_m_s,
        "roll_deg": s.roll_deg,
        "ops": ops_limits(s.thrust_n, rho, r.disk_area_m2, s.tail_kw),
    }


def _drivetrain(sized: SizedDesign) -> dict[str, float]:
    pp, r = sized.design.powerplant, sized.design.aircraft.rotor
    rate = pp.ratings(0.0)
    net = {"mcp": net_shaft_kw(rate.mcp_aeo_kw), "top": net_shaft_kw(rate.top_aeo_kw)}
    return {
        "engine_rpm": pp.engine.output_rpm,
        "rotor_rpm": r.rpm,
        "tail_rpm": TAIL_RPM,
        "ratio_main": pp.engine.output_rpm / r.rpm,
        "ratio_tail": pp.engine.output_rpm / TAIL_RPM,
        "mast_torque_mcp_nm": torque_nm(net["mcp"], r.rpm),
        "mast_torque_top_nm": torque_nm(net["top"], r.rpm),
        "engine_torque_mcp_nm": torque_nm(rate.mcp_aeo_kw / pp.count, pp.engine.output_rpm),
        "gearboxes": 3,
        "drive_shafts": 2,
    }


def _speeds(sized: SizedDesign) -> dict[str, Any]:
    pp = sized.design.powerplant
    model = sized.design
    cruise = power_grid(model.aircraft, CRUISE_ALTITUDE_M)
    seg = sized.m1.segments[2]
    mid = 0.5 * (seg.mass_start_kg + seg.mass_end_kg)
    sched = SpeedSchedule(cruise, pp)
    vbr, vlrc = sched.best_range_and_lrc(mid)
    sr = sched.specific_range_m_kg(mid)
    stall = [
        level_flight(model.aircraft, mid, CRUISE_ALTITUDE_M, v).rotor.stall_ratio_max
        for v in GRID_SPEEDS_M_S
    ]
    reserve = SpeedSchedule(power_grid(model.aircraft, RESERVE_ALTITUDE_M), pp)
    alt = sized.m1.segments[11]
    return {
        "mass_kg": mid,
        "speeds_m_s": GRID_SPEEDS_M_S.tolist(),
        "sr_m_kg": sr.tolist(),
        "stall": stall,
        "power_kw": cruise.speed_curve_kw(mid).tolist(),
        "vbr_m_s": vbr,
        "vlrc_m_s": vlrc,
        "vbe_m_s": SpeedSchedule(cruise, pp).optimum(mid, "END"),
        "reserve_vbr_m_s": reserve.optimum(alt.mass_start_kg, "BR"),
        "reserve_flown_m_s": alt.tas_m_s,  # the same optimum with the 145 kt reserve cap
        "reserve_vbe_m_s": reserve.optimum(sized.m1.segments[12].mass_start_kg, "END"),
    }


def _fuel_study(sized: SizedDesign) -> dict[str, Any]:
    tank = sized.usable_fuel_kg
    base = Conditions()
    out: dict[str, Any] = {}
    for label, cond, pax in (
        ("reference", base, 10),
        ("flow_plus_1pct", replace(base, flow_scale=1.01), 10),
        ("flow_plus_5pct", replace(base, flow_scale=1.05), 10),
        ("cross35_10pax", replace(base, crosswind_m_s=35 * KNOT_M_S), 10),
        ("cross35_9pax", replace(base, crosswind_m_s=35 * KNOT_M_S), 9),
        ("cruise_cap_135", replace(base, cruise_cap_m_s=REV2_CRUISE_CAP_KT * KNOT_M_S), 10),
    ):
        out[label] = mission_dict(sized.fly(M2_RADIUS_M, pax, cond, tank))
    cap = replace(base, cruise_cap_m_s=REV2_CRUISE_CAP_KT * KNOT_M_S)
    out["m1_cruise_cap_135"] = mission_dict(sized.fly(M1_RADIUS_M, M1_PAX, cap, None))
    slope = out["flow_plus_1pct"]["margin_kg"] - out["reference"]["margin_kg"]
    out["zero_margin_flow_pct"] = -out["reference"]["margin_kg"] / slope
    kit = replace(sized, design=with_extra_empty(sized.design, 8.0))
    out["kit_plus_8kg"] = mission_dict(kit.fly(M2_RADIUS_M, 10, base, tank))
    return out


def _trades(sized: SizedDesign, vlrc_m_s: float) -> dict[str, Any]:
    base = sized.design.aircraft
    mass = sized.mgw_kg
    out: dict[str, Any] = {"radius": [], "count": [], "twist": [], "taper": []}
    for radius in _TRADE_RADII_M:
        ac = replace(
            base,
            rotor=replace(
                base.rotor, radius_m=radius, c_eq_m=base.rotor.c_eq_m * radius / base.rotor.radius_m
            ),
        )
        r_tr = base.tail.radius_m
        d_val = d_value_m(radius, r_tr, radius + MIN_TIP_GAP_M + r_tr)
        out["radius"].append(
            {
                "radius_m": radius,
                "d_value_m": d_val,
                "margin_m": D_VALUE_LIMIT_M - d_val,
                "hover_kw": level_flight(ac, mass, 0.0, 0.0).installed_kw,
            }
        )
    for blades, chord in _TRADE_BLADES:
        ac = replace(base, rotor=replace(base.rotor, blades=blades, c_eq_m=chord))
        s = level_flight(ac, mass, CRUISE_ALTITUDE_M, 135 * KNOT_M_S)
        lrc = level_flight(ac, mass, CRUISE_ALTITUDE_M, vlrc_m_s)
        out["count"].append(
            {
                "blades": blades,
                "chord_m": chord,
                "stall": s.rotor.stall_ratio_max,
                "trim": s.rotor.converged,
                "stall_lrc": lrc.rotor.stall_ratio_max,
                "trim_lrc": lrc.rotor.converged,
                "sigma_e": ac.rotor.equivalent_solidity,
            }
        )
    for twist in _TRADE_TWISTS_DEG:
        ac = replace(base, rotor=replace(base.rotor, twist_deg=twist))
        s = level_flight(ac, mass, 0.0, 0.0)
        out["twist"].append(
            {
                "twist_deg": twist,
                "hover_kw": s.installed_kw,
                "inflow": (s.rotor.fields["vi"] / ac.rotor.tip_speed_m_s).tolist(),
            }
        )
    out["x"] = blade_mesh(base.rotor).x.tolist()
    out["chord_m"] = blade_mesh(base.rotor).chord_m.tolist()
    rho = hot_day(0.0).density_kg_m3
    out["rpm"] = []
    for rpm in _TRADE_RPMS:
        ac = replace(base, rotor=replace(base.rotor, rpm=rpm))
        s = level_flight(ac, mass, 0.0, 0.0)
        a, vt = ac.rotor.disk_area_m2, ac.rotor.tip_speed_m_s
        shaft = s.induced_kw + s.profile_kw
        ct = s.thrust_n / (rho * a * vt**2)
        out["rpm"].append(
            {
                "rpm": rpm,
                "ct": ct,
                "cp": shaft * 1000.0 / (rho * a * vt**3),
                "cp_notes": float(hover_cp(np.array(ct), ac.rotor.equivalent_solidity)),
                "hover_kw": s.installed_kw,
            }
        )
    disc = level_flight(base, mass, CRUISE_ALTITUDE_M, 135 * KNOT_M_S, retain=True).rotor.fields
    out["stall_map"] = {
        "x": blade_mesh(base.rotor).x.tolist(),
        "psi_deg": np.degrees(blade_mesh(base.rotor).psi_rad).tolist(),
        "load": np.where(disc["vt"] > 0.0, disc["load"], 0.0).tolist(),
    }
    for taper in (1.0, 0.82, 0.70):
        ac = replace(base, rotor=replace(base.rotor, taper=taper))
        out["taper"].append(
            {
                "taper": taper,
                "hover_kw": level_flight(ac, mass, 0.0, 0.0).installed_kw,
                "stall": level_flight(
                    ac, mass, CRUISE_ALTITUDE_M, 135 * KNOT_M_S
                ).rotor.stall_ratio_max,
            }
        )
    return out


def _gear_options(cg_band_m: tuple[float, float], z_cg_m: float) -> dict[str, Any]:
    """Tricycle gear against a taildragger with the tail wheel at the bumper (ADR 0017)."""
    tail = (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M)
    return {
        "tricycle": tricycle(cg_band_m, MAIN_GEAR_X_M - WHEELBASE_M, MAIN_GEAR_X_M)._asdict(),
        "taildragger": taildragger(
            cg_band_m, z_cg_m, tail, TAILDRAGGER_MAIN_ANGLE_DEG, MAX_STATIC_PITCH_DEG
        )._asdict(),
    }


def _drag() -> dict[str, Any]:
    """Prouty Ch. 4 parasite drag build-up at the design MGW (ADR 0020)."""
    build = drag_build_up()
    return {
        "components_m2": build._asdict(),
        "subtotal_m2": build.subtotal_m2,
        "total_m2": build.total_m2,
        "frontal_area_m2": frontal_area_m2(),
        "fineness_ratio": fineness_ratio(),
    }


def run_review(design: Design = Design()) -> dict[str, Any]:
    """Compute the full review data set for a design (about 1-2 min)."""
    sized = size_design(design)
    tank = sized.usable_fuel_kg
    crew = CREW_COUNT * CREW_MEMBER_MASS_KG
    low_mass = sized.empty_kg + crew + sized.m2.alternate_fuel_kg + sized.m2.final_reserve_fuel_kg
    groups = mass_groups(design, sized.mgw_kg)
    cg = {}
    for name, res in (("m1", sized.m1), ("m2", sized.m2)):
        phases = [
            ("Take-off", res.takeoff_mass_kg),
            *[(s.name, s.mass_end_kg) for s in res.segments],
        ]
        cg[name] = [p.__dict__ for p in cg_envelope(groups, res.pax, phases, tank)]
    x_band = [
        min(p["x_min_m"] for v in cg.values() for p in v),
        max(p["x_max_m"] for v in cg.values() for p in v),
    ]
    light = cg_envelope(groups, 0, [("Minimum weight", low_mass)], tank)[0]
    flap_cases = [
        (sized.mgw_kg, x_band, cg["m1"][0]["z_m"]),
        (low_mass, [light.x_min_m, light.x_max_m], light.z_m),
    ]
    team_case = size_design(replace(design, mass_budget="team"))
    cross = size_design(design, Conditions(crosswind_m_s=35 * KNOT_M_S))
    fleet_plans = {}
    for label, s in (("calm", sized), ("cross35", cross)):
        fleet_plans[label] = plan_fleet(
            (s.m1.trip_time_s, s.m2.trip_time_s), (s.m1.trip_fuel_kg, s.m2.trip_fuel_kg), s.m2.pax
        )
    oei = oei_review(sized)
    flapping = flapping_review(sized, flap_cases)
    demand = max(flapping["aft_deg"], flapping["forward_deg"], flapping["lateral_deg"])
    history = closure_history(design, 9100.0, 8)
    floats = size_floats(sized.mgw_kg, cg["m1"][0]["x_min_m"])
    one_float_m3 = floats.sponson_m3 / 2.0
    point = point_performance_review(sized)
    speeds = _speeds(sized)
    takeoff_kw = design.powerplant.count * TOP_TO_MCP * design.powerplant.engine.mcp_kw
    stop_moment = flapping["hub_stiffness_nm_deg"] * FLAPPING_STOP_DEG
    return {
        "closure_history": history,
        "mgw_kg": sized.mgw_kg,
        "empty_kg": sized.empty_kg,
        "tank_kg": tank,
        "tank_l": tank / FUEL_DENSITY_KG_L,
        "payload_m1_kg": crew + 16 * PAX_MASS_KG,
        "m1": mission_dict(sized.m1),
        "m2": mission_dict(sized.m2),
        "m2_ten": mission_dict(sized.m2_ten),
        "ratings": sized.design.powerplant.ratings(0.0)._asdict(),
        "hover": _hover(sized),
        "hover_validation": hover_validation(),
        "mass": mass_review(sized),
        "drivetrain": _drivetrain(sized),
        "speeds": speeds,
        "fuel_study": _fuel_study(sized),
        "fuel_audit": fuel_audit(sized),
        "blade_study": blade_study(sized),
        "retreating_blade": retreating_blade(sized),
        "prouty_cards": [
            {**c._asdict(), "mto_kg": c.mto_kg, "radius_m": c.radius_m, "ratio": c.inertia_ratio}
            for c in PROUTY_CARDS
        ],
        "rev3": trade_studies(sized, low_mass),
        "rev2_mgw_kg": REV2_MGW_KG,
        "cg": cg,
        "cg_x_band_m": x_band,
        "cg_minimum_weight": light.__dict__,
        "flapping": flapping,
        "clearance": clearance_review(sized, demand),
        "yaw": yaw_review(sized, low_mass),
        "oei": oei,
        "cat_a": cat_a_review(sized),
        "point": point,
        "advance_ratio": advance_ratio_review(
            sized, point["sea_level"]["vmax_kt"], point["cruise"]["vmax_kt"]
        ),
        "engine_options": engine_options_review(design),
        "door_surround": door_surround(sized.mgw_kg, stop_moment),
        "dynamics": dynamics_review(sized),
        "trades": _trades(sized, speeds["vlrc_m_s"]),
        "power_curve": power_curve(sized),
        "envelope": envelope_review(sized),
        "dimensions": principal_dimensions(),
        "drag": _drag(),
        "tail_geometry": {
            "fin_area_m2": fin_area_m2(),
            "stabiliser_chord_span_m": stabiliser_planform_m(),
            **tail_rotor_gaps_m()._asdict(),
        },
        "gear_options": _gear_options((x_band[0], x_band[1]), cg["m1"][0]["z_m"]),
        "fleet": {label: plan.__dict__ for label, plan in fleet_plans.items()},
        "ditching": floats._asdict(),
        "packaging": {
            "rows": [
                {**r._asdict(), "fits": r.fits}
                for r in fit_table(
                    tank, stowed_float_pack_m3(one_float_m3), bottle_gas_m3(one_float_m3)
                )
            ],
            "fuel_cell_usable_l": fuel_cell_usable_l(),
            "main_wheel_stowed_box_m": main_wheel_stowed_box_m(),
            "nose_wheel_stowed_box_m": nose_wheel_stowed_box_m(),
            "tail_shaft_path_m": tail_shaft_path_m(),
            "belly_upsweep_deg": belly_upsweep_deg(),
        },
        "maintenance_usd_1994_per_fh": ctm_maintenance_usd_per_fh(sized.empty_kg, takeoff_kw),
        "cost": cost_review(
            sized.empty_kg,
            takeoff_kw,
            design.aircraft.rotor.blades,
            fleet_plans["calm"],
            2 * DAILY_PAX_PER_MISSION,
        ),
        "static_stability": stability_review(sized, flap_cases, m_s_to_kt(speeds["vlrc_m_s"])),
        "gear_drop": gear_drop()._asdict(),
        "team_scenario": {
            "mgw_kg": team_case.mgw_kg,
            "empty_kg": team_case.empty_kg,
            "m1": mission_dict(team_case.m1),
            "m2_ten": mission_dict(team_case.m2_ten),
            "m2": mission_dict(team_case.m2),
        },
        "cross_scenario": {
            "mgw_kg": cross.mgw_kg,
            "empty_kg": cross.empty_kg,
            "m1": mission_dict(cross.m1),
            "m2": mission_dict(cross.m2),
        },
        "turning_d_value_m": d_value_m(
            design.aircraft.rotor.radius_m, design.aircraft.tail.radius_m
        ),
        "tip_gap_m": tip_gap_m(design.aircraft.rotor.radius_m, design.aircraft.tail.radius_m),
    }
