"""Tests of the source-panel flow over the airframe (core/body_flow.py; SI units: m, deg)."""

import math

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from matplotlib.path import Path as Outline

from rotorcraft.common.constants import COWLING_SKIN_X_M, SPONSON_SKIN_X_M
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core import body_flow
from rotorcraft.core.body_flow import (
    PanelFlow,
    airframe_grid,
    ring_seeds,
    solve_flow,
    streamlines,
    velocity_at,
)
from rotorcraft.core.skin import body_skin, cowling_skin, sponson_skin

PITCH_DEG = -6.97  # trimmed fuselage pitch at the long-range cruise speed


def ellipsoid(stations: int, points: int, axes: tuple[float, float, float]) -> FloatArray:
    """Starboard half of an ellipsoid about the origin as a (station, point, xyz) grid."""
    along = np.linspace(0.0, math.pi, stations + 1)[:, None]
    around = np.linspace(-0.5 * math.pi, 0.5 * math.pi, points + 1)
    a, b, c = axes
    ring = np.sin(along) * np.stack([b * np.cos(around), c * np.sin(around)])[:, None]
    grid = np.stack([np.broadcast_to(-a * np.cos(along), ring[0].shape), *ring], axis=-1)
    grid[[0, -1], :, 1:] = 0.0  # closed ends
    grid[:, [0, -1], 1] = 0.0  # keel and crown on the symmetry plane
    return grid


def rms_cp_error(flow: PanelFlow) -> float:
    """Difference from the exact Cp = 1 - 9/4 sin^2 of the angle to the stream, unit sphere."""
    radial = flow.centres / np.linalg.norm(flow.centres, axis=1)[:, None]
    exact = 1.0 - 2.25 * (1.0 - (radial @ flow.onset) ** 2)
    return float(np.sqrt(np.average((flow.cp - exact) ** 2, weights=flow.areas_m2)))


@pytest.fixture(scope="module")
def sphere() -> PanelFlow:
    return solve_flow(ellipsoid(24, 16, (1.0, 1.0, 1.0)), 0.0)


@pytest.fixture(scope="module")
def airframe() -> PanelFlow:
    return solve_flow(airframe_grid(), PITCH_DEG)


@pytest.mark.parametrize("alpha_deg", [0.0, PITCH_DEG, 40.0, 90.0])
def test_sphere_pressure_is_exact_for_every_flow_direction(alpha_deg: float) -> None:
    flow = solve_flow(ellipsoid(24, 16, (1.0, 1.0, 1.0)), alpha_deg)
    # 11 deg panels: their middles lie 0.5 % inside the sphere, about 1 % of the Cp range 2.25
    assert rms_cp_error(flow) < 0.02
    # the stagnation point faces the stream, the highest speed 1.5 V lies 90 deg from it
    front = flow.centres[np.argmax(flow.cp)]
    assert front @ flow.onset < -0.97  # one panel is 7.5-11 deg wide: cos(11 deg) = 0.98
    # at 90 deg the stream meets the side edges of the panels at the closed ends: 0.032 off
    assert flow.cp.min() == pytest.approx(-1.25, abs=0.035)


def test_pressure_error_falls_with_the_panel_count() -> None:
    errors = [rms_cp_error(solve_flow(ellipsoid(2 * n, n, (1, 1, 1)), 90.0)) for n in (4, 8, 16)]
    # constant sources on flat panels are first order in the panel size: factor 2 per level,
    # 0.6 leaves room for the higher-order terms of the coarse grids
    assert errors[1] < 0.6 * errors[0]
    assert errors[2] < 0.6 * errors[1]


def test_spheroid_reaches_the_exact_maximum_speed() -> None:
    # Prolate spheroid along the stream: V_max / V = 1 + k1 with Lamb's inertia coefficient
    # k1 = a0 / (2 - a0), a0 = 2 (1 - e^2) / e^3 (artanh e - e); k1 = 0.082 at fineness 4
    e = math.sqrt(1.0 - 1.0 / 16.0)
    a0 = 2.0 * (1.0 - e**2) / e**3 * (math.atanh(e) - e)
    exact = 1.0 + a0 / (2.0 - a0)
    assert exact == pytest.approx(1.082, abs=5e-4)  # rounding of the tabulated coefficient
    flow = solve_flow(ellipsoid(32, 16, (4.0, 1.0, 1.0)), 0.0)
    fastest = np.linalg.norm(flow.velocity, axis=1).max()
    assert fastest == pytest.approx(exact, rel=0.005)  # 512 flat panels on the half body


