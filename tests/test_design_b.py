"""Set-up of the Design B calculation: moved study grids, fuel law and engine (ADR 0036)."""

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_PROBE = """
import json, sys
sys.path[:0] = ["scripts", "src"]
import design_b
design_b.set_constants()
import rotorcraft.common.constants as const
from dataclasses import asdict
from rotorcraft.core.engine_options import EngineOption, option_powerplant
review = design_b._move_studies()
ours = design_b.make_design().powerplant
reference = option_powerplant(EngineOption(**asdict(design_b.RTM322)))
moved = {
    f"{module}.{name}": list(getattr(sys.modules[f"rotorcraft.core.{module}"], name)) == list(value)
    for module, values in design_b._TRADES.items() for name, value in values.items()
}
print(json.dumps({
    "radius": const.MR_RADIUS_M,
    "frames": {name: x for x, name in const.STRUCTURE_FRAMES_M},
    "stabiliser": [
        const.HORIZONTAL_TAIL_LE_X_M, const.HORIZONTAL_TAIL_AREA_M2, const.HORIZONTAL_TAIL_ASPECT
    ],
    "flow": [ours.flow_intercept_kg_h, ours.flow_slope_kg_kwh],
    "reference": [reference.flow_intercept_kg_h, reference.flow_slope_kg_kwh],
    "ratings": [list(p.ratings(0.0)) for p in (ours, reference)],
    "moved": moved,
}))
"""

_TAIL_PROBE = """
import json, sys
sys.path[:0] = ["scripts", "src"]
import design_b, stabiliser_study

def full_case(area_m2, aspect, review, make_design):
    loaded = [name for name in sys.modules if name.startswith("rotorcraft.core.")]
    stabiliser_study._set_stabiliser(area_m2, aspect)
    make_design()
    from rotorcraft.core import airframe_weights, point_performance
    top = float(point_performance._CURVE_KT[-1])
    return {"loaded": loaded, "area": airframe_weights.HORIZONTAL_TAIL_AREA_M2, "top": top}

stabiliser_study.full_case = full_case
print(json.dumps(design_b.run_stabiliser_full({})))
"""


_TIP_PROBE = """
import json, sys
sys.path[:0] = ["scripts", "src"]
import design_b
design_b.set_constants()
import numpy as np
from rotorcraft.common.constants import CRUISE_ALTITUDE_M
from rotorcraft.core.aircraft import level_flight
from rotorcraft.core.rotor import blade_mesh

design = design_b.make_design()
review = json.load(open("assets/design_b.json"))["review"]
trim = level_flight(
    design.aircraft, review["mgw_kg"], CRUISE_ALTITUDE_M, review["speeds"]["vlrc_m_s"], retain=True
).rotor.fields
tip = blade_mesh(design.aircraft.rotor).x >= 0.85
advancing = trim["vt"] > trim["vt"].mean(axis=1, keepdims=True)
lift = np.where(advancing & tip[:, None], trim["cl"], np.inf)
at = np.unravel_index(np.argmin(lift), lift.shape)
print(json.dumps({"cl": lift[at], "mach": trim["mach"][at], "ratio": trim["load"][at]}))
"""


def _run(code: str) -> dict[str, object]:
    # own process: the scripts change the constants before the first import of core
    run = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
    )
    result: dict[str, object] = json.loads(run.stdout.splitlines()[-1])
    return result


@pytest.fixture(scope="module")
def probe() -> dict[str, object]:
    return _run(_PROBE)


def test_design_b_uses_its_own_rotor_and_fuel_law(probe: dict[str, object]) -> None:
    assert probe["radius"] == 8.58
    assert probe["flow"] == pytest.approx(probe["reference"], rel=1e-12)  # same formula, rounding


def test_stabiliser_frame_is_at_the_quarter_chord(probe: dict[str, object]) -> None:
    # Design B shares the airframe of the engine study, whose stabiliser is smaller.
    leading_edge, area, aspect = probe["stabiliser"]  # type: ignore[misc]
    quarter_chord = leading_edge + 0.25 * (area / aspect) ** 0.5
    frames = probe["frames"]
    assert isinstance(frames, dict)
    # the frame stations are whole centimetres
    assert frames["stabiliser spar"] == pytest.approx(quarter_chord, abs=0.0051)
    assert frames["fin front spar"] == 16.27
    assert frames["tail gearbox frame"] == 17.42


def test_design_b_ratings_match_the_engine_option(probe: dict[str, object]) -> None:
    ours, reference = probe["ratings"]  # type: ignore[misc]
    assert ours == pytest.approx(reference, rel=1e-12)  # same formula, rounding only


def test_every_study_grid_is_moved(probe: dict[str, object]) -> None:
    moved = probe["moved"]
    assert isinstance(moved, dict)
    assert len(moved) == 10
    assert all(moved.values())


def test_complete_stabiliser_case_uses_the_larger_area() -> None:
    # The core copies the constants at import: loaded too early, it kept 4.0 m^2 and the
    # "larger" column of the comparison repeated the design.
    seen = _run(_TAIL_PROBE)
    assert seen["loaded"] == ["rotorcraft.core.mass"]  # does not use the stabiliser
    assert seen["area"] == 5.0
    assert seen["top"] == 200.0  # 205 kt has no trim with the added drag


def test_stored_stabiliser_comparison_has_two_different_aircraft() -> None:
    stored = json.loads((ROOT / "assets" / "design_b.json").read_text(encoding="utf-8"))
    rows = {row["item"]: row for row in stored["stabiliser_full"]}
    for item in ("Take-off mass, kg", "Empty mass, kg", "Drag area, m2", "Hover power, kW"):
        assert rows[item]["larger"] > rows[item]["design"]


@pytest.mark.parametrize(
    ("module", "name", "design_value"),
    [
        ("review", "_TRADE_RADII_M", 8.2),
        ("review", "_TRADE_RPMS", 244.0),
        ("review", "_TRADE_TWISTS_DEG", -18.0),
        ("review", "_TRADE_BLADES", (6, 0.49)),
    ],
)
def test_main_grids_still_hold_the_frozen_design(
    module: str, name: str, design_value: object
) -> None:
    assert design_value in getattr(importlib.import_module(f"rotorcraft.core.{module}"), name)


def test_report_names_the_negative_lift_of_the_advancing_tip() -> None:
    # The stall screen of the model looks at the retreating side only (forward._retreating_lift).
    tip = _run(_TIP_PROBE)
    text = (ROOT / "docs/reports/design_b/03-aerodynamics.tex").read_text(encoding="utf-8")
    assert f"$C_l={tip['cl']:.2f}$ at Mach~{tip['mach']:.2f}" in text
    ratio = float(str(tip["ratio"]))
    assert f"is at {100 * ratio:.0f}~\\% of the negative stall limit" in text
    assert ratio < 1.0
