"""Geometry handed to the three.js renders (app/geometry_export.py)."""

import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from rotorcraft.app.geometry_export import blade_stations, geometry_dict, superellipse_exponent
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    FUSELAGE_STATIONS_M,
    MR_RADIUS_M,
    MR_TAPER_RATIO,
    MR_TIP_START,
    MR_TWIST_DEG,
    TAIL_LATERAL_OFFSET_M,
)


def test_superellipse_exponent_limits() -> None:
    assert superellipse_exponent(1.0) == pytest.approx(2.0)  # full corner radius = ellipse, exact
    assert superellipse_exponent(0.35) > superellipse_exponent(0.6)  # sharper corner, larger n


def test_blade_stations_follow_the_planform() -> None:
    rows = blade_stations(0.55, 9.0)
    root, tip = rows[0], rows[-1]
    assert tip["r"] == pytest.approx(MR_RADIUS_M)
    assert tip["chord"] == pytest.approx(0.55 * MR_TAPER_RATIO)  # linear taper to the tip
    assert root["pitch_deg"] - tip["pitch_deg"] == pytest.approx(-MR_TWIST_DEG * 0.8)  # 0.2R-R
    outboard = (1.0 - MR_TIP_START) * MR_RADIUS_M
    assert tip["sweep_m"] == pytest.approx(outboard * math.tan(math.radians(20.0)))
    assert all(r["sweep_m"] == 0.0 for r in rows if r["r"] <= MR_TIP_START * MR_RADIUS_M)


def test_geometry_puts_the_tail_rotor_to_port() -> None:
    data = {"hover": {"root_chord_m": 0.55, "collective_deg": 9.0}}
    assert geometry_dict(data)["tail_rotor"]["hub"][1] == -TAIL_LATERAL_OFFSET_M


def test_baggage_bay_fits_inside_the_tail_cone() -> None:
    # every corner of the bay box inside the superellipse section at its station
    x0, x1, hw, z0, z1 = BAGGAGE_BAY_M
    st, n = np.asarray(FUSELAGE_STATIONS_M), superellipse_exponent()
    for x in (x0, x1):
        half, zb, zt = (float(np.interp(x, st[:, 0], st[:, k])) for k in (1, 2, 3))
        zc, hh = 0.5 * (zb + zt), 0.5 * (zt - zb)
        for z in (z0, z1):
            assert (hw / half) ** n + (abs(z - zc) / hh) ** n < 1.0, (x, z)
    assert (x1 - x0) * 2 * hw * (z1 - z0) >= 16 * 0.08 * 1.15  # 0.08 m^3 per pax + 15 % (deck)


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js for the three.js model")
def test_three_js_model_matches_the_design_values() -> None:
    # check_model.mjs builds the render model and compares it with output/review.json
    if not (ROOT / "output" / "review.json").exists():
        pytest.skip("run `python -m rotorcraft.app.cli review geometry` first")
    run = subprocess.run(
        ["node", "viz/team3/check_model.mjs"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert run.returncode == 0, run.stdout + run.stderr
