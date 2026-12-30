"""Data file of the interactive page viz/team3 (app/page_data.py)."""

import json
import math
from pathlib import Path
from typing import Any

import pytest

from rotorcraft.app.geometry_export import floats_dict, geometry_dict
from rotorcraft.app.page_data import flight_rows, write_page_data
from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    DOWNLOAD_DECAY_SPEED_M_S,
    DOWNLOAD_FRACTION,
    G_M_S2,
    KNOT_M_S,
    MR_RADIUS_M,
)
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "output" / "review.json"
PAGE = ROOT / "viz" / "team3" / "team3_data.json"
needs_review = pytest.mark.skipif(not REVIEW.exists(), reason="output/review.json not built")

HALF_DIGIT = 0.51e-4  # the file keeps 4 decimals; 2 % on top for the binary rounding


def _reject(name: str) -> float:
    raise AssertionError(f"{name} in {PAGE.name}")


@pytest.fixture(scope="module")
def page() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(PAGE.read_text(encoding="utf-8"), parse_constant=_reject)
    return data


def _review(speed_kt: float = 100.0) -> dict[str, Any]:
    """Smallest review dictionary with one forward speed."""
    row = {
        "speed_kt": speed_kt,
        "installed_kw": 1300.0,
        "mu": 0.2416,
        "tip_mach": 0.77,
        "stall_ratio": 0.6,
    }
    hover = {"h": CRUISE_ALTITUDE_M, "kt": 0, "installed": 2300.0, "stall": 0.54}
    return {
        "mgw_kg": 9600.0,
        "empty_kg": 6300.0,
        "tank_kg": 1900.0,
        "turning_d_value_m": 20.1,
        "dimensions": {"main_rotor_diameter_m": 16.4, "tail_rotor_diameter_m": 3.38},
        "point": {"cruise": {"vmax_kt": 189.7}},
        "power_curve": {"rows": [{**hover, "h": 0.0}, hover]},
        "retreating_blade": {"panels": [[0.9, 1.1]], "speeds_m_s": [80.0, 100.0]},
        "advance_ratio": {"tip_speed_m_s": 212.96, "v_lrc_kt": 165.4, "sweep": [row]},
    }


def test_committed_file_is_compact_and_complete(page: dict[str, Any]) -> None:
    assert PAGE.stat().st_size < 700_000
    assert set(page) == {"geometry", "flight", "facts"}
    speeds = [r["speed_kt"] for r in page["flight"]]
    assert speeds == sorted(set(speeds))
    assert speeds[0] == 0.0
    assert speeds[-1] == page["facts"]["v_max_kt"]
    assert page["facts"]["v_lrc_kt"] in speeds  # the page opens on a calculated row
    assert page["facts"]["main_rotor_diameter_m"] == 2.0 * MR_RADIUS_M


def test_committed_rows_obey_momentum_theory(page: dict[str, Any]) -> None:
    # Glauert as in core.aircraft.level_flight: T = 2 rho A vi sqrt(V^2 + (V sin a + vi)^2),
    # sin a = forward force / T; the page tilt is forward force over vertical force
    rho, area = hot_day(CRUISE_ALTITUDE_M).density_kg_m3, math.pi * MR_RADIUS_M**2
    for r in page["flight"]:
        v, vi, tilt = r["speed_kt"] * KNOT_M_S, r["vi_m_s"], math.radians(r["tilt_deg"])
        download = DOWNLOAD_FRACTION * math.exp(-((v / DOWNLOAD_DECAY_SPEED_M_S) ** 2))
        vertical = page["facts"]["takeoff_kg"] * G_M_S2 * (1.0 + download)
        sin_a = math.tan(tilt) * vertical / r["thrust_n"]
        thrust = 2.0 * rho * area * vi * math.hypot(v, v * sin_a + vi)
        # rel 5e-5: vi of 2.4 m/s or more with 4 decimals
        assert thrust == pytest.approx(r["thrust_n"], rel=5e-5)
        assert r["mu"] == pytest.approx(v / page["facts"]["tip_speed_m_s"], abs=2 * HALF_DIGIT)