def test_closed_body_has_no_net_source_and_no_force(sphere: PanelFlow) -> None:
    source = sphere.strengths * sphere.areas_m2
    assert abs(source.sum()) < 1e-10 * np.abs(source).sum()  # rounding: the sphere is symmetric
    force = -(sphere.cp * sphere.areas_m2) @ sphere.normals
    # d'Alembert, over the frontal area; the side force of a half body is not zero, its x and z are
    np.testing.assert_allclose(force[[0, 2]] / math.pi, 0.0, atol=1e-10)


def test_no_flow_through_the_control_points(airframe: PanelFlow) -> None:
    centres, normals = airframe.centres[::5], airframe.normals[::5]
    through = np.sum(velocity_at(airframe, centres + 1e-6 * normals) * normals, axis=1)
    np.testing.assert_allclose(through, 0.0, atol=2e-4)  # 1 um times the gradient at small panels


def test_flow_is_the_same_on_both_sides(airframe: PanelFlow) -> None:
    points = np.array([[5.0, 2.4, 1.0], [9.0, 1.3, 3.0], [-1.0, 0.3, 2.0]])
    mirror = np.array([1.0, -1.0, 1.0])
    port = velocity_at(airframe, mirror * points)
    np.testing.assert_allclose(port, mirror * velocity_at(airframe, points), rtol=1e-12)  # rounding
    middle = velocity_at(airframe, np.array([[-0.5, 0.0, 1.5], [7.0, 0.0, 4.5]]))
    np.testing.assert_array_equal(middle[:, 1], 0.0)


def test_disturbance_dies_out_far_from_the_body(sphere: PanelFlow) -> None:
    far = velocity_at(sphere, np.array([[0.0, 0.0, 10.0]]))[0]
    # dipole: 1 + R^3 / (2 r^3) beside the sphere; abs 2e-5 is 4 % of it, the flat-panel volume loss
    np.testing.assert_allclose(far, [1.0 + 0.5e-3, 0.0, 0.0], atol=2e-5)


@settings(max_examples=20, deadline=None)
@given(alpha=st.floats(-90.0, 90.0), scale=st.floats(0.01, 100.0), shift=st.floats(-50.0, 50.0))
def test_flow_is_linear_in_the_stream_and_free_of_scale(
    alpha: float, scale: float, shift: float
) -> None:
    grid = ellipsoid(8, 6, (2.0, 0.7, 1.0))
    along, upward = solve_flow(grid, 0.0), solve_flow(grid, 90.0)
    flow = solve_flow(scale * grid + np.array([shift, 0.0, 0.0]), alpha)
    a = math.radians(alpha)
    expected = math.cos(a) * along.velocity + math.sin(a) * upward.velocity
    # rounding of the 1e-6 panel-size offset when the body is small and 50 m from the origin
    np.testing.assert_allclose(flow.velocity, expected, atol=1e-5)
    np.testing.assert_allclose(flow.cp, 1.0 - np.sum(expected**2, axis=1), atol=3e-5)  # 2 V dV


def _reverse(grid: FloatArray) -> FloatArray:
    return grid[:, ::-1]


def _change(index: tuple[object, ...], value: float) -> FloatArray:
    grid = ellipsoid(6, 4, (1.0, 1.0, 1.0))
    grid[index] = value
    return grid


