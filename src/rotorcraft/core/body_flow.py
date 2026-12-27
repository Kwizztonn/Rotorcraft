"""Potential flow over the airframe: surface pressure and streamlines (SI units: m, m^2, deg).

Method: constant-strength source panels on flat quadrilaterals after Hess and Smith
[KatzPlotkin2001, section 10.4.1]. One panel with the source strength s and the outward normal n
moves the air at a point by

    V = s / (4 pi) * [ W n + sum_k e_k ln((r_k + r_k+1 + d_k) / (r_k + r_k+1 - d_k)) ]

with W the solid angle of the panel seen from the point (positive on the outer side)
[VanOosterom1983, for each of its two triangles], r_k the distance to corner k, d_k the length of
edge k and e_k the unit vector in the panel plane, normal to that edge and outward. The strengths
follow from zero flow through the skin at every panel centroid. All speeds are divided by the
free-stream speed, so Cp = 1 - |V|^2.

The free stream (cos a, 0, sin a) comes from ahead at the angle a, the nose-up pitch of the body
in level flight. The body and the flow are symmetric about y = 0: only the starboard half is
panelled, the port half enters as its mirror image.

Not in the model: viscosity and separation, lift (no wake, no Kutta condition at the sponson
tails), compressibility, the rotor wake, hub, fins, stabiliser and landing gear. The pressure
shows where the flow must slow down; it cannot show that the flow separates.
"""

