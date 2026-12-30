"""Layout, three-view, ditching and hydraulic drawings: every shape comes from the design data."""

import math
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from matplotlib.axes import Axes
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.legend import Legend
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from matplotlib.text import Annotation

import rotorcraft.common.constants as con
from rotorcraft.app import figures_cad_cabin, figures_dimensions, figures_layout, figures_systems
from rotorcraft.app.plotstyle import NAVY, ORANGE, TEAL
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.io.results import read_json

SECTIONS = ("cowling", "starboard sponson", "port sponson", "body")
DRAWN_M = 1e-9  # a drawn coordinate is the design value itself; only rounding of a float remains


@pytest.fixture
def ax() -> Iterator[Axes]:
    fig, axes = plt.subplots()
    yield axes
    plt.close(fig)


def _circles(ax: Axes) -> list[Circle]:
    return [p for p in ax.patches if isinstance(p, Circle)]


def _rectangles(ax: Axes) -> list[tuple[float, float, float, float]]:
    boxes = [p for p in ax.patches if isinstance(p, Rectangle)]
    return [(b.get_x(), b.get_y(), b.get_width(), b.get_height()) for b in boxes]


def test_section_shapes_are_symmetric_and_have_the_design_widths() -> None:
    shapes = figures_layout.section_shapes()
    assert tuple(shapes) == SECTIONS  # drawing order: the body covers the inner edges
    for name in ("cowling", "body"):
        y, _ = shapes[name]
        assert y.max() == pytest.approx(-y.min(), abs=DRAWN_M)
    body_y, _ = shapes["body"]
    # 5 mm: the widest section is a closed polygon of points on a smooth curve
    assert np.ptp(body_y) == pytest.approx(2.0 * con.FUSELAGE_STATIONS_M[4][1], abs=0.005)
    starboard, port = shapes["starboard sponson"], shapes["port sponson"]
    np.testing.assert_array_equal(port[0], -starboard[0])
    np.testing.assert_array_equal(port[1], starboard[1])


def test_section_shapes_stack_the_cowling_on_the_roof() -> None:
    shapes = figures_layout.section_shapes()
    top = shapes["cowling"][1].max()
    assert top == pytest.approx(con.COWLING_BOX_M[4], abs=0.005)  # 5 mm, as above
    assert shapes["body"][1].max() < top
    assert shapes["starboard sponson"][1].max() < shapes["body"][1].max()


def test_tail_parts_are_at_the_stations_of_the_design(ax: Axes) -> None:
    figures_layout.tail_parts_side(ax, NAVY)
    stabiliser, shoe = _rectangles(ax)
    assert stabiliser[:3] == (
        con.HORIZONTAL_TAIL_LE_X_M,
        con.HORIZONTAL_TAIL_Z_M,
        stabiliser_planform_m()[0],
    )
    assert shoe[0] < con.TAIL_BUMPER_X_M < shoe[0] + shoe[2]
    assert shoe[1] == con.TAIL_BUMPER_Z_M


@given(diameter=st.floats(0.6, 2.0))
def test_upright_front_view_floats_touch_the_waterline(diameter: float) -> None:
    fig, ax = plt.subplots()
    try:
        figures_systems._front(ax, diameter, 0.0, "x")
        sponson = [c for c in _circles(ax) if to_hex(c.get_edgecolor()) == ORANGE.lower()]
        assert sorted(c.center[0] for c in sponson) == pytest.approx(
            [-con.SPONSON_FLOAT_Y_M, con.SPONSON_FLOAT_Y_M]
        )
        [water] = {float(np.asarray(line.get_ydata())[0]) for line in ax.lines}
        for c in sponson:
            assert c.radius == pytest.approx(diameter / 2)
            assert c.center[1] + c.radius == pytest.approx(water)
    finally:
        plt.close(fig)


def test_rolled_front_view_rests_on_the_lower_roof_float(ax: Axes) -> None:
    figures_systems._front(ax, 1.286, 90.0, "x")
    [water] = {float(np.asarray(line.get_ydata())[0]) for line in ax.lines}
    roof = [c for c in _circles(ax) if to_hex(c.get_edgecolor()) == TEAL.lower()]
    lowest = min(roof, key=lambda c: c.center[1])
    assert lowest.center[1] == pytest.approx(water)
    upper = max(roof, key=lambda c: c.center[1])
    assert upper.center[1] - lowest.center[1] == pytest.approx(2 * figures_systems.ROOF_FLOAT_Y_M)
    assert upper.center[0] == pytest.approx(lowest.center[0])  # the roof edge is vertical now


def test_both_front_views_show_the_same_aircraft() -> None:
    areas = []
    for roll in (0.0, 90.0):
        fig, ax = plt.subplots()
        figures_systems._front(ax, 1.286, roll, "x")
        shapes = [p.get_xy() for p in ax.patches if type(p).__name__ == "Polygon"]
        areas.append([_area(np.asarray(xy)) for xy in shapes])
        plt.close(fig)
    assert areas[0] == pytest.approx(areas[1])  # a turn keeps every area
    assert len(areas[0]) == len(SECTIONS)


