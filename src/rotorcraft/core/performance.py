"""Installed-power surrogate grid and characteristic speeds.

Mission sizing evaluates the trimmed level-flight model on a mass x speed
grid and interpolates bilinearly (Rev2 method). Characteristic speeds follow
the lecture definitions [UUM527E-8, pp. 8-9, 13; Leishman2006, Ch. 5]:

* V_BE (best endurance) minimises fuel flow; with m_dot linear in P it is the
  minimum-power speed, which is also the best rate-of-climb speed.
* V_BR (best range) maximises specific range SR = V / m_dot (tangent from
  the origin).
* V_LRC is the speed above V_BR where SR = 0.99 SR_max [BellVFS2026RFP, §3].
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from numpy.typing import NDArray
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import brentq

from rotorcraft.common.constants import (
    GRID_MASS_MAX_KG,
    GRID_MASS_MIN_KG,
    GRID_MASS_STEP_KG,
    GRID_SPEED_MAX_KT,
    GRID_SPEED_MIN_KT,
    GRID_SPEED_STEP_KT,
    KNOT_M_S,
    VBE_SEARCH_KT,
    VBR_SEARCH_MIN_KT,
    VLRC_SPECIFIC_RANGE_RATIO,
)
from rotorcraft.common.exceptions import ConvergenceError, SizingError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.engine import Powerplant

__all__ = ["GRID_MASSES_KG", "GRID_SPEEDS_M_S", "PowerGrid", "SpeedSchedule", "power_grid"]

GRID_MASSES_KG = np.arange(GRID_MASS_MIN_KG, GRID_MASS_MAX_KG + 1.0, GRID_MASS_STEP_KG)
GRID_SPEEDS_M_S = (
    np.arange(GRID_SPEED_MIN_KT, GRID_SPEED_MAX_KT + 0.01, GRID_SPEED_STEP_KT) * KNOT_M_S
)


@dataclass(frozen=True)
class PowerGrid:
    """Installed power P(m, V) at one altitude, kW, on the sizing grid."""

    altitude_m: float
    table_kw: FloatArray
    converged: NDArray[np.bool_]  # False: no rotor trim solution at this node

    def __post_init__(self) -> None:
        """Build the interpolator once."""
        interp = RegularGridInterpolator((GRID_MASSES_KG, GRID_SPEEDS_M_S), self.table_kw)
        object.__setattr__(self, "_interp", interp)
        unsolved = np.where(self.converged, 0.0, 1.0)
        interp = RegularGridInterpolator((GRID_MASSES_KG, GRID_SPEEDS_M_S), unsolved)
        object.__setattr__(self, "_unsolved", interp)

    def power_kw(self, mass_kg: float, speed_m_s: float) -> float:
        """Bilinear installed power at (mass, true airspeed), kW.

        ConvergenceError when the value would use a node without a rotor trim solution.
        """
        if self._unsolved([mass_kg, speed_m_s])[0] > 0.0:  # type: ignore[attr-defined]
            raise ConvergenceError(
                f"no rotor trim near {speed_m_s / KNOT_M_S:.1f} kt, {mass_kg:.0f} kg, "
                f"{self.altitude_m:.0f} m"
            )
        return float(self._interp([mass_kg, speed_m_s])[0])  # type: ignore[attr-defined]

    def speed_curve_kw(self, mass_kg: float) -> FloatArray:
        """Installed power at every grid speed for one mass, kW.

        Nodes without a trim solution are kept: they only shape the speed search, and
        ``power_kw`` refuses the chosen speed if it rests on one.
        """
        pts = np.column_stack([np.full_like(GRID_SPEEDS_M_S, mass_kg), GRID_SPEEDS_M_S])
        return np.asarray(self._interp(pts), dtype=np.float64)  # type: ignore[attr-defined]


@lru_cache(maxsize=16)
def power_grid(aircraft: AircraftModel, altitude_m: float) -> PowerGrid:
    """Evaluate the trimmed level-flight model on the sizing grid (cached)."""
    flights = [
        [level_flight(aircraft, m, altitude_m, v) for v in GRID_SPEEDS_M_S] for m in GRID_MASSES_KG
    ]
    table = np.array([[f.installed_kw for f in row] for row in flights])
    solved = np.array([[f.rotor.converged for f in row] for row in flights])
    return PowerGrid(altitude_m, table, solved)


@dataclass(frozen=True)
class SpeedSchedule:
    """Characteristic speeds from a power grid and a fuel-flow model."""

    grid: PowerGrid
    powerplant: Powerplant

    def _flow(self, mass_kg: float) -> FloatArray:
        """Fuel flow at every grid speed, kg/h."""
        return np.array(
            [
                self.powerplant.fuel_flow_kg_h(p, self.grid.altitude_m)
                for p in self.grid.speed_curve_kw(mass_kg)
            ]
        )

    def optimum(
        self, mass_kg: float, kind: str, headwind_m_s: float = 0.0, cap_m_s: float | None = None
    ) -> float:
        """Grid-resolved V_BE (``kind='END'``) or V_BR (``'BR'``), m/s.

        Rev2 picks the best grid node (2.5 kt) inside the search window,
        minimising m_dot (END) or m_dot / (V - V_head) (BR). BR only considers speeds above
        the headwind; SizingError when there is none.
        """
        flow = self._flow(mass_kg)
        if kind == "END":
            low, high = VBE_SEARCH_KT[0] * KNOT_M_S, VBE_SEARCH_KT[1] * KNOT_M_S
        else:
            low = VBR_SEARCH_MIN_KT * KNOT_M_S
            high = GRID_SPEEDS_M_S[-1] if cap_m_s is None else cap_m_s
        inside = GRID_SPEEDS_M_S[(low <= GRID_SPEEDS_M_S) & (high >= GRID_SPEEDS_M_S)]
        x = np.unique(np.r_[inside, low, high])
        if kind != "END":
            x = x[x > headwind_m_s]
        if x.size == 0:
            raise SizingError(
                f"headwind of {headwind_m_s / KNOT_M_S:.1f} kt leaves no ground speed "
                f"at {high / KNOT_M_S:.1f} kt"
            )
        y = np.interp(x, GRID_SPEEDS_M_S, flow)
        value = y if kind == "END" else y / (x - headwind_m_s)
        return float(x[int(np.argmin(value))])

    def best_range_and_lrc(self, mass_kg: float) -> tuple[float, float | None]:
        """Return (V_BR, V_LRC) in m/s; V_LRC is None if beyond the grid."""
        flow = self._flow(mass_kg)
        vbr = self.optimum(mass_kg, "BR")
        target = np.interp(vbr, GRID_SPEEDS_M_S, flow) / vbr / VLRC_SPECIFIC_RANGE_RATIO
        if flow[-1] / GRID_SPEEDS_M_S[-1] < target:
            return vbr, None
        vlrc = brentq(
            lambda k: np.interp(k, GRID_SPEEDS_M_S, flow) / k - target,
            vbr,
            float(GRID_SPEEDS_M_S[-1]),
        )
        return vbr, float(vlrc)

    def specific_range_m_kg(self, mass_kg: float) -> FloatArray:
        """Specific range SR = V / m_dot at every grid speed, m/kg."""
        return np.asarray(GRID_SPEEDS_M_S * 3600.0 / self._flow(mass_kg), dtype=np.float64)