import math
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from rotorcraft.common.constants import (
    COWLING_SKIN_X_M,
    FUSELAGE_STATIONS_M,
    SPONSON_SKIN_X_M,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.skin import body_skin, cowling_skin, sponson_skin

__all__ = [
    "PanelFlow",
    "airframe_grid",
    "ring_seeds",
    "solve_flow",
    "streamlines",
    "velocity_at",
]

_MIRROR = np.array([1.0, -1.0, 1.0])
_BLOCK = 16  # points per evaluation: larger work arrays leave the processor cache
_OFFSET = 1e-6  # control points lie this share of the panel size outside the panel
_TINY_M = 1e-12  # keeps the edge terms finite for a triangle and for a point on an edge

# Stations of the airframe grid, dense at the three blunt noses and at the tail face, m
_SPONSON_NOSE_M, _COWLING_NOSE_M = SPONSON_SKIN_X_M[0], COWLING_SKIN_X_M[0]
_END_M = FUSELAGE_STATIONS_M[-1][0]
_STATIONS_M = np.unique(
    np.concatenate(
        [
            2.6 * np.linspace(0.0, 1.0, 14) ** 2,
            np.linspace(2.6, _SPONSON_NOSE_M - 0.6, 6),
            _SPONSON_NOSE_M - 0.6 * np.linspace(0.0, 1.0, 5) ** 2,
            _SPONSON_NOSE_M + (_COWLING_NOSE_M - _SPONSON_NOSE_M) * np.linspace(0.0, 1.0, 8) ** 1.5,
            _COWLING_NOSE_M + 1.1 * np.linspace(0.0, 1.0, 9) ** 1.5,
            np.linspace(_COWLING_NOSE_M + 1.1, 8.1, 8),
            np.linspace(8.1, SPONSON_SKIN_X_M[3] - 0.1, 12),
            np.linspace(SPONSON_SKIN_X_M[3], COWLING_SKIN_X_M[3], 4),
            np.linspace(COWLING_SKIN_X_M[3], _END_M - 0.7, 18),
            _END_M - 0.7 * np.linspace(0.0, 1.0, 5) ** 2,
        ]
    ).round(6)
)
# Directions of the section points seen from the centre line, deg from starboard: dense where the
# sponson and the cowling have their corners. Nose and tail boom use equal steps.
_RAYS_DEG = np.r_[
    [-90, -74, -59, -47, -37, -29, -23, -18.5, -15.3, -12.7, -10.2, -7.5, -4, 0],
    [4, 7.5, 10.2, 12.7, 15, 17.8, 21.5, 26.5, 33, 41.5, 50, 54.5, 58.5, 62, 66],
    [70, 74, 78, 84, 90],
]
_DENSE_SHARE = ((0.0, 4.5, 10.0, 12.0), (0.0, 1.0, 1.0, 0.0))  # x (m), share of the dense rays
# Centre line, x and z (m): at mid-height of the sponson as far as it reaches, then inside the boom
_CENTRE_LINE_M = (
    (0.0, 4.5, 9.5, 9.9, 10.02, 11.7, 17.3),
    (1.525, 1.07, 1.07, 1.1, 1.13, 2.205, 2.625),
)


@dataclass(frozen=True)
class PanelFlow:
    """Solved flow of a symmetric closed body; the arrays run over the starboard panels."""

    corners: FloatArray  # (panel, 4, xyz) of the flat panels, m
    centres: FloatArray  # (panel, xyz) centroids, m
    normals: FloatArray  # (panel, xyz) outward unit vectors
    areas_m2: FloatArray
    onset: FloatArray  # free-stream unit vector
    strengths: FloatArray  # source strength over the free-stream speed
    velocity: FloatArray  # (panel, xyz) at the centroids over the free-stream speed
    cp: FloatArray  # pressure coefficient at the centroids


def _farthest_crossing(outline: FloatArray, directions: FloatArray) -> FloatArray:
    """Distance from the origin to the last crossing of each ray with a polyline, 0 if none, m."""
    start, edge = outline[:-1], np.diff(outline, axis=0)
    ry, rz = directions[:, :1], directions[:, 1:]
    across = ry * edge[:, 1] - rz * edge[:, 0]
    parallel = across == 0.0
    across = np.where(parallel, 1.0, across)
    distance = (start[:, 0] * edge[:, 1] - start[:, 1] * edge[:, 0]) / across
    share = (start[:, 0] * rz - start[:, 1] * ry) / across
    hit = ~parallel & (share >= -1e-9) & (share <= 1.0 + 1e-9)  # both ends belong to the edge
    return np.asarray(np.where(hit, distance, 0.0).max(axis=1), dtype=np.float64)


def _airframe_section(x: float) -> FloatArray:
    """Outer edge of body, sponson and cowling at one station, keel to crown, (point, xyz), m."""
    parts = [body_skin(x)[0]]
    for skin, knots in ((sponson_skin, SPONSON_SKIN_X_M), (cowling_skin, COWLING_SKIN_X_M)):
        if knots[0] < x < knots[3]:
            parts.append(skin(x)[0])
    centre_z = np.interp(x, *_CENTRE_LINE_M)
    dense = np.interp(x, *_DENSE_SHARE)
    even = np.linspace(-90.0, 90.0, len(_RAYS_DEG))
    angle = np.radians(dense * _RAYS_DEG + (1.0 - dense) * even)
    rays = np.c_[np.cos(angle), np.sin(angle)]
    rays[[0, -1], 0] = 0.0  # keel and crown exactly on the symmetry plane
    reach = np.max([_farthest_crossing(p[:, 1:] - (0.0, centre_z), rays) for p in parts], axis=0)
    return np.column_stack([np.full(len(rays), x), reach[:, None] * rays + (0.0, centre_z)])


def airframe_grid() -> FloatArray:
    """Outer surface of body, sponson and cowling as a starboard grid (station, point, xyz), m.

    Every section keeps the last crossing of a ray from the centre line with the three skins, so
    the small gap between belly and sponson bottom near the sponson tail is faired over. The nose
    and tail faces are closed by a fan of triangles. The last station with a sponson lies 0.1 m
    ahead of its sharp tail edge.
    """
    sections = [_airframe_section(float(x)) for x in _STATIONS_M]
    caps = [
        np.tile([x, 0.0, np.interp(x, *_CENTRE_LINE_M)], (len(_RAYS_DEG), 1))
        for x in _STATIONS_M[[0, -1]]
    ]
    return np.asarray([caps[0], *sections, caps[1]], dtype=np.float64)


def _check_grid(grid: FloatArray) -> None:
    if grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 3:
        raise ModelInputError(f"grid must be (station >= 3, point >= 3, 3): {grid.shape}")
    if not np.isfinite(grid).all():
        raise ModelInputError("grid holds a value that is not finite")
    if grid[..., 1].min() < 0.0 or grid[:, [0, -1], 1].any():
        raise ModelInputError("grid must start and end on the symmetry plane and stay at y >= 0")
    if np.ptp(grid[[0, -1]], axis=1).any():
        raise ModelInputError("grid must be closed: the end stations must each be one point")


def _flat_panels(grid: FloatArray) -> tuple[FloatArray, FloatArray, FloatArray, FloatArray]:
    """Corners, centroids, outward normals and areas of the grid cells, made flat."""
    corners = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], axis=2)
    corners = corners.reshape(-1, 4, 3)
    normals = np.cross(corners[:, 2] - corners[:, 0], corners[:, 3] - corners[:, 1])
    double_area = np.linalg.norm(normals, axis=1)
    if not double_area.all():
        raise ModelInputError("grid has a panel with zero area")
    normals /= double_area[:, None]
    middle = corners.mean(axis=1, keepdims=True)
    height = np.einsum("nkc,nc->nk", corners - middle, normals)
    corners = corners - height[..., None] * normals[:, None]
    first, second = _triangles(corners, normals)
    fan = corners[:, 0] + corners[:, 2]
    centres = (fan + corners[:, 1]) * first[:, None] + (fan + corners[:, 3]) * second[:, None]
    return corners, centres / (3.0 * double_area[:, None]), normals, 0.5 * double_area


