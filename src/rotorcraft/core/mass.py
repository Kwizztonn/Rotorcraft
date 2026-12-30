"""Empty-mass groups and centre-of-gravity envelope.

Stations: x aft of the nose, y to starboard, z above the ground line (m).
x_CG = sum(m_i x_i) / sum(m_i), likewise y and z (statics). Passenger seats
are four rows of four; every combination of occupied seats is evaluated so
the CG band covers all seatings [BellVFS2026RFP, §2.4]. Static gear reactions
follow from moment balance about the main gear (wheelbase 6.20 m, track 3.70 m).
"""

from dataclasses import dataclass
from itertools import combinations, product
from typing import NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    BAGGAGE_X_M,
    BAGGAGE_Y_ARM_M,
    BAGGAGE_Z_M,
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CREW_STATION_X_M,
    CREW_STATION_Z_M,
    ENGINE_Z_M,
    FUEL_IMBALANCE_LIMIT_KG,
    FUEL_LATERAL_ARM_M,
    FUEL_X_M,
    FUEL_Z_M,
    G_M_S2,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    PAX_BAGGAGE_MASS_KG,
    PAX_MASS_KG,
    SEAT_COLUMN_Y_M,
    SEAT_ROW_X_M,
    SEAT_Z_M,
    TAIL_HUB_HEIGHT_M,
    WHEELBASE_M,
)
from rotorcraft.common.types import FloatArray

__all__ = [
    "TEAM_GROUPS",
    "CgPoint",
    "MassGroup",
    "cg_envelope",
    "empty_groups",
]


class MassGroup(NamedTuple):
    """Empty-mass group with its CG station (m)."""

    name: str
    mass_kg: float
    x_m: float
    z_m: float


# Rev2 group estimates (team), before the 6th-blade, tail and gear updates. The AFDD build-up
# (airframe_weights) keeps these CG stations and the fixed-group values. The heights of the first
# five groups come from the drawing since Rev3.9 (ADR 0034); the fuselage height is the centre of
# the body and sponson skin, the cabin floor and the tail surfaces. The fuselage station moved from
# 6.92 m with the stabiliser of 4.0 m^2 (Rev4.0, ADR 0037).
TEAM_GROUPS = (
    MassGroup("Fuselage, sponsons, tail boom and empennage", 2240.0, 6.997, 1.87),
    MassGroup("Main rotor blades, hub and mast", 780.0, 6.85, MR_HUB_HEIGHT_M),
    MassGroup("Tail rotor and tail hub", 135.0, 17.05, TAIL_HUB_HEIGHT_M),
    MassGroup("MGB, IGB, TGB and drive shafts", 625.0, 7.67, 0.5 * (MGB_BOX_M[2] + MGB_BOX_M[3])),
    MassGroup("Two engines and installation", 650.0, 7.35, ENGINE_Z_M),
    MassGroup("Wheeled landing gear", 410.0, 7.02, 0.53),
    MassGroup("Fuel system and tank hardware", 235.0, 6.80, 1.02),
    MassGroup("Flight controls and hydraulics", 295.0, 6.42, 2.10),
    MassGroup("Avionics, electrical, APU and wiring", 410.0, 5.35, 1.70),
    MassGroup("Cabin, seats, doors and furnishing", 570.0, 5.60, 1.65),
    MassGroup("OGP kits and emergency equipment", 385.0, 7.10, 1.50),
    MassGroup("Maturity allowance", 165.0, 6.85, 1.80),
)
_ROTOR, _TAIL, _DRIVE, _ENGINE, _GEAR = 1, 2, 3, 4, 5


