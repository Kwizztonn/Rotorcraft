"""Table rows of the CAD hand-over document: skin sections, frames, gear, mast, tail, open items.

Every expected length is calculated here from the constants or the skin lines (m), then compared
with the whole-millimetre strings of the rows.
"""

import copy
import math
import os
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

import rotorcraft.common.constants as con
from rotorcraft.app import cad_tables_parts, cad_tables_skin, figures_cad_tail
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.skin import body_lines, cowling_lines, cowling_skin, sponson_lines

ROOT = Path(__file__).resolve().parents[1]
RENDER_MODEL = ROOT / "viz" / "team3" / "team3_model.mjs"
HALF_MM = 0.5 + 1e-6  # the rows are whole millimetres
_END_X = con.FUSELAGE_STATIONS_M[-1][0]


@pytest.fixture(scope="module")
def geo() -> dict[str, Any]:
    """Geometry with a made-up hover result: only the blade pitch depends on it."""
    return geometry_dict({"hover": {"root_chord_m": 0.55, "collective_deg": 9.0}})


def _values(rows: list[list[str]]) -> np.ndarray:
    return np.array(rows, dtype=float)


# ---------------------------------------------------------------- outer skin


@given(st.lists(st.floats(0.0, _END_X), min_size=1, max_size=5))
def test_body_rows_are_the_skin_lines_in_mm(xs: list[float]) -> None:
    width, bottom, top = (1000.0 * v for v in body_lines(xs))
    rows = _values(cad_tables_skin.body_rows(xs))
    expected = np.c_[1000.0 * np.array(xs), 2.0 * width, bottom, top]
    np.testing.assert_allclose(rows[:, :4], expected, atol=HALF_MM)
    corner = con.SECTION_CORNER_RATIO * np.minimum(width, 0.5 * (top - bottom))
    np.testing.assert_allclose(rows[:, 4], corner, atol=HALF_MM)


@pytest.mark.parametrize("x", [-0.001, _END_X + 0.001, math.nan])
def test_body_rows_reject_a_station_off_the_body(x: float) -> None:
    with pytest.raises(ModelInputError):
        cad_tables_skin.body_rows([x])


def test_loft_rows_hold_every_bend_and_both_ends() -> None:
    x = _values(cad_tables_skin.loft_rows())[:, 0]
    assert (x[0], x[-1]) == (0.0, 1000.0 * _END_X)
    assert np.all(np.diff(x) > 0.0)
    blend = 1000.0 * con.BODY_BLEND_M
    for station in con.FUSELAGE_STATIONS_M[3:-1]:
        for d in (-blend, 0.0, blend):
            assert np.min(np.abs(x - 1000.0 * station[0] - d)) <= HALF_MM


def test_a_loft_through_the_rows_stays_on_the_skin() -> None:
    """Straight lines between the rows, the coarsest loft that a CAD program can make."""
    rows = _values(cad_tables_skin.loft_rows())
    x = np.linspace(0.05, _END_X, 2000)  # behind the first 50 mm of the blunt tip
    for column, line in zip((1, 2, 3), body_lines(x), strict=True):
        exact = 1000.0 * line * (2.0 if column == 1 else 1.0)
        error = np.interp(1000.0 * x, rows[:, 0], rows[:, column]) - exact
        # 45 mm of width (2 x 22 mm) in the nose, where a spline does better; measured 40 mm
        assert np.max(np.abs(error)) < 45.0
        assert np.max(np.abs(error[x > con.FUSELAGE_STATIONS_M[2][0]])) < 15.0  # measured 13 mm


def test_cowling_rows_start_and_end_on_the_roof() -> None:
    rows = _values(cad_tables_skin.cowling_rows())
    width, base, top = cowling_lines(rows[:, 0] / 1000.0)
    expected = 1000.0 * np.c_[2.0 * width, base, top]
    np.testing.assert_allclose(rows[:, 1:], expected, atol=HALF_MM)
    assert tuple(rows[[0, -1], 0]) == (
        1000 * con.COWLING_SKIN_X_M[0],
        1000 * con.COWLING_SKIN_X_M[3],
    )
    assert np.all(rows[[0, -1], 1] == 0.0)
    np.testing.assert_array_equal(rows[[0, -1], 2], rows[[0, -1], 3])
    assert np.max(rows[:, 1]) == 2000 * con.COWLING_BOX_M[2]