@pytest.mark.parametrize(
    ("grid", "alpha_deg", "message"),
    [
        (np.zeros((4, 3)), 0.0, "grid"),
        (np.zeros((2, 5, 3)), 0.0, "grid"),
        (np.zeros((5, 2, 3)), 0.0, "grid"),
        (np.zeros((5, 5, 2)), 0.0, "grid"),
        (_change((2, 2, 0), math.nan), 0.0, "grid"),
        (_change((2, 2, 0), math.inf), 0.0, "grid"),
        (_change((2, 2, 1), -0.1), 0.0, "symmetry plane"),
        (_change((2, 0, 1), 0.1), 0.0, "symmetry plane"),
        (_change((2, -1, 1), 0.1), 0.0, "symmetry plane"),
        (ellipsoid(6, 4, (1.0, 1.0, 1.0))[1:], 0.0, "closed"),
        (ellipsoid(6, 4, (1.0, 1.0, 1.0))[:-1], 0.0, "closed"),
        (np.repeat(ellipsoid(6, 4, (1.0, 1.0, 1.0)), 2, axis=0), 0.0, "zero area"),
        (_reverse(ellipsoid(6, 4, (1.0, 1.0, 1.0))), 0.0, "keel to the crown"),
        (ellipsoid(6, 4, (1.0, 1.0, 1.0)), math.nan, "alpha"),
        (ellipsoid(6, 4, (1.0, 1.0, 1.0)), 90.1, "alpha"),
        (ellipsoid(6, 4, (1.0, 1.0, 1.0)), -math.inf, "alpha"),
    ],
)
def test_solver_rejects_bad_input(grid: FloatArray, alpha_deg: float, message: str) -> None:
    with pytest.raises(ModelInputError, match=message):
        solve_flow(grid, alpha_deg)


@pytest.mark.parametrize("points", [np.zeros(3), np.zeros((2, 2)), np.full((1, 3), math.nan)])
def test_velocity_rejects_bad_points(sphere: PanelFlow, points: FloatArray) -> None:
    with pytest.raises(ModelInputError, match="points"):
        velocity_at(sphere, points)


def test_streamlines_on_a_sphere_keep_their_meridian_plane_and_stream_function(
    sphere: PanelFlow,
) -> None:
    turn = np.radians([-80.0, -30.0, 0.0, 45.0, 85.0])
    seeds = 1.1 * np.c_[np.zeros(5), np.cos(turn), np.sin(turn)]
    lines = streamlines(sphere, seeds, lengths_m=(2.5, 3.0), step_m=0.05, gap_m=0.02)
    assert lines.shape == (5, 1 + 50 + 60, 4)
    np.testing.assert_array_equal(lines[:, 50, :3], seeds)  # the seed stays on its line
    x, y, z, _ = np.moveaxis(lines, -1, 0)
    off_plane = y * np.sin(turn)[:, None] - z * np.cos(turn)[:, None]
    np.testing.assert_allclose(off_plane, 0.0, atol=1e-3)  # flat panels turn the flow a little
    r = np.sqrt(x**2 + y**2 + z**2)
    assert r.min() > 1.0
    # Exact stream function 0.5 s^2 (1 - 1 / r^3). It rises by 1.5 per radius at the sphere, so
    # 0.015 is 1 % of the radius, the size of the flat-panel error (sagitta 0.5 %)
    psi = 0.5 * (y**2 + z**2) * (1.0 - r**-3)
    np.testing.assert_allclose(psi, 0.5 * 1.1**2 * (1.0 - 1.1**-3), atol=0.015)
    assert (x[:, 0] < -1.5).all() and (x[:, -1] > 1.5).all()


def test_streamline_error_falls_with_the_square_of_the_step(sphere: PanelFlow) -> None:
    # two-step Adams-Bashforth is of second order: half the step, a quarter of the change
    seed = np.array([[0.0, 0.0, 1.5]])  # stays far from the skin, so no point is moved
    ends = [streamlines(sphere, seed, (0.0, 3.0), h, 0.01)[0, -1, :3] for h in (0.2, 0.1, 0.05)]
    coarse, fine = np.linalg.norm(np.diff(ends, axis=0), axis=1)
    # rel 0.15: measured 4.25, the next order still counts; the one-step Euler rule gives about 2
    assert coarse / fine == pytest.approx(4.0, rel=0.15)


def test_streamline_carries_the_pressure_of_the_field(sphere: PanelFlow) -> None:
    line = streamlines(sphere, np.array([[0.0, 0.0, 1.5]]), (1.0, 1.0), 0.25, 0.01)[0]
    speed = np.linalg.norm(velocity_at(sphere, line[:, :3]), axis=1)
    np.testing.assert_allclose(line[:, 3], 1.0 - speed**2, rtol=1e-12)  # rounding
    # beside the sphere V = 1 + 1 / (2 r^3); 0.01 is the flat-panel error of Cp
    assert line[4, 3] == pytest.approx(1.0 - (1.0 + 0.5 / 1.5**3) ** 2, abs=0.01)


