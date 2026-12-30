"""Alternative engines for the frozen Rev3.9 rotor: the design re-sized with each one (SI).

Screening level, not a new design: rotor, drag, cabin and drive-train mass law stay, and
the maximum gross weight closes again on Mission 1 with the engine's own dry mass, power
and fuel law [BellVFS2026RFP, §6 and DDN 6: the mass, MCP and MCP fuel flow of a known
engine may be used, the short ratings are 110 % and 137 % of MCP].

Certified engines without a published MCP fuel flow keep the CT7-family value, so their
result shows the effect of mass and idle flow only. Values marked UNVERIFIED in ``basis``
are class numbers from the manufacturer's announcements, not certificate data.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from rotorcraft.common.constants import (
    CT7_8A6_DRY_MASS_KG,
    CT7_8A6_MCP_KW,
    CT7_8A6_MCP_OUTPUT_RPM,
    CT7_FAMILY_MCP_SFC_KG_KWH,
    ENGINE_COUNT,
    INSTALLATION_LOSS,
    NDARC_WILLANS_INTERCEPT,
)
from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.common.units import KG_PER_LB, W_PER_HP, sfc_lb_hp_h_to_kg_kw_h
from rotorcraft.core.aircraft import level_flight
from rotorcraft.core.engine import EngineSpec, Powerplant
from rotorcraft.core.selection import K_LOSS
from rotorcraft.core.sizing import Design, SizedDesign, size_design

__all__ = ["OPTIONS", "EngineOption", "engine_options_review", "option_powerplant"]


@dataclass(frozen=True)
class EngineOption:
    """One engine installation: uninstalled sea-level data per engine, kg, kW, kg/(kW h)."""

    name: str
    dry_mass_kg: float
    mcp_kw: float
    sfc_kg_kwh: float
    basis: str
    count: int = ENGINE_COUNT
    oei30_kw: float | None = None  # published 30 s rating; None where there is none
    output_rpm: float = CT7_8A6_MCP_OUTPUT_RPM  # gearbox input speed; same as the CT7 if unknown

    def __post_init__(self) -> None:
        """One engine must remain after a failure, and it must burn fuel."""
        if self.count < 2 or self.sfc_kg_kwh <= 0.0:
            raise ModelInputError(f"need two or more engines and SFC > 0: {self}")


def _shp(power_hp: float) -> float:
    return power_hp * W_PER_HP / 1000.0


_CT7 = CT7_FAMILY_MCP_SFC_KG_KWH
_MCP_TO_TAKEOFF = CT7_8A6_MCP_KW / 2009.0  # CT7-8A6 MCP over take-off power [EASA2023CT7]
_MCP_T901_KW = _shp(3000.0) * _MCP_TO_TAKEOFF
_SFC_T64 = sfc_lb_hp_h_to_kg_kw_h(0.471)
OPTIONS = (
    EngineOption("CT7-8A6", CT7_8A6_DRY_MASS_KG, CT7_8A6_MCP_KW, _CT7, "EASA E.010", 2, 2122.0),
    EngineOption("CT7-8F5", 239.5, 1604.0, _CT7, "EASA E.010", 2, 2031.0),
    EngineOption("RTM322-01/9A", 232.15, 1566.0, _CT7, "EASA E.009", 2, 2204.0),
    EngineOption("CT7-2E1", 222.7, 1395.0, _CT7, "EASA E.010", 2, 1651.0),
    EngineOption("PT6C-67E", 217.0, 900.0, _CT7, "EASA E.022", 3, 1485.0),
    EngineOption("CTS800-4N", 185.1, 955.0, _CT7, "EASA E.232", 3, 1208.0),
    EngineOption(
        "T901, SFC 0.40 lb/(hp h)",
        207.0,
        _MCP_T901_KW,
        sfc_lb_hp_h_to_kg_kw_h(0.40),
        "GE class data, UNVERIFIED",
    ),
    EngineOption(  # GE objective: 25 % below the T700 [GET901]
        "T901, SFC goal -25 %", 207.0, _MCP_T901_KW, 0.75 * _CT7, "GE class data, UNVERIFIED"
    ),
    EngineOption("T64-GE-416A", 720.0 * KG_PER_LB, _shp(3700.0), _SFC_T64, "GE T64 data sheet"),
    EngineOption(
        "T408",
        501.0,
        _shp(7500.0) * _MCP_TO_TAKEOFF,
        0.82 * _SFC_T64,  # 18 % below the T64 [GET408]
        "GE class data, UNVERIFIED",
    ),
)


def option_powerplant(option: EngineOption) -> Powerplant:
    """NDARC fuel law and ratings of one option [Johnson2012NDARC, §18-7].

    Idle flow N f0 sfc P_MCP and slope (1 - f0) sfc / (1 - loss), as for the CT7-8A6.
    """
    f0, sfc = NDARC_WILLANS_INTERCEPT, option.sfc_kg_kwh
    return Powerplant(
        EngineSpec(option.name, option.dry_mass_kg, option.mcp_kw, option.output_rpm),
        option.count,
        flow_intercept_kg_h=option.count * f0 * sfc * option.mcp_kw,
        flow_slope_kg_kwh=(1.0 - f0) * sfc / (1.0 - INSTALLATION_LOSS),
    )


def _closed_row(option: EngineOption, sized: SizedDesign) -> dict[str, Any]:
    ac = sized.design.aircraft
    rate = sized.design.powerplant.ratings(0.0)
    brief = rate.oei30_kw
    published = None if option.oei30_kw is None else (option.count - 1) * option.oei30_kw * K_LOSS
    hover = level_flight(ac, sized.mgw_kg, 0.0, 0.0).installed_kw
    deck = max(sized.m1.approach_mass_kg, sized.m2.approach_mass_kg)
    deck_hover = level_flight(ac, deck, 0.0, 0.0).installed_kw
    return {
        "mgw_kg": sized.mgw_kg,
        "empty_kg": sized.empty_kg,
        "m1_fuel_kg": sized.m1.fuel_loaded_kg,
        "m1_trip_kg": sized.m1.trip_fuel_kg,
        "m2_fuel_kg": sized.m2.fuel_loaded_kg,
        "m2_pax": sized.m2.pax,
        "mcp_aeo_kw": rate.mcp_aeo_kw,
        "hover_kw": hover,
        "hover_mcp_fraction": hover / rate.mcp_aeo_kw,
        "oei_brief_margin_kw": brief - deck_hover,
        "oei_published_margin_kw": None if published is None else published - deck_hover,
        "oei_mgw_margin_kw": brief - hover,
    }


def engine_options_review(
    design: Design, options: Sequence[EngineOption] = OPTIONS
) -> list[dict[str, Any]]:
    """Re-size the design with every option; a row without ``mgw_kg`` did not close."""
    rows = []
    for option in options:
        row: dict[str, Any] = {
            "name": option.name,
            "count": option.count,
            "dry_mass_kg": option.dry_mass_kg,
            "mcp_kw": option.mcp_kw,
            "sfc_kg_kwh": option.sfc_kg_kwh,
            "basis": option.basis,
        }
        trial = Design(
            design.aircraft, option_powerplant(option), design.extra_empty_kg, design.mass_budget
        )
        try:
            row |= {"closes": True, **_closed_row(option, size_design(trial))}
        except SizingError:
            row["closes"] = False
        rows.append(row)
    return rows
