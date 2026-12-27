"""Outer skin lines of the body, the sponsons and the engine cowling (SI units: m, m^2).

One source for the drawings, the 3-D model, the blade clearance and the body-flow solution.

Body: the half-width, belly and roof run in straight lines between
``constants.FUSELAGE_STATIONS_M``. Ahead of the third station they follow
v = v0 + (v2 - v0) (x / x2)^p, with p set by the second station: a blunt nose whose tangent is
normal to the flight direction, so the small front face joins it without an edge. Every knuckle is
blended over +-c (``BODY_BLEND_M``) by the running mean

    v_smooth(x) = 1 / (2 c) * integral of v from x - c to x + c

(c falls to zero at the two ends, along the nose as 1 - (1 - x / x2)^2, so it adds no kink of its
own). A mean of slopes is never steeper than the steepest of them,
so the blend keeps the belly upsweep and does not overshoot the constant cabin section.

Sponsons and cowling: the full section is scaled along x with xi the distance into the end part
over its length,

    nose  s = sqrt(1 - xi^2)      (half ellipse)
    tail  s = 1 - xi^p            (p = 2; p = 3 for the sponson width)

The sponson height scales about mid-height, so the
section has no camber; its inner edge lies inside the body. The cowling sits on the roof line
with the section |y / a|^n + |z / b|^n = 1 (``COWLING_SECTION_POWER``), full enough for the engines.

The boxes ``SPONSON_BOX_M`` and ``COWLING_BOX_M`` stay the envelopes of the drag and weight
estimates; the skin areas here give the mass that the new shape adds to the booked one
(``airframe_weights.skin_extra_kg``).
"""

import math

import numpy as np
import numpy.typing as npt

