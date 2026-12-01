"""Design-review calculation set: every number the deck shows (SI, plain data).

Runs the baseline sizing, the Rev2 checks and the analyses added for the
30 Nov review (propulsion fraction, fuel and cruise-speed study, Table XX,
powerplant data, yaw at minimum/maximum weight, OEI/CAT A, rotor inertia,
blade dynamics, fleet). Returns nested dicts of floats for the I/O layer.
"""

import math
from dataclasses import replace
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    CLIMB_POWER_FACTOR,
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    CT7_8A6_MCP_OUTPUT_RPM,
    D_VALUE_LIMIT_M,
    DRIVELINE_EFFICIENCY,
    FUEL_DENSITY_KG_L,
    G_M_S2,
    KNOT_M_S,
    M1_PAX,
    M1_RADIUS_M,
    M2_RADIUS_M,
    MIN_TIP_GAP_M,
    MR_HINGE_OFFSET_M,
    MR_HUB_HEIGHT_M,
    MR_MAST_TILT_DEG,
    PAX_MASS_KG,
    POLAR_LIFT_SLOPE_PER_RAD,
    RESERVE_ALTITUDE_M,
    REV2_CRUISE_CAP_KT,
    REV2_MGW_KG,
    TAIL_ARM_M,
    TAIL_RPM,
)
from rotorcraft.core.aircraft import TailRotor, d_value_m, level_flight, tip_gap_m
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.closed_form import forward_power_components, hover_cp
from rotorcraft.core.dynamics import flapping_trim, hub_stiffness_nm_rad, lock_number, rigid_modes
from rotorcraft.core.fleet import plan_fleet
from rotorcraft.core.fuel_audit import fuel_audit
from rotorcraft.core.mass import cg_envelope
from rotorcraft.core.mission import Conditions, MissionResult
from rotorcraft.core.oei import (
    LandingProfile,
    droop_history,
    net_shaft_kw,
    rejected_landing,
    required_inertia_kg_m2,
    static_oei_mass_limit,
)
from rotorcraft.core.performance import GRID_SPEEDS_M_S, SpeedSchedule, power_grid
from rotorcraft.core.rotor import blade_flap_inertia, blade_mesh, planform_geometry
from rotorcraft.core.sizing import (
    Design,
    SizedDesign,
    closure_history,
    mass_groups,
    size_design,
    with_extra_empty,
)
from rotorcraft.core.trade_studies import trade_studies
from rotorcraft.core.weights import (
    DriveInputs,
    drive_weights,
    lecture_transmission_kg,
    rotor_weights,
    torque_nm,
)
from rotorcraft.core.yaw import ndarc_tail_diameter_m, worst_heading, yaw_sweep

__all__ = ["mission_dict", "run_review"]

_TEAM_DRIVE_KG = 625.0
_TEAM_ENGINE_GROUP_KG = 650.0
_MAST_TILTS_DEG = (0.0, 1.0, 2.0, 3.0, 4.0, 4.5, 5.0, 6.0)
_YAW_WINDS_KT = (0.0, 0.5, 1.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0, 25.0, 30.0, 35.0)
_OEI_SPEEDS_KT = (0.0, 10.0, 20.0, 25.0, 30.0, 35.0, 40.0, 46.65, 50.0, 60.0, 70.0, 80.0)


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


def _hover(sized: SizedDesign) -> dict[str, float]:
    ac = sized.design.aircraft
    rho = hot_day(0.0).density_kg_m3
    s = level_flight(ac, sized.mgw_kg, 0.0, 0.0)
    r = ac.rotor
    vi = math.sqrt(s.thrust_n / (2.0 * rho * r.disk_area_m2))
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
    }


