"""Geometry handed to the three.js renders (app/geometry_export.py)."""

import math

import pytest

from rotorcraft.app.geometry_export import blade_stations, geometry_dict, superellipse_exponent
from rotorcraft.common.constants import (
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