@needs_review
def test_committed_numbers_equal_the_review(page: dict[str, Any]) -> None:
    review = read_json(REVIEW)
    study = review["advance_ratio"]
    assert len(page["flight"]) == len(study["sweep"]) + 1
    for shown, source in zip(page["flight"][1:], study["sweep"], strict=True):
        for key in ("speed_kt", "installed_kw", "mu", "tip_mach", "stall_ratio"):
            assert shown[key] == pytest.approx(source[key], abs=HALF_DIGIT)
    hover = next(
        r for r in review["power_curve"]["rows"] if r["h"] == CRUISE_ALTITUDE_M and r["kt"] == 0
    )
    assert page["flight"][0]["installed_kw"] == pytest.approx(hover["installed"], abs=HALF_DIGIT)
    facts = {
        "takeoff_kg": review["mgw_kg"],
        "empty_kg": review["empty_kg"],
        "fuel_kg": review["tank_kg"],
        "d_value_m": review["turning_d_value_m"],
        "tail_rotor_diameter_m": review["dimensions"]["tail_rotor_diameter_m"],
        "v_max_kt": review["point"]["cruise"]["vmax_kt"],
    }
    for key, value in facts.items():
        assert page["facts"][key] == pytest.approx(value, abs=HALF_DIGIT)


@needs_review
def test_committed_file_equals_a_fresh_export(page: dict[str, Any], tmp_path: Path) -> None:
    # without the body streamlines: their panel solution takes half a minute
    review = read_json(REVIEW)
    geometry = {**geometry_dict(review), "floats": floats_dict(review["ditching"])}
    fresh = write_page_data(review, geometry, tmp_path / "page.json")
    committed = {**page, "geometry": {k: v for k, v in page["geometry"].items() if k != "flow"}}
    assert json.loads(fresh.read_text(encoding="utf-8")) == committed, "run `cli geometry` again"


def test_committed_streamlines_are_the_cruise_flow(page: dict[str, Any]) -> None:
    flow, cruise = page["geometry"]["flow"], page["facts"]["v_lrc_kt"] * KNOT_M_S
    assert flow["speed_m_s"] == pytest.approx(cruise, abs=1e-3)  # speed from rounded knots
    points = [p for line in flow["streamlines"] for p in line]
    assert all(len(p) == 4 and p[3] <= 1.0 for p in points)  # Cp = 1 at a stagnation point


def test_rows_run_from_hover_through_the_sweep() -> None:
    hover, cruise = flight_rows(_review())
    assert (hover["speed_kt"], hover["mu"], hover["tilt_deg"]) == (0.0, 0.0, 0.0)
    assert (hover["installed_kw"], hover["stall_ratio"]) == (2300.0, 0.54)  # the 1,830 m row
    assert cruise["installed_kw"] == 1300.0
    assert 0.0 < cruise["vi_m_s"] < hover["vi_m_s"]
    assert cruise["tilt_deg"] > 0.0  # forward tilt balances the drag


def test_missing_hover_row_raises() -> None:
    review = _review()
    review["power_curve"]["rows"].pop()
    with pytest.raises(StopIteration):
        flight_rows(review)


def test_written_file_is_rounded(tmp_path: Path) -> None:
    path = write_page_data(_review(), {"skins": [1.23456789, -2]}, tmp_path / "page.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["geometry"] == {"skins": [1.2346, -2]}
    assert data["facts"]["takeoff_kg"] == 9600.0
    # stall ratio 1 halfway between 80 and 100 m/s; half of the last digit kept
    assert data["facts"]["v_stall_kt"] == pytest.approx(90.0 / KNOT_M_S, abs=HALF_DIGIT)


@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_not_a_number_is_refused(tmp_path: Path, bad: float) -> None:
    path = tmp_path / "page.json"
    with pytest.raises(ValueError, match="not JSON compliant"):
        write_page_data(_review(), {"skins": [bad]}, path)
    assert not path.exists()
