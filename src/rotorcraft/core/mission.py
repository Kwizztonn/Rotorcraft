"""Mission fuel ledger for the RFP missions [BellVFS2026RFP, §2.3].

Segments: AEO TOP 1 min, climb at MCP to 1830 m, cruise at V_LRC,
descent at 120 KTAS and 500 ft/min, landing 1 min TOP, FPSO 15 min at
10 % MCP, then the return leg and the reserve (50 km at V_BR plus 30 min at
V_BE, both at 915 m). Each segment burns

    Delta m_F = m_dot_F(P) Delta t,

with power evaluated at the segment mid-mass (fixed-point, 5 passes).
Climb rate from excess power, V_c = (P_MCP - P_level) eta / (k m g); descent
recovers k m g V_d / eta (k = 1.12 includes the anti-torque share).
"""

import math
from dataclasses import dataclass, field

from rotorcraft.common.constants import (
    ALTERNATE_DISTANCE_M,
    CLIMB_POWER_FACTOR,
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CRUISE_ALTITUDE_M,
    DESCENT_RATE_M_S,
    DESCENT_TAS_M_S,
    DRIVELINE_EFFICIENCY,
    FINAL_RESERVE_S,
    FPSO_IDLE_MCP_FRACTION,
    FPSO_IDLE_S,
    G_M_S2,
    HOUR_S,
    KNOT_M_S,
    PAX_MASS_KG,
    RESERVE_ALTITUDE_M,
    SEGMENT_ITERATIONS,
    TOP_SEGMENT_S,
    VBR_RESERVE_CAP_KT,
)
from rotorcraft.common.exceptions import SizingError
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.performance import GRID_SPEEDS_M_S, PowerGrid, SpeedSchedule

__all__ = ["Conditions", "MissionModel", "MissionResult", "Segment", "fly_mission"]

CREW_MASS_KG = CREW_COUNT * CREW_MEMBER_MASS_KG
_TRIP_SEGMENTS = 11


@dataclass(frozen=True)
class Conditions:
    """Mission environment and margins (SI).

    Attributes
    ----------
    crosswind_m_s, along_wind_m_s : float
        Cruise wind; along-wind is a headwind outbound, tailwind inbound.
    alternate_headwind_m_s : float
        Headwind on the alternate leg.
    flow_scale, idle_flow_scale : float
        Fuel-flow multipliers (all segments / FPSO idle only).
    cruise_cap_m_s : float | None
        Cruise speed cap; None (default) flies V_LRC as the RFP requires.
    contingency : float
        Extra fuel as a fraction of trip fuel.
    preflight_kg : float
        Fuel burnt before the take-off segment.
    descent_relief_factor : float
        k in the descent power relief k m g V_d / eta (sensitivity; climb uses 1.12).
    """

    crosswind_m_s: float = 0.0
    along_wind_m_s: float = 0.0
    alternate_headwind_m_s: float = 0.0
    flow_scale: float = 1.0
    idle_flow_scale: float = 1.0
    cruise_cap_m_s: float | None = None
    contingency: float = 0.0
    preflight_kg: float = 0.0
    descent_relief_factor: float = CLIMB_POWER_FACTOR


@dataclass(frozen=True)
class MissionModel:
    """Aircraft data needed to fly a mission."""

    empty_kg: float
    powerplant: Powerplant
    grid_climb: PowerGrid  # 915 m, mean of the climb and descent
    grid_cruise: PowerGrid  # 1830 m

    def grid(self, altitude_m: float) -> PowerGrid:
        """Power grid for a segment altitude."""
        return self.grid_cruise if altitude_m == CRUISE_ALTITUDE_M else self.grid_climb

    def speeds(self, altitude_m: float) -> SpeedSchedule:
        """Characteristic-speed solver at a segment altitude."""
        return SpeedSchedule(self.grid(altitude_m), self.powerplant)


@dataclass(frozen=True)
class Segment:
    """One ledger row (SI; time in s, power in kW, flow in kg/h)."""

    name: str
    kind: str
    altitude_m: float
    mass_start_kg: float
    mass_end_kg: float
    time_s: float
    tas_m_s: float
    ground_speed_m_s: float
    distance_m: float
    power_kw: float
    fuel_flow_kg_h: float
    fuel_kg: float


