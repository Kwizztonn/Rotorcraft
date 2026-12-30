"""Numbers that the reports print and the review file does not hold (ADR 0037).

Run: ``python scripts/report_extras.py`` (about 2 min; ``cli review`` and ``scripts/design_b.py``
first). It writes ``assets/report_extras.json`` with one block per design: ``main`` (Rev4.0) and
``b`` (Design B). Each design runs in its own process, because Design B changes the constants
before the first import of ``rotorcraft.core``.
"""

import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from multiprocessing import get_context
from typing import TYPE_CHECKING, Any

from engine_alternative import ROOT
from scipy.optimize import brentq

import rotorcraft.common.constants as const

if TYPE_CHECKING:
    from rotorcraft.core.rotor import RotorDesign
    from rotorcraft.core.sizing import Design, SizedDesign

ASSET = ROOT / "assets" / "report_extras.json"
_REVIEWS = {"main": "output/review.json", "b": "output/design_b/review.json"}
_G = const.G_M_S2
_KT = const.KNOT_M_S
_CREW = const.CREW_COUNT * const.CREW_MEMBER_MASS_KG
_BAG = const.PAX_BAGGAGE_MASS_KG
_BODY = const.PAX_MASS_KG - _BAG
_FIN_WIND_KT = 35.0
_DECK_LIMIT_M = const.D_VALUE_LIMIT_M
_SAME_MASS_KG = 1e-3  # both numbers come from the same closure
Row = dict[str, float]


def _hover(
    sized: "SizedDesign", mass: float, h: float = 0.0, rotor: "RotorDesign | None" = None
) -> Row:
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.atmosphere import hot_day  # noqa: PLC0415
    from rotorcraft.core.closed_form import hover_cp  # noqa: PLC0415

    ac = sized.design.aircraft
    ac = ac if rotor is None else replace(ac, rotor=rotor)
    s, r, rho = level_flight(ac, mass, h, 0.0), ac.rotor, hot_day(h).density_kg_m3
    v_h = math.sqrt(s.thrust_n / (2.0 * rho * r.disk_area_m2))
    main = s.induced_kw + s.profile_kw
    scale = rho * r.disk_area_m2 * r.tip_speed_m_s**2
    ct = s.thrust_n / scale
    cp = 1000.0 * main / (scale * r.tip_speed_m_s)
    hand = float(hover_cp(ct, r.equivalent_solidity))  # type: ignore[arg-type]
    return {
        "thrust_n": s.thrust_n,
        "v_h_m_s": v_h,
        "ideal_kw": s.thrust_n * v_h / 1000.0,
        "induced_kw": s.induced_kw,
        "profile_kw": s.profile_kw,
        "main_kw": main,
        "fm": s.thrust_n * v_h / 1000.0 / main,
        "tail_kw": s.tail_kw,
        "installed_kw": s.installed_kw,
        "ct_sigma": s.ct_sigma,
        "stall": s.rotor.stall_ratio_max,
        "collective_deg": s.rotor.collective_deg,
        "cp": cp,
        "cp_hand": hand,
        "cp_hand_excess": hand / cp - 1.0,
        "tail_thrust_n": s.tail_thrust_n,
        "torque_nm": s.torque_nm,
    }


def _level(sized: "SizedDesign", kt: float, h: float, climb: float = 0.0) -> Row:
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.atmosphere import hot_day  # noqa: PLC0415

    ac = sized.design.aircraft
    s = level_flight(ac, sized.mgw_kg, h, kt * _KT, climb_m_s=climb)
    usable = const.TAIL_WIND_EFFECTIVENESS * ac.tail.capacity_n(hot_day(h).density_kg_m3)
    fin = max(0.0, s.tail_thrust_n - usable)
    pressure = 0.5 * hot_day(h).density_kg_m3 * max(kt * _KT, 1.0) ** 2
    return {
        "kt": kt,
        "h_m": h,
        "climb_m_s": climb,
        "induced_kw": s.induced_kw,
        "profile_kw": s.profile_kw,
        "parasite_kw": s.parasite_kw,
        "tail_kw": s.tail_kw,
        "installed_kw": s.installed_kw,
        "mu": kt * _KT / ac.rotor.tip_speed_m_s,
        "tip_mach": s.rotor.tip_mach,
        "stall": s.rotor.stall_ratio_max,
        "torque_nm": s.torque_nm,
        "tail_n": s.tail_thrust_n,
        "tail_usable_n": usable,
        "tail_short_n": fin,
        "fin_cl": fin / (pressure * const.VERTICAL_TAIL_AREA_M2),
    }


