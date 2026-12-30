"""Re-size the aircraft with one team input at a time at an adverse value (ADR 0033).

Run: ``python scripts/input_audit.py`` (about 20 min; needs ``output/review.json``).

Each case runs in its own process, which changes the constants before the first import of
``rotorcraft.core``; the frozen design in the package is not touched. The result shows which
unsourced inputs matter. ``docs/input-audit.md`` holds the verdict on every one of them.
"""

import argparse
import json
import logging
import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import rotorcraft.common.constants as const

REVIEW = Path("output/review.json")
_WORKERS = 3
_PART_POWER = 1.112  # GE class part-power SFC over the model at cruise (core/fuel_audit.py)
# Name of the case -> constants to replace. Where a source gives another value that value is
# taken; otherwise the input moves 5 % (efficiencies, induced factors) or 10 % the bad way.
CASES: dict[str, dict[str, float]] = {
    "base": {},
    "profile drag CD0 +10 %": {"MR_CD0": const.MR_CD0 * 1.10},
    "profile drag CD2 +10 %": {"MR_CD2": const.MR_CD2 * 1.10},
    "kappa hover +5 %": {"MR_HOVER_INDUCED_FACTOR": const.MR_HOVER_INDUCED_FACTOR * 1.05},
    "kappa forward +5 %": {"MR_FORWARD_INDUCED_FACTOR": const.MR_FORWARD_INDUCED_FACTOR * 1.05},
    "wake skew 0.88 (Drees)": {"MR_WAKE_SKEW": 0.88},
    "hover download 7 %": {"DOWNLOAD_FRACTION": 0.07},
    "side area x2, yaw volume x3": {
        "SIDE_AREA_M2": const.SIDE_AREA_M2 * 2.0,
        "YAW_MOMENT_VOLUME_M3": const.YAW_MOMENT_VOLUME_M3 * 3.0,
    },
    "driveline efficiency 0.95": {"DRIVELINE_EFFICIENCY": 0.95},
    "accessories 60 kW": {"ACCESSORY_POWER_KW": 60.0},
    "climb power factor +10 %": {"CLIMB_POWER_FACTOR": const.CLIMB_POWER_FACTOR * 1.10},
    "tail-rotor FM 0.63": {"TAIL_FIGURE_OF_MERIT": const.TAIL_FIGURE_OF_MERIT * 0.90},
    "tail-rotor CD0 +50 %": {"TAIL_PROFILE_CD0": const.TAIL_PROFILE_CD0 * 1.50},
    "tail-rotor effectiveness 0.70": {"TAIL_WIND_EFFECTIVENESS": 0.70},
    "drag area +10 %": {"DRAG_GROWTH_FACTOR": const.DRAG_GROWTH_FACTOR * 1.10},
    "fuel flow x 1.112 (GE part power)": {
        "FUEL_FLOW_INTERCEPT_KG_H": const.FUEL_FLOW_INTERCEPT_KG_H * _PART_POWER,
        "FUEL_FLOW_SLOPE_KG_KWH": const.FUEL_FLOW_SLOPE_KG_KWH * _PART_POWER,
    },
    "vertical tail +50 %": {"VERTICAL_TAIL_AREA_M2": const.VERTICAL_TAIL_AREA_M2 * 1.50},
    "tank design capacity +10 %": {"TANK_DESIGN_CAPACITY_L": const.TANK_DESIGN_CAPACITY_L * 1.10},
    "fixed systems at the top of the NDARC range": {
        "AFDD_COCKPIT_CONTROLS_LB": 125.0,
        "AFDD_AFCS_LB": 200.0,
        "AFDD_HYDRAULIC_EQUIPMENT_LB": 300.0,
    },
    "mast tilt 3 deg": {"MR_MAST_TILT_DEG": 3.0},
    "empty mass +100 kg": {"extra_empty_kg": 100.0},
}


def run_case(name: str, make_design: Callable[[], Any] | None = None) -> dict[str, Any]:
    """Close the design with the constants of one case; call it only in a fresh process.

    ``make_design`` builds another base design after the constants are changed.
    """
    values = dict(CASES[name])
    extra = values.pop("extra_empty_kg", 0.0)
    for key, value in values.items():
        if not hasattr(const, key):
            raise AttributeError(key)
        setattr(const, key, value)
    # The core modules copy the constants on import, so they must come after the change
    from rotorcraft.core.aircraft import level_flight  # noqa: PLC0415
    from rotorcraft.core.atmosphere import hot_day  # noqa: PLC0415
    from rotorcraft.core.sizing import Design, size_design, with_extra_empty  # noqa: PLC0415
    from rotorcraft.core.yaw import yaw_sweep  # noqa: PLC0415

    sized = size_design(with_extra_empty((make_design or Design)(), extra))
    ac, rating = sized.design.aircraft, sized.design.powerplant.ratings(0.0)
    hover = level_flight(ac, sized.m1.approach_mass_kg, 0.0, 0.0).installed_kw
    winds = (0.0, 17.5 * const.KNOT_M_S, 35.0 * const.KNOT_M_S)
    capacity = const.TAIL_WIND_EFFECTIVENESS * ac.tail.capacity_n(hot_day(0.0).density_kg_m3)
    worst = max(p.required_n for p in yaw_sweep(ac, sized.mgw_kg, winds))
    return {
        "case": name,
        "constants": CASES[name],
        "mgw_kg": sized.mgw_kg,
        "empty_kg": sized.empty_kg,
        "tank_kg": sized.usable_fuel_kg,
        "m2_pax": sized.m2.pax,
        "m2_margin_kg": sized.m2_ten.reserve_margin_kg,
        "oei_hover_margin_kw": rating.oei30_kw - hover,
        "yaw_margin": capacity / worst - 1.0,
    }


def main() -> None:
    """Run every case and write the results as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("assets/input_audit.json"))
    parser.add_argument("--workers", type=int, default=_WORKERS)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    frozen = json.loads(REVIEW.read_text(encoding="utf-8"))["mgw_kg"]
    with ProcessPoolExecutor(args.workers, get_context("spawn"), max_tasks_per_child=1) as pool:
        rows = list(pool.map(run_case, CASES))
    if not math.isclose(rows[0]["mgw_kg"], frozen, abs_tol=1e-3):  # closure noise, kg
        raise SystemExit(f"base case gives {rows[0]['mgw_kg']} kg, review {frozen} kg")
    args.out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for r in rows:
        logging.info(
            "%-46s MGW %+7.1f kg, M2 %d pax %+6.1f kg, OEI hover %+6.1f kW, yaw %+5.1f %%",
            r["case"],
            r["mgw_kg"] - frozen,
            r["m2_pax"],
            r["m2_margin_kg"],
            r["oei_hover_margin_kw"],
            100.0 * r["yaw_margin"],
        )


if __name__ == "__main__":
    main()