def empty_groups(
    gear_kg: float,
    rotor_increment_kg: float,
    tail_increment_kg: float,
    drive_increment_kg: float,
    engine_increment_kg: float,
) -> list[MassGroup]:
    """Return the twelve groups with the Rev2 updates applied.

    Parameters
    ----------
    gear_kg : float
        Landing gear mass at the current MGW.
    rotor_increment_kg, tail_increment_kg, drive_increment_kg, engine_increment_kg : float
        Increments to the rotor, tail-rotor, drive and engine groups.
    """
    groups = list(TEAM_GROUPS)
    for index, delta in (
        (_ROTOR, rotor_increment_kg),
        (_TAIL, tail_increment_kg),
        (_DRIVE, drive_increment_kg),
        (_ENGINE, engine_increment_kg),
    ):
        groups[index] = groups[index]._replace(mass_kg=groups[index].mass_kg + delta)
    groups[_GEAR] = groups[_GEAR]._replace(mass_kg=gear_kg)
    return groups


@dataclass(frozen=True)
class CgPoint:
    """CG band over all seatings at one mission point (m, kg, kN)."""

    phase: str
    mass_kg: float
    fuel_kg: float
    x_min_m: float
    x_max_m: float
    y_max_m: float
    z_m: float
    nose_gear_min_kn: float
    nose_gear_max_kn: float
    main_wheel_max_kn: float


def _seat_sums(pax: int) -> FloatArray:
    """(x, y) sums of every combination of occupied seats."""
    seats = list(product(SEAT_ROW_X_M, SEAT_COLUMN_Y_M))
    return np.asarray(
        [np.sum(c, axis=0) if c else (0.0, 0.0) for c in combinations(seats, pax)], dtype=np.float64
    )


def cg_envelope(
    groups: list[MassGroup],
    pax: int,
    phases: list[tuple[str, float]],
    tank_kg: float,
    balanced: bool = False,
) -> list[CgPoint]:
    """CG band and static gear loads for a list of (phase, mass) points.

    Parameters
    ----------
    groups : list[MassGroup]
        Empty-mass groups.
    pax : int
        Passengers on board.
    phases : list[tuple[str, float]]
        Mission points and total masses; fuel = mass - empty - payload.
    tank_kg : float
        Usable tank capacity. The left-right fuel difference is bounded by the
        fuel on board, the empty space and the cross-feed balancing limit.
    balanced : bool
        Ignore baggage and fuel lateral offsets.
    """
    body = PAX_MASS_KG - PAX_BAGGAGE_MASS_KG
    crew = CREW_COUNT * CREW_MEMBER_MASS_KG
    pos = _seat_sums(pax)
    fixed = sum(g.mass_kg for g in groups) + crew + PAX_MASS_KG * pax
    mx = (
        sum(g.mass_kg * g.x_m for g in groups)
        + crew * CREW_STATION_X_M
        + pax * PAX_BAGGAGE_MASS_KG * BAGGAGE_X_M
    )
    mz = (
        sum(g.mass_kg * g.z_m for g in groups)
        + crew * CREW_STATION_Z_M
        + pax * (body * SEAT_Z_M + PAX_BAGGAGE_MASS_KG * BAGGAGE_Z_M)
    )
    out = []
    for phase, mass in phases:
        fuel = max(0.0, mass - fixed)
        x = (mx + body * pos[:, 0] + fuel * FUEL_X_M) / mass
        y_moment = np.abs(body * pos[:, 1])
        if not balanced:
            y_moment = (
                y_moment
                + pax * PAX_BAGGAGE_MASS_KG * BAGGAGE_Y_ARM_M
                + FUEL_LATERAL_ARM_M * max(0.0, min(fuel, tank_kg - fuel, FUEL_IMBALANCE_LIMIT_KG))
            )
        nose = mass * G_M_S2 * (MAIN_GEAR_X_M - x) / WHEELBASE_M / 1000.0
        main = (
            mass * G_M_S2 / 1000.0 - nose + G_M_S2 * y_moment / (MAIN_GEAR_TRACK_M / 2.0) / 1000.0
        ) / 2.0
        out.append(
            CgPoint(
                phase,
                mass,
                fuel,
                float(x.min()),
                float(x.max()),
                float(np.max(y_moment)) / mass,
                (mz + fuel * FUEL_Z_M) / mass,
                float(nose.min()),
                float(nose.max()),
                float(main.max()),
            )
        )
    return out