def rotor_numbers(sized: "SizedDesign", review: dict[str, Any]) -> dict[str, Any]:
    """Diameter, speed window, hover tables, power columns and blade pitch."""
    from rotorcraft.core.aircraft import d_value_m, level_flight  # noqa: PLC0415

    ac, h = sized.design.aircraft, const.CRUISE_ALTITUDE_M
    r, tail = ac.rotor, ac.tail.radius_m
    arm = const.TAIL_ARM_M - r.radius_m  # the tail rotor moves with the blade tip
    limit = brentq(lambda x: d_value_m(x, tail, x + arm) - _DECK_LIMIT_M, 5.0, 12.0)
    v = next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s

    def scaled(diameter: float) -> "RotorDesign":
        """Scale the rotor at constant tip speed and solidity."""
        k = 0.5 * diameter / r.radius_m
        return replace(r, radius_m=k * r.radius_m, rpm=r.rpm / k, c_eq_m=k * r.c_eq_m)

    def stall(rpm: float) -> float:
        slow = replace(ac, rotor=replace(r, rpm=rpm))
        return level_flight(slow, sized.mgw_kg, h, v).rotor.stall_ratio_max - 1.0

    def excess(kt: float) -> float:
        return level_flight(ac, sized.mgw_kg, h, kt * _KT).installed_kw - hover["installed_kw"]

    hover = _hover(sized, sized.mgw_kg)
    vmax = review["point"]["cruise"]["vmax_kt"]
    vbr, vlrc = review["speeds"]["vbr_m_s"] / _KT, v / _KT
    errors: dict[float, float] = {}
    for row in review["power_curve"]["rows"]:
        if row["kt"] >= 40.0:
            model = row["induced"] + row["profile"] + row["parasite"]
            error = abs(sum(row["notes"].values()) / model - 1.0)
            errors[row["h"]] = max(error, errors.get(row["h"], 0.0))
    straight = _hover(sized, sized.mgw_kg, 0.0, replace(r, tip=None))
    # stations of Table D-blade
    pitch = {
        f"{x:.3f}": hover["collective_deg"] + r.twist_deg * (x - 0.75)
        for x in (0.2, 0.466, 0.497, 0.75, 0.823, 0.854, 0.929, 1.0)
    }
    return {
        "hover_sl": hover,
        "hover_1830": _hover(sized, sized.mgw_kg, h),
        "hover_17m_kw": _hover(sized, sized.mgw_kg, 0.0, scaled(17.0))["installed_kw"],
        "hover_straight_tip_kw": straight["installed_kw"],
        "deck_limit_diameter_m": 2.0 * limit,
        "deck_margin_m": _DECK_LIMIT_M - d_value_m(r.radius_m, tail),
        "stall_rpm": brentq(stall, 0.94 * r.rpm, 1.05 * r.rpm, xtol=0.05),
        "level": [_level(sized, float(round(kt)), h) for kt in (90.0, vbr, vlrc, vmax)],
        "level_exact_vlrc": _level(sized, vlrc, h),
        "level_vmax_sl": _level(sized, review["point"]["sea_level"]["vmax_kt"], 0.0),
        "hover_power_speed_kt": brentq(excess, 120.0, 200.0, xtol=0.05),
        "closed_form_error": errors,
        "pitch_deg": pitch,
        "forward_model_5kt_kw": _level(sized, 5.0, 0.0)["installed_kw"],
    }