def _mass(sized: SizedDesign) -> dict[str, Any]:
    d = sized.design
    groups = mass_groups(d, sized.mgw_kg)
    r = d.aircraft.rotor
    rotor_w = rotor_weights(r.blades, r.radius_m, r.c_eq_m, r.tip_speed_m_s)
    mcp = d.powerplant.ratings(0.0).mcp_aeo_kw
    drive = {}
    for label, length in (("x_hub_10_20", TAIL_ARM_M), ("x_hub_4_05", 4.05)):
        w = drive_weights(
            DriveInputs(
                mcp,
                CT7_8A6_MCP_OUTPUT_RPM,
                r.rpm,
                TAIL_RPM,
                3,
                2,
                3.0,
                length,
                rotor_w.blades_kg,
                r.tip_speed_m_s,
            )
        )
        drive[label] = {
            "gearbox_kg": w.gearbox_and_rotor_shaft_kg,
            "shafts_kg": w.drive_shafts_kg,
            "brake_kg": w.rotor_brake_kg,
            "total_kg": w.total_kg,
        }
    ndarc = drive["x_hub_10_20"]["total_kg"]
    fractions = {
        name: {
            "kg": kg,
            "pct_empty": 100.0 * kg / sized.empty_kg,
            "pct_mgw": 100.0 * kg / sized.mgw_kg,
        }
        for name, kg in (
            ("team_drive", _TEAM_DRIVE_KG),
            ("ndarc_drive", ndarc),
            ("team_propulsion", _TEAM_DRIVE_KG + _TEAM_ENGINE_GROUP_KG),
            ("ndarc_propulsion", ndarc + _TEAM_ENGINE_GROUP_KG),
            ("lecture_transmission", lecture_transmission_kg(mcp)),
        )
    }
    return {
        "groups": [g._asdict() for g in groups],
        "group_sum_kg": sum(g.mass_kg for g in groups),
        "empty_kg": sized.empty_kg,
        "drive": drive,
        "fractions": fractions,
        "afdd_blades_kg": rotor_w.blades_kg,
        "afdd_hub_kg": rotor_w.hub_kg,
        "lecture_gearbox_kg": 0.75 * lecture_transmission_kg(mcp),
        "drive_increment_kg": ndarc - _TEAM_DRIVE_KG,
    }