from rotorcraft.common.constants import (
    BODY_BLEND_M,
    COWLING_BOX_M,
    COWLING_SECTION_POWER,
    COWLING_SKIN_X_M,
    FUSELAGE_STATIONS_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    SPONSON_SKIN_X_M,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = [
    "SMOOTH_STATIONS_M",
    "body_lines",
    "body_skin",
    "body_skin_area_m2",
    "cowling_lines",
    "cowling_skin",
    "cowling_skin_area_m2",
    "end_scale",
    "rounded_section",
    "sponson_lines",
    "sponson_skin",
    "sponson_skin_area_m2",
]

Array = npt.NDArray[np.float64]
_ST = np.asarray(FUSELAGE_STATIONS_M, dtype=np.float64)
_WIDTH_POWER, _HEIGHT_POWER = 3, 2  # tail exponents, sponson width and every height
_EMBED_M = 0.25  # depth of the inner sponson edge inside the body side; hides the inner corners


def _knuckled_lines(x: Array) -> Array:
    """Body lines before blending: blunt nose, then straight lines between the stations, m."""
    x1, x2 = _ST[1, 0], _ST[2, 0]
    v0, v1, v2 = _ST[0, 1:], _ST[1, 1:], _ST[2, 1:]
    power = np.log((v1 - v0) / (v2 - v0)) / math.log(x1 / x2)
    nose = v0 + (v2 - v0) * np.clip(x[..., None] / x2, 0.0, 1.0) ** power
    straight = np.stack([np.interp(x, _ST[:, 0], _ST[:, k]) for k in (1, 2, 3)], axis=-1)
    return np.where(x[..., None] < x2, nose, straight)


# Running integral of the lines; the grid is dense at the tip, where the slope is steep
_GRID = np.r_[
    np.linspace(0.0, 1.0, 400) ** 2 * _ST[2, 0], np.linspace(_ST[2, 0], _ST[-1, 0], 3300)[1:]
]
_LINES = _knuckled_lines(_GRID)
_INTEGRAL = np.vstack(
    [np.zeros(3), np.cumsum(0.5 * (_LINES[1:] + _LINES[:-1]) * np.diff(_GRID)[:, None], axis=0)]
)


def _stations(x: npt.ArrayLike, first: float, last: float) -> Array:
    xs = np.atleast_1d(np.asarray(x, dtype=np.float64))
    if not np.all((xs >= first) & (xs <= last)):  # also rejects NaN
        raise ModelInputError(f"x must lie in {first}..{last} m: {x!r}")
    return xs


def end_scale(x: npt.ArrayLike, knots: tuple[float, float, float, float], power: int) -> Array:
    """Section scale at x (m) for ``knots`` = nose tip, full section from, to, tail edge."""
    xs = _stations(x, knots[0], knots[3])
    nose = np.clip((knots[1] - xs) / (knots[1] - knots[0]), 0.0, 1.0)
    tail = np.clip((xs - knots[2]) / (knots[3] - knots[2]), 0.0, 1.0)
    return np.asarray(np.sqrt(1.0 - nose**2) * (1.0 - tail**power), dtype=np.float64)


def body_lines(x: npt.ArrayLike) -> tuple[Array, Array, Array]:
    """Body half-width, belly and roof height at the stations x, m."""
    xs = _stations(x, _ST[0, 0], _ST[-1, 0])
    from_x2 = np.clip(1.0 - xs / _ST[2, 0], 0.0, 1.0)
    c = np.minimum(BODY_BLEND_M * (1.0 - from_x2**2), _ST[-1, 0] - xs)
    ends = [
        np.stack([np.interp(side, _GRID, _INTEGRAL[:, k]) for k in range(3)], axis=-1)
        for side in (xs - c, xs + c)
    ]
    at_end = c < 1e-6  # no length to average over
    mean = (ends[1] - ends[0]) / (2.0 * np.where(at_end, 1.0, c))[..., None]
    lines = np.where(at_end[..., None], _knuckled_lines(xs), mean)
    return lines[..., 0], lines[..., 1], lines[..., 2]


def _smooth_stations() -> tuple[tuple[float, float, float, float], ...]:
    even = np.linspace(_ST[0, 0], _ST[-1, 0], 347)  # 0.05 m apart
    xs = np.r_[even[1] * np.linspace(0.0, 1.0, 12)[:-1] ** 2, even[1:]]  # dense at the blunt tip
    return tuple(zip(xs.tolist(), *(v.tolist() for v in body_lines(xs)), strict=True))


SMOOTH_STATIONS_M = _smooth_stations()  # the body lines as (x, half-width, z_bottom, z_top)


def sponson_lines(x: npt.ArrayLike) -> tuple[Array, Array, Array]:
    """Outer edge y, bottom and top height of the starboard sponson at the stations x, m."""
    _, _, y_in, y_out, z0, z1 = SPONSON_BOX_M
    outer = y_in + (y_out - y_in) * end_scale(x, SPONSON_SKIN_X_M, _WIDTH_POWER)
    middle, half = 0.5 * (z0 + z1), 0.5 * (z1 - z0) * end_scale(x, SPONSON_SKIN_X_M, _HEIGHT_POWER)
    return outer, middle - half, middle + half


def cowling_lines(x: npt.ArrayLike) -> tuple[Array, Array, Array]:
    """Cowling half-width, body roof under it and cowling top at the stations x, m."""
    half_width, z_top = COWLING_BOX_M[2], COWLING_BOX_M[4]
    roof = body_lines(_stations(x, COWLING_SKIN_X_M[0], COWLING_SKIN_X_M[3]))[2]
    top = roof + (z_top - roof) * end_scale(x, COWLING_SKIN_X_M, _HEIGHT_POWER)
    return half_width * end_scale(x, COWLING_SKIN_X_M, _HEIGHT_POWER), roof, top


def rounded_section(a: float, b: float, points: int) -> Array:
    """Return a closed rounded rectangle (y, z) about its centre, corner radius k min(a, b), m.

    ``points`` per corner arc, anticlockwise from the top of the outer (+y) side; the first point
    is repeated at the end.
    """
    if not (a >= 0.0 and b >= 0.0) or points < 2:
        raise ModelInputError(f"invalid section: a={a}, b={b}, points={points}")
    r = SECTION_CORNER_RATIO * min(a, b)
    t = np.linspace(0.0, 0.5 * math.pi, points)
    arcs = [
        np.c_[sy * (a - r) + r * np.cos(t + turn), sz * (b - r) + r * np.sin(t + turn)]
        for turn, sy, sz in (
            (0.0, 1.0, 1.0),
            (0.5 * math.pi, -1.0, 1.0),
            (math.pi, -1.0, -1.0),
            (1.5 * math.pi, 1.0, -1.0),
        )
    ]
    return np.vstack([*arcs, arcs[0][:1]])


def body_skin(x: npt.ArrayLike, points: int = 9) -> Array:
    """Body sections as a grid (station, point, xyz), m."""
    xs = _stations(x, _ST[0, 0], _ST[-1, 0])
    a, zb, zt = body_lines(xs)
    grid = [
        np.c_[np.full(4 * points + 1, xi), rounded_section(ai, 0.5 * (t - b), points)]
        + (0.0, 0.0, 0.5 * (t + b))
        for xi, ai, b, t in zip(xs, a, zb, zt, strict=True)
    ]
    return np.asarray(grid, dtype=np.float64)


def sponson_skin(x: npt.ArrayLike, points: int = 9) -> Array:
    """Starboard sponson sections as a grid (station, point, xyz), m; inner edge inside the body."""
    xs = _stations(x, SPONSON_SKIN_X_M[0], SPONSON_SKIN_X_M[3])
    y_out, z0, z1 = sponson_lines(xs)
    y_in = body_lines(xs)[0] - _EMBED_M
    grid = [
        np.c_[np.full(4 * points + 1, xi), rounded_section(0.5 * (yo - yi), 0.5 * (t - b), points)]
        + (0.0, 0.5 * (yo + yi), 0.5 * (t + b))
        for xi, yi, yo, b, t in zip(xs, y_in, y_out, z0, z1, strict=True)
    ]
    return np.asarray(grid, dtype=np.float64)


def cowling_skin(x: npt.ArrayLike, points: int = 33) -> Array:
    """Cowling sections as a grid (station, point, xyz), starboard over the top to port, m."""
    xs = _stations(x, COWLING_SKIN_X_M[0], COWLING_SKIN_X_M[3])
    half_width, roof, top = cowling_lines(xs)
    t = np.linspace(0.0, math.pi, points)
    y = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2.0 / COWLING_SECTION_POWER)
    h = np.abs(np.sin(t)) ** (2.0 / COWLING_SECTION_POWER)
    grid = [
        np.c_[np.full(points, xi), a * y, r + (z - r) * h]
        for xi, a, r, z in zip(xs, half_width, roof, top, strict=True)
    ]
    return np.asarray(grid, dtype=np.float64)