def tail_numbers(sized: "SizedDesign", review: dict[str, Any]) -> dict[str, Any]:
    """Tail-rotor reserve, hover ceilings for two fin factors, need of the fin in climb."""
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.atmosphere import hot_day  # noqa: PLC0415
    from rotorcraft.core.point_performance import ceiling_m  # noqa: PLC0415

    ac, worst = sized.design.aircraft, review["yaw"]["mgw"]["worst_n"]
    usable = const.TAIL_WIND_EFFECTIVENESS * ac.tail.capacity_n(hot_day(0.0).density_kg_m3)

    def ceiling(factor: float) -> float | None:
        def margin(h: float) -> float:
            capacity = float(ac.tail.capacity_n(hot_day(h).density_kg_m3))
            return factor * capacity - level_flight(ac, sized.mgw_kg, h, 0.0).tail_thrust_n

        return ceiling_m(margin)

    climb = {
        key: _level(sized, p["best_climb_kt"], h, p["best_climb_m_s"])
        for key, h in (("sea_level", 0.0), ("cruise", const.CRUISE_ALTITUDE_M))
        for p in (review["point"][key],)
    }
    return {
        "usable_n": usable,
        "usable_by_diameter_n": {
            str(t["diameter_m"]): const.TAIL_WIND_EFFECTIVENESS * t["capacity_n"]
            for t in review["yaw"]["tails"]
        },
        "worst_n": max(worst),
        "reserve_n": usable - max(worst),
        "reserve_share": usable / max(worst) - 1.0,
        "reserve_35kt_n": usable - worst[-1],
        "ceiling_075_m": ceiling(0.75),
        "ceiling_085_m": ceiling(0.85),
        "climb": climb,
    }


