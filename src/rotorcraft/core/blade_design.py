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
noise.

Anhedral droops the tip so the tip vortex passes farther below the following
blade [Sikorsky1987RD]. The UH-60A anhedral tip (anhedral with taper and
compound sweep) lifted 2 % more gross weight in hover at the same main-rotor
power (YEH-60B flight test; whirlstand > 1.8 %) and showed no level-flight
difference [Sikorsky1987RD]. With the profile power held, induced power
scales as T^1.5, so the gain enters as a hover induced-power factor
(1 + gain)^-1.5; forward flight gets no credit.

Two airfoils beside the UH-60A pair are comparison cases. NACA 0012:
C_l,max(0.4) 1.1 and M_dd 0.765 at C_l = 0 [Leishman2006, Fig. 7.47]. A thin
8 % tip section (RAE 9634 class, as on BERP [Robinson2008BERPIV]) is an
estimate from trends, not a measured airfoil: M_dd 0.84 from the 8 %
symmetrical value 0.855 [Prouty1990, Fig. 6.28] less the 0.018 camber step
between that curve at 9.5 % and SC1095; C_l,max(0.4) 1.10 between the 6 %
sections (1.0-1.08) [Prouty1990, Fig. 6.18] and SC1095 (1.19).
"""

import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from rotorcraft.common.constants import (
    MR_TIP_ANHEDRAL_DEG,
    MR_TIP_START,
    MR_TIP_SWEEP_DEG,
    TIP_ANHEDRAL_HOVER_THRUST_GAIN,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray

__all__ = [
    "AIRFOILS",
    "DESIGN_TIP",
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
    "NACA 0012": AirfoilSpec("NACA 0012", 1.10, 0.765, "Leishman2006, Fig. 7.47"),
    "Thin 8 %": AirfoilSpec("Thin 8 %", 1.10, 0.84, "estimate: Prouty1990, Figs. 6.18 and 6.28"),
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
        Tip droop angle; any anhedral earns the hover credit.
    """

    start: float
    sweep_deg: float
    anhedral_deg: float = 0.0

    def __post_init__(self) -> None:
        """Validate the tip."""
        if not 0.5 < self.start < 1.0 or not 0.0 <= self.sweep_deg < 60.0:
            raise ModelInputError(f"invalid tip shape: {self}")

    def droop_m(self, radius_m: float) -> float:
        """Vertical tip displacement from anhedral, m; the rotor radius stays the same."""
        return (1.0 - self.start) * radius_m * math.tan(math.radians(self.anhedral_deg))

    @property
    def hover_induced_credit(self) -> float:
        """Hover induced-power factor (1 + gain)^-1.5 with anhedral, else 1 [Sikorsky1987RD]."""
        if self.anhedral_deg <= 0.0:
            return 1.0
        return float((1.0 + TIP_ANHEDRAL_HOVER_THRUST_GAIN) ** -1.5)


# UH-60A blade [Bousman2003, Table 3]: R = 322 in; SC1095 62-150 in, SC1094 R8 160-265 in,
# SC1095 275-322 in; 20 deg sweep outboard of 299 in.
UH60A_LAYOUT = AirfoilLayout(
    ((62.0 / 322.0, 150.0 / 322.0, "SC1095"), (160.0 / 322.0, 265.0 / 322.0, "SC1094 R8"),
     (275.0 / 322.0, 1.0, "SC1095"))
)  # fmt: skip
UH60A_TIP = TipShape(MR_TIP_START, MR_TIP_SWEEP_DEG)
DESIGN_TIP = TipShape(MR_TIP_START, MR_TIP_SWEEP_DEG, MR_TIP_ANHEDRAL_DEG)  # Rev3.4 (ADR 0012)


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
