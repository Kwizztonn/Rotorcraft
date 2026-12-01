"""Gross-mass closure and Mission 2 passenger/tank sizing.

RFP logic [BellVFS2026RFP, §2.3]: Mission 1 (16 passengers, 193 km) sets the
maximum gross weight; Mission 2 (362 km) starts at the same MGW with full
tanks and reports the largest passenger load. The empty mass depends on MGW
through the landing-gear fraction, so the closure solves

    m_reserve,M1(MGW) = 0,   MGW = m_E(MGW) + m_crew + 16 m_pax + m_F

with Brent's method [Team3Rev2]. A rotor planform other than the one of the
Rev2 mass budget changes the empty mass by the AFDD blade + hub difference
[Johnson2012NDARC, §19-7.1].
"""

import math
from dataclasses import dataclass, field, replace

from scipy.optimize import brentq

from rotorcraft.common.constants import (
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    CT7_8A6_DRY_MASS_KG,
    GEAR_ALLOWANCE_KG,
    GEAR_MASS_FRACTION,
    M1_PAX,
    M1_RADIUS_M,
    M2_RADIUS_M,
    PAX_MASS_KG,
    RESERVE_ALTITUDE_M,
    REV2_TAPER_RATIO,
    SIXTH_BLADE_INCREMENT_KG,
)
from rotorcraft.common.exceptions import ConvergenceError, SizingError
from rotorcraft.core.aircraft import AircraftModel
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.mass import BASE_GROUP_SUM_KG, MassGroup, empty_groups
from rotorcraft.core.mission import Conditions, MissionModel, MissionResult, fly_mission
from rotorcraft.core.performance import power_grid
from rotorcraft.core.rotor import RotorDesign, planform_geometry
from rotorcraft.core.weights import rotor_weights

__all__ = [
    "Design",
    "SizedDesign",
    "closure_history",
    "empty_mass_kg",
    "gear_mass_kg",
    "mass_groups",
    "mission_model",
    "rotor_mass_delta_kg",
    "size_design",
    "with_extra_empty",
]

_MGW_BRACKET_KG = (9600.0, 11500.0)
_MARGIN_TOL_KG = 1e-6


@dataclass(frozen=True)
class Design:
    """Inputs of a sizing run.

    Attributes
    ----------
    aircraft : AircraftModel
        Rotor and tail.
    powerplant : Powerplant
        Engines and fuel model.
    extra_empty_kg : float
        Empty-mass increment for sensitivity (e.g. drive-system update).
    """

    aircraft: AircraftModel = field(default_factory=AircraftModel)
    powerplant: Powerplant = field(default_factory=Powerplant)
    extra_empty_kg: float = 0.0


def gear_mass_kg(mgw_kg: float) -> float:
    """Wheeled landing gear mass, 0.0325 x 1.08 x 1.14 MGW (team fraction)."""
    return GEAR_MASS_FRACTION * mgw_kg


def _afdd_rotor_kg(rotor: RotorDesign) -> float:
    """AFDD blade + hub mass with the mean geometric chord, kg."""
    chord = planform_geometry(rotor).geometric_solidity * math.pi * rotor.radius_m / rotor.blades
    w = rotor_weights(rotor.blades, rotor.radius_m, chord, rotor.tip_speed_m_s)
    return w.blades_kg + w.hub_kg


def rotor_mass_delta_kg(rotor: RotorDesign) -> float:
    """AFDD blade + hub mass change against the Rev2 budget planform, kg."""
    return _afdd_rotor_kg(rotor) - _afdd_rotor_kg(RotorDesign(taper=REV2_TAPER_RATIO))


def empty_mass_kg(design: Design, mgw_kg: float) -> float:
    """Empty mass m_E(MGW) = groups + 6th blade + gear(MGW) + rotor, tail and engine deltas, kg."""
    engine_delta = design.powerplant.count * (
        design.powerplant.engine.dry_mass_kg - CT7_8A6_DRY_MASS_KG
    )
    return (
        BASE_GROUP_SUM_KG
        + SIXTH_BLADE_INCREMENT_KG
        - GEAR_ALLOWANCE_KG
        + gear_mass_kg(mgw_kg)
        + design.aircraft.tail.added_mass_kg
        + rotor_mass_delta_kg(design.aircraft.rotor)
        + engine_delta
        + design.extra_empty_kg
    )