def balance_numbers(sized: "SizedDesign", review: dict[str, Any]) -> dict[str, Any]:
    """Return loading cases, tank positions, uncertainty and flapping limits."""
    from rotorcraft.app.cad_mass import zone_masses  # noqa: PLC0415
    from rotorcraft.core.rotor_review import flapping_review  # noqa: PLC0415
    from rotorcraft.core.sizing import mass_groups  # noqa: PLC0415

    groups = mass_groups(sized.design, sized.mgw_kg)
    empty = sum(g.mass_kg for g in groups)
    e_x, e_z = (sum(g.mass_kg * getattr(g, k) for g in groups) for k in ("x_m", "z_m"))
    seats = [x for x in const.SEAT_ROW_X_M for _ in const.SEAT_COLUMN_Y_M]
    m2, x_fuel = sized.m2, const.FUEL_X_M

    def case(
        rows: list[float], bags: int, fuel: float, crew: bool = True, x: float = x_fuel
    ) -> Row:
        c = _CREW if crew else 0.0
        mass = empty + c + _BODY * len(rows) + _BAG * bags + fuel
        mx = e_x + c * const.CREW_STATION_X_M + _BODY * sum(rows) + _BAG * bags * const.BAGGAGE_X_M
        mz = e_z + c * const.CREW_STATION_Z_M + _BODY * len(rows) * const.SEAT_Z_M
        mz += _BAG * bags * const.BAGGAGE_Z_M + fuel * const.FUEL_Z_M
        x_cg = (mx + fuel * x) / mass
        nose = mass * _G * (const.MAIN_GEAR_X_M - x_cg) / const.WHEELBASE_M / 1000.0
        return {
            "mass_kg": mass,
            "fuel_kg": fuel,
            "x_m": x_cg,
            "z_m": mz / mass,
            "nose_kn": nose,
            "moment_kg_m": mx + fuel * x,
        }

    def fuel_at(phase: str, mission: str) -> float:
        return float(next(p["fuel_kg"] for p in review["cg"][mission] if p["phase"] == phase))

    reserve = sum(s.fuel_kg for s in m2.segments[-2:])
    f1, f2 = sized.m1.fuel_loaded_kg, m2.fuel_loaded_kg
    pax2 = m2.pax
    front, aft = seats[:pax2], seats[-pax2:]
    land1, land2 = (fuel_at("FPSO landing", m) for m in ("m1", "m2"))
    end2 = fuel_at("Final reserve 30 min", "m2")
    cases = {
        "empty": case([], 0, 0.0, crew=False),
        "crew": case([], 0, 0.0),
        "minimum": case([], 0, reserve),
        "full_fuel": case([], 0, f2),
        "m1_takeoff": case(seats, 16, f1),
        "m1_landing": case(seats, 16, land1),
        "m1_pax_out": case([], 16, land1),
        "m1_bags_out": case(seats, 0, land1),
        "m1_end": case(seats, 16, 0.0),
        "m1_end_no_bags": case(seats, 0, 0.0),
        "m2_takeoff_front": case(front, pax2, f2),
        "m2_takeoff_aft": case(aft, pax2, f2),
        "m2_landing_front": case(front, pax2, land2),
        "m2_landing_aft": case(aft, pax2, land2),
        "m2_end_front": case(front, pax2, end2),
        "m2_end_aft": case(aft, pax2, end2),
        "m2_dry_front": case(front, pax2, 0.0),
        "m2_dry_aft": case(aft, pax2, 0.0),
        "pax12": case(seats[:12], 12, reserve),
    }
    tanks = {}
    for x in (const.FUEL_X_M, 6.80, 8.52):
        full = [case(*c, x=x)["x_m"] for c in ((seats, 16, f1), (front, pax2, f2), (aft, pax2, f2))]
        dry = [case(seats, 16, 0.0)["x_m"], case(front, pax2, 0.0)["x_m"]]
        shift = [1000.0 * (d - t) for d, t in zip(dry, full, strict=False)]
        tanks[f"{x:.3f}"] = {"takeoff_x_m": full, "shift_mm": shift}

    x1, mgw = cases["m1_takeoff"]["x_m"], sized.mgw_kg
    errors = {g["name"]: g["error_kg"] for g in review["mass"]["groups"]}
    rows = [
        (g.mass_kg, g.x_m, errors[r["name"]])
        for g, r in zip(groups, review["mass"]["groups"], strict=True)
    ]
    top = next(g for g in review["mass"]["groups"] if g["name"].startswith("Avionics"))
    more = top["range_kg"][1] - top["mass_kg"]
    x_top = groups[8].x_m
    _, x_zone, x_model = zone_masses(review)

    def flap(mass: float, x: float, z: float, key: str = "aft_deg") -> float:
        return float(flapping_review(sized, [(mass, [x], z)])[key])

    def limit(mass: float, z: float, key: str, lo: float, hi: float) -> float:
        stop = const.FLAPPING_STOP_DEG
        f_lo, f_hi = flap(mass, lo, z, key), flap(mass, hi, z, key)
        return lo + (stop - f_lo) * (hi - lo) / (f_hi - f_lo)  # flapping is linear in the CG

    z1, low = cases["m1_takeoff"]["z_m"], cases["minimum"]
    ends = (cases["m1_end"]["x_m"], cases["m2_end_aft"]["x_m"])
    return {
        "cases": cases,
        "tanks": tanks,
        "sigma_mass_mm": 1000.0 * math.sqrt(sum((e * (x - x1)) ** 2 for _, x, e in rows)) / mgw,
        "sigma_empty_kg": math.sqrt(sum(e * e for *_, e in rows)),
        "sigma_station_mm": 100.0 * math.sqrt(sum(m * m for m, *_ in rows)) / mgw,
        "avionics_more_kg": more,
        "avionics_shift_mm": 1000.0 * more * (x_top - x1) / (mgw + more),
        "skin_area_shift_mm": 1000.0 * (x_zone - x_model),
        "one_row_aft_mm": 1000.0 * _BODY * (seats[4] - seats[0]) / mgw,
        "flapping_deg": [flap(mgw, x, z1) for x in ends]
        + [flap(low["mass_kg"], low["x_m"], low["z_m"])],
        "flapping_per_10mm_deg": (flap(mgw, ends[0], z1) - flap(mgw, ends[1], z1))
        / (100.0 * (ends[1] - ends[0])),
        "x_limit_m": limit(mgw, z1, "aft_deg", 6.0, 6.4),
        "x_limit_light_m": limit(low["mass_kg"], low["z_m"], "aft_deg", 5.9, 6.3),
        "x_forward_stop_m": limit(mgw, z1, "forward_deg", 7.6, 8.0),
        "useful_load_kg": mgw - empty,
    }


