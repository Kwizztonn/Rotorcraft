"""Repeat the complete review with other engines and with a rotor matched to them (ADR 0036).

Run: ``python scripts/engine_alternative.py`` (about 6 min on four cores). It writes one complete
review per case to ``output/engine_alternative/<case>.json`` (not versioned) and the condensed data
of the separate engine report to ``assets/engine_alternative.json``.

As in ``scripts/input_audit.py``, every case runs in its own process, which changes the constants
before the first import of ``rotorcraft.core``. The frozen Rev3.9 design in the package is not
touched, and every calculation, drawing and check follows the constants of the case.
"""

import argparse
import json
import logging
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from multiprocessing import get_context
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

import rotorcraft.common.constants as const
from rotorcraft.common.units import m_s_to_kt, sfc_lb_hp_h_to_kg_kw_h

if TYPE_CHECKING:
    from rotorcraft.core.sizing import Design

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / "assets" / "engine_alternative.json"
FULL = ROOT / "output" / "engine_alternative"
_WORKERS = 4
_LONGEST_LIST = 12  # longer number series (time histories, blade stations) stay in the full file
# One step lower than for Rev3.9: the lighter aircraft land empty below 6,500 kg
_GRID = {"GRID_MASS_MIN_KG": 6250.0}
# Parts of the review that compare Rev3.9 with its own earlier revisions or with other studies
_REV39_ONLY = {
    "rev3",
    "engine_options",
    "fuel_audit",
    "team_scenario",
    "hover_validation",
    "prouty_cards",
    "blade_study",
    "rev2_mgw_kg",
}

_CT7 = const.CT7_FAMILY_MCP_SFC_KG_KWH
_RTM_RPM = 21_675.0  # output shaft speed of the AEO ratings [EASA2024E009]


@dataclass(frozen=True)
class Engine:
    """Fields of ``core.engine_options.EngineOption``, which must not be imported here."""

    name: str
    dry_mass_kg: float
    mcp_kw: float
    sfc_kg_kwh: float
    basis: str
    count: int = 2
    oei30_kw: float | None = None
    output_rpm: float = const.CT7_8A6_MCP_OUTPUT_RPM


RTM322 = Engine("RTM322-01/9A C3098", 232.15, 1611.0, _CT7, "EASA E.009", 2, 2204.0, _RTM_RPM)
AL5512 = Engine(  # MCP: FAA; mass and 30-min OEI rating second-hand; SFC: T55 class, assumed
    "AL5512", 354.0, 2218.0, sfc_lb_hp_h_to_kg_kw_h(0.53), "FAA E4NE, second-hand", 2, 3248.0
)
CTS800 = Engine("CTS800-4N", 185.1, 955.0, _CT7, "EASA E.232", 3, 1208.0)
CT7_THREE = Engine("CT7-8A6", const.CT7_8A6_DRY_MASS_KG, 1736.0, _CT7, "EASA E.010", 3, 2122.0)
# Every engine that was screened with the Rev3.9 airframe and rotor
SCREEN = (
    Engine("CT7-8A6", const.CT7_8A6_DRY_MASS_KG, 1736.0, _CT7, "EASA E.010", 2, 2122.0),
    Engine("CT7-8F5", 239.5, 1604.0, _CT7, "EASA E.010", 2, 2031.0),
    Engine("RTM322-01/9A", 232.15, 1566.0, _CT7, "EASA E.009", 2, 2204.0, _RTM_RPM),
    RTM322,
    Engine("Makila 2A1", 278.9, 1303.0, _CT7, "EASA E.006", 2, 1776.0),
    AL5512,
    Engine(  # 30-minute OEI rating equals the take-off rating
        "JFTD12A-5A", 424.1, 3303.0, sfc_lb_hp_h_to_kg_kw_h(0.65), "EASA E.106", 2, 3579.0
    ),
    Engine(  # certified in Russia only; trade data, SFC as published by a dealer
        "TV7-117V", 435.0, 1471.0, 0.279, "no EASA/FAA certificate", 2, 2758.0
    ),
    CTS800,
    Engine("PT6C-67E", 217.0, 900.0, _CT7, "EASA E.022", 3, 1485.0),
    Engine("PT6C-67A", 207.3, 1024.0, _CT7, "EASA E.022", 3, 1749.0),
    Engine("Aneto-1K", 260.0, 914.0, _CT7, "EASA E.009", 3, 1572.0),
    Engine("CT7-2F1", 218.6, 1277.0, _CT7, "EASA E.010", 3, 1588.0),
    CT7_THREE,
)

_BOOM_M = 0.37  # the tail rotor and everything on the fin move aft with the tip of the longer blade


