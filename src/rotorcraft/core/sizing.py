"""Gross-mass closure and Mission 2 passenger/tank sizing.

RFP logic [BellVFS2026RFP, §2.3]: Mission 1 (16 passengers, 193 km) sets the
maximum gross weight; Mission 2 (362 km) starts at the same MGW with full
tanks and reports the largest passenger load. The empty mass depends on MGW
(AFDD body, gear and control equations), so the closure solves

    m_reserve,M1(MGW) = 0,   MGW = m_E(MGW) + m_crew + 16 m_pax + m_F

with Brent's method [Team3Rev2]. Two empty-mass budgets: ``"afdd"`` (default,
ADR 0004) sums the AFDD group equations [Johnson2012NDARC, §19] with the team
fixed groups; ``"team"`` is the Rev3 team budget, in which a planform other
than the Rev2 one changes the empty mass by the AFDD blade + hub difference.
"""

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.optimize import brentq

from rotorcraft.common.constants import (
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    CT7_8A6_DRY_MASS_KG,
    CT7_8A6_MCP_OUTPUT_RPM,
    ENGINE_COUNT,
    GEAR_MASS_FRACTION,
    M1_PAX,
    M1_RADIUS_M,
    M2_RADIUS_M,
    PAX_MASS_KG,
    RESERVE_ALTITUDE_M,
    REV2_TAPER_RATIO,
    SIXTH_BLADE_INCREMENT_KG,
    TAIL_ARM_M,
    TAIL_RPM,
    TOP_TO_MCP,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.core.aircraft import AircraftModel
from rotorcraft.core.airframe_weights import AirframeInputs, afdd_mass_groups
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.layout import mast_extension_kg
from rotorcraft.core.mass import MassGroup, empty_groups
from rotorcraft.core.mission import Conditions, MissionModel, MissionResult, fly_mission
from rotorcraft.core.performance import GRID_MASSES_KG, power_grid
from rotorcraft.core.rotor import RotorDesign, planform_geometry
from rotorcraft.core.weights import rotor_weights

__all__ = [
    "Design",
    "SizedDesign",
    "airframe_inputs",
    "blade_mass_kg",
    "closure_history",
    "empty_mass_kg",
    "gear_mass_kg",
    "mass_groups",
    "mission_model",
    "rotor_mass_delta_kg",
    "size_design",
    "with_extra_empty",
]

_MGW_UPPER_KG = 11800.0
_BRACKET_STEP_KG = 100.0  # upper bracket: step down while the rotor has no trim solution
_BRACKET_FUEL_KG = 100.0  # lower bracket: empty + payload + a little fuel (margin < 0 there)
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
        Empty-mass increment for sensitivity (e.g. an equipment kit).
    mass_budget : str
        ``"afdd"`` (AFDD group equations) or ``"team"`` (Rev3 team budget).
    """

    aircraft: AircraftModel = field(default_factory=AircraftModel)
    powerplant: Powerplant = field(default_factory=Powerplant)
    extra_empty_kg: float = 0.0
    mass_budget: str = "afdd"

    def __post_init__(self) -> None:
        """Validate the mass-budget name."""
        if self.mass_budget not in ("afdd", "team"):
            raise ModelInputError(f"unknown mass budget {self.mass_budget!r}")


def gear_mass_kg(mgw_kg: float) -> float:
    """Wheeled landing gear mass, 0.0325 x 1.08 x 1.14 MGW (team fraction)."""
    return GEAR_MASS_FRACTION * mgw_kg


def blade_mass_kg(rotor: RotorDesign) -> float:
    """AFDD mass of one blade (mean geometric chord), kg."""
    w = rotor_weights(rotor.blades, rotor.radius_m, _mean_chord_m(rotor), rotor.tip_speed_m_s)
    return w.blades_kg / rotor.blades


def _afdd_rotor_kg(rotor: RotorDesign) -> float:
    """AFDD blade + hub mass with the mean geometric chord, kg."""
    w = rotor_weights(rotor.blades, rotor.radius_m, _mean_chord_m(rotor), rotor.tip_speed_m_s)
    return w.blades_kg + w.hub_kg


def rotor_mass_delta_kg(rotor: RotorDesign) -> float:
    """AFDD blade + hub mass change against the Rev2 budget planform, kg."""
    return _afdd_rotor_kg(rotor) - _afdd_rotor_kg(RotorDesign(taper=REV2_TAPER_RATIO))


def _mean_chord_m(rotor: RotorDesign) -> float:
    """Mean chord from root cutout to tip (AFDD weight input), m [Johnson2012NDARC, §11-2]."""
    area_solidity = planform_geometry(rotor).geometric_solidity  # N x blade area / disc area
    return area_solidity * math.pi * rotor.radius_m / (rotor.blades * (1.0 - rotor.root_cut))


def airframe_inputs(design: Design, mgw_kg: float) -> AirframeInputs:
    """AFDD inputs of a design at this MGW (take-off fuel flow at SLS, delta sqrt(theta) = 1)."""
    r, pp = design.aircraft.rotor, design.powerplant
    takeoff = pp.count * TOP_TO_MCP * pp.engine.mcp_kw * (1.0 - pp.installation_loss)
    return AirframeInputs(
        mgw_kg,
        r.blades,
        r.radius_m,
        _mean_chord_m(r),
        r.tip_speed_m_s,
        r.rpm,
        TAIL_RPM,
        CT7_8A6_MCP_OUTPUT_RPM,
        design.aircraft.tail.radius_m,
        TAIL_ARM_M,
        pp.ratings(0.0).mcp_aeo_kw,
        pp.engine.dry_mass_kg,
        pp.count,
        pp.flow_intercept_kg_h + pp.flow_slope_kg_kwh * takeoff,
        design.aircraft.mast_extension_m,
    )


def empty_mass_kg(design: Design, mgw_kg: float) -> float:
    """Empty mass m_E(MGW), kg: the sum of the mass groups of the selected budget."""
    return sum(g.mass_kg for g in mass_groups(design, mgw_kg))


def mass_groups(design: Design, mgw_kg: float) -> list[MassGroup]:
    """Empty-mass groups at this MGW; the increment goes to the allowance (AFDD) or drive (team)."""
    if design.mass_budget == "afdd":
        groups = afdd_mass_groups(airframe_inputs(design, mgw_kg))
        last = groups[-1]
        return [*groups[:-1], last._replace(mass_kg=last.mass_kg + design.extra_empty_kg)]
    rotor = SIXTH_BLADE_INCREMENT_KG + rotor_mass_delta_kg(design.aircraft.rotor)
    drive = mast_extension_kg(design.aircraft.mast_extension_m) + design.extra_empty_kg
    # shortcut: only the dry engine mass follows the engine count; the 205 kg installation of the
    # team estimate stays at two engines. Use the AFDD budget for a three-engine design.
    pp = design.powerplant
    engine = pp.count * pp.engine.dry_mass_kg - ENGINE_COUNT * CT7_8A6_DRY_MASS_KG
    tail = design.aircraft.tail.added_mass_kg
    return empty_groups(gear_mass_kg(mgw_kg), rotor, tail, drive, engine)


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


def _search_top(design: Design, cond: Conditions) -> tuple[float, float]:
    """Heaviest search mass whose Mission 1 has a rotor trim solution, and its margin, kg."""
    for mass in np.arange(_MGW_UPPER_KG, GRID_MASSES_KG[0], -_BRACKET_STEP_KG):
        try:
            return float(mass), _fly(
                design, mass, M1_RADIUS_M, M1_PAX, cond, None
            ).reserve_margin_kg
        except ConvergenceError:
            continue
    raise SizingError("no search mass has a rotor trim solution on Mission 1")


def size_design(design: Design = Design(), cond: Conditions = Conditions()) -> SizedDesign:
    """Close MGW on Mission 1 and size the Mission 2 payload and tank.

    Returns
    -------
    SizedDesign
        MGW from Brent's method on the M1 reserve margin (xtol 1e-7 kg); the M2
        passenger count is the largest with a non-negative margin and the tank
        holds that case's full fuel allowance.

    Raises
    ------
    SizingError
        No MGW inside the model range carries both the design and the Mission 1 fuel.
    """
    payload = CREW_COUNT * CREW_MEMBER_MASS_KG + M1_PAX * PAX_MASS_KG
    lower = empty_mass_kg(design, _MGW_UPPER_KG) + payload + _BRACKET_FUEL_KG
    upper, top = _search_top(design, cond)
    if lower >= upper or top < 0.0:
        raise SizingError(f"Mission 1 does not close below {upper:.0f} kg: {top:.0f} kg")
    mgw, info = brentq(
        lambda m: _fly(design, m, M1_RADIUS_M, M1_PAX, cond, None).reserve_margin_kg,
        lower,
        upper,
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
