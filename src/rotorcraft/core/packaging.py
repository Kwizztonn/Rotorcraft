"""Does it fit? Required against available space for the housed items (SI: m, m^3, L).

The fuel cells sit in the sponsons and the main gear retracts aft into the sponson
bay behind them (ADR 0019). Each check compares a need with what the layout
constants provide; the deck shows the table and the tests pin it.
"""

from typing import NamedTuple

from rotorcraft.common.constants import (
    BAG_PACKING_FACTOR,
    BAG_VOLUME_M3,
    BAGGAGE_BAY_M,
    FUEL_CELL_USABLE_FRACTION,
    FUEL_DENSITY_KG_L,
    FUEL_TANK_BOX_M,
    FUEL_TANK_COUNT,
    M1_PAX,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    MIN_AISLE_WIDTH_M,
    SEAT_COLUMN_Y_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
    SPONSON_BOX_M,
    WHEEL_RADIUS_M,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = [
    "FitRow",
    "fit_table",
    "fuel_burn_cg_shift_m",
    "fuel_cell_usable_l",
    "main_wheel_stowed_box_m",
]

_M3_TO_L = 1000.0


class FitRow(NamedTuple):
    """One packaging check: the item fits when need <= have."""

    item: str
    need: float
    have: float
    unit: str

    @property
    def fits(self) -> bool:
        """True when the available space covers the need."""
        return self.need <= self.have


def fuel_cell_usable_l() -> float:
    """Usable fuel of all cells: envelope volume times the usable fraction, L."""
    x0, x1, y0, y1, z0, z1 = FUEL_TANK_BOX_M
    return (
        FUEL_TANK_COUNT * (x1 - x0) * (y1 - y0) * (z1 - z0) * FUEL_CELL_USABLE_FRACTION * _M3_TO_L
    )


def fuel_burn_cg_shift_m(mass_kg: float, x_cg_m: float, fuel_kg: float, x_fuel_m: float) -> float:
    """CG move when all fuel at x_fuel burns off, m (positive aft).

    x_empty = (m x_cg - f x_f) / (m - f), so dx = f (x_cg - x_f) / (m - f) (statics).
    """
    if not 0.0 <= fuel_kg < mass_kg:
        raise ModelInputError(f"need 0 <= fuel < mass, got fuel {fuel_kg} kg, mass {mass_kg} kg")
    return fuel_kg * (x_cg_m - x_fuel_m) / (mass_kg - fuel_kg)


def main_wheel_stowed_box_m() -> tuple[float, float, float, float]:
    """Return the main wheel box after a 90 deg aft swing about the trunnion, (x0, x1, z0, z1), m.

    Extended, the wheel centre sits under the trunnion at the wheel radius; the
    strut length is the trunnion height less that radius (rigid strut, stroke not
    modelled). Retracted, the centre lies one strut length aft at trunnion height.
    """
    strut = MAIN_GEAR_TRUNNION_Z_M - WHEEL_RADIUS_M
    x_c = MAIN_GEAR_X_M + strut
    z_c = MAIN_GEAR_TRUNNION_Z_M
    return (x_c - WHEEL_RADIUS_M, x_c + WHEEL_RADIUS_M, z_c - WHEEL_RADIUS_M, z_c + WHEEL_RADIUS_M)


def fit_table(fuel_kg: float) -> list[FitRow]:
    """Need against have for seats, aisle, baggage, fuel and the main-gear bay.

    Parameters
    ----------
    fuel_kg : float
        Usable fuel the tanks must hold (sized tank), kg.
    """
    if not fuel_kg > 0.0:
        raise ModelInputError(f"fuel to house must be positive, got {fuel_kg} kg")
    bx0, bx1, half_width, bz0, bz1 = BAGGAGE_BAY_M
    inner = sorted(abs(y) for y in SEAT_COLUMN_Y_M)[:2]
    aisle = inner[0] + inner[1] - SEAT_WIDTH_M
    wheel_x0, wheel_x1, wheel_z0, wheel_z1 = main_wheel_stowed_box_m()
    cell_aft, sponson_aft, sponson_top = FUEL_TANK_BOX_M[1], SPONSON_BOX_M[1], SPONSON_BOX_M[5]
    return [
        FitRow(
            "Passenger seats", float(M1_PAX), float(len(SEAT_ROW_X_M) * len(SEAT_COLUMN_Y_M)), "-"
        ),
        FitRow("Cabin aisle width", MIN_AISLE_WIDTH_M, aisle, "m"),
        FitRow(
            "Baggage volume",
            M1_PAX * BAG_VOLUME_M3 * BAG_PACKING_FACTOR,
            (bx1 - bx0) * 2.0 * half_width * (bz1 - bz0),
            "m^3",
        ),
        FitRow(
            "Usable fuel, sponson cells", fuel_kg / FUEL_DENSITY_KG_L, fuel_cell_usable_l(), "L"
        ),
        FitRow("Main-gear bay length", wheel_x1 - cell_aft, sponson_aft - cell_aft, "m"),
        FitRow("Stowed wheel top under the sponson top", wheel_z1, sponson_top, "m"),
        FitRow("Stowed wheel bottom over the sponson floor", SPONSON_BOX_M[4], wheel_z0, "m"),
        FitRow("Fuel cell ahead of the stowed wheel", cell_aft, wheel_x0, "m"),
    ]