def _aft(points: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float], ...]:
    return tuple((round(x + _BOOM_M, 3), z) for x, z in points)


def _frames_aft(frames: tuple[tuple[float, str], ...]) -> tuple[tuple[float, str], ...]:
    """Frames of the tail boom moved with the longer boom; the others stay."""
    boom_x = const.MASS_ZONES_M[3][1]
    return tuple((round(x + _BOOM_M, 3) if x > boom_x else x, name) for x, name in frames)


# Main design at the time of this study; the package holds Rev4.0 since ADR 0037
_FRAMES_REV39 = tuple(  # Rev4.0 moved this frame with its larger stabiliser
    (14.62 if name == "stabiliser spar" else x, name) for x, name in const.STRUCTURE_FRAMES_M
)
REV39: dict[str, Any] = {
    "MR_RPM": 248.0,
    "HORIZONTAL_TAIL_AREA_M2": 3.0,
    "HORIZONTAL_TAIL_LE_X_M": 14.40,
    "COWLING_BOX_M": (5.70, 9.40, 0.95, 3.20, 3.85),
    "ENGINE_Y_M": 0.62,
    "ENGINE_Z_M": 3.47,
    "ENGINE_DIAMETER_M": 0.40,
    "STRUCTURE_FRAMES_M": _FRAMES_REV39,
}
_REV39_GROUPS = {0: 6.92}
ROTOR: dict[str, Any] = {
    "MR_RADIUS_M": 8.58,
    "MR_RPM": 232.0,
    "MR_EQUIVALENT_CHORD_M": 0.43,
    "MR_TWIST_DEG": -20.0,
}
# Airframe changes of the matched design: tail group 0.37 m aft, bumper 40 mm higher (first contact
# stays above 8 deg), engine bay and cowling for the certificate envelope of the engine
# (1,181 x 689 x 648 mm) beside the gearbox mounts at +-0.45 m.
AIRFRAME: dict[str, Any] = {
    "TAIL_ARM_M": const.TAIL_ARM_M + _BOOM_M,
    "FUSELAGE_STATIONS_M": (
        *const.FUSELAGE_STATIONS_M[:-2],
        *((round(x + _BOOM_M, 3), *rest) for x, *rest in const.FUSELAGE_STATIONS_M[-2:]),
    ),
    "HORIZONTAL_TAIL_LE_X_M": 14.77,  # stabiliser of 3.0 m^2
    "FIN_OUTLINE_M": _aft(const.FIN_OUTLINE_M),
    "VENTRAL_FIN_OUTLINE_M": tuple(
        (x, 1.43 if z == 1.39 else z) for x, z in _aft(const.VENTRAL_FIN_OUTLINE_M)
    ),
    "TAIL_BUMPER_X_M": round(const.TAIL_BUMPER_X_M + _BOOM_M, 3),
    "TAIL_BUMPER_Z_M": 1.37,
    "MASS_ZONES_M": (
        *const.MASS_ZONES_M[:-2],
        ("Tail boom", 9.70, 16.27),
        ("Fin and tail rotor", 16.27, 19.17),
    ),
    "STRUCTURE_FRAMES_M": _frames_aft(const.STRUCTURE_FRAMES_M),
    "COWLING_BOX_M": (5.70, 9.40, 1.30, 3.20, 4.00),
    "ENGINE_X_M": (6.75, 7.93),
    "ENGINE_Y_M": 0.80,
    "ENGINE_Z_M": 3.55,
    "ENGINE_DIAMETER_M": 0.65,
}


@dataclass(frozen=True)
class Case:
    """One complete re-run: engine, constants to replace and CG stations of moved mass groups."""

    engine: Engine
    constants: dict[str, Any] = field(default_factory=dict)
    group_x_m: dict[int, float] = field(default_factory=dict)  # index in core.mass.TEAM_GROUPS


# Mass groups that move with the tail: tail rotor by 0.37 m; fuselage and drive by the share of
# their mass that sits on the longer boom and the fin. A third engine sits behind the gearbox
# (centre x = 8.60 m), so the group centre is (2 x 7.35 + 8.60) / 3.
_TAIL_GROUPS = {0: 6.975, 2: 17.42, 3: 7.70}
_THIRD_ENGINE = {4: 7.77}
CASES: dict[str, Case] = {
    "swap": Case(RTM322),
    "matched": Case(
        RTM322,
        ROTOR | AIRFRAME | {"STRUCTURE_FRAMES_M": _frames_aft(_FRAMES_REV39)},
        _TAIL_GROUPS,
    ),
    "al5512": Case(AL5512),
    "cts800_three": Case(CTS800, group_x_m=_THIRD_ENGINE),
    "ct7_three": Case(CT7_THREE, group_x_m=_THIRD_ENGINE),
}
# Rotors tried around the chosen one (airframe of the matched case)
ROTORS = tuple(
    ROTOR | change
    for change in (
        {},
        {"MR_RPM": 216.0, "MR_EQUIVALENT_CHORD_M": 0.49},
        {"MR_RPM": 224.0, "MR_EQUIVALENT_CHORD_M": 0.46},
        {"MR_RPM": 240.0},
        {"MR_EQUIVALENT_CHORD_M": 0.40},
        {"MR_TWIST_DEG": -18.0},
        {"MR_RADIUS_M": 8.40},
    )
)