def _area(xy: np.ndarray) -> float:
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def test_both_hydraulic_systems_and_the_afcs_reach_every_servo() -> None:
    links = {(a, b) for a, b, _ in figures_systems._LINKS}
    sources = {a for a, _ in links}
    servos = [name for name in figures_systems._BOXES if "servo" in name and name not in sources]
    assert len(servos) == 2  # three main-rotor servos in one box and the tail-rotor servo
    [afcs] = [name for name in figures_systems._BOXES if name.startswith("AFCS")]
    for servo in servos:
        assert {("Pump 1", servo), ("Pump 2", servo), (afcs, servo)} <= links


def _dimension_axes(monkeypatch: pytest.MonkeyPatch, data: dict[str, Any]) -> list[Axes]:
    drawn: list[Figure] = []
    monkeypatch.setattr(figures_dimensions, "save", lambda fig, path: drawn.append(fig) or path)
    figures_dimensions.fig_dimensions(data, Path("x.png"))
    return drawn[0].axes


def _review() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[1] / "output" / "review.json"
    if not path.exists():
        pytest.skip("run `python -m rotorcraft.app.cli review` first")
    return read_json(path)


def test_three_view_tilts_the_disc_and_draws_the_tail_parts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    side = _dimension_axes(monkeypatch, _review())[0]
    corners = [box[:2] for box in _rectangles(side)]
    assert (con.HORIZONTAL_TAIL_LE_X_M, con.HORIZONTAL_TAIL_Z_M) in corners
    disc = next(line for line in side.lines if line.get_linewidth() == 2.2)
    (x0, x1), (z0, z1) = np.asarray(disc.get_xdata()), np.asarray(disc.get_ydata())
    assert math.degrees(math.atan2(z1 - z0, x1 - x0)) == pytest.approx(con.MR_MAST_TILT_DEG)
    assert 0.5 * (z0 + z1) == pytest.approx(con.MR_HUB_HEIGHT_M)
    assert 0.5 * (x0 + x1) == pytest.approx(con.MR_HUB_STATION_M)
    plt.close("all")


def test_dimension_arrows_reach_their_end_points(ax: Axes) -> None:
    figures_dimensions._dim(ax, (0.0, 1.0), (3.0, 1.0), "3.00 m")
    arrow = next(t for t in ax.texts if isinstance(t, Annotation) and not t.get_text())
    patch = arrow.arrow_patch
    assert isinstance(patch, FancyArrowPatch)
    assert (patch.shrinkA, patch.shrinkB) == (0, 0)  # a gap would show a shorter length


def test_windows_and_doors_have_their_own_colours(ax: Axes) -> None:
    figures_layout._plan(ax, 1.69)
    walls = [line for line in ax.lines if len(set(np.asarray(line.get_ydata()))) == 1]
    spans: dict[str, list[tuple[float, float]]] = {}
    for line in walls:
        x = np.asarray(line.get_xdata())
        spans.setdefault(str(line.get_color()), []).append((float(x.min()), float(x.max())))
    assert spans[ORANGE].count(con.CABIN_DOOR_M[:2]) == 2  # one door on each side
    windows = spans[TEAL]
    assert len(windows) == 2 * len(con.SEAT_ROW_X_M)  # one window for each row and side
    middles = sorted({round(0.5 * (a + b), 6) for a, b in windows})
    assert middles == pytest.approx(sorted(con.SEAT_ROW_X_M))
    assert max(b for _, b in windows) < con.CABIN_DOOR_M[0]  # no window in the door
    legend = {t.get_text() for box in _legends(ax) for t in box.get_texts()}
    assert {"door (each side)", "push-out window"} <= legend


def _legends(ax: Axes) -> list[Legend]:
    return [child for child in ax.get_children() if isinstance(child, Legend)]


def test_cabin_side_view_shows_the_roof_beam_over_the_door(ax: Axes) -> None:
    figures_cad_cabin._side(ax)
    low, high = con.F4_ROOF_BEAM_Z_M
    beams = [b for b in _rectangles(ax) if b[1] == low]
    [(x, _, width, height)] = beams
    assert height == pytest.approx(high - low)
    assert x + width / 2 == pytest.approx(con.STRUCTURE_FRAMES_M[3][0])
    door_front, door_aft = con.CABIN_DOOR_M[:2]
    assert door_front < x and x + width < door_aft
    door_top = con.CABIN_FLOOR_Z_M + con.CABIN_DOOR_M[2]
    assert door_top < low < high < con.CABIN_FLOOR_Z_M + con.CABIN_HEIGHT_M + 0.1
