"""One-engine-inoperative screens: static limit and CAT A energy.

Static limit: the largest mass m with P_inst(m, V) = P_OEI,30s at sea level.

CAT A rejected landing (energy method) [BellVFS2026RFP, §2.4]: along a
prescribed deceleration from the landing decision point (LDP) the shaft
power needed is

    P_req = P_level(m, V) + k m g w + m V dV/dt,

the deficit P_req - P_avail is drawn from the rotor energy
E_R = 1/2 I Omega^2, and NR must stay above 90 %; the profile ends with the
touchdown sink w_td <= 0.9144 m/s.
"""

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from rotorcraft.common.constants import (
    ACCESSORY_POWER_KW,
    CLIMB_POWER_FACTOR,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    OEI_RECOGNITION_S,
    OEI_SINK_LIMIT_M_S,
)
from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.aircraft import AircraftModel, level_flight

__all__ = [
    "LandingProfile",
    "LandingResult",
    "net_shaft_kw",
    "rejected_landing",
    "static_oei_mass_limit",
]

_SEARCH_MASS_KG = (4000.0, 12000.0)


def static_oei_mass_limit(aircraft: AircraftModel, oei_kw: float, speed_m_s: float) -> float | None:
    """Largest mass the 30-s OEI power holds in level flight at sea level, kg.

    Returns None when the limit lies above the 12 t search ceiling; raises
    SizingError when one engine cannot hold even 4 t.
    """

    def excess(mass: float) -> float:
        return level_flight(aircraft, mass, 0.0, speed_m_s).installed_kw - oei_kw

    lo, hi = _SEARCH_MASS_KG
    if excess(hi) <= 0.0:
        return None
    if excess(lo) >= 0.0:
        raise SizingError(f"{oei_kw:.0f} kW cannot hold {lo:.0f} kg at {speed_m_s:.1f} m/s")
    return float(brentq(excess, lo, hi))


def net_shaft_kw(installed_kw: float) -> float:
    """Power delivered to the rotors: (P - P_acc) eta_drive, kW."""
    return (installed_kw - ACCESSORY_POWER_KW) * DRIVELINE_EFFICIENCY


@dataclass(frozen=True)
class LandingProfile:
    """Prescribed CAT A rejected-landing path from the LDP (SI).

    Attributes
    ----------
    speed_m_s : float
        Airspeed at the LDP (Rev2: 24 m/s = 46.65 kt).
    sink_m_s : float
        Approach sink rate at the LDP.
    recognition_s : float
        Time before the pilot reacts (controls held).
    decel_s : float
        Deceleration time to zero airspeed after recognition.
    flare_s : float
        Final flare that reduces the sink to the touchdown value.
    touchdown_sink_m_s : float
        Sink rate at touchdown (RFP limit 0.9144 m/s).
    """

    speed_m_s: float = 24.0
    sink_m_s: float = 1.8
    recognition_s: float = OEI_RECOGNITION_S
    decel_s: float = 9.0
    flare_s: float = 3.0
    touchdown_sink_m_s: float = 0.75

    def __post_init__(self) -> None:
        """Enforce the RFP touchdown sink limit."""
        if not 0.0 < self.touchdown_sink_m_s <= OEI_SINK_LIMIT_M_S:
            raise ModelInputError(
                f"touchdown sink {self.touchdown_sink_m_s} m/s outside (0, {OEI_SINK_LIMIT_M_S}]"
            )


def _smoothstep(t: FloatArray, start: float, duration: float) -> tuple[FloatArray, FloatArray]:
    """Cubic smoothstep s(t) and its time derivative."""
    q = np.clip((t - start) / duration, 0.0, 1.0)
    return q * q * (3.0 - 2.0 * q), 6.0 * q * (1.0 - q) / duration


@dataclass(frozen=True)
class LandingResult:
    """Rejected-landing energy screen output."""

    time_s: FloatArray
    speed_m_s: FloatArray
    height_m: FloatArray
    required_kw: FloatArray
    available_kw: float
    nr: FloatArray
    ldp_height_m: float
    ldp_distance_m: float

    @property
    def nr_min(self) -> float:
        """Lowest NR fraction along the path."""
        return float(np.min(self.nr))


def rejected_landing(
    aircraft: AircraftModel, mass_kg: float, oei_kw: float, inertia: float, profile: LandingProfile
) -> LandingResult:
    """Energy screen of a rejected landing after an engine failure at the LDP."""
    total = profile.recognition_s + profile.decel_s
    t = np.linspace(0.0, total, 401)
    s_u, ds_u = _smoothstep(t, profile.recognition_s, profile.decel_s)
    s_w, _ = _smoothstep(t, total - profile.flare_s, profile.flare_s)
    speed = profile.speed_m_s * (1.0 - s_u)
    accel = -profile.speed_m_s * ds_u
    sink = profile.sink_m_s - (profile.sink_m_s - profile.touchdown_sink_m_s) * s_w
    climb = -sink
    height = np.concatenate(([0.0], np.cumsum(0.5 * (sink[1:] + sink[:-1]) * np.diff(t))))
    height = height[-1] - height
    grid = np.linspace(0.0, profile.speed_m_s, 25)
    level = np.array(
        [net_shaft_kw(level_flight(aircraft, mass_kg, 0.0, v).installed_kw) for v in grid]
    )
    shaft = (
        np.interp(speed, grid, level)
        + (CLIMB_POWER_FACTOR * mass_kg * G_M_S2 * climb + mass_kg * speed * accel) / 1000.0
    )
    avail = net_shaft_kw(oei_kw)
    omega0 = aircraft.rotor.omega_rad_s
    energy = 0.5 * inertia * omega0**2 / 1000.0
    e, nr = energy, np.empty_like(t)
    for i in range(len(t)):
        nr[i] = math.sqrt(e / energy)
        if i + 1 < len(t):
            e = min(energy, e + (avail - shaft[i]) * (t[i + 1] - t[i]))
    distance = float(np.sum(0.5 * (speed[1:] + speed[:-1]) * np.diff(t)))
    return LandingResult(t, speed, height, shaft, avail, nr, float(height[0]), distance)
