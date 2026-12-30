"""Powerplant ratings and fuel flow.

RFP rating structure [BellVFS2026RFP, DDN 6]: 5-min take-off power
P_TOP = 1.10 P_MCP and 30-s OEI power P_OEI = 1.37 P_MCP, with 4.5 %
installation loss. Without manufacturer lapse data every rating lapses with
the hot-day theta = T / T0 and delta = p / p0 [UUM527E-Systems, p. 9]:

    P = P0 (1 - k_t (theta - 1) - k_t2 (theta - 1)^2) (1 + k_h (delta - 1) + k_h2 (delta - 1)^2),

k_t = 1.07, k_t2 = 5.4, k_h = 1.14, k_h2 = 0.2 (500-4000 hp class); at SL
ISA+15 the factor is 0.930, at 1830 m 0.772. Fuel flow of both engines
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
    CT7_8A6_DRY_MASS_KG,
    CT7_8A6_MCP_KW,
    CT7_8A6_MCP_OUTPUT_RPM,
    ENGINE_COUNT,
    FUEL_FLOW_INTERCEPT_KG_H,
    FUEL_FLOW_SLOPE_KG_KWH,
    INSTALLATION_LOSS,
    LAPSE_K_H,
    LAPSE_K_H2,
    LAPSE_K_T,
    LAPSE_K_T2,
    OEI30_TO_MCP,
    P0_ISA_PA,
    T0_ISA_K,
    TOP_TO_MCP,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.atmosphere import hot_day

__all__ = ["EngineSpec", "Powerplant", "Ratings", "power_lapse", "referred_flow_factor"]


def power_lapse(altitude_m: float) -> float:
    """Rated-power ratio P / P0 of the hot-day atmosphere [UUM527E-Systems, p. 9].

    Quadratic in theta - 1 and delta - 1 (see the module docstring); 1 at SL ISA.
    """
    atm = hot_day(altitude_m)
    dt, dp = atm.temperature_k / T0_ISA_K - 1.0, atm.pressure_pa / P0_ISA_PA - 1.0
    return (1.0 - LAPSE_K_T * dt - LAPSE_K_T2 * dt**2) * (1.0 + LAPSE_K_H * dp + LAPSE_K_H2 * dp**2)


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
    output_rpm : float
        Output shaft speed at MCP, rpm (input speed of the main gearbox).
    """

    name: str = "CT7-8A6"
    dry_mass_kg: float = CT7_8A6_DRY_MASS_KG
    mcp_kw: float = CT7_8A6_MCP_KW
    output_rpm: float = CT7_8A6_MCP_OUTPUT_RPM

    def __post_init__(self) -> None:
        """Validate catalogue values."""
        if not all(value > 0.0 for value in (self.dry_mass_kg, self.mcp_kw, self.output_rpm)):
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
        30-s OEI power of the engines that remain after one failure (one of two, two of three).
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
    flow_intercept_kg_h: float = FUEL_FLOW_INTERCEPT_KG_H
    flow_slope_kg_kwh: float = FUEL_FLOW_SLOPE_KG_KWH
    flow_scale: float = 1.0

    def installed_mcp_one_kw(self, altitude_m: float) -> float:
        """Installed MCP of one engine at altitude, kW: P_MCP (1 - loss) power_lapse(h)."""
        return self.engine.mcp_kw * (1.0 - self.installation_loss) * power_lapse(altitude_m)

    def ratings(self, altitude_m: float) -> Ratings:
        """Installed AEO MCP, AEO TOP (1.10 MCP) and OEI 30 s (1.37 MCP, one engine failed)."""
        one = self.installed_mcp_one_kw(altitude_m)
        return Ratings(
            self.count * one, self.count * one * TOP_TO_MCP, (self.count - 1) * one * OEI30_TO_MCP
        )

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