@dataclass(frozen=True)
class MissionResult:
    """Mission closure summary (masses in kg, time in s)."""

    pax: int
    fuel_loaded_kg: float
    takeoff_mass_kg: float
    approach_mass_kg: float
    deck_mass_kg: float
    trip_fuel_kg: float
    alternate_fuel_kg: float
    final_reserve_fuel_kg: float
    reserve_margin_kg: float
    trip_time_s: float
    segments: tuple[Segment, ...] = field(default_factory=tuple)


@dataclass
class _Ledger:
    model: MissionModel
    cond: Conditions
    rows: list[Segment]
    start_mass: float

    def _cruise_speed(self, mass: float) -> float:
        vlrc = self.model.speeds(CRUISE_ALTITUDE_M).best_range_and_lrc(mass)[1]
        if vlrc is None:
            top = float(GRID_SPEEDS_M_S[-1])
            raise SizingError(f"V_LRC above the {top:.1f} m/s power grid at {mass:.0f} kg")
        return vlrc if self.cond.cruise_cap_m_s is None else min(self.cond.cruise_cap_m_s, vlrc)

    def _state(
        self, kind: str, h: float, mass: float, dist: float, align: float
    ) -> tuple[float, ...]:
        """Return (power kW, time s, TAS, ground speed, distance) for a segment."""
        handler = {
            "TOP": self._top,
            "IDLE": self._idle,
            "CL": self._climb,
            "DESC": self._descent,
            "LRC": self._cruise,
            "BR": self._alternate,
            "END": self._hold,
        }[kind]
        return handler(h, mass, dist, align)

    def _top(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        return self.model.powerplant.ratings(0.0).top_aeo_kw, TOP_SEGMENT_S, 0.0, 0.0, 0.0

    def _idle(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        mcp = self.model.powerplant.ratings(0.0).mcp_aeo_kw
        return FPSO_IDLE_MCP_FRACTION * mcp, FPSO_IDLE_S, 0.0, 0.0, 0.0

    def _climb(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        power = self.model.powerplant.ratings(h).mcp_aeo_kw
        tas = self.model.speeds(h).optimum(mass, "END")
        excess = power - self.model.grid(h).power_kw(mass, tas)
        roc = excess * DRIVELINE_EFFICIENCY * 1000.0 / (mass * G_M_S2 * CLIMB_POWER_FACTOR)
        if roc <= 0.0:
            raise SizingError(f"no positive climb rate at MCP for {mass:.1f} kg")
        time = CRUISE_ALTITUDE_M / roc
        return power, time, tas, tas, tas * time

    def _descent(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        time = CRUISE_ALTITUDE_M / DESCENT_RATE_M_S
        k = self.cond.descent_relief_factor
        relief = mass * G_M_S2 * DESCENT_RATE_M_S * k / (DRIVELINE_EFFICIENCY * 1000.0)
        power = self.model.grid(h).power_kw(mass, DESCENT_TAS_M_S) - relief
        return power, time, DESCENT_TAS_M_S, DESCENT_TAS_M_S, DESCENT_TAS_M_S * time

    def _cruise(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        tas = self._cruise_speed(mass)
        along_sq = tas * tas - self.cond.crosswind_m_s**2
        gs = math.sqrt(max(along_sq, 0.0)) + align * self.cond.along_wind_m_s
        if along_sq <= 0.0 or gs <= 0.0:
            raise SizingError(f"no ground speed along the track at {tas:.1f} m/s in {self.cond}")
        return self.model.grid(h).power_kw(mass, tas), dist / gs, tas, gs, dist

    def _alternate(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        head = self.cond.alternate_headwind_m_s
        tas = self.model.speeds(h).optimum(mass, "BR", head, VBR_RESERVE_CAP_KT * KNOT_M_S)
        return self.model.grid(h).power_kw(mass, tas), dist / (tas - head), tas, tas - head, dist

    def _hold(self, h: float, mass: float, dist: float, align: float) -> tuple[float, ...]:
        tas = self.model.speeds(h).optimum(mass, "END")
        return self.model.grid(h).power_kw(mass, tas), FINAL_RESERVE_S, tas, tas, 0.0

    def add(self, name: str, kind: str, h: float, dist: float = 0.0, align: float = 0.0) -> float:
        """Append a segment converged on its mid-mass; return its distance, m."""
        start = self.rows[-1].mass_end_kg if self.rows else self.start_mass
        mid, burn = start, 0.0
        for _ in range(SEGMENT_ITERATIONS):
            power, time, tas, gs, dist_out = self._state(kind, h, mid, dist, align)
            scale = self.cond.idle_flow_scale if kind == "IDLE" else 1.0
            flow = self.cond.flow_scale * self.model.powerplant.fuel_flow_kg_h(power, h) * scale
            burn = flow * time / HOUR_S
            mid = start - burn / 2.0
        self.rows.append(
            Segment(name, kind, h, start, start - burn, time, tas, gs, dist_out, power, flow, burn)
        )
        return dist_out


def _route(
    model: MissionModel, start_mass: float, radius_m: float, cond: Conditions
) -> list[Segment]:
    """Fly the RFP segment sequence and the reserve; return the ledger."""
    book = _Ledger(model, cond, [], start_mass)
    descent_m = DESCENT_TAS_M_S * CRUISE_ALTITUDE_M / DESCENT_RATE_M_S
    for leg, align in (("outbound", -1.0), ("return", 1.0)):
        book.add("Airport take-off" if leg == "outbound" else "FPSO take-off", "TOP", 0.0)
        climb = book.add(f"Climb {leg}", "CL", RESERVE_ALTITUDE_M)
        cruise = radius_m - climb - descent_m
        if cruise < 0.0:
            raise SizingError(
                f"radius {radius_m / 1000.0:.1f} km is shorter than the climb and the descent, "
                f"{(climb + descent_m) / 1000.0:.1f} km"
            )
        book.add(f"Cruise {leg}", "LRC", CRUISE_ALTITUDE_M, cruise, align)
        book.add(f"Descent {leg}", "DESC", RESERVE_ALTITUDE_M)
        book.add("FPSO landing" if leg == "outbound" else "Airport landing", "TOP", 0.0)
        if leg == "outbound":
            book.add("FPSO passenger exchange", "IDLE", 0.0)
    book.add("Alternate 50 km", "BR", RESERVE_ALTITUDE_M, ALTERNATE_DISTANCE_M)
    book.add("Final reserve 30 min", "END", RESERVE_ALTITUDE_M)
    return book.rows


def fly_mission(
    model: MissionModel, radius_m: float, pax: int, fuel_kg: float, cond: Conditions = Conditions()
) -> MissionResult:
    """Fly a mission with a given passenger and fuel load.

    Parameters
    ----------
    model : MissionModel
        Empty mass, engines and power grids.
    radius_m : float
        Mission radius (one way).
    pax : int
        Passengers (with baggage, 115.6 kg each).
    fuel_kg : float
        Fuel loaded at the airport.
    cond : Conditions
        Winds and margins.

    Returns
    -------
    MissionResult
        Reserve margin = fuel left after the trip - alternate - final reserve.

    Raises
    ------
    SizingError
        The radius is shorter than climb plus descent, or the wind leaves no ground speed.
    """
    fixed = model.empty_kg + CREW_MASS_KG + pax * PAX_MASS_KG
    takeoff = fuel_kg - cond.preflight_kg
    rows = _route(model, fixed + takeoff, radius_m, cond)
    trip = sum(r.fuel_kg for r in rows[:_TRIP_SEGMENTS])
    alternate, final = rows[_TRIP_SEGMENTS].fuel_kg, rows[_TRIP_SEGMENTS + 1].fuel_kg
    margin = takeoff - trip - alternate - final - cond.contingency * trip
    return MissionResult(
        pax=pax,
        fuel_loaded_kg=fuel_kg,
        takeoff_mass_kg=fixed + takeoff,
        approach_mass_kg=rows[3].mass_end_kg,
        deck_mass_kg=rows[4].mass_end_kg,
        trip_fuel_kg=trip,
        alternate_fuel_kg=alternate,
        final_reserve_fuel_kg=final,
        reserve_margin_kg=margin,
        trip_time_s=sum(r.time_s for r in rows[:_TRIP_SEGMENTS]),
        segments=tuple(rows),
    )