def _drivetrain(sized: SizedDesign) -> dict[str, float]:
    pp, r = sized.design.powerplant, sized.design.aircraft.rotor
    rate = pp.ratings(0.0)
    net = {"mcp": net_shaft_kw(rate.mcp_aeo_kw), "top": net_shaft_kw(rate.top_aeo_kw)}
    return {
        "engine_rpm": CT7_8A6_MCP_OUTPUT_RPM,
        "rotor_rpm": r.rpm,
        "tail_rpm": TAIL_RPM,
        "ratio_main": CT7_8A6_MCP_OUTPUT_RPM / r.rpm,
        "ratio_tail": CT7_8A6_MCP_OUTPUT_RPM / TAIL_RPM,
        "mast_torque_mcp_nm": torque_nm(net["mcp"], r.rpm),
        "mast_torque_top_nm": torque_nm(net["top"], r.rpm),
        "engine_torque_mcp_nm": torque_nm(rate.mcp_aeo_kw / pp.count, CT7_8A6_MCP_OUTPUT_RPM),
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


def _flapping(sized: SizedDesign, cases: list[tuple[float, list[float], float]]) -> dict[str, Any]:
    """Hover/35 kt and cruise flapping for each mast tilt (hub-moment equilibrium).

    ``cases`` holds (mass, CG stations, CG height) at the maximum and minimum
    weight [BellVFS2026RFP, §2.4: cyclic authority, 35 kt any direction].
    """
    ac = sized.design.aircraft
    r = ac.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    blade = rotor_weights(r.blades, r.radius_m, r.c_eq_m, r.tip_speed_m_s).blades_kg / r.blades
    k_hub = hub_stiffness_nm_rad(r.blades, e, r.radius_m, r.omega_rad_s, blade)
    wind = 35 * KNOT_M_S
    hover = [
        (z, level_flight(ac, mass, 0.0, wind * math.cos(b), wind * math.sin(b), x_cg_m=x, z_cg_m=z))
        for mass, xs, z in cases
        for x in xs
        for b in np.radians(np.arange(0.0, 360.0, 15.0))
    ]
    _, xs, z = cases[0]
    x_mid = sum(xs) / len(xs)
    cruise = {
        kt: level_flight(
            ac, sized.m1.approach_mass_kg, CRUISE_ALTITUDE_M, kt * KNOT_M_S, 0.0, 0.0, x_mid, z
        )
        for kt in (135, 145)
    }
    study = []
    for tau in _MAST_TILTS_DEG:
        fl = [flapping_trim(st, tau, k_hub, MR_HUB_HEIGHT_M - zc) for zc, st in hover]
        cr = {kt: flapping_trim(st, tau, k_hub, MR_HUB_HEIGHT_M - z) for kt, st in cruise.items()}
        study.append(
            {
                "mast_tilt_deg": tau,
                "aft_deg": max(f.flap_aft_deg for f in fl),
                "forward_deg": max(0.0, *(-f.flap_aft_deg for f in fl)),
                "lateral_deg": max(abs(f.flap_starboard_deg) for f in fl),
                "hover_pitch_min_deg": min(f.pitch_deg for f in fl),
                "hover_pitch_max_deg": max(f.pitch_deg for f in fl),
                **{f"cruise{kt}_pitch_deg": c.pitch_deg for kt, c in cr.items()},
                **{f"cruise{kt}_flap_aft_deg": c.flap_aft_deg for kt, c in cr.items()},
            }
        )
    chosen = next(row for row in study if row["mast_tilt_deg"] == MR_MAST_TILT_DEG)
    return {
        **chosen,
        "study": study,
        "cyclic145_deg": cruise[145].rotor.cyclic_deg,
        "hub_stiffness_nm_deg": k_hub * math.pi / 180.0,
        "cases": [{"mass_kg": m, "x_cg_m": x, "z_cg_m": zc} for m, x, zc in cases],
    }


def _yaw(sized: SizedDesign, low_mass: float) -> dict[str, Any]:
    ac = sized.design.aircraft
    rho = hot_day(0.0).density_kg_m3
    winds = tuple(w * KNOT_M_S for w in _YAW_WINDS_KT)
    out: dict[str, Any] = {"low_mass_kg": low_mass, "winds_m_s": list(winds)}
    for label, mass in (("mgw", sized.mgw_kg), ("low", low_mass)):
        pts = yaw_sweep(ac, mass, winds)
        out[label] = {
            "worst_n": [worst_heading(pts, w).required_n for w in winds],
            "worst_bearing": [worst_heading(pts, w).bearing_deg for w in winds],
            "polar35": [(p.bearing_deg, p.required_n) for p in pts if p.wind_m_s == winds[-1]],
        }
    out["tails"] = [
        {
            "diameter_m": d,
            "capacity_n": TailRotor(d).capacity_n(rho),
            "gap_m": tip_gap_m(ac.rotor.radius_m, d / 2.0),
            "d_value_m": d_value_m(ac.rotor.radius_m, d / 2.0),
        }
        for d in (3.10, 3.30, 3.38, 3.40)
    ]
    out["ndarc_diameter_m"] = ndarc_tail_diameter_m(ac.rotor.radius_m, sized.mgw_kg)
    return out


def _oei(sized: SizedDesign) -> dict[str, Any]:
    ac, pp = sized.design.aircraft, sized.design.powerplant
    rate = pp.ratings(0.0)
    limits = [static_oei_mass_limit(ac, rate.oei30_kw, v * KNOT_M_S) for v in _OEI_SPEEDS_KT]
    r = ac.rotor
    blade = rotor_weights(r.blades, r.radius_m, r.c_eq_m, r.tip_speed_m_s).blades_kg / r.blades
    inertia = r.blades * blade_flap_inertia(blade, r.radius_m, r.root_cut)
    load, avail = net_shaft_kw(rate.top_aeo_kw), net_shaft_kw(rate.oei30_kw)
    droop = {
        f"k{k}": droop_history(inertia, load, avail, r.omega_rad_s, k)[1].tolist() for k in (0, 3)
    }
    need = {f"k{k}": required_inertia_kg_m2(load, avail, r.omega_rad_s, 0.9, k) for k in (0, 2, 3)}
    landing = {}
    for name, res in (("m1", sized.m1), ("m2", sized.m2)):
        lr = rejected_landing(ac, res.approach_mass_kg, rate.oei30_kw, inertia, LandingProfile())
        hover = level_flight(ac, res.approach_mass_kg, 0.0, 0.0).installed_kw
        landing[name] = {
            "mass_kg": res.approach_mass_kg,
            "nr_min": lr.nr_min,
            "ldp_height_m": lr.ldp_height_m,
            "ldp_distance_m": lr.ldp_distance_m,
            "hover_kw": hover,
            "hover_margin_kw": rate.oei30_kw - hover,
            "time_s": lr.time_s.tolist(),
            "nr": lr.nr.tolist(),
            "required_kw": lr.required_kw.tolist(),
            "height_m": lr.height_m.tolist(),
            "speed_m_s": lr.speed_m_s.tolist(),
            "available_kw": lr.available_kw,
        }
    vy = 80 * KNOT_M_S
    climb = {
        name: (rate.oei30_kw - level_flight(ac, res.approach_mass_kg, 0.0, vy).installed_kw)
        * DRIVELINE_EFFICIENCY
        * 1000.0
        / (CLIMB_POWER_FACTOR * res.approach_mass_kg * G_M_S2)
        for name, res in (("m1", sized.m1), ("m2", sized.m2))
    }
    return {
        "speeds_kt": list(_OEI_SPEEDS_KT),
        "mass_limit_kg": limits,
        "oei30_kw": rate.oei30_kw,
        "inertia_kg_m2": inertia,
        "droop_t_s": np.linspace(0, 1, 101).tolist(),
        "droop": droop,
        "required_inertia": need,
        "landing": landing,
        "oei_climb_80kt_m_s": climb,
        "ldp_speed_m_s": LandingProfile().speed_m_s,
    }


def _dynamics(sized: SizedDesign, inertia_total: float) -> dict[str, float]:
    r = sized.design.aircraft.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    modes = rigid_modes(e)
    return {
        "hinge_offset": e,
        "flap_per_rev": modes.flap_per_rev,
        "lag_per_rev": modes.lag_per_rev,
        "lock_number": lock_number(
            hot_day(0.0).density_kg_m3,
            POLAR_LIFT_SLOPE_PER_RAD,
            r.c_eq_m,
            r.radius_m,
            inertia_total / r.blades,
        ),
        "rotor_hz": r.rpm / 60.0,
    }


def _trades(sized: SizedDesign) -> dict[str, Any]:
    base = sized.design.aircraft
    mass = sized.mgw_kg
    out: dict[str, Any] = {"radius": [], "count": [], "twist": [], "taper": []}
    for radius in (7.8, 8.0, 8.2, 8.4, 8.6):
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
    for blades, chord in ((4, 0.49), (5, 0.49), (6, 0.49), (7, 0.49), (5, 0.588), (4, 0.735)):
        ac = replace(base, rotor=replace(base.rotor, blades=blades, c_eq_m=chord))
        s = level_flight(ac, mass, CRUISE_ALTITUDE_M, 135 * KNOT_M_S)
        out["count"].append(
            {
                "blades": blades,
                "chord_m": chord,
                "stall": s.rotor.stall_ratio_max,
                "trim": s.rotor.converged,
                "sigma_e": ac.rotor.equivalent_solidity,
            }
        )
    for twist in (0.0, -8.0, -14.0, -18.0, -20.0):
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
    for rpm in (230.0, 240.0, 248.0, 255.0, 262.0):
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


def _power_curve(sized: SizedDesign) -> dict[str, Any]:
    ac = sized.design.aircraft
    hover = level_flight(ac, sized.mgw_kg, 0.0, 0.0)
    speeds = np.arange(0.0, 160.0, 5.0) * KNOT_M_S
    notes = forward_power_components(
        hover.thrust_n,
        hot_day(0.0).density_kg_m3,
        ac.rotor.disk_area_m2,
        ac.rotor.tip_speed_m_s,
        ac.rotor.equivalent_solidity,
        3.4,
        speeds,
    )
    rows = []
    for h in (0.0, CRUISE_ALTITUDE_M):
        for kt in range(0, 160, 5):
            s = level_flight(ac, sized.mgw_kg, h, kt * KNOT_M_S)
            rows.append(
                {
                    "h": h,
                    "kt": kt,
                    "installed": s.installed_kw,
                    "induced": s.induced_kw,
                    "profile": s.profile_kw,
                    "parasite": s.parasite_kw,
                    "tail": s.tail_kw,
                    "stall": s.rotor.stall_ratio_max,
                    "pitch_deg": s.pitch_deg,
                }
            )
    return {"rows": rows, "notes": {k: v.tolist() for k, v in notes.items()}}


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
    drive_case = size_design(with_extra_empty(design, _mass(sized)["drive_increment_kg"]))
    cross = size_design(design, Conditions(crosswind_m_s=35 * KNOT_M_S))
    fleets = {}
    for label, s in (("calm", sized), ("cross35", cross)):
        plan = plan_fleet(
            (s.m1.trip_time_s, s.m2.trip_time_s), (s.m1.trip_fuel_kg, s.m2.trip_fuel_kg), s.m2.pax
        )
        fleets[label] = plan.__dict__
    oei = _oei(sized)
    history = closure_history(design, 9100.0, 8)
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
        "mass": _mass(sized),
        "drivetrain": _drivetrain(sized),
        "speeds": _speeds(sized),
        "fuel_study": _fuel_study(sized),
        "fuel_audit": fuel_audit(design),
        "rev3": trade_studies(sized, low_mass),
        "rev2_mgw_kg": REV2_MGW_KG,
        "cg": cg,
        "cg_x_band_m": x_band,
        "cg_minimum_weight": light.__dict__,
        "flapping": _flapping(sized, flap_cases),
        "yaw": _yaw(sized, low_mass),
        "oei": oei,
        "dynamics": _dynamics(sized, oei["inertia_kg_m2"]),
        "trades": _trades(sized),
        "power_curve": _power_curve(sized),
        "fleet": fleets,
        "drive_scenario": {
            "mgw_kg": drive_case.mgw_kg,
            "empty_kg": drive_case.empty_kg,
            "m1": mission_dict(drive_case.m1),
            "m2_ten": mission_dict(drive_case.m2_ten),
            "m2": mission_dict(drive_case.m2),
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
