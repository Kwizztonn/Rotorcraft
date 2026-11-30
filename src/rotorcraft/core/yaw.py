"""Tail-rotor yaw authority in OGE hover with wind from any direction.

Requirement [BellVFS2026RFP, §2.4]: hold heading in OGE hover in 35 kt
(65 km/h) wind from any direction at minimum and maximum gross weight.
Required tail thrust T_TR = (Q_MR + N_wind) / l_TR from the trimmed
level-flight model; margin = eta T_max - T_TR with the team effectiveness
eta = 0.75 for fin blockage and interference. Tail-radius scaling from NDARC:
R_TR = R_MR (0.1348 + 0.0071 W/A), W/A in lb/ft^2 [Johnson2012NDARC, §11-2,
Fig. 11-1].
"""

import math
from dataclasses import dataclass

import numpy as np

from rotorcraft.common.constants import KNOT_M_S, TAIL_WIND_EFFECTIVENESS
from rotorcraft.common.units import KG_PER_LB, M_PER_FT
from rotorcraft.core.aircraft import AircraftModel, TailRotor, level_flight
from rotorcraft.core.atmosphere import hot_day

__all__ = ["YawPoint", "ndarc_tail_diameter_m", "worst_heading", "yaw_sweep"]


@dataclass(frozen=True)
class YawPoint:
    """Tail-rotor demand at one wind speed and heading (N, kN m)."""

    mass_kg: float
    wind_m_s: float
    bearing_deg: float
    required_n: float
    main_torque_nm: float
    wind_moment_nm: float
    cyclic_deg: float
    roll_deg: float
    pitch_deg: float

    def margin_n(self, tail: TailRotor, effectiveness: float = TAIL_WIND_EFFECTIVENESS) -> float:
        """Thrust margin eta T_max - T_TR at sea level, N."""
        return effectiveness * tail.capacity_n(hot_day(0.0).density_kg_m3) - self.required_n


def yaw_sweep(
    aircraft: AircraftModel, mass_kg: float, winds_m_s: tuple[float, ...], step_deg: float = 5.0
) -> list[YawPoint]:
    """Sweep wind speed and bearing (0 = from the nose, 90 = from starboard).

    The wind is modelled as an airspeed (u, v) = V (cos b, sin b) at sea level.
    """
    out = []
    for wind in winds_m_s:
        bearings = np.arange(0.0, 360.0, step_deg) if wind > 0.0 else np.array([0.0])
        for b in bearings:
            u, v = wind * math.cos(math.radians(b)), wind * math.sin(math.radians(b))
            s = level_flight(aircraft, mass_kg, 0.0, u, v)
            out.append(
                YawPoint(
                    mass_kg,
                    wind,
                    float(b),
                    abs(s.tail_thrust_n),
                    s.torque_nm,
                    s.wind_yaw_moment_nm,
                    s.rotor.cyclic_deg,
                    s.roll_deg,
                    s.pitch_deg,
                )
            )
    return out


def worst_heading(points: list[YawPoint], wind_m_s: float) -> YawPoint:
    """Heading with the largest tail-thrust demand at one wind speed."""
    return max((p for p in points if p.wind_m_s == wind_m_s), key=lambda p: p.required_n)


def ndarc_tail_diameter_m(main_radius_m: float, mass_kg: float) -> float:
    """NDARC historical tail-rotor diameter, 2 R_MR (0.1348 + 0.0071 W/A)."""
    disk_loading_lb_ft2 = (mass_kg / KG_PER_LB) / (math.pi * (main_radius_m / M_PER_FT) ** 2)
    return 2.0 * main_radius_m * (0.1348 + 0.0071 * disk_loading_lb_ft2)


def knots(values: tuple[float, ...]) -> tuple[float, ...]:
    """Wind speeds given in knots, returned in m/s."""
    return tuple(v * KNOT_M_S for v in values)
