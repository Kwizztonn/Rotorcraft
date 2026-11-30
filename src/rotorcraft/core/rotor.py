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
    MR_TWIST_DEG,
    MR_WAKE_SKEW,
    RADIAL_STATIONS,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray

__all__ = [
    "BladeMesh",
    "PlanformGeometry",
    "RotorDesign",
    "blade_flap_inertia",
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

    def __post_init__(self) -> None:
        """Validate the design point."""
        if self.blades < 2 or self.radius_m <= 0.0 or self.rpm <= 0.0 or self.c_eq_m <= 0.0:
            raise ModelInputError(f"invalid rotor design: {self}")
        if not 0.0 < self.root_cut < self.taper_start < 1.0 or not 0.0 < self.taper <= 1.0:
            raise ModelInputError(f"invalid planform: {self}")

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
    """

    x: FloatArray
    weights: FloatArray
    chord_m: FloatArray
    psi_rad: FloatArray


@lru_cache(maxsize=64)
def blade_mesh(
    design: RotorDesign, radial: int = RADIAL_STATIONS, azimuth: int = AZIMUTH_STATIONS
) -> BladeMesh:
    """Build the radial Gauss mesh and the azimuth grid for a design.

    Parameters
    ----------
    design : RotorDesign
        Rotor parameters.
    radial, azimuth : int
        Number of radial and azimuthal stations.
    """
    nodes, w = leggauss(radial)
    lo = design.root_cut
    x = (nodes + 1.0) * (1.0 - lo) / 2.0 + lo
    weights = w * (1.0 - lo) / 2.0
    shape = 1.0 - (1.0 - design.taper) * np.clip(
        (x - design.taper_start) / (1.0 - design.taper_start), 0.0, 1.0
    )
    chord = shape * (design.c_eq_m / (3.0 * np.dot(weights, shape * x * x)))
    psi = (np.arange(azimuth) + 0.5) * 2.0 * math.pi / azimuth
    return BladeMesh(x, weights, chord, psi)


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


def blade_flap_inertia(blade_mass_kg: float, radius_m: float, inner_station: float) -> float:
    """Flap moment of inertia of one blade about the rotor axis.

    I_b = ∫ m(r) r^2 dr with mass spread uniformly from x_0 R to R gives
    I_b = m R^2 (1 + x_0 + x_0^2) / 3   [BellVFS2026RFP, Table XX item 12].

    Parameters
    ----------
    blade_mass_kg : float
        Mass of one blade.
    radius_m : float
        Rotor radius.
    inner_station : float
        Inner end of the uniform mass distribution, x_0 = r_0 / R.

    Returns
    -------
    float
        Inertia, kg m^2.
    """
    if blade_mass_kg <= 0.0 or not 0.0 <= inner_station < 1.0:
        raise ModelInputError("blade mass must be positive and 0 <= x0 < 1")
    return blade_mass_kg * radius_m**2 * (1.0 + inner_station + inner_station**2) / 3.0
