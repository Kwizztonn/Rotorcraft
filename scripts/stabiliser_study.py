"""Re-size the aircraft with other horizontal stabilisers (study only, ADR 0032).

Run: ``python scripts/stabiliser_study.py`` (about 4 min; needs ``output/review.json``).
With ``--full`` it runs every calculation of the review for 5.0 m^2 (about 12 min) and writes
the comparison with the design to ``assets/stabiliser_full.json``.

Every case runs in its own process, which sets the stabiliser constants before the first
import of ``rotorcraft.core``. So the mass equation, the drag build-up, the closure of the
take-off mass and the stability all use the new surface, and the frozen design in the
package is not touched. The trailing edge stays where it is, so the gap to the tail rotor
does not change; a larger chord moves the leading edge forward.

The mass model keeps the added tail mass at the station of its fuselage group. The study
corrects the CG of every load case for the true station (``cg_shift_m``).
"""

import argparse
import json
import logging
import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import reduce
from multiprocessing import get_context
from operator import getitem
from pathlib import Path
from typing import Any

import rotorcraft.common.constants as const

CASES = ((4.0, 4.0), (3.0, 4.0), (5.0, 4.0), (6.0, 4.0), (8.0, 4.0), (5.0, 5.0))  # m^2, aspect
FULL_CASE = (5.0, 4.0)  # case of the complete review
REVIEW = Path("output/review.json")
_WORKERS = 3
# Rows of the whole-aircraft comparison: name with unit, path in review.json
COMPARED: tuple[tuple[str, tuple[str | int, ...]], ...] = (
    ("Take-off mass, kg", ("mgw_kg",)),
    ("Empty mass, kg", ("empty_kg",)),
    ("Usable fuel, L", ("tank_l",)),
    ("Drag area, m2", ("drag", "total_m2")),
    ("Hover power, kW", ("hover", "installed_kw")),
    ("Cruise power, mission 1 outbound, kW", ("m1", "segments", 2, "power_kw")),
    ("Trip fuel, mission 1, kg", ("m1", "trip_kg")),
    ("Trip fuel, mission 2, kg", ("m2_ten", "trip_kg")),
    ("Fuel margin, mission 2, kg", ("m2_ten", "margin_kg")),
    ("Long-range cruise speed, m/s", ("speeds", "vlrc_m_s")),
    ("Maximum speed at 1830 m, kt", ("point", "cruise", "vmax_kt")),
    ("Best climb at sea level, m/s", ("point", "sea_level", "best_climb_m_s")),
    ("Hover ceiling, engine power, m", ("point", "hover_ceiling_top_m")),
    ("Hover ceiling, tail rotor, m", ("point", "hover_ceiling_tail_m")),
    ("OEI hover margin, mission 1, kW", ("oei", "landing", "m1", "hover_margin_kw")),
    ("OEI climb at V_TOSS, m/s", ("cat_a", "climb_200ft_m_s")),
    ("Runway take-off distance, m", ("cat_a", "runway", "brief", "takeoff_distance_m")),
    ("CG, front limit, m", ("cg_x_band_m", 0)),
    ("CG, rear limit, m", ("cg_x_band_m", 1)),
    ("CG at 6838 kg, m", ("cg_minimum_weight", "x_max_m")),
    ("Flapping aft, largest, deg", ("flapping", "aft_deg")),
    ("Body pitch at 135 kt, deg", ("flapping", "cruise135_pitch_deg")),
    (
        "Smallest margin of the door frame",
        ("door_surround", "members", "f4_roof", "margins", "cap"),
    ),
    ("Aircraft in the fleet", ("fleet", "calm", "aircraft")),
    ("Fuel per day, kg", ("fleet", "calm", "fuel_per_day_kg")),
    ("Price of one aircraft, US$ of 2025", ("cost", "price_2025")),
)


def cg_shift_m(
    tail_kg: float,
    tail_x_m: float,
    base_kg: float,
    base_x_m: float,
    group_x_m: float,
    mass_kg: float,
) -> float:
    """CG shift (aft positive) from booking the tail mass at its own station, m."""
    return (tail_kg * (tail_x_m - group_x_m) - base_kg * (base_x_m - group_x_m)) / mass_kg


def _set_stabiliser(area_m2: float, aspect: float) -> tuple[float, float, float]:
    """Change the constants; gives the old chord, the new chord and the trailing edge, m."""
    base_area, base_aspect = const.HORIZONTAL_TAIL_AREA_M2, const.HORIZONTAL_TAIL_ASPECT
    base_chord, chord = math.sqrt(base_area / base_aspect), math.sqrt(area_m2 / aspect)
    trailing_x = const.HORIZONTAL_TAIL_LE_X_M + base_chord
    const.HORIZONTAL_TAIL_AREA_M2, const.HORIZONTAL_TAIL_ASPECT = area_m2, aspect
    const.HORIZONTAL_TAIL_LE_X_M = trailing_x - chord
    return base_chord, chord, trailing_x


def compare(base: dict[str, Any], larger: dict[str, Any]) -> list[dict[str, Any]]:
    """Give the ``COMPARED`` values of two reviews, one row each."""
    return [
        {
            "item": name,
            "design": reduce(getitem, path, base),
            "larger": reduce(getitem, path, larger),
        }
        for name, path in COMPARED
    ]


