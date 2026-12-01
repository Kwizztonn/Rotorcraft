"""Main rotor design parameters, blade mesh and planform geometry.

Planform: constant chord inboard of ``taper_start``, then linear taper to
``taper`` x root chord at the tip. The chord is scaled so that the
thrust-weighted chord equals the design equivalent chord,

    c_e = 3 ∫_0^1 c(x) x^2 dx    [BellVFS2026RFP, Table XX, item 15],

evaluated over the aerodynamic span (x >= root cut-out). Equivalent solidity
sigma_e = N_b c_e / (pi R) [Leishman2006, Ch. 3].
"""

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np
from numpy.polynomial.legendre import leggauss

from rotorcraft.common.constants import (
    AZIMUTH_STATIONS,
    MR_BLADES,
    MR_CD0,
    MR_CD2,
    MR_EQUIVALENT_CHORD_M,
    MR_FORWARD_INDUCED_FACTOR,
    MR_HOVER_INDUCED_FACTOR,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_RPM,
    MR_TAPER_RATIO,
    MR_TAPER_START,
    MR_TIP_MASS_KG,
    MR_TWIST_DEG,
    MR_WAKE_SKEW,
    POLAR_DRAG_DIVERGENCE_MACH,
    POLAR_MIDSPAN_CLMAX_BONUS,
    RADIAL_STATIONS,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.airfoil import Sections
from rotorcraft.core.blade_design import UH60A_LAYOUT, AirfoilLayout, TipShape, layout_arrays

_SC1095_ONLY = AirfoilLayout(((0.0, 1.0, "SC1095"),))

__all__ = [
    "BladeMesh",
    "PlanformGeometry",
    "RotorDesign",
    "blade_mesh",
    "planform_geometry",
]


@dataclass(frozen=True)
class RotorDesign:
    """Main rotor parameters (SI; angles in degrees as named).

    Attributes
    ----------
    blades : int
        Number of blades N_b.
    radius_m : float
        Rotor radius R.
    rpm : float
        Rotor speed.
    twist_deg : float
        Linear twist theta_tw per unit r/R (negative = washout).
    c_eq_m : float
        Thrust-weighted (equivalent) chord.
    root_cut : float
        Aerodynamic root cut-out, r/R.
    taper : float
        Tip chord over root chord.
    taper_start : float
        r/R where the linear taper starts.
    cd0, cd2 : float
        Section profile-drag constants.
    lift_factor : float
        C_l,max multiplier (sensitivity).
    skew : float
        Linear inflow skew factor in forward flight.
    hover_induced_factor : float
        Induced-power correction on the BEMT integral.
    forward_induced_factor : float
        Induced-power factor kappa in forward flight.
    tip_mass_kg : float
        Concentrated tip mass per blade (inertia, empty mass).
    airfoils : AirfoilLayout or None
        Airfoil segments along r/R; default the UH-60A SC1095 / SC1094 R8 layout
        with Bousman data (ADR 0005). None selects the Rev2/Rev3 surrogate
        (SC1095 with a smooth SC1094 R8 mid-span C_l,max bonus, M_dd 0.85).
    tip : TipShape or None
        Swept / drooped tip; None is a straight tip.
    radial_stations, azimuth_stations : int
        Mesh resolution (convergence studies).
    """

    blades: int = MR_BLADES
    radius_m: float = MR_RADIUS_M
    rpm: float = MR_RPM
    twist_deg: float = MR_TWIST_DEG
    c_eq_m: float = MR_EQUIVALENT_CHORD_M
    root_cut: float = MR_ROOT_CUT
    taper: float = MR_TAPER_RATIO
    taper_start: float = MR_TAPER_START
    cd0: float = MR_CD0
    cd2: float = MR_CD2
    lift_factor: float = 1.0
    skew: float = MR_WAKE_SKEW
    hover_induced_factor: float = MR_HOVER_INDUCED_FACTOR
    forward_induced_factor: float = MR_FORWARD_INDUCED_FACTOR
    tip_mass_kg: float = MR_TIP_MASS_KG
    airfoils: AirfoilLayout | None = UH60A_LAYOUT
    tip: TipShape | None = None
    radial_stations: int = RADIAL_STATIONS
    azimuth_stations: int = AZIMUTH_STATIONS

    def __post_init__(self) -> None:
        """Validate the design point."""
        if self.blades < 2 or self.radius_m <= 0.0 or self.rpm <= 0.0 or self.c_eq_m <= 0.0:
            raise ModelInputError(f"invalid rotor design: {self}")
        if not 0.0 < self.root_cut < self.taper_start < 1.0 or not 0.0 < self.taper <= 1.0:
            raise ModelInputError(f"invalid planform: {self}")
        if self.tip_mass_kg < 0.0:
            raise ModelInputError(f"tip mass must be non-negative: {self.tip_mass_kg}")

    @property
    def omega_rad_s(self) -> float:
        """Rotor angular speed Omega, rad/s."""
        return self.rpm * 2.0 * math.pi / 60.0

    @property
    def tip_speed_m_s(self) -> float:
        """Tip speed Omega R, m/s."""
        return self.omega_rad_s * self.radius_m

    @property
    def disk_area_m2(self) -> float:
        """Disk area A = pi R^2, m^2."""
        return math.pi * self.radius_m**2

    @property
    def equivalent_solidity(self) -> float:
        """Equivalent solidity sigma_e = N_b c_e / (pi R)."""
        return self.blades * self.c_eq_m / (math.pi * self.radius_m)


class BladeMesh(NamedTuple):
    """Quadrature mesh of the aerodynamic span.

    Attributes
    ----------
    x : FloatArray
        Gauss-Legendre stations r/R on [root_cut, 1].
    weights : FloatArray
        Quadrature weights for d(r/R).
    chord_m : FloatArray
        Chord at each station.
    psi_rad : FloatArray
        Azimuth stations (cell centres), psi = 0 over the tail.
    sections : Sections
        Airfoil and tip properties at each station.
    """

    x: FloatArray
    weights: FloatArray
    chord_m: FloatArray
    psi_rad: FloatArray
    sections: Sections


def _surrogate_offset(x: FloatArray) -> FloatArray:
    """Rev2 surrogate: SC1094 R8 bonus ramped in over 0.28-0.50R, 45 % faded out at the tip."""
    mid = np.clip((x - 0.28) / 0.22, 0.0, 1.0) * (1.0 - 0.45 * np.clip((x - 0.88) / 0.12, 0.0, 1.0))
    return np.asarray(POLAR_MIDSPAN_CLMAX_BONUS * mid, dtype=np.float64)


@lru_cache(maxsize=64)
def blade_mesh(design: RotorDesign) -> BladeMesh:
    """Build the radial Gauss mesh, the azimuth grid and the section properties of a design."""
    nodes, w = leggauss(design.radial_stations)
    lo = design.root_cut
    x = (nodes + 1.0) * (1.0 - lo) / 2.0 + lo
    weights = w * (1.0 - lo) / 2.0
    shape = 1.0 - (1.0 - design.taper) * np.clip(
        (x - design.taper_start) / (1.0 - design.taper_start), 0.0, 1.0
    )
    chord = shape * (design.c_eq_m / (3.0 * np.dot(weights, shape * x * x)))
    psi = (np.arange(design.azimuth_stations) + 0.5) * 2.0 * math.pi / design.azimuth_stations
    if design.airfoils is None:
        factor = np.ones_like(x)
        if design.tip is not None:
            factor = layout_arrays(x, _SC1095_ONLY, design.tip)[2]
        mdd = np.full_like(x, POLAR_DRAG_DIVERGENCE_MACH)
        sections = Sections(_surrogate_offset(x), mdd, factor)
    else:
        sections = Sections(*layout_arrays(x, design.airfoils, design.tip))
    return BladeMesh(x, weights, chord, psi, sections)


class PlanformGeometry(NamedTuple):
    """Planform summary.

    Attributes
    ----------
    geometric_solidity : float
        sigma = N_b ∫c dr / (pi R) over the aerodynamic span.
    equivalent_solidity : float
        sigma_e = N_b c_e / (pi R).
    root_chord_m, tip_chord_m : float
        Chord at the innermost and outermost quadrature station.
    thrust_weighted_chord_m : float
        c_e = 3 ∫ c x^2 dx recomputed from the mesh (check value).
    """

    geometric_solidity: float
    equivalent_solidity: float
    root_chord_m: float
    tip_chord_m: float
    thrust_weighted_chord_m: float


def planform_geometry(design: RotorDesign) -> PlanformGeometry:
    """Return solidities and chords of the meshed planform."""
    mesh = blade_mesh(design)
    return PlanformGeometry(
        float(design.blades * np.dot(mesh.weights, mesh.chord_m) / (math.pi * design.radius_m)),
        design.equivalent_solidity,
        float(mesh.chord_m[0]),
        float(mesh.chord_m[-1]),
        float(3.0 * np.dot(mesh.weights, mesh.chord_m * mesh.x**2)),
    )
