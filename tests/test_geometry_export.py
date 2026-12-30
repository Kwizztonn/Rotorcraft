"""Geometry handed to the three.js renders (app/geometry_export.py)."""

import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from rotorcraft.app import geometry_export
from rotorcraft.app.geometry_export import (
    blade_stations,
    floats_dict,
    geometry_dict,
    write_geometry,
)
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    MR_RADIUS_M,
    MR_TAPER_RATIO,
    MR_TIP_START,
    MR_TWIST_DEG,
    SECTION_CORNER_RATIO,
    TAIL_LATERAL_OFFSET_M,
)
from rotorcraft.core.ditching import size_floats
from rotorcraft.core.skin import body_lines
from rotorcraft.io.results import read_json


def test_skin_grids_reach_the_overall_dimensions() -> None:
    skins = geometry_dict({"hover": {"root_chord_m": 0.55, "collective_deg": 9.0}})["skins"]
    body, sponson, cowling = (np.asarray(skins[k]) for k in ("body", "sponson", "cowling"))
    # abs 1e-4 m is the rounding of the file
    assert np.ptp(body[..., 0]) == pytest.approx(17.3, abs=1e-4)
    assert np.ptp(body[..., 1]) == pytest.approx(2.80, abs=1e-4)
    assert sponson[..., 1].max() == pytest.approx(2.15, abs=1e-4)
    assert cowling[..., 2].max() == pytest.approx(4.00, abs=1e-3)  # 0.1 mm + station spacing
    np.testing.assert_array_equal(body[:, 0], body[:, -1])  # closed sections


def test_blade_stations_follow_the_planform() -> None:
    rows = blade_stations(0.55, 9.0)
    root, tip = rows[0], rows[-1]
    assert tip["r"] == pytest.approx(MR_RADIUS_M)
    assert tip["chord"] == pytest.approx(0.55 * MR_TAPER_RATIO)  # linear taper to the tip
    assert root["pitch_deg"] - tip["pitch_deg"] == pytest.approx(-MR_TWIST_DEG * 0.8)  # 0.2R-R
    outboard = (1.0 - MR_TIP_START) * MR_RADIUS_M
    assert tip["sweep_m"] == pytest.approx(outboard * math.tan(math.radians(20.0)))
    assert all(r["sweep_m"] == 0.0 for r in rows if r["r"] <= MR_TIP_START * MR_RADIUS_M)


def test_blade_sections_follow_the_uh60a_layout() -> None:
    # SC1094 R8 from 0.497R to 0.823R, SC1095 inboard of 0.466R and outboard of 0.854R, with the
    # panel edges as stations [Bousman2003, Table 3]; abs 1e-3 is the rounding of the quoted ratios
    rows = blade_stations(0.55, 9.0)
    middle = [r["r"] / MR_RADIUS_M for r in rows if r["section"] == "SC1094 R8"]
    outer = [r["r"] / MR_RADIUS_M for r in rows if r["section"] == "SC1095"]
    assert (min(middle), max(middle)) == pytest.approx((0.497, 0.823), abs=1e-3)
    assert max(x for x in outer if x < 0.5) == pytest.approx(0.466, abs=1e-3)
    assert min(x for x in outer if x > 0.5) == pytest.approx(0.854, abs=1e-3)


def test_exported_sections_share_one_point_count_for_the_loft() -> None:
    data = {"hover": {"root_chord_m": 0.55, "collective_deg": 9.0}}
    sections = geometry_dict(data)["main_rotor"]["sections"]
    assert {len(loop) for loop in sections.values()} == {47}  # 2 x 24 - 1, as nacaProfil(…, 24)
    used = {r["section"] for r in blade_stations(0.55, 9.0)}
    assert used == set(sections)


def test_geometry_puts_the_tail_rotor_to_port() -> None:
    data = {"hover": {"root_chord_m": 0.55, "collective_deg": 9.0}}
    assert geometry_dict(data)["tail_rotor"]["hub"][1] == -TAIL_LATERAL_OFFSET_M


