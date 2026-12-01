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
"""

import math
from collections.abc import Sequence
from itertools import pairwise

from rotorcraft.common.constants import (
    COWLING_BOX_M,
    FUSELAGE_STATIONS_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = [
    "body_length_m",
    "body_wetted_area_m2",
    "cowling_wetted_area_m2",
    "ellipse_perimeter_m",
    "section_perimeter_m",
    "sponson_wetted_area_m2",
]

Station = tuple[float, float, float, float]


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
