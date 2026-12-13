"""Mass by airframe zone at the M1 take-off point, for the CAD hand-over document (SI: kg, m).

Every weight-model group (``review.json`` ``mass.groups``) goes to one zone, except
the airframe (spread by skin area, ``core.zones``), the landing gear (nose and
main gear by the lever rule) and the drive (tail shafts to the boom). The useful
load sits at the mass-model stations. The zone picture keeps every kilogram; its
CG differs from the weight model only through the skin-area spread of the airframe.
"""

from typing import Any, NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    BAGGAGE_X_M,
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    CREW_STATION_X_M,
    FIN_OUTLINE_M,
    FUEL_X_M,
    HORIZONTAL_TAIL_LE_X_M,
    MAIN_GEAR_X_M,
    MASS_ZONES_M,
    PAX_BAGGAGE_MASS_KG,
    PAX_MASS_KG,
    SEAT_ROW_X_M,
    WHEELBASE_M,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.zones import lever_split, lumped_split, skin_area_by_zone

__all__ = ["UPPER_DECK", "ZoneMass", "zone_masses"]

UPPER_DECK = "Upper deck: rotor, gearbox, engines"
_AIRFRAME = "Fuselage, sponsons, tail boom and empennage"
_GEAR = "Wheeled landing gear"
_DRIVE = "MGB, IGB, TGB, rotor shaft, drive shafts and brake"
_ON_DECK = ("Main rotor blades and hub", "Two engines and installation")


class ZoneMass(NamedTuple):
    """Empty and useful-load mass of one zone, kg, and its x range, m."""

    name: str
    x_range_m: tuple[float, float]
    empty_kg: float
    useful_kg: float


def _points(data: dict[str, Any]) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Empty-mass points for the lower zones, and the upper-deck points (mass, x)."""
    items, lower, deck = data["mass"]["items"], [], []
    for g in data["mass"]["groups"]:
        name, mass, x = g["name"], g["mass_kg"], g["x_m"]
        if name == _AIRFRAME:
            chord = stabiliser_planform_m()[0]
            lower.append((items["horizontal_tail"], HORIZONTAL_TAIL_LE_X_M + 0.5 * chord))
            fin_x = float(np.mean([p[0] for p in FIN_OUTLINE_M]))
            lower.append((items["vertical_tail"], fin_x))
        elif name == _GEAR:
            nose, main = lever_split(mass, x, MAIN_GEAR_X_M - WHEELBASE_M, MAIN_GEAR_X_M)
            lower += [(nose, MAIN_GEAR_X_M - WHEELBASE_M), (main, MAIN_GEAR_X_M)]
        elif name == _DRIVE:
            shafts = items["drive_shafts"]
            lower.append((shafts, 0.5 * (MASS_ZONES_M[3][1] + MASS_ZONES_M[3][2])))
            deck.append((mass - shafts, x))
        elif name in _ON_DECK:
            deck.append((mass, x))
        else:
            lower.append((mass, x))
    return lower, deck


def zone_masses(data: dict[str, Any]) -> tuple[list[ZoneMass], float, float]:
    """Zones at M1 take-off, the zone-model CG x and the weight-model CG x, m."""
    edges = [z[1] for z in MASS_ZONES_M] + [MASS_ZONES_M[-1][2]]
    lower, deck = _points(data)
    body = data["mass"]["items"]["body"] + data["mass"]["items"]["body_crash"]
    area, centre = skin_area_by_zone(edges)
    spread = body * area / area.sum()
    empty = lumped_split(lower, edges) + spread
    pax = data["m1"]["pax"]
    useful_pts = [
        (CREW_COUNT * CREW_MEMBER_MASS_KG, CREW_STATION_X_M),
        (pax * (PAX_MASS_KG - PAX_BAGGAGE_MASS_KG), float(np.mean(SEAT_ROW_X_M))),
        (pax * PAX_BAGGAGE_MASS_KG, BAGGAGE_X_M),
        (data["m1"]["fuel_kg"], FUEL_X_M),
    ]
    useful = lumped_split(useful_pts, edges)
    zones = [
        ZoneMass(n, (x0, x1), float(e), float(u))
        for (n, x0, x1), e, u in zip(MASS_ZONES_M, empty, useful, strict=True)
    ]
    zones.append(ZoneMass(UPPER_DECK, (deck[0][1], deck[0][1]), sum(m for m, _ in deck), 0.0))
    total = sum(z.empty_kg + z.useful_kg for z in zones)
    if abs(total - data["m1"]["takeoff_kg"]) > 1e-6 * total:
        raise ModelInputError(f"zone masses {total:.1f} kg != take-off mass")
    moment = sum(m * x for m, x in lower + deck + useful_pts) + float(np.dot(spread, centre))
    return zones, moment / total, data["cg"]["m1"][0]["x_min_m"]
