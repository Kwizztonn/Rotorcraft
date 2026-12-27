"""Row builders for the outer skins of the body, cowling and sponsons, and the fuel-cell front.

The sections come from ``core.skin``, the one source of the drawings and the renders. Same rules as
``cad_tables``: SI metres in, whole-millimetre strings out.
"""

from collections.abc import Sequence

import numpy as np

from rotorcraft.app.figures_cad_sheet import mm as _mm
from rotorcraft.app.figures_cad_sheet import skin_stations
from rotorcraft.common.constants import (
    BODY_BLEND_M,
    COWLING_SKIN_X_M,
    FUEL_CELL_NOSE_TAPER,
    FUEL_TANK_BOX_M,
    FUSELAGE_STATIONS_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    SPONSON_SKIN_X_M,
)
from rotorcraft.core.skin import body_lines, cowling_lines, sponson_skin

__all__ = ["body_rows", "cell_front_m", "cowling_rows", "loft_rows", "sponson_skin_rows"]


def _corner(width: float, height: float) -> str:
    return _mm(SECTION_CORNER_RATIO * 0.5 * min(width, height))


def _end_stations(knots: Sequence[float]) -> np.ndarray:
    """Sections of a nose and a tail part; the part between them is constant, m."""
    tail = np.linspace(knots[2], knots[3], 5)
    return np.round(np.r_[skin_stations(knots[:2], 5, 1.0), tail], 3)


def body_rows(xs: Sequence[float]) -> list[list[str]]:
    """Fuselage sections at ``xs`` (m): x, full width, bottom, top, corner radius (mm)."""
    return [
        [_mm(x), _mm(2.0 * a), _mm(zb), _mm(zt), _corner(2.0 * a, zt - zb)]
        for x, a, zb, zt in zip(xs, *body_lines(xs), strict=True)
    ]


def loft_rows() -> list[list[str]]:
    """Fuselage sections for the loft, mm: the blunt nose, then before, at and after each bend."""
    knots = [s[0] for s in FUSELAGE_STATIONS_M]
    bends = [x + d for x in knots[2:-1] for d in (-BODY_BLEND_M, 0.0, BODY_BLEND_M)]
    aft = {round(x, 3) for x in (*bends, knots[-1]) if x > knots[2]}
    return body_rows([*skin_stations(knots[:3], 4, 0.2), *sorted(aft)])


def cowling_rows() -> list[list[str]]:
    """Cowling sections: x, full width, base on the body roof, top (mm)."""
    xs = _end_stations(COWLING_SKIN_X_M)
    return [
        [_mm(x), _mm(2.0 * a), _mm(base), _mm(top)]
        for x, a, base, top in zip(xs, *cowling_lines(xs), strict=True)
    ]


def sponson_skin_rows() -> list[list[str]]:
    """Starboard sponson sections: x, inner and outer y, bottom, top, corner radius (mm)."""
    grid = sponson_skin(_end_stations(SPONSON_SKIN_X_M))
    low, high = np.min(grid, axis=1), np.max(grid, axis=1)
    return [
        [_mm(x), _mm(y0), _mm(y1), _mm(z0), _mm(z1), _corner(y1 - y0, z1 - z0)]
        for (x, y0, z0), (_, y1, z1) in zip(low, high, strict=True)
    ]


def cell_front_m() -> tuple[float, float]:
    """Width and height of the front face of the fuel cell, m (linear front taper)."""
    x0, _, *section = SPONSON_BOX_M
    front, _, *cell = FUEL_TANK_BOX_M
    length, *ends = FUEL_CELL_NOSE_TAPER
    width, height = (
        (hi - lo) * (end + (1.0 - end) * (front - x0) / length) - (hi - lo - c1 + c0)
        for lo, hi, c0, c1, end in zip(
            section[::2], section[1::2], cell[::2], cell[1::2], ends, strict=True
        )
    )
    return width, height