def apply(constants: dict[str, Any], group_x_m: dict[int, float]) -> None:
    """Replace constants and group stations; call it only in a fresh process."""
    for key, value in constants.items():
        if not hasattr(const, key):
            raise AttributeError(key)
        setattr(const, key, value)
    # core.mass imports constants only, so the other core modules still copy the changed groups
    from rotorcraft.core import mass  # noqa: PLC0415

    mass.TEAM_GROUPS = tuple(
        g._replace(x_m=group_x_m.get(i, g.x_m), z_m=const.ENGINE_Z_M if i == 4 else g.z_m)
        for i, g in enumerate(mass.TEAM_GROUPS)
    )


def apply_case(name: str | None, extra: dict[str, Any] | None = None) -> None:
    """Turn the package into Rev3.9 (``None``) or into one case built on it."""
    case = Case(SCREEN[0]) if name is None else CASES[name]
    apply(REV39 | case.constants | (extra or {}), _REV39_GROUPS | case.group_x_m)


def compact(value: object) -> object:
    """Drop number series longer than ``_LONGEST_LIST`` from nested results."""
    if isinstance(value, dict):
        kept = {k: compact(v) for k, v in value.items()}
        return {k: v for k, v in kept.items() if v is not None or value[k] is None}
    if isinstance(value, list | tuple):
        if len(value) > _LONGEST_LIST and not isinstance(value[0], dict):
            return None
        return [compact(v) for v in value]
    return value


def mixed_day(review: dict[str, Any]) -> dict[str, float]:
    """Mission 2 cruise speed that fits two sorties of each mission into the 12 h of one aircraft.

    The time over 12 h is taken from the cruise of the two Mission 2 sorties. The extra fuel
    follows the specific range at the cruise mass of the review. The time is negative, and the
    speed below V_LRC, when the day already fits.
    """
    over_s = 2.0 * sum(review["fleet"]["calm"]["cycle_s"]) - const.OPERATING_DAY_S
    legs = [s for s in review["m2"]["segments"] if s["kind"] == "LRC"]
    time_s, fuel_kg = (sum(leg[key] for leg in legs) for key in ("time_s", "fuel_kg"))
    old = sum(leg["tas_m_s"] * leg["time_s"] for leg in legs) / time_s
    new = old * time_s / (time_s - over_s / 2.0)
    speeds = review["speeds"]
    grid = speeds["speeds_m_s"]
    if not grid[0] <= new <= grid[-1]:
        raise ValueError(f"cruise at {new:.1f} m/s is outside the speed grid")
    range_old, range_new = np.interp([old, new], grid, speeds["sr_m_kg"])
    return {
        "over_s": over_s,
        "vlrc_kt": m_s_to_kt(old),
        "speed_kt": m_s_to_kt(new),
        "extra_fuel_kg": float(fuel_kg * (range_old / range_new - 1.0)),
    }


def _partial_review(design: "Design", reason: str) -> dict[str, Any]:
    """Sizing, missions and engine-failure results of a case whose rotor stalls in cruise."""
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.review import mission_dict  # noqa: PLC0415
    from rotorcraft.core.rotor_review import cat_a_review, oei_review  # noqa: PLC0415
    from rotorcraft.core.sizing import size_design  # noqa: PLC0415

    sized = size_design(design)
    cruise_m_s = next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s
    cruise = level_flight(design.aircraft, sized.mgw_kg, const.CRUISE_ALTITUDE_M, cruise_m_s)
    return {
        "incomplete": reason,
        "mgw_kg": sized.mgw_kg,
        "empty_kg": sized.empty_kg,
        "tank_kg": sized.usable_fuel_kg,
        "tank_l": sized.usable_fuel_kg / const.FUEL_DENSITY_KG_L,
        "cruise_stall_ratio": cruise.rotor.stall_ratio_max,
        "m1": mission_dict(sized.m1),
        "m2": mission_dict(sized.m2),
        "ratings": design.powerplant.ratings(0.0)._asdict(),
        "oei": oei_review(sized),
        "cat_a": cat_a_review(sized),
    }