def test_cowling_curve_of_the_text_is_the_skin() -> None:
    """y = W/2 (cos t)^(2/n), z = z_b + (z_t - z_b) (sin t)^(2/n), as the document tells it."""
    x = con.COWLING_SKIN_X_M[1]
    half, base, top = (float(v[0]) for v in cowling_lines(x))
    grid = cowling_skin(x, 181)[0, :91]  # starboard edge to the top, one degree apart
    t = np.radians(np.arange(91))
    power = 2.0 / con.COWLING_SECTION_POWER
    # round-off of cos(90 deg), raised to the power 2/3
    np.testing.assert_allclose(grid[:, 1], half * np.cos(t) ** power, atol=1e-9)
    np.testing.assert_allclose(grid[:, 2], base + (top - base) * np.sin(t) ** power, atol=1e-9)


def test_sponson_skin_rows_close_at_both_ends_and_reach_the_box() -> None:
    rows = _values(cad_tables_skin.sponson_skin_rows())
    outer, bottom, top = sponson_lines(rows[:, 0] / 1000.0)
    np.testing.assert_allclose(rows[:, 2:5], 1000.0 * np.c_[outer, bottom, top], atol=HALF_MM)
    side = 1000.0 * body_lines(rows[:, 0] / 1000.0)[0]
    assert np.all(rows[:, 1] < side)  # the inner edge is inside the body
    np.testing.assert_array_equal(rows[[0, -1], 3], rows[[0, -1], 4])
    _, _, _, y1, z0, z1 = con.SPONSON_BOX_M
    assert np.max(rows[:, 2]) == 1000 * y1
    assert (np.min(rows[:, 3]), np.max(rows[:, 4])) == (1000 * z0, 1000 * z1)


def test_front_face_of_the_fuel_cell_by_hand() -> None:
    # taper 0.20 m long from x 5.40 m, cell front at x 5.45 m: one quarter of the way, so the
    # section is 0.750 x (0.70 + 0.30 / 4) = 0.58125 m wide and 0.900 x (0.75 + 0.25 / 4) =
    # 0.73125 m high; less two wall gaps of 0.030 m
    assert cad_tables_skin.cell_front_m() == pytest.approx(
        (0.52125, 0.67125), abs=1e-9
    )  # round-off


# ---------------------------------------------------------------- frames, gear, mast and tail


def test_frame_rows_run_from_nose_to_tail_with_f4a_ahead_of_f4() -> None:
    rows = cad_tables_parts.frame_rows()
    assert [r[0] for r in rows] == ["F1", "F2", "F3", "F4A", *(f"F{i}" for i in range(4, 11))]
    x = [int(r[1]) for r in rows]
    assert all(a < b for a, b in pairwise(x))
    cut = [r[0] for r in rows if "cut by the door opening" in r[2]]
    assert cut == ["F4"]
    assert not any("MGB" in r[2] for r in rows)


def test_gear_rows_turn_each_leg_aft(geo: dict[str, Any]) -> None:
    rows = {r[0]: r[1:] for r in cad_tables_parts.gear_rows(geo)}
    for name, x, trunnion in (
        ("Nose", con.MAIN_GEAR_X_M - con.WHEELBASE_M, con.NOSE_GEAR_TRUNNION_Z_M),
        ("Main", con.MAIN_GEAR_X_M, con.MAIN_GEAR_TRUNNION_Z_M),
    ):
        down, stowed = rows[f"{name} wheel axle, gear down"], rows[f"{name} wheel axle, stowed"]
        leg = 1000 * (trunnion - con.WHEEL_RADIUS_M)
        assert float(down[0]) == pytest.approx(1000 * x, abs=HALF_MM)
        assert float(stowed[0]) == pytest.approx(1000 * x + leg, abs=HALF_MM)  # 90 deg aft
        assert float(stowed[2]) == pytest.approx(1000 * trunnion, abs=HALF_MM)
        assert f"axle to trunnion {leg:.0f}" in rows[f"{name} gear trunnion (axis along y)"][3]
    assert rows["Tail bumper, lowest point"][0] == f"{1000 * con.TAIL_BUMPER_X_M:.0f}"


