"""Rotor and handling review: flapping, yaw, OEI / CAT A, inertia and rigid blade data (SI).

Split from ``review`` (module size). One blade model (``blade_model``: AFDD
blade mass uniform from the hinge) feeds the hub stiffness, the rotor inertia
and the Lock number [Johnson2013, Ch. 5; Johnson2012NDARC, §19-2]; the
analyses are those of the 30 Nov review [BellVFS2026RFP, §2.4].
"""

import math
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    CLIMB_POWER_FACTOR,
    CRUISE_ALTITUDE_M,
    DRIVELINE_EFFICIENCY,
    FLAPPING_STOP_DEG,
    G_M_S2,
    HELIDECK_HEIGHT_M,
    KNOT_M_S,
    MR_HINGE_OFFSET_M,
    MR_MAST_TILT_DEG,
    POLAR_LIFT_SLOPE_PER_RAD,
    REV31_HUB_HEIGHT_M,
    TOP_TO_MCP,
)
from rotorcraft.core.aircraft import TailRotor, d_value_m, level_flight, tip_gap_m
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.cat_a_takeoff import (
    ACCEL_M_S2,
    DECK_CLIMB_M_S,
    RUNWAY_TDP_HEIGHT_M,
    TOUCHDOWN_SPEED_M_S,
    V_CLIMB_M_S,
    V_TOSS_M_S,
    EnginePower,
    FlightState,
    Path,
    deck_clearance_m,
    deck_decision_height_m,
    fly_away,
    normal_takeoff,
    rejected_takeoff,
    runway_decision_speed_m_s,
    takeoff_distance_m,
)
from rotorcraft.core.dynamics import (
    BladeMoments,
    blade_mass_moments,
    flapping_trim,
    hub_stiffness_nm_rad,
    lock_number,
    rigid_modes,
)
from rotorcraft.core.layout import (
    blade_clearance,
    mast_extension_drag_m2,
    mast_extension_kg,
    tail_down_angle_deg,
    tail_rotor_strike_angle_deg,
)
from rotorcraft.core.oei import (
    LandingProfile,
    PowerMap,
    net_shaft_kw,
    power_map,
    rejected_landing,
    rotor_energy_kj,
    static_oei_mass_limit,
)
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.selection import certificate_oei30_kw
from rotorcraft.core.sizing import (
    SizedDesign,
    blade_mass_kg,
)
from rotorcraft.core.yaw import ndarc_tail_diameter_m, worst_heading, yaw_sweep

__all__ = [
    "blade_model",
    "cat_a_review",
    "clearance_review",
    "dynamics_review",
    "flapping_review",
    "oei_review",
    "yaw_review",
]

_DECK_LOADING = 5  # ledger row of the FPSO idle; its end mass is the FPSO take-off mass
_MAST_TILTS_DEG = (0.0, 1.0, 2.0, 3.0, 4.0, 4.5, 5.0, 6.0)
_YAW_WINDS_KT = (0.0, 0.5, 1.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0, 25.0, 30.0, 35.0)
_HUB_SCAN_M = tuple(REV31_HUB_HEIGHT_M + 0.05 * i for i in range(13))  # 4.05-4.65 m
_OEI_SPEEDS_KT = (0.0, 10.0, 20.0, 25.0, 30.0, 35.0, 40.0, 46.65, 50.0, 60.0, 70.0, 80.0)


def blade_model(rotor: RotorDesign) -> BladeMoments:
    """One blade model for hub stiffness, inertia and Lock number (dynamics docstring)."""
    return blade_mass_moments(
        blade_mass_kg(rotor),
        rotor.radius_m,
        MR_HINGE_OFFSET_M / rotor.radius_m,
    )


