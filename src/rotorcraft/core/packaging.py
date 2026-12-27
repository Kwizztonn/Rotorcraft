"""Does it fit? Required against available space for the housed items (SI: m, m^3, L).

The fuel cells sit in the sponsons and the main gear retracts aft into the sponson
bay behind them (ADR 0019), with the stowed float pack between the cell and the
gear strut and the gas bottle above the strut (ADR 0024). The nose gear retracts
aft under the cockpit floor and the tail drive shaft runs inside the boom
(ADR 0022). Each check compares a need with what the layout constants provide; the deck
shows the table and the tests pin it.
"""

import math
from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    BAG_PACKING_FACTOR,
    BAG_VOLUME_M3,
    BAGGAGE_BAY_M,
    CABIN_FLOOR_DEPTH_M,
    CABIN_FLOOR_Z_M,
    COWLING_BOX_M,
    FIN_OUTLINE_M,
    FLOAT_BOTTLE_GAS_FRACTION,
    FLOAT_BOTTLE_WHEEL_GAP_M,
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_CELL_CORNER_RADIUS_M,
    FUEL_CELL_NOSE_TAPER,
    FUEL_CELL_USABLE_FRACTION,
    FUEL_DENSITY_KG_L,
    FUEL_TANK_BOX_M,
    FUEL_TANK_COUNT,
    FUSELAGE_STATIONS_M,
    M1_PAX,
    MAIN_GEAR_STRUT_RADIUS_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    MIN_AISLE_WIDTH_M,
    MR_HUB_STATION_M,
    NOSE_GEAR_TRUNNION_Z_M,
    SEAT_COLUMN_Y_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
    SPONSON_BOX_M,
    TAIL_ARM_M,
    TAIL_GEARBOX_FORWARD_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_SHAFT_DEPTH_M,
    TAIL_SHAFT_MIN_GAP_M,
    TAIL_SHAFT_RADIUS_M,
    TAIL_SHAFT_START_M,
    WHEEL_RADIUS_M,
    WHEELBASE_M,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.skin import sponson_lines

__all__ = [
    "FitRow",
    "bottle_wheel_gap_m",
    "fit_table",
    "float_bay_x_m",
    "fuel_burn_cg_shift_m",
    "fuel_cell_usable_l",
    "main_wheel_stowed_box_m",
    "nose_wheel_stowed_box_m",
    "tail_shaft_gap_m",
    "tail_shaft_path_m",
]

_M3_TO_L = 1000.0
_ST = np.asarray(FUSELAGE_STATIONS_M)
Box = tuple[float, float, float, float]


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


def _cell_section_m2(x_m: float) -> float:
    """Fuel-cell section at station x, m^2: the sponson section less the wall gap all round.

    A rounded rectangle, w h - (4 - pi) r^2, that follows the front taper of the cell.
    """
    sx0, _, sy0, sy1, sz0, sz1 = SPONSON_BOX_M
    _, _, y0, y1, z0, z1 = FUEL_TANK_BOX_M
    length, width_end, height_end = FUEL_CELL_NOSE_TAPER
    span = min((x_m - sx0) / length, 1.0)
    w = (sy1 - sy0) * (width_end + (1.0 - width_end) * span) - (sy1 - sy0 - y1 + y0)
    h = (sz1 - sz0) * (height_end + (1.0 - height_end) * span) - (sz1 - sz0 - z1 + z0)
    return w * h - (4.0 - math.pi) * FUEL_CELL_CORNER_RADIUS_M**2


def fuel_cell_usable_l() -> float:
    """Usable fuel of all cells: envelope volume times the usable fraction, L.

    The section is quadratic in x along the front taper, so Simpson's rule is exact there.
    """
    x0, x1 = FUEL_TANK_BOX_M[:2]
    x_full = SPONSON_BOX_M[0] + FUEL_CELL_NOSE_TAPER[0]
    nose = sum(k * _cell_section_m2(x) for k, x in ((1, x0), (4, 0.5 * (x0 + x_full)), (1, x_full)))
    volume = (x_full - x0) * nose / 6.0 + (x1 - x_full) * _cell_section_m2(x1)
    return FUEL_TANK_COUNT * volume * FUEL_CELL_USABLE_FRACTION * _M3_TO_L


