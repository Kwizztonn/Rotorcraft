"""Mass by airframe zone for the CG picture (SI units: kg, m).

The weight model lumps each group at one CG point. For a zone picture the
airframe group is spread along the body in proportion to the skin area of
each zone (wetted area of the lofted sections, ``core.layout``): a skin-area
weighting, team assumption for a semi-monocoque shell without a structural
model. A two-point group (nose and main gear) is split by the lever rule so
that its moment is kept: m_a = m (x_b - x) / (x_b - x_a).
"""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from rotorcraft.common.constants import FUSELAGE_STATIONS_M
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.layout import section_perimeter_m

__all__ = ["lever_split", "lumped_split", "skin_area_by_zone"]

_SAMPLES = 2001  # x samples along the body for the area integral


def skin_area_by_zone(edges_m: Sequence[float]) -> tuple[FloatArray, FloatArray]:
    """Body skin area between consecutive x edges, m^2, and its x centroid per zone, m.

    Edges beyond the body ends simply catch no area (centroid then at the zone middle).
    """
    edges = np.asarray(edges_m, dtype=np.float64)
    if edges.size < 2 or np.any(np.diff(edges) <= 0.0):
        raise ModelInputError(f"zone edges must increase: {edges_m}")
    st = np.asarray(FUSELAGE_STATIONS_M)
    x = np.linspace(st[0, 0], st[-1, 0], _SAMPLES)
    half = np.interp(x, st[:, 0], st[:, 1])
    semi = 0.5 * (np.interp(x, st[:, 0], st[:, 3]) - np.interp(x, st[:, 0], st[:, 2]))
    per = np.array([section_perimeter_m(a, b) for a, b in zip(half, semi, strict=True)])
    area, centre = [], []
    for x0, x1 in pairwise(edges):
        xs = np.clip(np.linspace(x0, x1, 401), st[0, 0], st[-1, 0])  # off-body part: zero width
        p = np.interp(xs, x, per)
        a = float(np.trapezoid(p, xs))
        area.append(a)
        centre.append(float(np.trapezoid(p * xs, xs)) / a if a > 0.0 else 0.5 * (x0 + x1))
    return np.array(area), np.array(centre)


def lumped_split(points: Sequence[tuple[float, float]], edges_m: Sequence[float]) -> FloatArray:
    """Sum point masses (mass_kg, x_m) into the zones bounded by ``edges_m``, kg."""
    edges = np.asarray(edges_m, dtype=np.float64)
    out = np.zeros(edges.size - 1)
    for mass, x in points:
        if not edges[0] <= x < edges[-1]:
            raise ModelInputError(f"mass point at x = {x} m outside the zones {edges_m}")
        out[int(np.searchsorted(edges, x, side="right")) - 1] += mass
    return out


def lever_split(mass_kg: float, x_m: float, x_a_m: float, x_b_m: float) -> tuple[float, float]:
    """Split a mass at x between two points a and b, keeping mass and moment, kg."""
    if not x_a_m <= x_m <= x_b_m or x_a_m == x_b_m:
        raise ModelInputError(f"x = {x_m} m must lie between {x_a_m} and {x_b_m} m")
    share_a = (x_b_m - x_m) / (x_b_m - x_a_m)
    return mass_kg * share_a, mass_kg * (1.0 - share_a)
