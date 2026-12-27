"""Airframe outline and wetted areas (SI units: m, m^2).

The body is lofted through cross sections (x, half-width, z_bottom, z_top)
[Team3 layout, constants.FUSELAGE_STATIONS_M]. Each section is a rounded
rectangle with semi-axes a, b and corner radius r = k min(a, b), perimeter
P = 4 (a + b) - (8 - 2 pi) r (exact); the wetted area is S = integral of
P(x) dx (trapezoidal rule). Sponsons are boxes without the face attached to
the body; the engine cowling is a half-elliptic cylinder with closed ends,
using Ramanujan's second ellipse perimeter

    P = pi (a + b) [1 + 3 h / (10 + sqrt(4 - 3 h))],  h = ((a - b) / (a + b))^2

[Ramanujan1914].
These areas feed the AFDD body and cowling weight equations
[Johnson2012NDARC, §19-4, §19-6].

Blade clearance: a rigid blade flapped down by beta about the hinge offset e,
on a disc tilted forward by the mast tilt, must stay above the body and
cowling upper surface at every azimuth; outboard of the tip start the
anhedral tip droops by (r - r_tip) sin(Gamma) (CS 29.661 rotor blade clearance
[EASACS29]); the clearance is the minimum vertical gap on a 0.5 deg x 200
station grid. The mast extension that buys it is a steel tube (mass
rho pi (D^2 - d^2) L / 4) whose exposed length adds drag area C_d D L
[Hoerner1965]. The surface is the smooth skin of ``core.skin``.

Tail surfaces: the stabiliser chord and span are c = sqrt(S / AR) and
b = sqrt(S AR); polygon areas use the shoelace formula. The tail-rotor plane
must clear the boom side wherever the body section overlaps the disc, and the
stabiliser must stay outside the disc where it crosses the rotor plane
(geometric interference checks, no source needed).

Aft-body upsweep: the steepest belly slope phi of the smooth skin, flow stays
attached in cruise while phi - alpha < 20 deg, alpha the trimmed fuselage
attitude (nose up positive) [Seddon2011, §6.6].

Tail-down angle: the nose-up pitch about the main-wheel contact at which the
first aft point (a fuselage section bottom or the tail bumper) touches the
ground, min over points of atan(z / (x - x_gear)); Prouty suggests at least
8 deg for the landing flare [Prouty1990, Ch. 10]. The tail-rotor disc must
touch only at a larger pitch, so the bumper protects it.
"""

import math
from collections.abc import Sequence
from itertools import pairwise
from typing import NamedTuple

import numpy as np
import numpy.typing as npt

from rotorcraft.common.constants import (
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    COWLING_BOX_M,
    COWLING_SECTION_POWER,
    COWLING_SKIN_X_M,
    FIN_OUTLINE_M,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_AREA_M2,
    HORIZONTAL_TAIL_ASPECT,
    HORIZONTAL_TAIL_LE_X_M,
    HORIZONTAL_TAIL_Z_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_X_M,
    MAST_DRAG_COEFFICIENT,
    MAST_OUTER_DIAMETER_M,
    MAST_WALL_M,
    MR_HINGE_OFFSET_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    MR_RADIUS_M,
    MR_TIP_ANHEDRAL_DEG,
    MR_TIP_START,
    SEAT_COLUMN_Y_M,
    SEAT_WIDTH_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    STEEL_DENSITY_KG_M3,
    TAIL_ARM_M,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    VENTRAL_FIN_OUTLINE_M,
    WHEELBASE_M,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.skin import SMOOTH_STATIONS_M, body_lines, cowling_lines

__all__ = [
    "Clearance",
    "TailGaps",
    "belly_upsweep_deg",
    "blade_clearance",
    "blade_points",
    "body_length_m",
    "body_wetted_area_m2",
    "cowling_wetted_area_m2",
    "ellipse_perimeter_m",
    "fin_area_m2",
    "mast_extension_drag_m2",
    "mast_extension_kg",
    "polygon_area_m2",
    "principal_dimensions",
    "section_area_m2",
    "section_perimeter_m",
    "sponson_wetted_area_m2",
    "stabiliser_planform_m",
    "tail_down_angle_deg",
    "tail_rotor_gaps_m",
    "tail_rotor_strike_angle_deg",
    "upper_surface_z_m",
]

Station = tuple[float, float, float, float]
Array = npt.NDArray[np.float64]
_PSI = np.radians(np.arange(0.0, 360.0, 0.5))[:, None]  # azimuth from aft, deg grid
_SPAN_POINTS = 200


class Clearance(NamedTuple):
    """Smallest blade-to-airframe gap (m) and where it occurs (x from the nose, y to starboard)."""

    gap_m: float
    x_m: float
    y_m: float


class TailGaps(NamedTuple):
    """Tail-rotor gaps, m: lateral to the boom side, radial from the stabiliser to the disc edge."""

    boom_m: float
    stabiliser_m: float


def ellipse_perimeter_m(a: float, b: float) -> float:
    """Perimeter of an ellipse with semi-axes a, b (m), Ramanujan II."""
    if a < 0.0 or b < 0.0:
        raise ModelInputError(f"semi-axes must be non-negative: {a}, {b}")
    if a + b == 0.0:
        return 0.0
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1.0 + 3.0 * h / (10.0 + math.sqrt(4.0 - 3.0 * h)))