def fuel_burn_cg_shift_m(mass_kg: float, x_cg_m: float, fuel_kg: float, x_fuel_m: float) -> float:
    """CG move when all fuel at x_fuel burns off, m (positive aft).

    x_empty = (m x_cg - f x_f) / (m - f), so dx = f (x_cg - x_f) / (m - f) (statics).
    """
    if not 0.0 <= fuel_kg < mass_kg:
        raise ModelInputError(f"need 0 <= fuel < mass, got fuel {fuel_kg} kg, mass {mass_kg} kg")
    return fuel_kg * (x_cg_m - x_fuel_m) / (mass_kg - fuel_kg)


def float_bay_x_m() -> tuple[float, float]:
    """Stowed float pack zone in the sponson: from the cell to the gear strut, (x0, x1), m."""
    return (FUEL_TANK_BOX_M[1], MAIN_GEAR_X_M - MAIN_GEAR_STRUT_RADIUS_M)


def _stowed_box_m(x_wheel_m: float, trunnion_z_m: float) -> Box:
    """Wheel box after a 90 deg aft swing about the trunnion, (x0, x1, z0, z1), m.

    Extended, the wheel centre sits under the trunnion at the wheel radius; the
    strut length is the trunnion height less that radius (rigid strut, stroke not
    modelled). Retracted, the centre lies one strut length aft at trunnion height.
    """
    x_c, r = x_wheel_m + trunnion_z_m - WHEEL_RADIUS_M, WHEEL_RADIUS_M
    return (x_c - r, x_c + r, trunnion_z_m - r, trunnion_z_m + r)


def main_wheel_stowed_box_m() -> Box:
    """Stowed main wheel in the sponson, (x0, x1, z0, z1), m."""
    return _stowed_box_m(MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M)


def bottle_wheel_gap_m() -> float:
    """Smallest gap in side view between the gas bottle and the main wheel as it swings, m."""
    swing = np.linspace(0.0, math.pi / 2.0, 181)
    strut = MAIN_GEAR_TRUNNION_Z_M - WHEEL_RADIUS_M
    x = MAIN_GEAR_X_M + strut * np.sin(swing)
    z = MAIN_GEAR_TRUNNION_Z_M - strut * np.cos(swing)
    dx, dz = x - np.clip(x, *FLOAT_BOTTLE_X_M), z - np.clip(z, *FLOAT_BOTTLE_Z_M)
    return float(np.min(np.hypot(dx, dz))) - WHEEL_RADIUS_M


def nose_wheel_stowed_box_m() -> Box:
    """Stowed nose wheel under the cockpit floor, (x0, x1, z0, z1), m."""
    return _stowed_box_m(MAIN_GEAR_X_M - WHEELBASE_M, NOSE_GEAR_TRUNNION_Z_M)


def tail_shaft_path_m() -> list[tuple[float, float]]:
    """Tail drive shaft centreline nodes (x, z) in the plane y = 0, m.

    From the MGB aft face under the cowling to the cowling end, then a constant depth
    below the boom top at every fuselage station (hanger bearings) to the intermediate
    gearbox at the fin root, and up the fin to the tail gearbox.
    """
    x_boom, x_fin = COWLING_BOX_M[1], FIN_OUTLINE_M[0][0]
    xs = [x_boom, *(float(x) for x in _ST[:, 0] if x_boom < x < x_fin), x_fin]
    boom = [(x, float(np.interp(x, _ST[:, 0], _ST[:, 3])) - TAIL_SHAFT_DEPTH_M) for x in xs]
    gearbox = (MR_HUB_STATION_M + TAIL_ARM_M - TAIL_GEARBOX_FORWARD_M, TAIL_HUB_HEIGHT_M)
    return [TAIL_SHAFT_START_M, *boom, gearbox]


def tail_shaft_gap_m(path: Sequence[tuple[float, float]]) -> float:
    """Smallest vertical gap between the shaft tube and the boom top or belly, m.

    Checked from the cowling end to the fin root; negative where the tube cuts the skin.
    """
    x = np.linspace(COWLING_BOX_M[1], FIN_OUTLINE_M[0][0], 500)
    nodes = np.asarray(path)
    z = np.interp(x, nodes[:, 0], nodes[:, 1])
    belly, top = (np.interp(x, _ST[:, 0], _ST[:, i]) for i in (2, 3))
    return float(np.min(np.minimum(top - z, z - belly))) - TAIL_SHAFT_RADIUS_M


