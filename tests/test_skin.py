"""Tests of the smooth outer skin (SI units: m, m^2)."""

import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    COWLING_BOX_M,
    COWLING_SECTION_POWER,
    COWLING_SKIN_X_M,
    ENGINE_DIAMETER_M,
    ENGINE_X_M,
    ENGINE_Y_M,
    ENGINE_Z_M,
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_TANK_BOX_M,
    FUSELAGE_STATIONS_M,
    MGB_BOX_M,
    MGB_MOUNT_Y_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    SPONSON_SKIN_X_M,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.airframe_weights import skin_extra_kg
from rotorcraft.core.layout import (
    body_wetted_area_m2,
    cowling_wetted_area_m2,
    section_area_m2,
    section_perimeter_m,
    sponson_wetted_area_m2,
)
from rotorcraft.core.packaging import main_wheel_stowed_box_m
from rotorcraft.core.skin import (
    body_lines,
    body_skin,
    body_skin_area_m2,
    cowling_lines,
    cowling_skin,
    cowling_skin_area_m2,
    end_scale,
    rounded_section,
    sponson_lines,
    sponson_skin,
    sponson_skin_area_m2,
)

KNOTS = (0.0, 1.0, 2.0, 4.0)
ROUND_OFF = 1e-12


def test_body_lines_follow_the_stations_and_only_cut_the_knuckles() -> None:
    table = np.asarray(FUSELAGE_STATIONS_M)
    lines = np.c_[body_lines(table[:, 0])]
    # A knuckle with slope change d is cut by c d / 4 (mean of two ramps over +-c, c = 0.40 m):
    # belly at 7.70 m, slope 0 to 0.18. abs 1e-5 m is the 5 mm integration grid.
    assert lines[5, 1] == pytest.approx(0.62 + 0.1 * 0.18, abs=1e-5)
    np.testing.assert_allclose(lines[[0, -1]], table[[0, -1], 1:], atol=ROUND_OFF)
    assert np.max(np.abs(lines - table[:, 1:])) < 0.06  # largest at the windscreen top, 1.70 m
    middle = np.c_[body_lines([5.0, 13.8])]  # more than c away from every station
    straight = [[np.interp(x, table[:, 0], table[:, k]) for k in (1, 2, 3)] for x in (5.0, 13.8)]
    np.testing.assert_allclose(middle, straight, atol=1e-5)


def test_nose_lines_have_no_dent() -> None:
    # from the tip to the windscreen the lines only flatten: no slope grows again.
    # 1e-3 is the noise of the 5 mm integration grid in a 20 mm difference
    x = np.linspace(0.02, 1.20, 60)
    half, belly, roof = body_lines(x)
    for line in (half, -belly, roof):
        assert np.max(np.diff(np.diff(line) / np.diff(x))) < 1e-3


def test_body_lines_do_not_overshoot_the_stations() -> None:
    x = np.linspace(0.0, 17.3, 2001)
    half, belly, roof = body_lines(x)
    # abs 1e-9 m is round-off of the running integral
    assert (half.max(), belly.min(), roof.max()) == pytest.approx((1.40, 0.62, 3.20), abs=1e-9)
    forward = x <= 2.60
    assert np.all(np.diff(half[forward]) >= -ROUND_OFF)
    assert np.all(np.diff(half[x >= 7.70]) <= ROUND_OFF)
    assert np.all(np.diff(belly[x >= 7.70]) >= -ROUND_OFF)  # the belly only rises aft


def test_nose_is_blunt_so_the_front_face_joins_without_an_edge() -> None:
    half, belly, roof = body_lines([0.0, 0.001])
    # x^p with p = 0.39 to 0.73: next to the front face the lines leave at more than 70 deg
    for line in (half, belly, roof):
        assert abs(math.degrees(math.atan2(line[1] - line[0], 0.001))) > 70.0