def section_perimeter_m(a: float, b: float, corner_ratio: float = SECTION_CORNER_RATIO) -> float:
    """Perimeter of a rounded rectangle with semi-axes a, b and corner radius k min(a, b), m."""
    if a < 0.0 or b < 0.0 or not 0.0 <= corner_ratio <= 1.0:
        raise ModelInputError(f"invalid section: a={a}, b={b}, k={corner_ratio}")
    return 4.0 * (a + b) - (8.0 - 2.0 * math.pi) * corner_ratio * min(a, b)


def section_area_m2(a: float, b: float, corner_ratio: float = SECTION_CORNER_RATIO) -> float:
    """Area of a rounded rectangle with semi-axes a, b and corner radius k min(a, b), m^2.

    A = 4 a b - (4 - pi) r^2: the rectangle less four corner squares plus four quarter circles.
    """
    if a < 0.0 or b < 0.0 or not 0.0 <= corner_ratio <= 1.0:
        raise ModelInputError(f"invalid section: a={a}, b={b}, k={corner_ratio}")
    r = corner_ratio * min(a, b)
    return 4.0 * a * b - (4.0 - math.pi) * r * r


def body_wetted_area_m2(stations: Sequence[Station] = FUSELAGE_STATIONS_M) -> float:
    """Wetted area of the lofted body, trapezoidal over the sections, m^2."""
    xs = [s[0] for s in stations]
    if any(b <= a for a, b in pairwise(xs)):
        raise ModelInputError("body stations must be strictly increasing in x")
    per = [section_perimeter_m(hw, 0.5 * (zt - zb)) for _, hw, zb, zt in stations]
    return sum(
        0.5 * (p0 + p1) * (x1 - x0)
        for (x0, x1), (p0, p1) in zip(pairwise(xs), pairwise(per), strict=True)
    )


def belly_upsweep_deg(stations: Sequence[Station] = SMOOTH_STATIONS_M) -> float:
    """Steepest upward belly slope between neighbouring sections, deg (0 for a flat belly)."""
    if len(stations) < 2:
        raise ModelInputError("a belly needs at least two sections")
    return max(
        0.0,
        *(math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])) for a, b in pairwise(stations)),
    )


def body_length_m(stations: Sequence[Station] = FUSELAGE_STATIONS_M) -> float:
    """Body length, first to last section, m."""
    return stations[-1][0] - stations[0][0]


def sponson_wetted_area_m2(box: Sequence[float] = SPONSON_BOX_M) -> float:
    """Two sponsons: each a box (x0, x1, y_in, y_out, z0, z1) less its body face, m^2."""
    x0, x1, y_in, y_out, z0, z1 = box
    length, width, height = x1 - x0, y_out - y_in, z1 - z0
    return 2.0 * (2.0 * length * width + length * height + 2.0 * width * height)


def cowling_wetted_area_m2(box: Sequence[float] = COWLING_BOX_M) -> float:
    """Engine/MGB cowling (x0, x1, half-width, z_roof, z_top): half-elliptic cylinder, m^2."""
    x0, x1, half_width, z_roof, z_top = box
    height = z_top - z_roof
    side = 0.5 * ellipse_perimeter_m(half_width, height) * (x1 - x0)
    return side + math.pi * half_width * height  # two half-ellipse end caps


