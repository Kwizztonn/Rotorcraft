"""Rotor and handling review: flapping, yaw, OEI / CAT A, inertia and blade dynamics (SI).

Split from ``review`` (module size). One blade model (``blade_model``: AFDD
blade mass uniform from the hinge plus the droop tip mass) feeds the hub
stiffness, the rotor inertia and the Lock number [Johnson2013, Ch. 5;
Johnson2012NDARC, §19-2]; the analyses are those of the 30 Nov review
[BellVFS2026RFP, §2.4-2.5].
"""

import math
from typing import Any

import numpy as np

from rotorcraft.common.constants import (
    CLIMB_POWER_FACTOR,
    CRUISE_ALTITUDE_M,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    KNOT_M_S,
    MR_HINGE_OFFSET_M,
    MR_HUB_HEIGHT_M,
    MR_MAST_TILT_DEG,
    MR_TIP_MASS_STATION,
    POLAR_LIFT_SLOPE_PER_RAD,
)
from rotorcraft.core.aircraft import TailRotor, d_value_m, level_flight, tip_gap_m
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.dynamics import (
    BladeMoments,
    blade_mass_moments,
    flapping_trim,
    hub_stiffness_nm_rad,
    lock_number,
    rigid_modes,
)
from rotorcraft.core.oei import (
    LandingProfile,
    droop_history,
    net_shaft_kw,
    rejected_landing,
    required_inertia_kg_m2,
    static_oei_mass_limit,
)
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.sizing import (
    SizedDesign,
    blade_mass_kg,
)
from rotorcraft.core.yaw import ndarc_tail_diameter_m, worst_heading, yaw_sweep

__all__ = ["blade_model", "dynamics_review", "flapping_review", "oei_review", "yaw_review"]

_MAST_TILTS_DEG = (0.0, 1.0, 2.0, 3.0, 4.0, 4.5, 5.0, 6.0)
_YAW_WINDS_KT = (0.0, 0.5, 1.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 20.0, 25.0, 30.0, 35.0)
_OEI_SPEEDS_KT = (0.0, 10.0, 20.0, 25.0, 30.0, 35.0, 40.0, 46.65, 50.0, 60.0, 70.0, 80.0)


def blade_model(rotor: RotorDesign) -> BladeMoments:
    """One blade model for hub stiffness, inertia and Lock number (dynamics docstring)."""
    return blade_mass_moments(
        blade_mass_kg(rotor),
        rotor.radius_m,
        MR_HINGE_OFFSET_M / rotor.radius_m,
        rotor.tip_mass_kg,
        MR_TIP_MASS_STATION,
    )


def flapping_review(
    sized: SizedDesign, cases: list[tuple[float, list[float], float]]
) -> dict[str, Any]:
    """Hover/35 kt and cruise flapping for each mast tilt (hub-moment equilibrium).

    ``cases`` holds (mass, CG stations, CG height) at the maximum and minimum
    weight [BellVFS2026RFP, §2.4: cyclic authority, 35 kt any direction].
    """
    ac = sized.design.aircraft
    r = ac.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    blade = blade_model(r)
    k_hub = hub_stiffness_nm_rad(r.blades, e, r.radius_m, r.omega_rad_s, blade.first_moment_kg_m)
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
    """OEI mass limits, 1-s droop with the blade-model inertia and the CAT A landing (§2.4-2.5)."""
    ac, pp = sized.design.aircraft, sized.design.powerplant
    rate = pp.ratings(0.0)
    limits = [static_oei_mass_limit(ac, rate.oei30_kw, v * KNOT_M_S) for v in _OEI_SPEEDS_KT]
    r = ac.rotor
    inertia = r.blades * blade_model(r).axis_inertia_kg_m2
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


def dynamics_review(sized: SizedDesign) -> dict[str, float]:
    """Rigid flap/lag frequencies, Lock number and blade mass data (§2.5)."""
    r = sized.design.aircraft.rotor
    e = MR_HINGE_OFFSET_M / r.radius_m
    modes = rigid_modes(e)
    blade = blade_model(r)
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
        "blade_mass_kg": blade_mass_kg(r),
        "tip_mass_kg": r.tip_mass_kg,
        "polar_inertia_kg_m2": r.blades * blade.axis_inertia_kg_m2,
    }