def test_port_streamlines_mirror_the_starboard_ones(sphere: PanelFlow) -> None:
    seed = np.array([[-1.5, 0.05, 0.1]])  # passes the nose and is held off the skin there
    mirror = np.array([1.0, -1.0, 1.0, 1.0])
    starboard = streamlines(sphere, seed, (0.5, 2.0), 0.1, 0.1)
    port = streamlines(sphere, seed * mirror[:3], (0.5, 2.0), 0.1, 0.1)
    np.testing.assert_allclose(port, mirror * starboard, rtol=1e-9, atol=1e-12)  # rounding


@pytest.mark.parametrize(
    ("seeds", "lengths", "step", "gap", "message"),
    [
        (np.zeros((1, 3)), (1.0, 1.0), 0.1, 0.1, "seed"),  # inside the sphere
        (np.array([[0.0, -0.5, 0.0]]), (1.0, 1.0), 0.1, 0.1, "seed"),  # inside, port side
        (np.array([0.0, 0.0, 2.0]), (1.0, 1.0), 0.1, 0.1, "points"),
        (np.array([[0.0, 0.0, 2.0]]), (-1.0, 1.0), 0.1, 0.1, "lengths"),
        (np.array([[0.0, 0.0, 2.0]]), (1.0, math.nan), 0.1, 0.1, "lengths"),
        (np.array([[0.0, 0.0, 2.0]]), (1.0, math.inf), 0.1, 0.1, "lengths"),
        (np.array([[0.0, 0.0, 2.0]]), (1.0, 1.0), 0.0, 0.1, "lengths"),
        (np.array([[0.0, 0.0, 2.0]]), (1.0, 1.0), 0.1, 0.0, "lengths"),
    ],
)
def test_streamlines_reject_bad_input(
    sphere: PanelFlow,
    seeds: FloatArray,
    lengths: tuple[float, float],
    step: float,
    gap: float,
    message: str,
) -> None:
    with pytest.raises(ModelInputError, match=message):
        streamlines(sphere, seeds, lengths, step, gap)


def test_streamline_into_the_stagnation_point_goes_on_along_the_skin(sphere: PanelFlow) -> None:
    line = streamlines(sphere, np.array([[-1.5, 0.0, 0.0]]), (0.0, 4.0), 0.1, 0.02)[0]
    distance = np.linalg.norm(line[:, :3], axis=1)
    np.testing.assert_allclose(line[:5, 1:3], 0.0, atol=1e-12)  # straight in along the axis
    assert distance.min() > 1.01  # 0.02 gap less the 0.005 sagitta of the panels
    assert line[-1, 0] > 0.5  # it leaves the front and reaches the rear half