@pytest.mark.parametrize("power", [2, 3])
def test_end_scale_at_hand_points(power: int) -> None:
    x = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
    # nose: xi = 0.5 gives sqrt(0.75); tail: xi = 0.5 gives 1 - 0.5^p
    expected = [0.0, math.sqrt(0.75), 1.0, 1.0, 1.0, 1.0 - 0.5**power, 0.0]
    np.testing.assert_allclose(end_scale(x, KNOTS, power), expected, atol=ROUND_OFF)


@given(st.floats(min_value=0.0, max_value=4.0))
def test_end_scale_stays_between_zero_and_one(x: float) -> None:
    assert 0.0 <= end_scale(x, KNOTS, 2)[0] <= 1.0


@pytest.mark.parametrize("x", [-0.01, 17.31, math.nan, math.inf])
def test_stations_off_the_body_are_rejected(x: float) -> None:
    with pytest.raises(ModelInputError):
        body_lines(x)
    with pytest.raises(ModelInputError):
        sponson_lines(x)
    with pytest.raises(ModelInputError):
        cowling_lines(x)


@given(st.floats(min_value=0.01, max_value=3.0), st.floats(min_value=0.01, max_value=3.0))
def test_rounded_section_matches_the_exact_area_and_perimeter(a: float, b: float) -> None:
    p = rounded_section(a, b, 60)
    y, z = p[:, 0], p[:, 1]
    area = 0.5 * float(np.sum(y[:-1] * z[1:] - y[1:] * z[:-1]))
    length = float(np.sum(np.hypot(np.diff(y), np.diff(z))))
    # 59 chords per quarter arc: relative error of the arc below 1e-4
    assert area == pytest.approx(section_area_m2(a, b), rel=1e-4)
    assert length == pytest.approx(section_perimeter_m(a, b), rel=1e-4)
    np.testing.assert_array_equal(p[0], p[-1])


@pytest.mark.parametrize(("a", "b", "n"), [(-1.0, 1.0, 9), (math.nan, 1.0, 9), (1.0, 1.0, 1)])
def test_rounded_section_rejects_bad_input(a: float, b: float, n: int) -> None:
    with pytest.raises(ModelInputError):
        rounded_section(a, b, n)


def test_sponson_section_has_no_camber_and_keeps_the_box_in_the_middle() -> None:
    y_out, z0, z1 = sponson_lines(np.linspace(SPONSON_SKIN_X_M[0], SPONSON_SKIN_X_M[3], 400))
    _, _, _, box_out, box_bottom, box_top = SPONSON_BOX_M
    np.testing.assert_allclose(0.5 * (z0 + z1), 0.5 * (box_bottom + box_top), atol=ROUND_OFF)
    box = (box_out, box_bottom, box_top)
    assert (y_out.max(), z0.min(), z1.max()) == pytest.approx(box, abs=ROUND_OFF)


def _inside_sponson(x: float, y: float, z: float) -> bool:
    outer, z0, z1 = (float(v[0]) for v in sponson_lines(x))
    r = SECTION_CORNER_RATIO * 0.5 * (z1 - z0)  # upper bound of the corner radius
    dy, dz = max(y - (outer - r), 0.0), max(z - (z1 - r), (z0 + r) - z, 0.0)
    return y <= outer and z0 <= z <= z1 and math.hypot(dy, dz) <= r


def test_cell_bottle_and_stowed_wheel_lie_inside_the_sponson_skin() -> None:
    x0, x1, _, y1, z0, z1 = FUEL_TANK_BOX_M
    for x in np.linspace(x0, x1, 20):  # the rounded cell edge touches both flats
        assert _inside_sponson(x, y1, 0.5 * (z0 + z1)) and _inside_sponson(x, 1.8, z1)
        assert _inside_sponson(x, 1.8, z0)
    radius = 0.5 * (FLOAT_BOTTLE_X_M[1] - FLOAT_BOTTLE_X_M[0])  # bottle axis along y
    centre = (sum(FLOAT_BOTTLE_X_M) / 2, sum(FLOAT_BOTTLE_Z_M) / 2)
    wx0, wx1, wz0, wz1 = main_wheel_stowed_box_m()
    wheel = ((wx0 + wx1) / 2, (wz0 + wz1) / 2)
    for t in np.linspace(0.0, 2.0 * math.pi, 73):
        c, s = math.cos(t), math.sin(t)
        assert _inside_sponson(centre[0] + radius * c, FLOAT_BOTTLE_Y_M[1], centre[1] + radius * s)
        # wheel 0.30 m radius, track 3.70 m, outer face 0.10 m outboard of its centre plane (team)
        assert _inside_sponson(wheel[0] + 0.30 * c, 1.95, wheel[1] + 0.30 * s)