def test_shaft_axis_passes_the_hub_at_the_mast_tilt(geo: dict[str, Any]) -> None:
    rows = {r[0]: r[1:] for r in cad_tables_parts.mast_rows(geo)}
    foot = float(rows["Shaft axis"][1].split("through x ")[1].split(",")[0])
    drop = 1000 * (con.MR_HUB_HEIGHT_M - con.MGB_BOX_M[3])
    tilt = math.degrees(math.atan((foot - 1000 * con.MR_HUB_STATION_M) / drop))
    assert tilt == pytest.approx(con.MR_MAST_TILT_DEG, abs=0.05)  # 0.5 mm over 750 mm
    length = float(rows["Mast tube"][0].split("length ")[1])
    assert length == pytest.approx(math.hypot(foot - 1000 * con.MR_HUB_STATION_M, drop), abs=1.0)
    assert rows["Blades"][1].startswith("every 60°")


def test_tail_rows_put_the_rotor_on_the_port_side(geo: dict[str, Any]) -> None:
    rows = {r[0]: r[1:] for r in cad_tables_parts.tail_rows(geo)}
    assert f"y −{1000 * con.TAIL_LATERAL_OFFSET_M:.0f} (port)" in rows["Tail-rotor hub centre"][1]
    assert f"Ø {1000 * con.TAIL_DIAMETER_M:.0f}" in rows["Tail-rotor blades"][0]
    assert f"z {1000 * con.HORIZONTAL_TAIL_Z_M:.0f}" in rows["Stabiliser"][1]


# ---------------------------------------------------------------- open items


# value of the open item -> the text of the render model that sets it
_RENDER_SOURCE = {
    "Windscreen": ("x0: 0.42, x1: 1.62",),
    "Cockpit side windows": ("yan(1.05, 2.40, 2.05, 2.75",),
    "Cabin windows": (
        "for (const x of G.seats.rows) yan(x - 0.27, x + 0.27, f + 0.62, f + 1.15",
        "yan(dm - 0.2, dm + 0.2, f + 0.75, f + 1.25",
    ),
    "Rotor hub": (
        "cubuk([0, 0, -0.16], [0, 0, 0.14], 0.42",
        "cubuk([0, 0, 0.14], [0, 0, 0.32], 0.16",
    ),
    "Blade cuff": (
        "r: R.hinge_offset, veter: 0.16",
        "r: 0.9, veter: 0.24",
        "r: 0.75 * R.stations[0].r, veter: 0.42",
    ),
    "Main gearbox": ("kutu(mx0, mx1, -0.45, 0.45, mz0, mz1",),
    "Engine exhaust": ("[E.x[1] + 0.45, s * (E.y + 0.35), E.z + 0.12], 0.14",),
    "Tail-rotor hub and gearbox": (
        "cubuk([0, 0, -0.12], [0, 0, 0.12], 0.13",
        "kutu(T[0] - 0.2, T[0] + 0.12, T[1] + 0.1, 0.06, T[2] - 0.14, T[2] + 0.14",
    ),
    "Fin, ventral fin": ("z1: f1[1], t: 0.15 }", "z1: v1[1], t: 0.12 }"),
    "Stabiliser, tail-rotor blade": ("nacaProfil(0, 0.4, 0.12, 20)",),
    "Tyres and nose leg": (
        "CylinderGeometry(T.wheel_r, T.wheel_r, 0.2",
        "[T.nose_x, 0, T.nose_trunnion_z], 0.05",
    ),
    "Tail bumper": ("G.bumper[0] - 0.18, G.bumper[0] + 0.08, -0.05, 0.05",),
    "Cockpit floor and panel": (
        "G.panel_x + 0.2, K.x[0], -1.0, 1.0",
        "px - 0.06, px + 0.06, -0.95, 0.95, f + 0.45, f + 0.82",
    ),
}


def _open_items(geo: dict[str, Any]) -> dict[str, str]:
    """Item without the numbers behind its name -> starting value."""
    return {item.split(" (")[0]: text for item, _, text in cad_tables_parts.missing_rows(geo)}


def test_open_items_follow_the_render_model(geo: dict[str, Any]) -> None:
    """A starting value is a value of the render model; an item without one says 'ask'."""
    source = RENDER_MODEL.read_text(encoding="utf-8")
    for item, value in _open_items(geo).items():
        assert (value == "ask") == (item not in _RENDER_SOURCE), item
        for snippet in _RENDER_SOURCE.get(item, ()):
            assert snippet in source, item


