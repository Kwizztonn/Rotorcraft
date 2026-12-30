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
sys.path.insert(0, "scripts")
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
    "flow": [ours.flow_intercept_kg_h, ours.flow_slope_kg_kwh],
    "reference": [reference.flow_intercept_kg_h, reference.flow_slope_kg_kwh],
    "ratings": [list(p.ratings(0.0)) for p in (ours, reference)],
    "moved": moved,
}))
"""


@pytest.fixture(scope="module")
def probe() -> dict[str, object]:
    # own process: the script changes the constants before the first import of core
    run = subprocess.run(
        [sys.executable, "-c", _PROBE], cwd=ROOT, capture_output=True, text=True, check=True
    )
    result: dict[str, object] = json.loads(run.stdout.splitlines()[-1])
    return result


def test_design_b_uses_its_own_rotor_and_fuel_law(probe: dict[str, object]) -> None:
    assert probe["radius"] == 8.58
    assert probe["flow"] == pytest.approx(probe["reference"], rel=1e-12)  # same formula, rounding


def test_design_b_ratings_match_the_engine_option(probe: dict[str, object]) -> None:
    ours, reference = probe["ratings"]  # type: ignore[misc]
    assert ours == pytest.approx(reference, rel=1e-12)  # same formula, rounding only


def test_every_study_grid_is_moved(probe: dict[str, object]) -> None:
    moved = probe["moved"]
    assert isinstance(moved, dict)
    assert len(moved) == 10
    assert all(moved.values())


@pytest.mark.parametrize(
    ("module", "name", "design_value"),
    [
        ("review", "_TRADE_RADII_M", 8.2),
        ("review", "_TRADE_RPMS", 248.0),
        ("review", "_TRADE_TWISTS_DEG", -18.0),
        ("review", "_TRADE_BLADES", (6, 0.49)),
    ],
)
def test_rev39_grids_still_hold_the_frozen_design(
    module: str, name: str, design_value: object
) -> None:
    assert design_value in getattr(importlib.import_module(f"rotorcraft.core.{module}"), name)