def _triangles(corners: FloatArray, normals: FloatArray) -> tuple[FloatArray, FloatArray]:
    """Twice the area of the triangles 0-1-2 and 0-2-3 of every panel, m^2."""
    side = corners[:, 1:] - corners[:, :1]
    first = np.einsum("nc,nc->n", np.cross(side[:, 0], side[:, 1]), normals)
    second = np.einsum("nc,nc->n", np.cross(side[:, 1], side[:, 2]), normals)
    return first, second


def _edges(corners: FloatArray, normals: FloatArray) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Edge vectors (panel, 4, xyz), their lengths and outward in-plane unit normals."""
    edge = np.roll(corners, -1, axis=1) - corners
    length = np.linalg.norm(edge, axis=2)
    outward = np.cross(edge, normals[:, None]) / np.maximum(length, _TINY_M)[..., None]
    return edge, length, outward


def _panel_influence(
    points: FloatArray, corners: FloatArray, normals: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """Velocity (point, panel, xyz) for unit strength and solid angle (point, panel)."""
    _, length, outward = _edges(corners, normals)
    to_corner = corners - points[:, None, None]
    r = np.linalg.norm(to_corner, axis=3)
    following = np.roll(r, -1, axis=2)
    log = np.log((r + following + length) / np.maximum(r + following - length, _TINY_M))
    height = -np.einsum("mnc,nc->mn", to_corner[:, :, 0], normals)

    # Dot products of the vectors to neighbouring corners and across the diagonal 0-2
    side = 0.5 * (r**2 + following**2 - length**2)
    across = np.einsum("mnc,mnc->mn", to_corner[:, :, 0], to_corner[:, :, 2])
    r0, r2 = r[..., 0], r[..., 2]
    first, second = _triangles(corners, normals)
    angle = np.zeros_like(height)
    for double_area, rk, to_0, to_2 in (
        (first, r[..., 1], side[..., 0], side[..., 1]),
        (second, r[..., 3], side[..., 3], side[..., 2]),
    ):
        below = r0 * rk * r2 + to_0 * r2 + to_2 * r0 + across * rk
        angle += 2.0 * np.arctan2(height * double_area, below)
    velocity = np.einsum("mnk,nkc->mnc", log, outward) + angle[..., None] * normals
    return velocity / (4.0 * math.pi), angle


def _influence(
    points: FloatArray, corners: FloatArray, normals: FloatArray
) -> Iterator[tuple[FloatArray, FloatArray]]:
    """:func:`_panel_influence` of each panel with its mirror image, in blocks of points."""
    for start in range(0, len(points), _BLOCK):
        block = points[start : start + _BLOCK]
        own, own_angle = _panel_influence(block, corners, normals)
        image, image_angle = _panel_influence(_MIRROR * block, corners, normals)
        yield own + _MIRROR * image, own_angle + image_angle


def solve_flow(grid: npt.ArrayLike, alpha_deg: float) -> PanelFlow:
    """Flow over the closed symmetric body ``grid`` in a stream from ``alpha_deg`` below ahead.

    ``grid`` holds the starboard half, (station nose to tail, point keel to crown, xyz) in m.
    """
    nodes = np.asarray(grid, dtype=np.float64)
    _check_grid(nodes)
    if not abs(alpha_deg) <= 90.0:  # also rejects NaN
        raise ModelInputError(f"alpha must lie in -90..90 deg: {alpha_deg}")
    corners, centres, normals, areas = _flat_panels(nodes)
    if np.sum(centres * normals * areas[:, None], axis=0)[1] <= 0.0:  # half the volume
        raise ModelInputError("grid must run from nose to tail and from the keel to the crown")
    alpha = math.radians(alpha_deg)
    onset = np.array([math.cos(alpha), 0.0, math.sin(alpha)])
    control = centres + _OFFSET * np.sqrt(areas)[:, None] * normals
    unit = np.concatenate([velocity for velocity, _ in _influence(control, corners, normals)])
    through = np.einsum("mnc,mc->mn", unit, normals)
    strengths = np.linalg.solve(through, -normals @ onset)
    velocity = onset + np.einsum("mnc,n->mc", unit, strengths)
    cp = 1.0 - np.sum(velocity**2, axis=1)
    return PanelFlow(corners, centres, normals, areas, onset, strengths, velocity, cp)


def _points(points: npt.ArrayLike) -> FloatArray:
    array = np.asarray(points, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 3 or not np.isfinite(array).all():
        raise ModelInputError(f"points must be finite and (n, 3): shape {array.shape}")
    return array


def _field(flow: PanelFlow, points: FloatArray) -> tuple[FloatArray, npt.NDArray[np.bool_]]:
    """Velocity at the points and whether each lies outside: the skin fills no angle there."""
    velocity, outside = [], []
    for unit, angle in _influence(points, flow.corners, flow.normals):
        velocity.append(np.einsum("mnc,n->mc", unit, flow.strengths))
        outside.append(angle.sum(axis=1) > -2.0 * math.pi)  # 0 outside, -4 pi inside
    return flow.onset + np.concatenate(velocity), np.concatenate(outside)


def velocity_at(flow: PanelFlow, points: npt.ArrayLike) -> FloatArray:
    """Velocity over the free-stream speed at points (n, xyz) outside the body, both sides."""
    return _field(flow, _points(points))[0]


def _nearest_panel(flow: PanelFlow, points: FloatArray) -> tuple[npt.NDArray[np.intp], FloatArray]:
    """Nearest panel of each starboard point and the height over it, inf beside its edges, m."""
    edge, length, outward = _edges(flow.corners, flow.normals)
    from_corner = points[:, None, None] - flow.corners
    height = np.einsum("mnc,nc->mn", from_corner[:, :, 0], flow.normals)
    over = np.einsum("mnkc,nkc->mnk", from_corner, outward).max(axis=2) <= 0.0
    along = np.einsum("mnkc,nkc->mnk", from_corner, edge) / np.maximum(length, _TINY_M) ** 2
    to_edge = from_corner - np.clip(along, 0.0, 1.0)[..., None] * edge
    distance = np.where(over, np.abs(height), np.linalg.norm(to_edge, axis=3).min(axis=2))
    nearest = np.argmin(distance, axis=1)
    return nearest, np.where(over, height, np.inf)[np.arange(len(points)), nearest]


def _keep_off(flow: PanelFlow, points: FloatArray, gap_m: float) -> FloatArray:
    """Move points that are closer than ``gap_m`` to the nearest panel out to that distance."""
    side = np.where(points[:, 1:2] < 0.0, _MIRROR, 1.0)
    half = side * points
    for _ in range(2):  # the second pass serves the other wall of a concave corner
        nearest, height = _nearest_panel(flow, half)
        half = half + np.maximum(gap_m - height, 0.0)[:, None] * flow.normals[nearest]
    return np.asarray(side * half, dtype=np.float64)


def _march(
    flow: PanelFlow, start: FloatArray, steps: int, step_m: float, gap_m: float
) -> list[FloatArray]:
    """Rows (line, x y z Cp) of the points along the lines; a negative step goes upstream."""
    points, rows = start, []
    previous = None
    for _ in range(steps + 1):
        velocity, outside = _field(flow, points)
        if not outside.all():
            raise ConvergenceError("a streamline enters the body: use a larger gap or finer panels")
        square = np.sum(velocity**2, axis=1, keepdims=True)
        rows.append(np.c_[points, 1.0 - square])
        direction = velocity / np.sqrt(square)
        mean = direction if previous is None else 1.5 * direction - 0.5 * previous
        points = _keep_off(flow, points + step_m * mean, gap_m)
        previous = direction
    return rows


def streamlines(
    flow: PanelFlow,
    seeds: npt.ArrayLike,
    lengths_m: tuple[float, float],
    step_m: float,
    gap_m: float,
) -> FloatArray:
    """Streamlines through the seeds as (line, point, x y z Cp), upstream end first.

    Each line runs ``lengths_m`` = (against, with) the flow in steps of ``step_m`` of arc length
    (two-step Adams-Bashforth rule). The panels stop the flow exactly only at their centroids, so
    a line may drift towards the skin between them: it is held at least ``gap_m`` outside. A line
    that meets a stagnation point goes on along the skin to one side.
    """
    start = _points(seeds)
    if not all(0.0 <= v < math.inf for v in lengths_m) or not all(
        0.0 < v < math.inf for v in (step_m, gap_m)
    ):
        raise ModelInputError(f"invalid lengths: {lengths_m}, step {step_m}, gap {gap_m} m")
    if not _field(flow, start)[1].all():
        raise ModelInputError("a seed lies inside the body")
    back, ahead = (round(v / step_m) for v in lengths_m)
    upstream = _march(flow, start, back, -step_m, gap_m)
    return np.stack(upstream[:0:-1] + _march(flow, start, ahead, step_m, gap_m), axis=1)


def ring_seeds(grid: FloatArray, x: float, count: int, gap_m: float) -> FloatArray:
    """``count`` points at equal arc length around the grid section nearest x, ``gap_m`` outside."""
    if not (grid[0, 0, 0] < x < grid[-1, 0, 0]) or count < 1 or not gap_m > 0.0:
        raise ModelInputError(f"invalid seeds: x={x}, count={count}, gap={gap_m}")
    ring = grid[1:-1][np.argmin(np.abs(grid[1:-1, 0, 0] - x))]
    edge = np.diff(ring[:, 1:], axis=0)
    length = np.linalg.norm(edge, axis=1)
    arc = np.r_[0.0, np.cumsum(length)]
    at = (np.arange(count) + 0.5) / count * arc[-1]
    k = np.searchsorted(arc, at) - 1
    tangent = edge[k] / length[k, None]
    on_ring = ring[k, 1:] + (at - arc[k])[:, None] * tangent
    outside = on_ring + gap_m * np.c_[tangent[:, 1], -tangent[:, 0]]
    return np.column_stack([np.full(count, ring[0, 0]), outside])