def engine_failure_numbers(sized: "SizedDesign", review: dict[str, Any]) -> dict[str, Any]:
    """Hover margins at both ratings, mass limits, landing energy and its sensitivity."""
    from rotorcraft.core.oei import (  # noqa: PLC0415
        LandingProfile,
        rejected_landing,
        rotor_energy_kj,
        static_oei_mass_limit,
    )

    ac, pp, oei = sized.design.aircraft, sized.design.powerplant, review["oei"]
    brief, cert = oei["oei30_kw"], oei["certificate_oei30_kw"]
    two = brief * const.OEI2_TO_MCP / const.OEI30_TO_MCP
    out: dict[str, Any] = {
        "two_minute_kw": two,
        "one_engine_mcp_kw": pp.ratings(0.0).mcp_aeo_kw / 2,
    }
    energy = rotor_energy_kj(ac, oei["inertia_kg_m2"])
    for name, mission in (("m1", sized.m1), ("m2", sized.m2)):
        mass = {s.name: s.mass_end_kg for s in mission.segments}
        phases = {
            "arrival": mission.approach_mass_kg,
            "deck_takeoff": mass["FPSO passenger exchange"],
            "airport_landing": mass["Descent return"],
        }
        hover = {k: _hover(sized, m)["installed_kw"] for k, m in phases.items()}
        land = oei["landing"][name]
        peak = max(land["required_kw"])
        out[name] = {
            "mass_kg": phases,
            "hover_kw": hover,
            "brief_kw": {k: brief - p for k, p in hover.items()},
            "certificate_kw": {k: cert - p for k, p in hover.items()},
            "two_minute_short_kw": hover["arrival"] - two,
            "landing_peak_kw": peak,
            "landing_peak_s": land["time_s"][land["required_kw"].index(peak)],
            "landing_short_kw": peak - land["available_kw"],
            "rotor_gives_kj": energy * (1.0 - land["nr_min"] ** 2),
            "nr_min": land["nr_min"],
            "nr_min_certificate": land["nr_min_certificate"],
        }
    profiles = [
        {"speed_m_s": 20.0},
        {"speed_m_s": 28.0},
        {"sink_m_s": 2.5},
        {"decel_s": 6.0},
        {"decel_s": 12.0},
        {"flare_s": 2.0},
        {"flare_s": 4.0},
        {"touchdown_sink_m_s": 0.5},
    ]
    mass = sized.m1.approach_mass_kg
    lowest = [
        [
            rejected_landing(ac, mass, kw, oei["inertia_kg_m2"], LandingProfile(**p)).nr_min
            for p in profiles
        ]
        for kw in (brief, cert)
    ]
    return out | {
        "energy_kj": energy,
        "energy_s": energy / _hover(sized, sized.mgw_kg)["installed_kw"],
        "certificate_mass_kg": static_oei_mass_limit(ac, cert, 0.0),
        "brief_mass_kg": static_oei_mass_limit(ac, brief, 0.0),
        "profile_nr_brief": [min(lowest[0]), max(lowest[0])],
        "profile_nr_certificate": [min(lowest[1]), max(lowest[1])],
    }


def mission_numbers(sized: "SizedDesign", review: dict[str, Any]) -> dict[str, Any]:
    """Conditions of Table 8-fuel, one passenger less or more, mast stress, transmission mass."""
    from rotorcraft.core.mission import Conditions  # noqa: PLC0415
    from rotorcraft.core.sizing import size_design  # noqa: PLC0415

    wind = Conditions(crosswind_m_s=_FIN_WIND_KT * _KT)
    conditions = {
        "design": Conditions(),
        "flow_1pct": Conditions(flow_scale=1.01),
        "flow_5pct": Conditions(flow_scale=1.05),
        "side_wind": wind,
        "cruise_135kt": Conditions(cruise_cap_m_s=const.REV2_CRUISE_CAP_KT * _KT),
    }
    left = {}
    for name, cond in conditions.items():
        flights = (
            sized.fly(const.M1_RADIUS_M, const.M1_PAX, cond),
            sized.fly(const.M2_RADIUS_M, sized.m2.pax, cond),
        )
        left[name] = {
            "margin_kg": [f.reserve_margin_kg for f in flights],
            "time_min": [sum(s.time_s for s in f.segments) / 60.0 for f in flights],
        }
    slower = left["cruise_135kt"]["time_min"][1] - left["design"]["time_min"][1]
    arrival = sized.m1.approach_mass_kg
    power = [_hover(sized, m)["installed_kw"] for m in (arrival, arrival - const.PAX_MASS_KG)]
    d, wall = const.MAST_OUTER_DIAMETER_M, const.MAST_WALL_M
    polar = math.pi / 32.0 * (d**4 - (d - 2.0 * wall) ** 4)
    moment = review["flapping"]["hub_stiffness_nm_deg"] * const.FLAPPING_STOP_DEG
    bend = moment * d / polar / 1e6
    shear = review["drivetrain"]["mast_torque_mcp_nm"] * 0.5 * d / polar / 1e6
    return {
        "left": left,
        "slower_135kt_min": slower,
        "side_wind_mgw_kg": size_design(sized.design, wind).mgw_kg,
        "eleventh_passenger_kg": sized.fly(
            const.M2_RADIUS_M, sized.m2.pax + 1, Conditions()
        ).reserve_margin_kg,
        "one_passenger_less_kw": power[0] - power[1],
        "mast_mpa": [bend, shear, math.sqrt(bend**2 + 3.0 * shear**2)],
        "transmission_course_kg": 0.3507 * review["ratings"]["mcp_aeo_kw"] - 106.31,
    }