def _nose_gear_and_shaft_rows() -> list[FitRow]:
    x0, _, z0, z1 = nose_wheel_stowed_box_m()
    # the nose belly falls towards the cabin, so it is highest at the forward end of the bay
    belly = float(np.interp(x0, _ST[:, 0], _ST[:, 2]))
    return [
        FitRow("Stowed nose wheel bottom over the belly", belly, z0, "m"),
        FitRow(
            "Stowed nose wheel top under the floor", z1, CABIN_FLOOR_Z_M - CABIN_FLOOR_DEPTH_M, "m"
        ),
        FitRow(
            "Tail shaft tube to boom skin",
            TAIL_SHAFT_MIN_GAP_M,
            tail_shaft_gap_m(tail_shaft_path_m()),
            "m",
        ),
    ]


def _bottle_rows(bottle_gas_m3: float) -> list[FitRow]:
    d = FLOAT_BOTTLE_X_M[1] - FLOAT_BOTTLE_X_M[0]
    length = FLOAT_BOTTLE_Y_M[1] - FLOAT_BOTTLE_Y_M[0]
    gas = math.pi / 4.0 * d * d * length * FLOAT_BOTTLE_GAS_FRACTION
    return [
        FitRow("Float gas, one bottle (one side)", bottle_gas_m3 * _M3_TO_L, gas * _M3_TO_L, "L"),
        FitRow(
            "Gas bottle to the swinging wheel", FLOAT_BOTTLE_WHEEL_GAP_M, bottle_wheel_gap_m(), "m"
        ),
    ]


def fit_table(fuel_kg: float, float_pack_m3: float, bottle_gas_m3: float) -> list[FitRow]:
    """Need against have for seats, aisle, baggage, fuel, floats, gear bays and the tail shaft.

    Parameters
    ----------
    fuel_kg : float
        Usable fuel the tanks must hold (sized tank), kg.
    float_pack_m3 : float
        Stowed float pack of one sponson, m^3.
    bottle_gas_m3 : float
        Bottle gas volume that inflates one sponson float, m^3.
    """
    if not (fuel_kg > 0.0 and float_pack_m3 > 0.0 and bottle_gas_m3 > 0.0):
        raise ModelInputError(
            f"need fuel, float pack and gas > 0, got {fuel_kg}, {float_pack_m3}, {bottle_gas_m3}"
        )
    bx0, bx1, half_width, bz0, bz1 = BAGGAGE_BAY_M
    inner = sorted(abs(y) for y in SEAT_COLUMN_Y_M)[:2]
    aisle = inner[0] + inner[1] - SEAT_WIDTH_M
    wheel_x0, wheel_x1, wheel_z0, wheel_z1 = main_wheel_stowed_box_m()
    cell_aft, sponson_aft = FUEL_TANK_BOX_M[1], SPONSON_BOX_M[1]
    # the wheel is stowed in the tapered tail, so the skin at the wheel centre is the limit
    skin = sponson_lines([0.5 * (wheel_x0 + wheel_x1)])
    _, sponson_floor, sponson_top = (float(line[0]) for line in skin)
    float_x0, float_x1 = float_bay_x_m()
    float_bay = (float_x1 - float_x0) * _cell_section_m2(float_x0)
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
        FitRow(
            "Float pack, cell to gear strut (one side)",
            float_pack_m3 * _M3_TO_L,
            float_bay * _M3_TO_L,
            "L",
        ),
        *_bottle_rows(bottle_gas_m3),
        FitRow("Main-gear bay length", wheel_x1 - cell_aft, sponson_aft - cell_aft, "m"),
        FitRow("Stowed wheel top under the sponson top", wheel_z1, sponson_top, "m"),
        FitRow("Stowed wheel bottom over the sponson floor", sponson_floor, wheel_z0, "m"),
        FitRow("Fuel cell ahead of the stowed wheel", cell_aft, wheel_x0, "m"),
        *_nose_gear_and_shaft_rows(),
    ]