def test_geometry_file_holds_the_streamlines_of_both_sides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # half circles of radius 2 m, points crowded at the start, Cp = cos(turn angle)
    turn = math.pi * np.linspace(0.0, 1.0, 900) ** 2
    line = np.c_[2 * (1 - np.cos(turn)), 3 + 2 * np.sin(turn), np.ones(900), np.cos(turn)]
    solved = (85.0, -7.0, None, np.stack([line, line + np.array([0.0, 0.0, 1.0, 0.0])]))
    monkeypatch.setattr(geometry_export, "cruise_flow", lambda _: solved)
    data = {
        "hover": {"root_chord_m": 0.55, "collective_deg": 9.0},
        "ditching": {"nose_diameter_m": 0.8, "sponson_diameter_m": 1.3},
    }
    written = read_json(write_geometry(data, tmp_path / "geometry.json"))
    assert written["floats"]["sponson"]["d"] == 1.3
    flow = written["flow"]
    assert set(flow) == {"speed_m_s", "pitch_deg", "streamlines"}
    assert (flow["speed_m_s"], flow["pitch_deg"]) == (85.0, -7.0)
    lines = np.array(flow["streamlines"])
    assert lines.shape == (4, 60, 4)  # two lines on each side
    np.testing.assert_array_equal(lines[2:], lines[:2] * (1.0, -1.0, 1.0, 1.0))
    # atol 2e-4 m: two points rounded to 0.1 mm each, chord for arc is 0.01 % here
    steps = np.linalg.norm(np.diff(lines[..., :3], axis=1), axis=2)
    np.testing.assert_allclose(steps, 2 * math.pi / 59, atol=2e-4)
    np.testing.assert_allclose(lines[0, :, 3], np.cos(np.linspace(0, math.pi, 60)), atol=2e-4)


def test_drawn_floats_hold_the_volumes_of_the_ditching_model() -> None:
    needed = size_floats(9500.0, 6.6)
    floats = floats_dict(needed._asdict())
    for name, volume in (("nose", needed.nose_m3), ("sponson", needed.sponson_m3)):
        x0, x1 = floats[name]["x"]
        pair = 2 * math.pi / 4 * floats[name]["d"] ** 2 * (x1 - x0)  # two cylinders
        assert pair == pytest.approx(volume, rel=1e-9)  # same formula, floating point only
        assert floats[name]["y"] > 0.0  # starboard float; the render mirrors it
    assert floats["nose"]["x"][1] < floats["sponson"]["x"][0]
    # the sponson floats are just covered in the drawing
    centre, d = floats["sponson"]["z"], floats["sponson"]["d"]
    assert floats["waterline_z"] == pytest.approx(centre + d / 2)


def test_larger_floats_raise_the_drawn_water_line() -> None:
    small, large = (
        floats_dict({"nose_diameter_m": 0.8, "sponson_diameter_m": d})["waterline_z"]
        for d in (1.0, 1.4)
    )
    assert large - small == pytest.approx(0.2)


def test_baggage_bay_fits_inside_the_tail_cone() -> None:
    # every corner of the bay box inside the rounded section at its station
    x0, x1, hw, z0, z1 = BAGGAGE_BAY_M
    for half, zb, zt in zip(*body_lines([x0, x1]), strict=True):
        a, b, zc = float(half), 0.5 * float(zt - zb), 0.5 * float(zt + zb)
        r = SECTION_CORNER_RATIO * min(a, b)
        for z in (z0, z1):
            past = max(hw - (a - r), 0.0), max(abs(z - zc) - (b - r), 0.0)
            assert hw < a and abs(z - zc) < b and math.hypot(*past) < r, (half, z)
    assert (x1 - x0) * 2 * hw * (z1 - z0) >= 16 * 0.08 * 1.15  # 0.08 m^3 per pax + 15 % (deck)


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js for the three.js model")
def test_three_js_model_matches_the_design_values() -> None:
    # check_model.mjs builds the render model from output/team3_geometry.json and compares it
    # with output/review.json; both are generated, so a clean copy has neither
    needed = (ROOT / "output" / name for name in ("review.json", "team3_geometry.json"))
    if not all(path.exists() for path in needed):
        pytest.skip("run `python -m rotorcraft.app.cli review geometry` first")
    run = subprocess.run(
        ["node", "viz/team3/check_model.mjs"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert run.returncode == 0, run.stdout + run.stderr