def test_open_item_positions_follow_the_layout(geo: dict[str, Any]) -> None:
    """Positions of the open items that depend on a constant (mm)."""
    value = _open_items(geo)
    floor = 1000 * con.CABIN_FLOOR_Z_M
    windows = value["Cabin windows"]
    assert ", ".join(f"{1000 * x:.0f}" for x in con.SEAT_ROW_X_M) in windows
    assert f"z {floor + 620:.0f} to {floor + 1150:.0f}" in windows
    door_x = 500 * (con.CABIN_DOOR_M[0] + con.CABIN_DOOR_M[1])  # middle of the opening
    assert f"x {door_x - 200:.0f} to {door_x + 200:.0f}" in windows
    assert f"z {floor + 750:.0f} to {floor + 1250:.0f}" in windows
    hinge, root = 1000 * con.MR_HINGE_OFFSET_M, 1000 * con.MR_ROOT_CUT * con.MR_RADIUS_M
    names = [item for item, _, _ in cad_tables_parts.missing_rows(geo)]
    assert f"Blade cuff (r {hinge:.0f} to {root:.0f})" in names
    assert f"r {hinge:.0f}," in value["Blade cuff"]
    assert f"420 at r {0.75 * root:.0f}" in value["Blade cuff"]
    hub_x = 1000 * (con.MR_HUB_STATION_M + con.TAIL_ARM_M)
    hub_z = 1000 * con.TAIL_HUB_HEIGHT_M
    gearbox = value["Tail-rotor hub and gearbox"]
    assert f"x {hub_x - 200:.0f} to {hub_x + 120:.0f}" in gearbox
    assert f"z {hub_z - 140:.0f} to {hub_z + 140:.0f}" in gearbox
    bumper_x, bumper_z = 1000 * con.TAIL_BUMPER_X_M, 1000 * con.TAIL_BUMPER_Z_M
    assert f"x {bumper_x - 180:.0f} to {bumper_x + 80:.0f}" in value["Tail bumper"]
    assert f"z {bumper_z:.0f} to {bumper_z + 60:.0f}" in value["Tail bumper"]
    panel = value["Cockpit floor and panel"]
    assert (
        f"floor x {1000 * con.INSTRUMENT_PANEL_X_M + 200:.0f} to {1000 * con.CABIN_X_M[0]:.0f}"
        in panel
    )
    z0, z1 = con.INSTRUMENT_PANEL_Z_M  # the drawings use the constants, the render model the text
    half_width = con.INSTRUMENT_PANEL_HALF_WIDTH_M
    assert f"panel y ±{1000 * half_width:.0f}, z {1000 * z0:.0f} to {1000 * z1:.0f}" in panel
    assert (1000 * z0, 1000 * z1) == pytest.approx((floor + 450, floor + 820))  # rounding only


def _longer_tail(geo: dict[str, Any], dx: float) -> dict[str, Any]:
    """Same aircraft with the tail rotor, the fin, the bumper and the shaft end ``dx`` m aft."""
    moved = copy.deepcopy(geo)
    moved["tail_rotor"]["hub"][0] += dx
    moved["bumper"][0] += dx
    moved["fin"] = [(x + dx, z) for x, z in moved["fin"]]
    path = moved["tail_shaft"]["path"]
    moved["tail_shaft"]["path"] = [*path[:-2], *((x + dx, z) for x, z in path[-2:])]
    return moved


def test_open_items_move_with_the_tail_and_the_rotor(geo: dict[str, Any]) -> None:
    """Regression: the open items gave the tail of the first design for every design."""
    moved = _longer_tail(geo, 0.37)
    moved["main_rotor"]["stations"][0]["r"] = 2.0
    old, new = _open_items(geo), _open_items(moved)
    assert {k for k in old if old[k] != new[k]} == {
        "Blade cuff",
        "Tail-rotor hub and gearbox",
        "Tail bumper",
    }
    hub_x = 1000 * (con.MR_HUB_STATION_M + con.TAIL_ARM_M + 0.37)
    assert f"gearbox x {hub_x - 200:.0f} to {hub_x + 120:.0f}" in new["Tail-rotor hub and gearbox"]
    bumper_x = 1000 * con.TAIL_BUMPER_X_M + 370
    assert f"x {bumper_x - 180:.0f} to {bumper_x + 80:.0f}" in new["Tail bumper"]
    assert "420 at r 1500" in new["Blade cuff"]
    assert "Blade cuff (r 382 to 2000)" in [r[0] for r in cad_tables_parts.missing_rows(moved)]