def flapping_review(
    sized: SizedDesign, cases: list[tuple[float, list[float], float]]
) -> dict[str, Any]:
    """Hover (calm and 35 kt) and cruise flapping for each mast tilt (hub-moment equilibrium).

    ``cases`` holds (mass, CG stations, CG height) at the maximum and minimum
    weight [BellVFS2026RFP, §2.4: cyclic authority, 35 kt any direction].
    """
    ac = sized.design.aircraft
    r = ac.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    blade = blade_model(r)
    k_hub = hub_stiffness_nm_rad(r.blades, e, r.radius_m, r.omega_rad_s, blade.first_moment_kg_m)
    wind = 35 * KNOT_M_S
    airs = [(0.0, 0.0)] + [
        (wind * math.cos(b), wind * math.sin(b)) for b in np.radians(np.arange(0.0, 360.0, 15.0))
    ]
    hover = [
        (z, level_flight(ac, mass, 0.0, u, v, x_cg_m=x, z_cg_m=z))
        for mass, xs, z in cases
        for x in xs
        for u, v in airs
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
        fl = [flapping_trim(st, tau, k_hub, ac.hub_height_m - zc) for zc, st in hover]
        cr = {kt: flapping_trim(st, tau, k_hub, ac.hub_height_m - z) for kt, st in cruise.items()}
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
    chosen_flap = [
        flapping_trim(st, MR_MAST_TILT_DEG, k_hub, ac.hub_height_m - zc) for zc, st in hover
    ]
    # Calm-air hover attitude with hub moment and tail-rotor height [Bramwell2001, Eqs. 4.16-4.17].
    calm = chosen_flap[:: len(airs)]
    return {
        **chosen,
        "study": study,
        "cyclic145_deg": cruise[145].rotor.cyclic_deg,
        # Swashplate cyclic relative to the shaft = cyclic relative to the tip-path plane + flapping
        # (equivalence of flapping and feathering) [Leishman2006, Ch. 4]. The sum of the two
        # magnitudes is an upper bound for every direction of the two vectors.
        "hover_cyclic_max_deg": max(
            st.rotor.cyclic_deg + math.hypot(f.flap_aft_deg, f.flap_starboard_deg)
            for (_, st), f in zip(hover, chosen_flap, strict=True)
        ),
        "hover_collective_max_deg": max(st.rotor.collective_deg for _, st in hover),
        "hover_roll_min_deg": min(f.roll_deg for f in calm),
        "hover_roll_max_deg": max(f.roll_deg for f in calm),
        "hub_stiffness_nm_deg": k_hub * math.pi / 180.0,
        "cases": [{"mass_kg": m, "x_cg_m": x, "z_cg_m": zc} for m, x, zc in cases],
    }


def _clearance_row(hub_m: float, demand_deg: float) -> dict[str, float]:
    stop = blade_clearance(hub_m, FLAPPING_STOP_DEG)
    return {
        "hub_m": hub_m,
        "gap0_m": blade_clearance(hub_m, 0.0).gap_m,
        "gap_demand_m": blade_clearance(hub_m, demand_deg).gap_m,
        "gap_stop_m": stop.gap_m,
        "x_stop_m": stop.x_m,
        "y_stop_m": stop.y_m,
    }


def clearance_review(sized: SizedDesign, flap_demand_deg: float) -> dict[str, Any]:
    """Blade-fuselage clearance over hub height, blade flapped down at any azimuth.

    Gaps at 0 deg, at the largest trim flapping (applied downward everywhere,
    conservative) and at the flapping stop; CS 29.661 [EASACS29]. The mast
    extension mass and drag follow ``layout`` [Hoerner1965].
    """
    ac = sized.design.aircraft
    return {
        "hub_height_m": ac.hub_height_m,
        "flap_stop_deg": FLAPPING_STOP_DEG,
        "flap_demand_deg": flap_demand_deg,
        "rev31": _clearance_row(REV31_HUB_HEIGHT_M, flap_demand_deg),
        "design": _clearance_row(ac.hub_height_m, flap_demand_deg),
        "scan": [_clearance_row(h, flap_demand_deg) for h in _HUB_SCAN_M],
        "mast_extension_m": ac.mast_extension_m,
        "mast_kg": mast_extension_kg(ac.mast_extension_m),
        "mast_drag_m2": mast_extension_drag_m2(ac.mast_extension_m),
        "tail_down_deg": tail_down_angle_deg(),
        "tail_rotor_strike_deg": tail_rotor_strike_angle_deg(ac.tail.radius_m),
    }


def yaw_review(sized: SizedDesign, low_mass: float) -> dict[str, Any]:
    """Tail-rotor thrust demand over wind speed and heading at MGW and minimum weight (§2.4)."""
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


def oei_review(sized: SizedDesign) -> dict[str, Any]:
    """OEI mass limits and the CAT A landing with the blade-model inertia (§2.4)."""
    ac, pp = sized.design.aircraft, sized.design.powerplant
    rate = pp.ratings(0.0)
    limits = [static_oei_mass_limit(ac, rate.oei30_kw, v * KNOT_M_S) for v in _OEI_SPEEDS_KT]
    r = ac.rotor
    inertia = r.blades * blade_model(r).axis_inertia_kg_m2
    tcds_kw = (pp.count - 1) * certificate_oei30_kw(pp.engine.name)
    landing = {}
    for name, res in (("m1", sized.m1), ("m2", sized.m2)):
        lr = rejected_landing(ac, res.approach_mass_kg, rate.oei30_kw, inertia, LandingProfile())
        hover = level_flight(ac, res.approach_mass_kg, 0.0, 0.0).installed_kw
        cert = rejected_landing(ac, res.approach_mass_kg, tcds_kw, inertia, LandingProfile())
        landing[name] = {
            "mass_kg": res.approach_mass_kg,
            "nr_min": lr.nr_min,
            "nr_min_certificate": cert.nr_min,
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
        "certificate_oei30_kw": tcds_kw,
        "inertia_kg_m2": inertia,
        "landing": landing,
        "oei_climb_80kt_m_s": climb,
        "ldp_speed_m_s": LandingProfile().speed_m_s,
    }


def _path_data(path: Path) -> dict[str, Any]:
    """Time history of a path for the figures, with its lowest height and rotor speed."""
    out: dict[str, Any] = {key: value.tolist() for key, value in vars(path).items()}
    return out | {"nr_min": path.nr_min, "height_min_m": path.height_min_m}


def _runway_case(table: PowerMap, power: EnginePower) -> dict[str, Any]:
    """Runway take-off: TDP, accelerate-stop and take-off distances (29.61, 29.62)."""
    speed, all_safe = runway_decision_speed_m_s(table, power)
    start = FlightState(speed, RUNWAY_TDP_HEIGHT_M, 0.0)
    normal, height, _, _ = normal_takeoff(speed)
    go = fly_away(table, start, power)
    stop = rejected_takeoff(table, start, power, min(speed, TOUCHDOWN_SPEED_M_S))
    roll = float(stop.speed_m_s[-1]) ** 2 / (2.0 * ACCEL_M_S2)
    return {
        "tdp_speed_m_s": speed,
        "tdp_height_m": RUNWAY_TDP_HEIGHT_M,
        "all_rejections_safe": all_safe,
        "normal": {"distance_m": normal.tolist(), "height_m": height.tolist()},
        "continued": _path_data(go),
        "rejected": _path_data(stop),
        "takeoff_distance_m": float(normal[-1]) + takeoff_distance_m(go),
        "rejected_distance_m": float(normal[-1] + stop.distance_m[-1]) + roll,
    }


def _deck_case(table: PowerMap, power: EnginePower) -> dict[str, Any]:
    """Vertical take-off from the helideck: TDP height, deck-edge and water clearance (29.60)."""
    height, all_safe = deck_decision_height_m(table, power)
    start = FlightState(0.0, height, DECK_CLIMB_M_S)
    go = fly_away(table, start, power)
    return {
        "tdp_height_m": height,
        "all_rejections_safe": all_safe,
        "continued": _path_data(go),
        "rejected": _path_data(rejected_takeoff(table, start, power, 0.0)),
        "deck_clearance_m": deck_clearance_m(go),
        "water_clearance_m": HELIDECK_HEIGHT_M + go.height_min_m,
    }


def cat_a_review(sized: SizedDesign) -> dict[str, Any]:
    """Category A take-offs and the balked landing for the Brief and the certificate rating."""
    ac, pp = sized.design.aircraft, sized.design.powerplant
    rate = pp.ratings(0.0)
    left = pp.count - 1  # engines after the failure
    mcp_left = left * pp.installed_mcp_one_kw(0.0)
    inertia = ac.rotor.blades * blade_model(ac.rotor).axis_inertia_kg_m2
    energy = rotor_energy_kj(ac, inertia)
    sustained = net_shaft_kw(mcp_left * TOP_TO_MCP)
    ratings = {"brief": rate.oei30_kw, "certificate": left * certificate_oei30_kw(pp.engine.name)}
    power = {k: EnginePower(net_shaft_kw(kw), sustained, energy) for k, kw in ratings.items()}
    airport = power_map(ac, sized.mgw_kg)
    out: dict[str, Any] = {
        "v_toss_m_s": V_TOSS_M_S,
        "airport_mass_kg": sized.mgw_kg,
        "climb_200ft_m_s": airport.climb_m_s(V_TOSS_M_S, sustained),
        "climb_1000ft_m_s": airport.climb_m_s(V_CLIMB_M_S, net_shaft_kw(mcp_left)),
        "runway": {k: _runway_case(airport, p) for k, p in power.items()},
        "deck": {},
        "balked": {},
    }
    ldp = LandingProfile()
    ldp_height = float(ldp.sink_m_s * (ldp.recognition_s + ldp.decel_s))
    ldp_height -= (ldp.sink_m_s - ldp.touchdown_sink_m_s) * ldp.flare_s / 2.0
    for name, res in (("m1", sized.m1), ("m2", sized.m2)):
        deck = power_map(ac, res.segments[_DECK_LOADING].mass_end_kg)
        out["deck"][name] = {k: _deck_case(deck, p) for k, p in power.items()}
        out["deck"][name]["mass_kg"] = deck.mass_kg
        arrival = power_map(ac, res.approach_mass_kg)
        start = FlightState(ldp.speed_m_s, ldp_height, -ldp.sink_m_s)
        out["balked"][name] = {k: _path_data(fly_away(arrival, start, p)) for k, p in power.items()}
    return out


def dynamics_review(sized: SizedDesign) -> dict[str, float]:
    """Rigid flap/lag frequencies, Lock number and blade mass data.

    The lag mode seen by the airframe is split into a progressive (nu_zeta + 1)
    and a regressive |nu_zeta - 1| Omega whirl [Seddon2011, §4.4.6]; with
    nu_zeta < 1 the regressive one can meet the airframe-on-gear modes (ground
    resonance), so lag dampers and gear damping are required.
    """
    r = sized.design.aircraft.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    blade = blade_model(r)
    modes = rigid_modes(e, r.radius_m, blade)
    return {
        "hinge_offset": e,
        "flap_per_rev": modes.flap_per_rev,
        "lag_per_rev": modes.lag_per_rev,
        "lock_number": lock_number(
            hot_day(0.0).density_kg_m3,
            POLAR_LIFT_SLOPE_PER_RAD,
            r.c_eq_m,
            r.radius_m,
            blade.hinge_inertia_kg_m2,
        ),
        "rotor_hz": r.rpm / 60.0,
        "regressive_lag_hz": abs(modes.lag_per_rev - 1.0) * r.rpm / 60.0,
        "progressive_lag_hz": (modes.lag_per_rev + 1.0) * r.rpm / 60.0,
        "blade_mass_kg": blade_mass_kg(r),
        "polar_inertia_kg_m2": r.blades * blade.axis_inertia_kg_m2,
    }