def test_a_line_that_leaks_into_the_body_is_not_returned(
    sphere: PanelFlow, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(body_flow, "_keep_off", lambda flow, points, gap: points)
    with pytest.raises(ConvergenceError, match="enters the body"):
        streamlines(sphere, np.array([[-1.2, 0.0, 0.0]]), (0.0, 1.0), 0.1, 0.02)


def test_ring_seeds_lie_evenly_outside_the_section() -> None:
    seeds = ring_seeds(ellipsoid(24, 48, (1.0, 1.0, 1.0)), 0.0, 6, 0.1)
    np.testing.assert_allclose(seeds[:, 0], 0.0, atol=1e-12)  # rounding of cos(90 deg)
    # chord of a 3.75 deg panel lies 0.0005 inside the circle
    np.testing.assert_allclose(np.hypot(seeds[:, 1], seeds[:, 2]), 1.1, atol=1e-3)
    angle = np.degrees(np.arctan2(seeds[:, 2], seeds[:, 1]))
    # middles of six equal arcs; the offset follows the panel normal, up to half a panel off
    np.testing.assert_allclose(angle, [-75.0, -45.0, -15.0, 15.0, 45.0, 75.0], atol=0.25)


@pytest.mark.parametrize(
    ("x", "count", "gap"), [(-1.1, 4, 0.1), (math.nan, 4, 0.1), (0.0, 0, 0.1), (0.0, 4, 0.0)]
)
def test_ring_seeds_reject_bad_input(x: float, count: int, gap: float) -> None:
    with pytest.raises(ModelInputError, match="seeds"):
        ring_seeds(ellipsoid(6, 4, (1.0, 1.0, 1.0)), x, count, gap)


def _outlines(x: float) -> list[FloatArray]:
    """Return the sections (y, z) of the parts that exist at the station x, starboard sponson."""
    parts = [body_skin(x)[0]]
    if SPONSON_SKIN_X_M[0] < x < SPONSON_SKIN_X_M[3]:
        parts.append(sponson_skin(x)[0])
    if COWLING_SKIN_X_M[0] < x < COWLING_SKIN_X_M[3]:
        parts.append(cowling_skin(x)[0])
    return [part[:, 1:] for part in parts]


def test_airframe_grid_is_the_outer_union_of_the_skins() -> None:
    grid = airframe_grid()
    # overall size of the skins: 17.30 m long, 2.15 m half-width, belly 0.62 m, cowling top 4.00 m
    np.testing.assert_allclose(grid.min(axis=(0, 1)), [0.0, 0.0, 0.62], atol=1e-9)  # rounding
    np.testing.assert_allclose(grid.max(axis=(0, 1)), [17.3, 2.15, 4.00], atol=1e-9)
    for ring in grid[1:-1]:
        outlines = _outlines(float(ring[0, 0]))
        # on the outline of one part and inside none: 1e-6 m is above the rounding of the crossing
        gaps = [_distance(ring[:, 1:], part) for part in outlines]
        assert np.min(gaps, axis=0).max() < 1e-6
        for part in outlines:
            inside = Outline(part).contains_points(ring[:, 1:])
            assert _distance(ring[inside, 1:], part).max(initial=0.0) < 1e-6


def _distance(points: FloatArray, outline: FloatArray) -> FloatArray:
    """Distance of every point from the closed polyline, m."""
    a, edge = outline, np.roll(outline, -1, axis=0) - outline
    along = np.einsum("pec,ec->pe", points[:, None] - a, edge)
    share = np.clip(along / np.maximum(np.sum(edge**2, axis=1), 1e-30), 0.0, 1.0)
    foot = a + share[..., None] * edge
    return np.linalg.norm(points[:, None] - foot, axis=2).min(axis=1)


def test_airframe_flow_is_closed_and_stagnates_at_the_nose(airframe: PanelFlow) -> None:
    source = airframe.strengths * airframe.areas_m2
    # Flat panels do not close the twisted corners exactly: 0.1 % of the total source flow
    assert abs(source.sum()) < 2e-3 * np.abs(source).sum()
    force = -(airframe.cp * airframe.areas_m2) @ airframe.normals
    # d'Alembert: x and z force below 0.02 of the frontal area of the half airframe, by hand
    # (test_drag.py): body and cowling 8.683 m^2, sponsons 1.350 m^2, half of the sum 5.02 m^2
    np.testing.assert_allclose(force[[0, 2]] / 5.02, 0.0, atol=0.02)
    assert airframe.cp.max() == pytest.approx(1.0, abs=0.01)  # stagnation, never above 1
    assert airframe.cp.max() <= 1.0
    front = airframe.centres[np.argmax(airframe.cp)]
    assert front[0] < 0.05 and front[2] > 1.525  # nose-down: above the middle of the nose


def test_airframe_streamlines_stay_outside_the_real_skin(airframe: PanelFlow) -> None:
    seeds = ring_seeds(airframe_grid(), 6.9, 13, 0.07)
    lines = streamlines(airframe, seeds, lengths_m=(8.0, 11.6), step_m=0.1, gap_m=0.05)
    assert np.isfinite(lines).all() and lines[..., 3].max() <= 1.0
    assert (lines[:, 0, 0] < -0.5).all() and (lines[:, -1, 0] > 17.3).all()
    # no jumps: one step, at most doubled by the two moves of 0.05 m off the skin
    assert np.linalg.norm(np.diff(lines[..., :3], axis=1), axis=2).max() < 0.2
    for x, y, z, _ in lines.reshape(-1, 4):
        if 0.0 <= x <= 17.3:
            assert not any(Outline(part).contains_point((abs(y), z)) for part in _outlines(x))