# ---------------------------------------------------------------- tail shaft against the roof


@pytest.mark.parametrize("dx", [0.0, 0.1, 0.2])  # the shaft end stays on the body
def test_shaft_openings_are_where_the_tube_cuts_the_roof(geo: dict[str, Any], dx: float) -> None:
    """The tube is clear of the roof at both edges of an opening and cuts it inside."""
    geo = _longer_tail(geo, dx)
    run = cad_tables_parts.shaft_roof_mm(geo)
    path = np.array(geo["tail_shaft"]["path"])
    radius = 1000.0 * con.TAIL_SHAFT_RADIUS_M

    def depth(x_mm: float) -> float:
        axis = np.interp(0.001 * x_mm, path[:, 0], path[:, 1])
        return float(1000.0 * (body_lines([0.001 * x_mm])[2][0] - axis))

    for x0, x1 in (run["cowling"], run["fin"]):
        assert x0 % 10 == x1 % 10 == 0  # printed to 10 mm, rounded outwards
        assert abs(depth(x0)) > radius
        assert abs(depth(x1)) > radius
        assert abs(depth(0.5 * (x0 + x1))) < radius
        assert abs(depth(x0 + 10)) <= radius  # not more than 10 mm too long at either edge
        assert abs(depth(x1 - 10)) <= radius
    low, high = run["depth"]
    for x in np.linspace(1000.0 * con.COWLING_BOX_M[1], 1000.0 * geo["fin"][0][0], 40):
        assert low - HALF_MM <= depth(x) <= high + HALF_MM


def test_shaft_opening_moves_with_the_fin(geo: dict[str, Any]) -> None:
    """Regression: the opening in the fin root was a fixed text."""
    old = cad_tables_parts.shaft_roof_mm(geo)
    new = cad_tables_parts.shaft_roof_mm(_longer_tail(geo, 0.2))
    assert new["cowling"] == old["cowling"]
    assert new["fin"][0] > old["fin"][0]
    assert new["fin"][1] > old["fin"][1]


def test_shaft_that_misses_the_roof_is_an_error(geo: dict[str, Any]) -> None:
    low = copy.deepcopy(geo)
    low["tail_shaft"]["path"] = [(x, z - 1.0) for x, z in low["tail_shaft"]["path"]]
    with pytest.raises(ModelInputError, match="roof"):
        cad_tables_parts.shaft_roof_mm(low)


# ---------------------------------------------------------------- blade drawing and Design B

_PAGE_ROOM_MM = 210.0 - 2 * 20.0  # portrait page less its margins


@pytest.mark.parametrize(("radius", "scale"), [(8.20, 50), (8.58, 55), (8.0, 50), (6.5, 40)])
def test_blade_scale_of_known_rotors(radius: float, scale: int) -> None:
    assert figures_cad_tail.blade_scale(radius) == scale


@given(st.floats(1.0, 20.0))
def test_blade_drawing_fits_the_page_at_the_largest_round_scale(radius: float) -> None:
    """Regression: the blade of Design B at 1:50 was 7 mm wider than the text."""
    scale = figures_cad_tail.blade_scale(radius)
    edges = 5.6  # 4 mm on the sheet and 1.6 mm of picture border
    assert scale % 5 == 0
    assert 1000.0 * radius / scale + edges <= _PAGE_ROOM_MM + 1e-9
    assert scale == 5 or 1000.0 * radius / (scale - 5) + edges > _PAGE_ROOM_MM


@pytest.mark.parametrize("radius", [0.0, -1.0, math.nan, math.inf])
def test_blade_scale_rejects_a_wrong_radius(radius: float) -> None:
    with pytest.raises(ModelInputError):
        figures_cad_tail.blade_scale(radius)


@pytest.mark.skipif("DESIGN_B_RUN" in os.environ, reason="this is the run for Design B")
def test_these_tests_hold_for_design_b() -> None:
    """The final design has other constants: run this file with them in its own process."""
    code = (
        "import sys, pytest; sys.path[:0] = ['scripts', 'src']; import design_b; "
        "design_b.set_constants(); "
        "sys.exit(pytest.main(['tests/test_cad_tables.py', '-q', '--no-cov', '-p', 'no:xdist',"
        " '-p', 'no:cacheprovider']))"
    )
    run = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "DESIGN_B_RUN": "1"},
    )
    assert run.returncode == 0, run.stdout[-3000:]
