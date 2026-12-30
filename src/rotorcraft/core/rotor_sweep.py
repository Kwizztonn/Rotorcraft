"""Main-rotor parameter sweep at constant equivalent solidity (SI units).

Blade count N_b, radius R, rotor speed, linear twist and taper are varied at
sigma_e = N_b c_e / (pi R) fixed, so c_e = sigma_e pi R / N_b. Each point is
trimmed in OGE hover at sea level and at 135 / 145 KTAS at 1830 m (ISA+15)
with the BEMT / BET models; screens are the static stall ratio
(C_l / C_l,max <= 1) and the advancing-tip Mach number (<= 0.85, team limit
from the drag-divergence Mach of the polar) [Leishman2006, Fig. 6.5;
Team3EngineReview2026]. The candidate set follows the team's 324-point grid,
extended to R = 8.3-8.4 m for the six-blade -18 deg / 0.68 planform.
"""

import itertools
import math
from dataclasses import dataclass, replace

from rotorcraft.common.constants import CRUISE_ALTITUDE_M, KNOT_M_S
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.atmosphere import hot_day

__all__ = ["SweepPoint", "rotor_sweep", "sweep_grid"]

_BLADES = (5, 6, 7)
_RADII_M = (8.0, 8.1, 8.2)
_RPMS = (238.0, 244.0, 248.0, 254.0)
_TWISTS_DEG = (-10.0, -14.0, -18.0)
_TAPERS = (0.68, 0.82, 1.0)
_LONG_RADII_M = (8.3, 8.4)


@dataclass(frozen=True)
class SweepPoint:
    """One rotor geometry: powers (kW), stall ratios, tip Mach and hover data."""

    blades: int
    radius_m: float
    rpm: float
    twist_deg: float
    taper: float
    hover_kw: float
    hover_fm: float
    hover_collective_deg: float
    tail_thrust_n: float
    cruise135_kw: float
    cruise145_kw: float
    stall135: float
    stall145: float
    mach145: float


def sweep_grid() -> list[tuple[int, float, float, float, float]]:
    """Return the (N_b, R, rpm, twist, taper) combinations of the sweep."""
    grid = list(itertools.product(_BLADES, _RADII_M, _RPMS, _TWISTS_DEG, _TAPERS))
    grid += [(6, r, n, min(_TWISTS_DEG), min(_TAPERS)) for r in _LONG_RADII_M for n in _RPMS]
    return grid


def _point(
    base: AircraftModel, mass_kg: float, combo: tuple[int, float, float, float, float]
) -> SweepPoint:
    blades, radius, rpm, twist, taper = combo
    sigma = base.rotor.equivalent_solidity
    rotor = replace(
        base.rotor,
        blades=blades,
        radius_m=radius,
        rpm=rpm,
        twist_deg=twist,
        taper=taper,
        c_eq_m=sigma * math.pi * radius / blades,
    )
    ac = replace(base, rotor=rotor)
    hover = level_flight(ac, mass_kg, 0.0, 0.0)
    rho = hot_day(0.0).density_kg_m3
    ideal_kw = hover.thrust_n * math.sqrt(hover.thrust_n / (2.0 * rho * rotor.disk_area_m2)) / 1e3
    c135, c145 = (
        level_flight(ac, mass_kg, CRUISE_ALTITUDE_M, kt * KNOT_M_S) for kt in (135.0, 145.0)
    )
    return SweepPoint(
        blades,
        radius,
        rpm,
        twist,
        taper,
        hover.installed_kw,
        ideal_kw / hover.main_shaft_kw,
        hover.rotor.collective_deg,
        hover.tail_thrust_n,
        c135.installed_kw,
        c145.installed_kw,
        c135.rotor.stall_ratio_max,
        c145.rotor.stall_ratio_max,
        c145.rotor.tip_mach,
    )


def rotor_sweep(base: AircraftModel, mass_kg: float) -> list[SweepPoint]:
    """Trim every sweep geometry at one mass (about 1 min).

    Hover figure of merit FM = T v_i / P_MR with v_i = sqrt(T / (2 rho A)).
    """
    return [_point(base, mass_kg, combo) for combo in sweep_grid()]