def mass_groups(design: Design, mgw_kg: float) -> list[MassGroup]:
    """Empty-mass groups with the rotor, tail and extra increments at this MGW."""
    rotor = SIXTH_BLADE_INCREMENT_KG + rotor_mass_delta_kg(design.aircraft.rotor)
    return empty_groups(
        gear_mass_kg(mgw_kg), rotor, design.aircraft.tail.added_mass_kg, design.extra_empty_kg
    )


def mission_model(design: Design, mgw_kg: float) -> MissionModel:
    """Build the mission model (empty mass at this MGW and cached power grids)."""
    return MissionModel(
        empty_mass_kg(design, mgw_kg),
        design.powerplant,
        power_grid(design.aircraft, RESERVE_ALTITUDE_M),
        power_grid(design.aircraft, CRUISE_ALTITUDE_M),
    )


def _fly(
    design: Design, mgw: float, radius: float, pax: int, cond: Conditions, tank: float | None
) -> MissionResult:
    model = mission_model(design, mgw)
    free = mgw - model.empty_kg - CREW_COUNT * CREW_MEMBER_MASS_KG - PAX_MASS_KG * pax
    load = free if tank is None else min(tank, free)
    if load < 0.0:
        raise SizingError(f"payload exceeds MGW {mgw:.1f} kg with {pax} passengers")
    return fly_mission(model, radius, pax, load, cond)


@dataclass(frozen=True)
class SizedDesign:
    """Closed design: MGW, empty mass, M1, M2 (fixed 10-pax check) and M2 sized."""

    design: Design
    conditions: Conditions
    mgw_kg: float
    empty_kg: float
    m1: MissionResult
    m2_ten: MissionResult
    m2: MissionResult

    @property
    def usable_fuel_kg(self) -> float:
        """Usable tank capacity = Mission 2 fuel load, kg."""
        return self.m2.fuel_loaded_kg

    def fly(
        self, radius_m: float, pax: int, cond: Conditions, tank_kg: float | None = None
    ) -> MissionResult:
        """Fly another case with this MGW (fixed hardware when ``tank_kg`` is given)."""
        return _fly(self.design, self.mgw_kg, radius_m, pax, cond, tank_kg)


def size_design(design: Design = Design(), cond: Conditions = Conditions()) -> SizedDesign:
    """Close MGW on Mission 1 and size the Mission 2 payload and tank.

    Returns
    -------
    SizedDesign
        MGW from Brent's method on the M1 reserve margin (xtol 1e-7 kg); the M2
        passenger count is the largest with a non-negative margin and the tank
        holds that case's full fuel allowance.
    """
    mgw, info = brentq(
        lambda m: _fly(design, m, M1_RADIUS_M, M1_PAX, cond, None).reserve_margin_kg,
        *_MGW_BRACKET_KG,
        xtol=1e-7,
        full_output=True,
    )
    if not info.converged:
        raise ConvergenceError(f"MGW closure did not converge: {info.flag}")
    m1 = _fly(design, mgw, M1_RADIUS_M, M1_PAX, cond, None)
    ten = _fly(design, mgw, M2_RADIUS_M, 10, cond, None)
    for pax in range(M1_PAX - 1, -1, -1):
        trial = _fly(design, mgw, M2_RADIUS_M, pax, cond, None)
        if trial.reserve_margin_kg >= -_MARGIN_TOL_KG:
            m2 = _fly(design, mgw, M2_RADIUS_M, pax, cond, trial.fuel_loaded_kg)
            return SizedDesign(design, cond, mgw, empty_mass_kg(design, mgw), m1, ten, m2)
    raise SizingError("Mission 2 does not close with any passenger load")


def with_extra_empty(design: Design, extra_kg: float) -> Design:
    """Return a copy of the design with an empty-mass increment."""
    return replace(design, extra_empty_kg=design.extra_empty_kg + extra_kg)


def closure_history(
    design: Design, start_kg: float, steps: int, cond: Conditions = Conditions()
) -> list[tuple[float, float]]:
    """Fixed-point view of the M1 closure, m_(k+1) = m_k - margin(m_k).

    Returns
    -------
    list[tuple[float, float]]
        (MGW, M1 reserve margin) per iteration, kg.
    """
    out, mgw = [], start_kg
    for _ in range(steps):
        margin = _fly(design, mgw, M1_RADIUS_M, M1_PAX, cond, None).reserve_margin_kg
        out.append((mgw, margin))
        mgw -= margin
    return out