def run_case(name: str) -> dict[str, Any]:
    """Complete review of one case; the full file is written, the condensed data returned.

    A case whose rotor stalls in level cruise has no complete review; its reason is recorded.
    """
    case = CASES[name]
    apply_case(name, _GRID)
    from rotorcraft.common.exceptions import ModelInputError  # noqa: PLC0415
    from rotorcraft.core import point_performance as point  # noqa: PLC0415
    from rotorcraft.core import review as full  # noqa: PLC0415
    from rotorcraft.core.engine_options import EngineOption, option_powerplant  # noqa: PLC0415
    from rotorcraft.core.sizing import Design  # noqa: PLC0415
    from rotorcraft.io.results import read_json, write_json  # noqa: PLC0415

    # the last speed of the curve, 210 kt, is beyond the trim limit of the matched rotor at 1,830 m
    point._CURVE_KT = point._CURVE_KT[:-1]
    for study in ("fuel_audit", "blade_study", "trade_studies", "engine_options_review"):
        setattr(full, study, lambda *_: None)  # long studies of _REV39_ONLY
    design = Design(powerplant=option_powerplant(EngineOption(**asdict(case.engine))))
    try:
        review = full.run_review(design)
    except ModelInputError as error:
        review = _partial_review(design, str(error))
    path = FULL / f"{name}.json"
    write_json({k: v for k, v in review.items() if k not in _REV39_ONLY}, path)
    data = read_json(path)
    day = {} if "fleet" not in data else {"mixed_day": mixed_day(data)}
    return {"engine": asdict(case.engine), "review": compact(data)} | day


def run_screen(engine: Engine) -> dict[str, Any]:
    """Close the Rev3.9 aircraft with one engine; nothing else changes."""
    apply_case(None)
    from rotorcraft.core.engine_options import EngineOption, engine_options_review  # noqa: PLC0415
    from rotorcraft.core.sizing import Design  # noqa: PLC0415

    return engine_options_review(Design(), [EngineOption(**asdict(engine))])[0]


def run_rotor(rotor: dict[str, Any]) -> dict[str, Any]:
    """Close the RTM322 aircraft with one rotor and check its runway rejected take-off."""
    arm = {"TAIL_ARM_M": rotor["MR_RADIUS_M"] + AIRFRAME["TAIL_ARM_M"] - ROTOR["MR_RADIUS_M"]}
    apply(REV39 | rotor | AIRFRAME | arm, _TAIL_GROUPS)
    return rotor_result(rotor)


def rotor_result(rotor: dict[str, Any]) -> dict[str, Any]:
    """Mass loop, stall and runway check with the constants set before."""
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.engine_options import (  # noqa: PLC0415
        EngineOption,
        engine_options_review,
        option_powerplant,
    )
    from rotorcraft.core.rotor_review import cat_a_review  # noqa: PLC0415
    from rotorcraft.core.sizing import Design, size_design  # noqa: PLC0415

    option = EngineOption(**asdict(RTM322))
    row = engine_options_review(Design(), [option])[0]
    sized = size_design(Design(powerplant=option_powerplant(option)))
    runway = cat_a_review(sized)["runway"]
    cruise = level_flight(
        sized.design.aircraft, sized.mgw_kg, const.CRUISE_ALTITUDE_M, 160.0 * const.KNOT_M_S
    )
    return {
        "rotor": rotor,
        "row": row,
        "stall_160kt_mgw": cruise.rotor.stall_ratio_max,
        "runway_all_safe": {k: v["all_rejections_safe"] for k, v in runway.items()},
        "takeoff_distance_m": {k: v["takeoff_distance_m"] for k, v in runway.items()},
    }


def main() -> None:
    """Run every case, the engine screen and the rotor study, and write the condensed data."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ASSET)
    parser.add_argument("--workers", type=int, default=_WORKERS)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    with ProcessPoolExecutor(args.workers, get_context("spawn"), max_tasks_per_child=1) as pool:
        cases = {name: pool.submit(run_case, name) for name in CASES}
        screen = [pool.submit(run_screen, engine) for engine in SCREEN]
        rotors = [pool.submit(run_rotor, rotor) for rotor in ROTORS]
        data: dict[str, Any] = {"cases": {}}
        for name, job in cases.items():
            data["cases"][name] = job.result()
            logging.info("%-13s MGW %.1f kg", name, data["cases"][name]["review"]["mgw_kg"])
        data["screen"] = [job.result() for job in screen]
        data["rotors"] = [job.result() for job in rotors]
    args.out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    logging.info("written to %s", args.out)


if __name__ == "__main__":
    main()
