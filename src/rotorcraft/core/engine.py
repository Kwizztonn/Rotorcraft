"""Powerplant ratings and fuel flow.

RFP rating structure [BellVFS2026RFP, DDN 6]: 5-min take-off power
P_TOP = 1.10 P_MCP and 30-s OEI power P_OEI = 1.37 P_MCP, with 4.5 %
installation loss. The Rev2 model adds a hot-day factor (0.96) and a linear
MCP lapse to 0.92 at 1830 m (team assumptions). Fuel flow of both engines
is a linear (Willans-line) law in referred quantities,
W_f / (delta sqrt(theta)) = a + b P / (delta sqrt(theta)), hence

    m_dot_F = s (a delta sqrt(theta) + b P_inst)   [kg/h, P in kW],

with delta = p / p0 and theta = T / T0 of the hot-day atmosphere
[UUM527E-Propulsion, slides 11, 37, 63; Johnson2012NDARC, §18-7, Fig. 18-1].
The default a, b follow from the selected engine's MCP fuel flow (RFP §6) and
the NDARC RPTEM shape w = w0C (0.20 + 0.80 q): a = 2 x 0.20 sfc P_MCP and
b = 0.80 sfc / (1 - loss), sfc = 0.452 lb/(shp h) [GE2004T700T6A]. The
power-specific fuel consumption m_dot / P rises at part load.
"""

import math
from dataclasses import dataclass
from typing import NamedTuple

from rotorcraft.common.constants import (
    CRUISE_LAPSE_FACTOR,
    CT7_8A6_DRY_MASS_KG,
    CT7_8A6_MCP_KW,
    ENGINE_COUNT,
    FUEL_FLOW_INTERCEPT_KG_H,
    FUEL_FLOW_SLOPE_KG_KWH,
    HOT_DAY_FACTOR,
    INSTALLATION_LOSS,
    LAPSE_REFERENCE_ALTITUDE_M,
    OEI30_TO_MCP,
    P0_ISA_PA,
    T0_ISA_K,
    TOP_TO_MCP,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.atmosphere import hot_day

__all__ = ["EngineSpec", "Powerplant", "Ratings", "referred_flow_factor"]


def referred_flow_factor(altitude_m: float) -> float:
    """Fuel-flow referral factor delta sqrt(theta) of the hot-day atmosphere.

    delta = p / p0 and theta = T / T0 relative to sea-level ISA
    [Johnson2012NDARC, §18-3].
    """
    atm = hot_day(altitude_m)
    return atm.pressure_pa / P0_ISA_PA * math.sqrt(atm.temperature_k / T0_ISA_K)


@dataclass(frozen=True)
class EngineSpec:
    """Catalogue data of one engine (uninstalled, SL static).

    Attributes
    ----------
    name : str
        Engine designation.
    dry_mass_kg : float
        Dry mass.
    mcp_kw : float
        Maximum continuous power.
    """

    name: str = "CT7-8A6"
    dry_mass_kg: float = CT7_8A6_DRY_MASS_KG
    mcp_kw: float = CT7_8A6_MCP_KW

    def __post_init__(self) -> None:
        """Validate catalogue values."""
        if self.dry_mass_kg <= 0.0 or self.mcp_kw <= 0.0:
            raise ModelInputError(f"invalid engine data: {self}")


class Ratings(NamedTuple):
    """Installed power ratings at one altitude, kW.

    Attributes
    ----------
    mcp_aeo_kw : float
        All-engines MCP.
    top_aeo_kw : float
        All-engines 5-min take-off power.
    oei30_kw : float
        30-s OEI power of one engine.
    """

    mcp_aeo_kw: float
    top_aeo_kw: float
    oei30_kw: float


@dataclass(frozen=True)
class Powerplant:
    """Engines, installation and fuel-flow model."""

    engine: EngineSpec = EngineSpec()
    count: int = ENGINE_COUNT
    installation_loss: float = INSTALLATION_LOSS
    hot_day_factor: float = HOT_DAY_FACTOR
    cruise_lapse: float = CRUISE_LAPSE_FACTOR
    flow_intercept_kg_h: float = FUEL_FLOW_INTERCEPT_KG_H
    flow_slope_kg_kwh: float = FUEL_FLOW_SLOPE_KG_KWH
    flow_scale: float = 1.0

    def installed_mcp_one_kw(self, altitude_m: float) -> float:
        """Installed MCP of one engine at altitude, kW.

        P = P_MCP (1 - loss) k_hot [1 - (1 - k_lapse) h / 1830].
        """
        lapse = 1.0 - (1.0 - self.cruise_lapse) * altitude_m / LAPSE_REFERENCE_ALTITUDE_M
        return self.engine.mcp_kw * (1.0 - self.installation_loss) * self.hot_day_factor * lapse

    def ratings(self, altitude_m: float) -> Ratings:
        """Installed AEO MCP, AEO TOP (1.10 MCP) and OEI 30 s (1.37 MCP)."""
        one = self.installed_mcp_one_kw(altitude_m)
        return Ratings(self.count * one, self.count * one * TOP_TO_MCP, one * OEI30_TO_MCP)

    def fuel_flow_kg_h(self, installed_kw: float, altitude_m: float) -> float:
        """Total fuel flow of all engines for an installed power at altitude, kg/h."""
        idle = self.flow_intercept_kg_h * referred_flow_factor(altitude_m)
        return self.flow_scale * (idle + self.flow_slope_kg_kwh * installed_kw)

    def fuel_flow_one_engine_kg_h(self, engine_kw: float, altitude_m: float) -> float:
        """Fuel flow of one engine (intercept split evenly) at altitude, kg/h."""
        idle = self.flow_intercept_kg_h * referred_flow_factor(altitude_m) / self.count
        return self.flow_scale * (idle + self.flow_slope_kg_kwh * engine_kw)

    def psfc_kg_kwh(self, installed_kw: float, altitude_m: float) -> float:
        """Power-specific fuel consumption m_dot / P, kg/(kW h)."""
        if installed_kw <= 0.0:
            raise ModelInputError("power must be positive for PSFC")
        return self.fuel_flow_kg_h(installed_kw, altitude_m) / installed_kw