def speed_table(sized: "SizedDesign", masses_kg: tuple[float, ...]) -> list[dict[str, float]]:
    """Endurance, best-range and long-range cruise speed with the fuel flow at each, kt and kg/h."""
    from rotorcraft.core.performance import SpeedSchedule, power_grid  # noqa: PLC0415

    pp = sized.design.powerplant
    rows = []
    for h in (0.0, const.RESERVE_ALTITUDE_M, const.CRUISE_ALTITUDE_M):
        schedule = SpeedSchedule(power_grid(sized.design.aircraft, h), pp)
        for mass in masses_kg:
            best, long_range = schedule.best_range_and_lrc(mass)
            row = {"h_m": h, "mass_kg": mass}
            for key, v in (
                ("be", schedule.optimum(mass, "END")),
                ("br", best),
                ("lrc", long_range),
            ):
                if v is None:
                    raise ValueError(f"no long-range cruise speed at {mass} kg, {h} m")
                row[f"v_{key}_kt"] = v / const.KNOT_M_S
                flow = pp.fuel_flow_kg_h(schedule.grid.power_kw(mass, v), h)
                row[f"flow_{key}_kg_h"] = flow
            rows.append(row)
    return rows


def numbers(design: "Design", review: dict[str, Any]) -> dict[str, Any]:
    """All extra numbers of one design; the review must belong to the same design."""
    from rotorcraft.core.sizing import size_design  # noqa: PLC0415

    sized = size_design(design)
    if abs(review["mgw_kg"] - sized.mgw_kg) > _SAME_MASS_KG:
        raise ValueError(f"old review: {review['mgw_kg']} kg against {sized.mgw_kg} kg")
    balance = balance_numbers(sized, review)
    lightest = balance["cases"]["minimum"]["mass_kg"]
    return {
        "rotor": rotor_numbers(sized, review),
        "tail": tail_numbers(sized, review),
        "balance": balance,
        "speeds": speed_table(sized, (lightest, 8000.0, 9000.0, sized.mgw_kg)),
        "engine_failure": engine_failure_numbers(sized, review),
        "missions": mission_numbers(sized, review),
    }


def run(name: str) -> dict[str, Any]:
    """Extra numbers of ``main`` or ``b``; call it only in a fresh process."""
    if name == "b":
        import design_b  # noqa: PLC0415

        design_b.set_constants()
        design = design_b.make_design()
    else:
        from rotorcraft.core.sizing import Design  # noqa: PLC0415

        design = Design()
    review = json.loads((ROOT / _REVIEWS[name]).read_text(encoding="utf-8"))
    return numbers(design, review.get("data", review))


if __name__ == "__main__":
    with ProcessPoolExecutor(2, mp_context=get_context("spawn"), max_tasks_per_child=1) as pool:
        results = dict(zip(_REVIEWS, pool.map(run, _REVIEWS), strict=True))
    from rotorcraft.io.results import write_json

    write_json(results, ASSET)