def _cell_areas_m2(grid: Array) -> Array:
    """Area of every cell of a skin grid (station, point, xyz), as two triangles, m^2."""
    p, q, r, s = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    first, second = np.cross(q - p, r - p), np.cross(r - p, s - p)
    area = 0.5 * (np.linalg.norm(first, axis=-1) + np.linalg.norm(second, axis=-1))
    return np.asarray(area, dtype=np.float64)


def _dense_stations(knots: tuple[float, float, float, float], n: int = 60) -> Array:
    """Stations of a skin, dense at the blunt nose tip, m."""
    nose = knots[0] + (knots[1] - knots[0]) * np.linspace(0.0, 1.0, n) ** 2
    return np.concatenate([nose, np.linspace(knots[1], knots[3], 2 * n)[1:]])


def body_skin_area_m2() -> float:
    """Skin of the body without its end faces, as in ``layout.body_wetted_area_m2``, m^2."""
    knots = (_ST[0, 0], _ST[2, 0], _ST[2, 0], _ST[-1, 0])
    return float(np.sum(_cell_areas_m2(body_skin(_dense_stations(knots), 20))))


def sponson_skin_area_m2() -> float:
    """Skin of both sponsons outside the body side, m^2."""
    grid = sponson_skin(_dense_stations(SPONSON_SKIN_X_M), 40)
    side = body_lines(grid[:, 0, 0])[0][:, None]
    hidden = grid[..., 1] <= side
    grid[..., 1] = np.maximum(grid[..., 1], side)
    inside = hidden[:-1, :-1] & hidden[1:, :-1] & hidden[1:, 1:] & hidden[:-1, 1:]
    return 2.0 * float(np.sum(_cell_areas_m2(grid)[~inside]))


def cowling_skin_area_m2() -> float:
    """Skin of the cowling above the roof line, m^2."""
    return float(np.sum(_cell_areas_m2(cowling_skin(_dense_stations(COWLING_SKIN_X_M), 121))))