def test_engines_lie_inside_the_cowling_skin() -> None:
    for x in np.linspace(*ENGINE_X_M, 20):
        half, roof, top = (float(v[0]) for v in cowling_lines(x))
        for angle in np.linspace(0.0, 0.5 * math.pi, 10):  # upper outer quarter of the engine
            y = ENGINE_Y_M + 0.5 * ENGINE_DIAMETER_M * math.cos(angle)
            z = ENGINE_Z_M + 0.5 * ENGINE_DIAMETER_M * math.sin(angle)
            share = (y / half) ** COWLING_SECTION_POWER
            assert share + ((z - roof) / (top - roof)) ** COWLING_SECTION_POWER < 1.0


@pytest.mark.parametrize("x", MGB_BOX_M[:2])
def test_gearbox_corners_lie_inside_the_cowling_skin(x: float) -> None:
    half, roof, top = (float(v[0]) for v in cowling_lines(x))
    # upper outer corner of the box against |y/a|^n + |z/b|^n = 1
    share = (MGB_MOUNT_Y_M / half) ** COWLING_SECTION_POWER
    assert share + ((MGB_BOX_M[3] - roof) / (top - roof)) ** COWLING_SECTION_POWER < 1.0


def test_cowling_starts_and_ends_on_the_roof_and_keeps_its_height() -> None:
    half, roof, top = cowling_lines(np.linspace(COWLING_SKIN_X_M[0], COWLING_SKIN_X_M[3], 400))
    np.testing.assert_allclose((top - roof)[[0, -1]], 0.0, atol=ROUND_OFF)
    np.testing.assert_allclose(half[[0, -1]], 0.0, atol=ROUND_OFF)
    assert top.max() == pytest.approx(COWLING_BOX_M[4]) and half.max() == COWLING_BOX_M[2]


def test_skin_grids_follow_the_lines() -> None:
    x = [6.0, 9.0]
    body, sponson, cowling = body_skin(x), sponson_skin(x), cowling_skin(x)
    np.testing.assert_allclose(body[..., 1].max(axis=1), body_lines(x)[0])
    np.testing.assert_allclose(sponson[..., 1].max(axis=1), sponson_lines(x)[0])
    np.testing.assert_allclose(cowling[..., 2].max(axis=1), cowling_lines(x)[2])
    assert np.all(sponson[..., 1].min(axis=1) < body_lines(x)[0])  # inner edge inside the body


def test_smooth_skins_add_little_area_and_mass_to_the_booked_ones() -> None:
    # Booked: the straight-line loft and the box. The smooth skin may add a few percent.
    assert body_wetted_area_m2() < body_skin_area_m2() < 1.04 * body_wetted_area_m2()
    assert sponson_wetted_area_m2() < sponson_skin_area_m2() < 1.15 * sponson_wetted_area_m2()
    assert cowling_wetted_area_m2() < cowling_skin_area_m2() < 1.05 * cowling_wetted_area_m2()
    booked = body_wetted_area_m2() + sponson_wetted_area_m2()
    extra = body_skin_area_m2() + sponson_skin_area_m2() - booked
    # first order of (1 + e)^0.1676 - 1; e is about 4 %, so the square term stays below 2 %
    assert skin_extra_kg(1000.0, 0.0) == pytest.approx(167.6 * extra / booked, rel=0.02)
    # e is 3.5 % for the cowling: the square term 0.17 e^2 stays below 1 % of 1.3476 e
    share = cowling_skin_area_m2() / cowling_wetted_area_m2() - 1.0
    assert skin_extra_kg(0.0, 1000.0) == pytest.approx(1347.6 * share, rel=0.01)