def full_case(
    area_m2: float,
    aspect: float,
    review: dict[str, Any],
    make_design: Callable[[], Any] | None = None,
) -> list[dict[str, Any]]:
    """Run the complete review with one stabiliser and compare it with the design.

    ``make_design`` builds another base design after the constants are changed.
    """
    base_chord, chord, trailing_x = _set_stabiliser(area_m2, aspect)
    from rotorcraft.core import airframe_weights  # noqa: PLC0415
    from rotorcraft.core.review import run_review  # noqa: PLC0415
    from rotorcraft.core.sizing import (  # noqa: PLC0415
        Design,
        airframe_inputs,
        mass_groups,
        size_design,
    )

    sized = size_design((make_design or Design)())
    items = airframe_weights.afdd_items(airframe_inputs(sized.design, sized.mgw_kg))
    group = mass_groups(sized.design, sized.mgw_kg)[0]  # fuselage group, holds the tail
    first, *others = airframe_weights.TEAM_GROUPS
    shift = cg_shift_m(
        items["horizontal_tail"],
        trailing_x - chord / 2.0,
        review["mass"]["items"]["horizontal_tail"],
        trailing_x - base_chord / 2.0,
        group.x_m,
        group.mass_kg,
    )
    airframe_weights.TEAM_GROUPS = (first._replace(x_m=first.x_m + shift), *others)
    return compare(review, run_review(sized.design))


def study_case(
    area_m2: float,
    aspect: float,
    review: dict[str, Any],
    make_design: Callable[[], Any] | None = None,
) -> dict[str, Any]:
    """Close the design with one stabiliser; call it only in a fresh process."""
    base_chord, chord, trailing_x = _set_stabiliser(area_m2, aspect)
    # The core modules copy the constants on import, so they must come after the change
    from rotorcraft.core.airframe_weights import afdd_items  # noqa: PLC0415
    from rotorcraft.core.mass import TEAM_GROUPS  # noqa: PLC0415
    from rotorcraft.core.rotor_review import oei_review  # noqa: PLC0415
    from rotorcraft.core.sizing import Design, airframe_inputs, size_design  # noqa: PLC0415
    from rotorcraft.core.static_stability import pitch_stiffness  # noqa: PLC0415

    sized = size_design((make_design or Design)())
    tail_kg = afdd_items(airframe_inputs(sized.design, sized.mgw_kg))["horizontal_tail"]
    old_kg = review["mass"]["items"]["horizontal_tail"]
    height = {review["mgw_kg"]: review["cg"]["m1"][0]["z_m"]}
    pitch = []
    for row in review["static_stability"]:
        mass = row["mass_kg"]
        shift = cg_shift_m(
            tail_kg,
            trailing_x - chord / 2.0,
            old_kg,
            trailing_x - base_chord / 2.0,
            TEAM_GROUPS[0].x_m,
            mass,
        )
        total = pitch_stiffness(
            sized.design.aircraft,
            mass,
            row["speed_kt"] * const.KNOT_M_S,
            row["x_cg_m"] + shift,
            height.get(mass, review["cg_minimum_weight"]["z_m"]),
        ).total
        pitch.append((mass, row["x_cg_m"], row["speed_kt"], total, shift))
    landing = oei_review(sized)["landing"]
    return {
        "area_m2": area_m2,
        "aspect": aspect,
        "chord_m": chord,
        "span_m": math.sqrt(area_m2 * aspect),
        "leading_edge_x_m": trailing_x - chord,
        "tail_kg": tail_kg,
        "mgw_kg": sized.mgw_kg,
        "empty_kg": sized.empty_kg,
        "tank_kg": sized.usable_fuel_kg,
        "trip_fuel_kg": (sized.m1.trip_fuel_kg, sized.m2.trip_fuel_kg),
        "m2_pax": sized.m2.pax,
        "m2_margin_kg": sized.m2_ten.reserve_margin_kg,
        "oei_hover_margin_kw": landing["m1"]["hover_margin_kw"],
        "pitch": pitch,
    }


def main() -> None:
    """Run every case and write the results as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("assets/stabiliser_study.json"))
    parser.add_argument("--full", action="store_true", help="complete review for 5.0 m^2")
    args = parser.parse_args()
    out = args.out
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    if args.full:
        rows = full_case(*FULL_CASE, review)
        out.with_name("stabiliser_full.json").write_text(json.dumps(rows, indent=1), "utf-8")
        return
    with ProcessPoolExecutor(_WORKERS, get_context("spawn"), max_tasks_per_child=1) as pool:
        rows = list(pool.map(study_case, *zip(*CASES, strict=True), [review] * len(CASES)))
    if not math.isclose(rows[0]["mgw_kg"], review["mgw_kg"], abs_tol=1e-3):  # closure noise, kg
        raise SystemExit(f"base case gives {rows[0]['mgw_kg']} kg, review {review['mgw_kg']} kg")
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for r in rows:
        worst = max(p[3] for p in r["pitch"]) / 1000.0
        logging.info(
            "%.1f m2 AR %.0f: tail %.0f kg, MGW %.0f kg, worst dM/dalpha %+.0f kN m/rad",
            *(r["area_m2"], r["aspect"], r["tail_kg"], r["mgw_kg"], worst),
        )


if __name__ == "__main__":
    main()