def upper_surface_z_m(x: Array, y: Array) -> Array:
    """Height of the body or cowling top surface above (x, y), m; -inf off the airframe."""
    first, last = FUSELAGE_STATIONS_M[0][0], FUSELAGE_STATIONS_M[-1][0]
    a, zb, zt = body_lines(np.clip(x, first, last))
    rc = SECTION_CORNER_RATIO * np.minimum(a, 0.5 * (zt - zb))
    ay = np.abs(y)
    corner = zt - rc + np.sqrt(np.clip(rc**2 - (ay - (a - rc)) ** 2, 0.0, None))
    on_body = (x >= first) & (x <= last) & (ay <= a)
    body = np.where(on_body, np.where(ay <= a - rc, zt, corner), -np.inf)
    x0, x1 = COWLING_SKIN_X_M[0], COWLING_SKIN_X_M[3]
    hw, z_roof, z_top = cowling_lines(np.clip(x, x0, x1))
    on_cowl = (x >= x0) & (x <= x1) & (ay < hw)
    share = np.divide(ay, hw, out=np.ones_like(hw), where=on_cowl)
    n = COWLING_SECTION_POWER
    cowl = z_roof + (z_top - z_roof) * (1.0 - share**n) ** (1.0 / n)
    return np.where(on_cowl, np.maximum(body, cowl), body)


def blade_points(
    hub_height_m: float, flap_down_deg: float, psi_rad: Array = _PSI
) -> tuple[Array, Array, Array]:
    """Blade (x, y, z), m, at azimuths ``psi_rad`` (column, 0 = aft) x 200 span stations.

    Includes the droop of the design anhedral tip.
    """
    tilt, beta = math.radians(MR_MAST_TILT_DEG), math.radians(flap_down_deg)
    r = np.linspace(MR_HINGE_OFFSET_M, MR_RADIUS_M, _SPAN_POINTS)[None, :]
    reach = MR_HINGE_OFFSET_M + (r - MR_HINGE_OFFSET_M) * math.cos(beta)
    aft, y = reach * np.cos(psi_rad), reach * np.sin(psi_rad)
    x = MR_HUB_STATION_M + aft * math.cos(tilt)
    droop = np.clip(r - MR_TIP_START * MR_RADIUS_M, 0.0, None) * math.tan(
        math.radians(MR_TIP_ANHEDRAL_DEG)
    )
    z = hub_height_m + aft * math.sin(tilt) - (r - MR_HINGE_OFFSET_M) * math.sin(beta) - droop
    return x, y, z


def blade_clearance(hub_height_m: float, flap_down_deg: float) -> Clearance:
    """Minimum gap between a rigid blade flapped down by ``flap_down_deg`` and the airframe."""
    x, y, z = blade_points(hub_height_m, flap_down_deg)
    gap = z - upper_surface_z_m(x, y)
    i = np.unravel_index(np.argmin(gap), gap.shape)
    return Clearance(float(gap[i]), float(x[i]), float(y[i]))


def mast_extension_kg(length_m: float) -> float:
    """Steel tube extension of the mast, rho pi (D^2 - (D - 2 t)^2) L / 4, kg."""
    if length_m < 0.0:
        raise ModelInputError(f"mast extension must be non-negative, got {length_m}")
    inner = MAST_OUTER_DIAMETER_M - 2.0 * MAST_WALL_M
    return STEEL_DENSITY_KG_M3 * math.pi * (MAST_OUTER_DIAMETER_M**2 - inner**2) / 4.0 * length_m


def mast_extension_drag_m2(length_m: float) -> float:
    """Drag area of the exposed mast extension, C_d D L, m^2 [Hoerner1965]."""
    if length_m < 0.0:
        raise ModelInputError(f"mast extension must be non-negative, got {length_m}")
    return MAST_DRAG_COEFFICIENT * MAST_OUTER_DIAMETER_M * length_m


def tail_down_angle_deg() -> float:
    """Nose-up pitch about the main wheels at which the bumper or body first touches, deg.

    Rigid gear: the oleo stroke is not modelled [Prouty1990, Ch. 10].
    """
    points = [(x, z) for x, _, z, _ in FUSELAGE_STATIONS_M if x > MAIN_GEAR_X_M]
    points.append((TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M))
    return min(math.degrees(math.atan2(z, x - MAIN_GEAR_X_M)) for x, z in points)


def tail_rotor_strike_angle_deg(tail_radius_m: float) -> float:
    """Nose-up pitch about the main wheels at which the tail-rotor disc touches, deg.

    The disc (centre c, radius r, in the x-z plane) first touches along the
    lower tangent from the wheel contact: atan2(z_c, x_c - x_g) - asin(r / d).
    """
    dx, dz = MR_HUB_STATION_M + TAIL_ARM_M - MAIN_GEAR_X_M, TAIL_HUB_HEIGHT_M
    dist = math.hypot(dx, dz)
    if not 0.0 < tail_radius_m < dz:
        raise ModelInputError(f"tail radius must lie in (0, {dz}) m, got {tail_radius_m}")
    return math.degrees(math.atan2(dz, dx) - math.asin(tail_radius_m / dist))


