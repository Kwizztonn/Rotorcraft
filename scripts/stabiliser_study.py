"""Re-size the aircraft with other horizontal stabilisers (study only, ADR 0032).

Run: ``python scripts/stabiliser_study.py`` (about 4 min; needs ``output/review.json``).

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
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import rotorcraft.common.constants as const

CASES = ((3.0, 4.0), (4.0, 4.0), (5.0, 4.0), (6.0, 4.0), (8.0, 4.0), (5.0, 5.0))  # m^2, aspect
REVIEW = Path("output/review.json")
_WORKERS = 3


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


def study_case(area_m2: float, aspect: float, review: dict[str, Any]) -> dict[str, Any]:
    """Close the design with one stabiliser; call it only in a fresh process."""
    base_area, base_aspect = const.HORIZONTAL_TAIL_AREA_M2, const.HORIZONTAL_TAIL_ASPECT
    base_chord, chord = math.sqrt(base_area / base_aspect), math.sqrt(area_m2 / aspect)
    trailing_x = const.HORIZONTAL_TAIL_LE_X_M + base_chord
    const.HORIZONTAL_TAIL_AREA_M2, const.HORIZONTAL_TAIL_ASPECT = area_m2, aspect
    const.HORIZONTAL_TAIL_LE_X_M = trailing_x - chord
    # The core modules copy the constants on import, so they must come after the change
    from rotorcraft.core.airframe_weights import afdd_items  # noqa: PLC0415
    from rotorcraft.core.mass import TEAM_GROUPS  # noqa: PLC0415
    from rotorcraft.core.rotor_review import oei_review  # noqa: PLC0415
    from rotorcraft.core.sizing import airframe_inputs, size_design  # noqa: PLC0415
    from rotorcraft.core.static_stability import pitch_stiffness  # noqa: PLC0415

    sized = size_design()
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
    out = parser.parse_args().out
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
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
