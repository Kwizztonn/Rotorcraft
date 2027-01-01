"""Supplementary cost estimate in US dollars (masses in kg, power in kW).

The Brief asks for mission cost factors and not for dollars [BellVFS2026RFP,
§2.4]; this estimate only supports them. The purchase price is the statistical
base price of [HarrisScully1998, eqs. (7)-(8)] in 1994 dollars, plus the average
share of optional equipment. Consumer prices carry 1994 dollars to 2025
[BLSCPIU2025], fuel has the 2025 spot price [EIAJetFuel2025]. Crew, insurance,
depreciation, finance and spares are not included.

The break-even of the manufacturer is a plain balance without a source: the price
is the production cost of one aircraft plus a profit share of it, every aircraft
costs the same to build, and the profits of all sales pay the development cost.
"""

import math
from typing import Any

from rotorcraft.common.constants import (
    BASE_PRICE_BLADE_EXP,
    BASE_PRICE_COEFF,
    BASE_PRICE_EMPTY_EXP,
    BASE_PRICE_POWER_EXP,
    BASE_PRICE_SCATTER,
    BASE_PRICE_TYPE_FACTOR,
    CPI_1994,
    CPI_2025,
    FUEL_DENSITY_KG_L,
    JET_FUEL_USD_2025_PER_GAL,
    OPTIONAL_EQUIPMENT_FACTOR,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.units import kg_to_lb, kw_to_hp, litre_to_us_gal
from rotorcraft.core.fleet import FleetPlan, ctm_maintenance_usd_per_fh

__all__ = [
    "base_price_usd_1994",
    "break_even_aircraft",
    "cost_review",
    "profit_per_aircraft_usd",
]


def base_price_usd_1994(empty_kg: float, takeoff_kw: float, blades: int) -> float:
    """Estimate the base price of a twin-turbine helicopter with retractable gear, 1994 US$.

    Parameters
    ----------
    empty_kg : float
        Empty mass, kg (converted to lb for the regression).
    takeoff_kw : float
        Rated take-off power of all engines, kW (converted to hp).
    blades : int
        Number of main rotor blades.
    """
    if not (empty_kg > 0.0 and takeoff_kw > 0.0 and blades > 0):
        raise ModelInputError(f"invalid price inputs: {empty_kg} kg, {takeoff_kw} kW, {blades}")
    return float(
        BASE_PRICE_COEFF
        * BASE_PRICE_TYPE_FACTOR
        * kg_to_lb(empty_kg) ** BASE_PRICE_EMPTY_EXP
        * kw_to_hp(takeoff_kw) ** BASE_PRICE_POWER_EXP
        * blades**BASE_PRICE_BLADE_EXP
    )


def cost_review(
    empty_kg: float, takeoff_kw: float, blades: int, fleet: FleetPlan, passengers: int
) -> dict[str, Any]:
    """Price per aircraft, and fuel and maintenance of the daily service, US$.

    ``passengers`` counts the passenger round trips per day of both missions.
    """
    if passengers <= 0:
        raise ModelInputError(f"passengers must be positive, got {passengers}")
    inflation = CPI_2025 / CPI_1994
    base = base_price_usd_1994(empty_kg, takeoff_kw, blades)
    price = base * OPTIONAL_EQUIPMENT_FACTOR * inflation
    maintenance_fh = ctm_maintenance_usd_per_fh(empty_kg, takeoff_kw) * inflation
    fuel_day = (
        litre_to_us_gal(fleet.fuel_per_day_kg / FUEL_DENSITY_KG_L) * JET_FUEL_USD_2025_PER_GAL
    )
    maintenance_day = maintenance_fh * fleet.flight_hours_per_day
    return {
        "inflation": inflation,
        "base_price_1994": base,
        "price_2025": price,
        "price_2025_range": [price * (1 - BASE_PRICE_SCATTER), price * (1 + BASE_PRICE_SCATTER)],
        "fleet_price_2025": price * fleet.aircraft,
        "maintenance_2025_per_fh": maintenance_fh,
        "fuel_2025_per_fh": fuel_day / fleet.flight_hours_per_day,
        "maintenance_2025_per_day": maintenance_day,
        "fuel_2025_per_day": fuel_day,
        "fuel_and_maintenance_2025_per_passenger": (fuel_day + maintenance_day) / passengers,
    }


def profit_per_aircraft_usd(price_usd: float, markup: float) -> float:
    """Profit of one sale, US$, when the price is the production cost times (1 + markup).

    Parameters
    ----------
    price_usd : float
        Selling price of one aircraft, US$.
    markup : float
        Profit as a share of the production cost of one aircraft (0.10 for 10 %).
    """
    if not (math.isfinite(price_usd) and price_usd > 0.0):
        raise ModelInputError(f"price must be positive and finite, got {price_usd}")
    if not (math.isfinite(markup) and markup > 0.0):
        raise ModelInputError(f"markup must be positive and finite, got {markup}")
    return price_usd * markup / (1.0 + markup)


def break_even_aircraft(development_usd: float, price_usd: float, markup: float) -> int:
    """Smallest number of sales whose profit pays the development cost.

    Parameters
    ----------
    development_usd : float
        Cost of development, certification and tooling before the first sale, US$.
    price_usd : float
        Selling price of one aircraft, US$, in the same price level.
    markup : float
        Profit as a share of the production cost of one aircraft.
    """
    if not (math.isfinite(development_usd) and development_usd >= 0.0):
        raise ModelInputError(f"development cost must be finite and >= 0, got {development_usd}")
    return math.ceil(development_usd / profit_per_aircraft_usd(price_usd, markup))