def principal_dimensions() -> dict[str, float]:
    """Principal external and cabin dimensions of the layout, m (rigid, untilted discs).

    Overall length with rotors turning runs from the main-disc leading edge
    (x_hub - R) to the tail-disc trailing edge (x_hub + l_tail + R_tail); the
    overall width is the main-rotor diameter. Heights are above the ground line
    at the static attitude [Team3 layout, constants].
    """
    fore = MR_HUB_STATION_M - MR_RADIUS_M
    aft = MR_HUB_STATION_M + TAIL_ARM_M + 0.5 * TAIL_DIAMETER_M
    return {
        "length_rotors_turning_m": aft - min(fore, FUSELAGE_STATIONS_M[0][0]),
        "fuselage_length_m": body_length_m(),
        "main_rotor_diameter_m": 2.0 * MR_RADIUS_M,
        "tail_rotor_diameter_m": TAIL_DIAMETER_M,
        "fuselage_width_m": 2.0 * max(st[1] for st in FUSELAGE_STATIONS_M),
        "sponson_span_m": 2.0 * SPONSON_BOX_M[3],
        "hub_height_m": MR_HUB_HEIGHT_M,
        "tail_rotor_top_m": TAIL_HUB_HEIGHT_M + 0.5 * TAIL_DIAMETER_M,
        "wheelbase_m": WHEELBASE_M,
        "track_m": MAIN_GEAR_TRACK_M,
        "cabin_length_m": CABIN_X_M[1] - CABIN_X_M[0],
        "cabin_width_m": CABIN_WIDTH_M,
        "cabin_height_m": CABIN_HEIGHT_M,
        "aisle_width_m": 2.0 * min(abs(y) for y in SEAT_COLUMN_Y_M) - SEAT_WIDTH_M,
        "seat_row_width_m": 2.0 * max(abs(y) for y in SEAT_COLUMN_Y_M) + SEAT_WIDTH_M,
        "tail_arm_m": TAIL_ARM_M,
    }


def polygon_area_m2(points: Sequence[tuple[float, float]]) -> float:
    """Area of a simple polygon, shoelace formula, m^2."""
    if len(points) < 3:
        raise ModelInputError(f"a polygon needs three points, got {len(points)}")
    closed = [*points, points[0]]
    return 0.5 * abs(sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in pairwise(closed)))


def fin_area_m2() -> float:
    """Drawn vertical-tail area: upper fin plus ventral fin, m^2."""
    return polygon_area_m2(FIN_OUTLINE_M) + polygon_area_m2(VENTRAL_FIN_OUTLINE_M)


def stabiliser_planform_m() -> tuple[float, float]:
    """Horizontal stabiliser chord sqrt(S / AR) and span sqrt(S AR), m."""
    area, aspect = HORIZONTAL_TAIL_AREA_M2, HORIZONTAL_TAIL_ASPECT
    return math.sqrt(area / aspect), math.sqrt(area * aspect)


def tail_rotor_gaps_m(offset_m: float = TAIL_LATERAL_OFFSET_M) -> TailGaps:
    """Gaps of the tail-rotor plane (``offset_m`` to port) to the boom and the stabiliser, m.

    Boom: offset minus the largest body half-width over the x stations whose
    section height overlaps the disc. Stabiliser: distance from the hub to the
    nearest stabiliser point in the rotor plane, less the disc radius
    (infinite when the stabiliser does not reach the plane).
    """
    xh, zh, rad = MR_HUB_STATION_M + TAIL_ARM_M, TAIL_HUB_HEIGHT_M, 0.5 * TAIL_DIAMETER_M
    st = np.asarray(FUSELAGE_STATIONS_M)
    x = np.linspace(max(xh - rad, st[0, 0]), min(xh + rad, st[-1, 0]), 400)
    half = np.sqrt(np.clip(rad**2 - (x - xh) ** 2, 0.0, None))
    zb, zt = np.interp(x, st[:, 0], st[:, 2]), np.interp(x, st[:, 0], st[:, 3])
    overlap = (zb < zh + half) & (zt > zh - half)
    boom = offset_m - float(np.max(np.interp(x, st[:, 0], st[:, 1])[overlap], initial=0.0))
    chord, span = stabiliser_planform_m()
    if 0.5 * span < offset_m:
        return TailGaps(boom, math.inf)
    nearest = min(max(xh, HORIZONTAL_TAIL_LE_X_M), HORIZONTAL_TAIL_LE_X_M + chord)
    return TailGaps(boom, math.hypot(xh - nearest, zh - HORIZONTAL_TAIL_Z_M) - rad)
