"""One-engine-inoperative screens: static limit and CAT A energy.

Static limit: the largest mass m with P_inst(m, V) = P_OEI,30s at sea level.

CAT A rejected landing (energy method) [BellVFS2026RFP, §2.4]: along a
prescribed deceleration from the landing decision point (LDP) the shaft
power needed is

    P_req = P(m, V, w) + S(V) (n - 1) + m V dV/dt + m w dw/dt,

with P the steady power at climb rate w from the level-flight model
(``PowerMap``: the momentum inflow falls in a climb and grows in a descent,
[Leishman2006, §2.13, 5.5.4]) and S the extra power per unit load factor
n = sqrt((1 + w'/g)^2 + (V'/g)^2). The deficit P_req - P_avail is drawn from
the rotor energy E_R = 1/2 I Omega^2, and NR must stay above 90 %; the
profile ends with the touchdown sink w_td <= 0.9144 m/s. Ground effect is
left out (safe side).
"""

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from rotorcraft.common.constants import (
    ACCESSORY_POWER_KW,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    OEI_RECOGNITION_S,
    OEI_SINK_LIMIT_M_S,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.aircraft import AircraftModel, level_flight

__all__ = [
    "LandingProfile",
    "LandingResult",
    "PowerMap",
    "net_shaft_kw",
    "power_map",
    "rejected_landing",
    "rotor_energy_kj",
    "rotor_speed_history",
    "static_oei_mass_limit",
]

_SEARCH_MASS_KG = (4000.0, 12000.0)
_MAP_SPEEDS_M_S = (0.0, 1.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0, 24.0, 28.0, 34.0, 41.2)
_MAP_CLIMBS_M_S = (-6.0, -4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0, 6.0, 9.0)
_HOVER_CLIMB_M_S = 0.01  # smallest climb that uses the forward model at V = 0
_LOAD_STEP = 1.1  # load factor of the finite difference S = dP/dn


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
class PowerMap:
    """Net shaft power of one mass at sea level, ISA+15, over speed and climb rate.

    Attributes
    ----------
    mass_kg : float
        Aircraft mass.
    speeds_m_s, climbs_m_s : FloatArray
        Grid axes.
    power_kw : FloatArray
        Steady net shaft power, rows: speed, columns: climb rate.
    load_kw : FloatArray
        Extra net power per unit load factor at each speed.
    """

    mass_kg: float
    speeds_m_s: FloatArray
    climbs_m_s: FloatArray
    power_kw: FloatArray
    load_kw: FloatArray

    def _row(self, speed: float) -> FloatArray:
        """Power against climb rate at one speed, kW; raises outside the grid."""
        if not 0.0 <= speed <= self.speeds_m_s[-1]:
            raise ModelInputError(f"speed {speed:.2f} m/s outside 0-{self.speeds_m_s[-1]:.0f} m/s")
        i = min(int(np.searchsorted(self.speeds_m_s, speed, "right")), len(self.speeds_m_s) - 1)
        lo, hi = self.speeds_m_s[i - 1], self.speeds_m_s[i]
        f = (speed - lo) / (hi - lo)
        return np.asarray((1.0 - f) * self.power_kw[i - 1] + f * self.power_kw[i])

    def _manoeuvre_kw(self, speed: float, accel: float, climb_accel: float) -> float:
        """Power for the load factor and the forward acceleration, kW."""
        n = math.hypot(1.0 + climb_accel / G_M_S2, accel / G_M_S2)
        load = float(np.interp(speed, self.speeds_m_s, self.load_kw))
        return load * (n - 1.0) + self.mass_kg * speed * accel / 1000.0

    def required_kw(
        self, speed: float, climb: float, accel: float = 0.0, climb_accel: float = 0.0
    ) -> float:
        """Net shaft power on an accelerated path, kW (speeds m/s, accelerations m/s^2)."""
        if not self.climbs_m_s[0] <= climb <= self.climbs_m_s[-1]:
            raise ModelInputError(f"climb rate {climb:.2f} m/s outside the power map")
        steady = float(np.interp(climb, self.climbs_m_s, self._row(speed)))
        work = self.mass_kg * climb * climb_accel / 1000.0
        return steady + self._manoeuvre_kw(speed, accel, climb_accel) + work

    def climb_m_s(self, speed: float, net_kw: float, accel: float = 0.0) -> float:
        """Steady climb rate that ``net_kw`` gives while accelerating, m/s (grid-limited)."""
        spare = net_kw - self._manoeuvre_kw(speed, accel, 0.0)
        return float(np.interp(spare, self._row(speed), self.climbs_m_s))


def power_map(aircraft: AircraftModel, mass_kg: float) -> PowerMap:
    """Tabulate the net shaft power of ``level_flight`` at sea level, ISA+15.

    The V = 0 row uses the forward model with climb and is shifted to the hover
    solution at w = 0, so level flight stays the model of ``level_flight``.
    """
    speeds = np.array(_MAP_SPEEDS_M_S)
    climbs = np.array(_MAP_CLIMBS_M_S)

    def net(v: float, w: float = 0.0, load: float = 1.0) -> float:
        state = level_flight(aircraft, mass_kg * load, 0.0, v, climb_m_s=w)
        return net_shaft_kw(state.installed_kw)

    power = np.array([[net(v, w) for w in climbs] for v in speeds])
    zero = int(np.flatnonzero(climbs == 0.0)[0])
    hover = power[0, zero]
    power[0] += hover - net(0.0, _HOVER_CLIMB_M_S)
    power[0, zero] = hover
    load = np.array([(net(v, 0.0, _LOAD_STEP) - net(v)) / (_LOAD_STEP - 1.0) for v in speeds])
    return PowerMap(mass_kg, speeds, climbs, power, load)


def rotor_energy_kj(aircraft: AircraftModel, inertia: float) -> float:
    """Kinetic energy of the main rotor at 100 % NR, 1/2 I Omega^2, kJ."""
    return 0.5 * inertia * aircraft.rotor.omega_rad_s**2 / 1000.0


def rotor_speed_history(
    time_s: FloatArray, required_kw: FloatArray, available_kw: float | FloatArray, energy_kj: float
) -> FloatArray:
    """NR fraction when the rotor energy covers the power deficit; capped at 100 %.

    ``available_kw`` is constant or one value per time point, held until the next point.
    Raises ConvergenceError when the rotor energy is used up.
    """
    e, nr = energy_kj, np.empty_like(time_s)
    avail = np.broadcast_to(available_kw, time_s.shape)
    for i in range(len(time_s)):
        nr[i] = math.sqrt(e / energy_kj)
        if i + 1 < len(time_s):
            e = min(energy_kj, e + (avail[i] - required_kw[i]) * (time_s[i + 1] - time_s[i]))
            if e <= 0.0:
                raise ConvergenceError(f"rotor energy used up {time_s[i]:.1f} s after the failure")
    return nr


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
    s_w, ds_w = _smoothstep(t, total - profile.flare_s, profile.flare_s)
    speed = profile.speed_m_s * (1.0 - s_u)
    accel = -profile.speed_m_s * ds_u
    sink = profile.sink_m_s - (profile.sink_m_s - profile.touchdown_sink_m_s) * s_w
    climb_accel = (profile.sink_m_s - profile.touchdown_sink_m_s) * ds_w
    height = np.concatenate(([0.0], np.cumsum(0.5 * (sink[1:] + sink[:-1]) * np.diff(t))))
    height = height[-1] - height
    table = power_map(aircraft, mass_kg)
    path = zip(speed, -sink, accel, climb_accel, strict=True)
    shaft = np.array([table.required_kw(*(float(x) for x in point)) for point in path])
    avail = net_shaft_kw(oei_kw)
    nr = rotor_speed_history(t, shaft, avail, rotor_energy_kj(aircraft, inertia))
    distance = float(np.sum(0.5 * (speed[1:] + speed[:-1]) * np.diff(t)))
    return LandingResult(t, speed, height, shaft, avail, nr, float(height[0]), distance)
