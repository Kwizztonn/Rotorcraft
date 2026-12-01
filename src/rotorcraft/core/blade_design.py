"""Airfoil layout and tip shape: blade design inputs beside the planform (SI; angles in deg).

Three separate inputs describe a blade: the planform (chord, twist; in
``RotorDesign``), the airfoil layout along r/R and the tip shape. The airfoil
data are the wind-tunnel means of the ten-test evaluation of the UH-60A
sections [Bousman2003]: static C_l,max at M = 0.4 (Tables 7-8) and the
analysed drag-divergence Mach number (Tables 9-10). The C_l,max(M) shape of
the polar surrogate is shifted by C_l,max(0.4) - 1.19 per airfoil. Properties
blend linearly across gaps between segments.

Tip sweep exists to delay or weaken the shocks of the advancing blade
[Guillet1984]. It enters here through the simple-sweep (independence)
principle: the compressibility terms (C_l,max(M), Prandtl-Glauert factor,
wave drag) use the Mach number normal to the swept quarter-chord line,
M_n = M cos(Lambda) (textbook statement of the principle not checked for this
package: UNVERIFIED). At the advancing tip (psi = 90 deg) the radial flow is
zero, so the normal component is the whole sweep effect there; the model does
not resolve 3-D tip relief, shock structure, the aft shift of the
aerodynamic centre (pitching moment, pitch-link load), dynamic stall or BVI
noise. Anhedral is geometry only (tip droop, clearance).
"""

import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray

__all__ = [
    "AIRFOILS",
    "UH60A_LAYOUT",
    "UH60A_TIP",
    "AirfoilLayout",
    "AirfoilSpec",
    "TipShape",
    "layout_arrays",
]

_SC1095_CLMAX_04 = 1.19  # anchor of the surrogate C_l,max(M) curve [Bousman2003, Table 7]


@dataclass(frozen=True)
class AirfoilSpec:
    """Section data of one airfoil (wind-tunnel means).

    Attributes
    ----------
    name : str
        Section name.
    clmax_04 : float
        Static maximum lift coefficient at M = 0.4.
    mdd : float
        Drag-divergence Mach number.
    source : str
        Citation of the values.
    """

    name: str
    clmax_04: float
    mdd: float
    source: str


AIRFOILS = {
    "SC1095": AirfoilSpec("SC1095", 1.19, 0.814, "Bousman2003, Tables 7 and 9"),
    "SC1094 R8": AirfoilSpec("SC1094 R8", 1.30, 0.798, "Bousman2003, Tables 8 and 10"),
}


@dataclass(frozen=True)
class AirfoilLayout:
    """Airfoil segments (r/R start, r/R end, airfoil name), inboard to outboard."""

    segments: tuple[tuple[float, float, str], ...]

    def __post_init__(self) -> None:
        """Validate order and names."""
        ends = [x for s in self.segments for x in s[:2]]
        if not self.segments or any(b < a for a, b in pairwise(ends)):
            raise ModelInputError(f"segments must be ordered and non-empty: {self.segments}")
        unknown = {s[2] for s in self.segments} - AIRFOILS.keys()
        if unknown:
            raise ModelInputError(f"unknown airfoils {sorted(unknown)}")


@dataclass(frozen=True)
class TipShape:
    """Swept / drooped tip outboard of ``start`` (r/R).

    Attributes
    ----------
    start : float
        r/R where sweep and anhedral begin.
    sweep_deg : float
        Quarter-chord sweep, aft positive.
    anhedral_deg : float
        Tip droop angle (geometry only).
    """

    start: float
    sweep_deg: float
    anhedral_deg: float = 0.0

    def __post_init__(self) -> None:
        """Validate the tip."""
        if not 0.5 < self.start < 1.0 or not 0.0 <= self.sweep_deg < 60.0:
            raise ModelInputError(f"invalid tip shape: {self}")

    def droop_m(self, radius_m: float) -> float:
        """Vertical tip displacement from anhedral, m."""
        return (1.0 - self.start) * radius_m * math.sin(math.radians(self.anhedral_deg))


# UH-60A blade [Bousman2003, Table 3]: R = 322 in; SC1095 62-150 in, SC1094 R8 160-265 in,
# SC1095 275-322 in; 20 deg sweep outboard of 299 in.
UH60A_LAYOUT = AirfoilLayout(
    ((62.0 / 322.0, 150.0 / 322.0, "SC1095"), (160.0 / 322.0, 265.0 / 322.0, "SC1094 R8"),
     (275.0 / 322.0, 1.0, "SC1095"))
)  # fmt: skip
UH60A_TIP = TipShape(299.0 / 322.0, 20.0)


def layout_arrays(
    x: FloatArray, layout: AirfoilLayout, tip: TipShape | None
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return (C_l,max offset, M_dd, normal-Mach factor cos Lambda) at stations x."""
    nodes, offsets, mdds = [], [], []
    for x0, x1, name in layout.segments:
        spec = AIRFOILS[name]
        nodes += [x0, x1]
        offsets += [spec.clmax_04 - _SC1095_CLMAX_04] * 2
        mdds += [spec.mdd] * 2
    offset = np.interp(x, nodes, offsets)
    mdd = np.interp(x, nodes, mdds)
    factor = np.ones_like(x)
    if tip is not None:
        factor = np.where(x >= tip.start, math.cos(math.radians(tip.sweep_deg)), 1.0)
    return (
        np.asarray(offset, dtype=np.float64),
        np.asarray(mdd, dtype=np.float64),
        np.asarray(factor, dtype=np.float64),
    )
