"""Category A take-off: continued and rejected take-off paths after an engine failure (SI).

Point mass in the vertical plane, no wind, no ground effect. Requirements:
14 CFR 29.53-29.62, 29.67 and 29.85 [CFR14Part29]; ratings and the touchdown
sink limit: [BellVFS2026RFP, §2.4 and DDN 6].

* **Continued flight** (``fly_away``). The controls are held for the
  recognition time. Then the aircraft accelerates at a chosen rate and takes
  the climb rate that the rest of the one-engine power allows,

      P(V, w) + S (n - 1) + m V V' + m w w' + dE_R/dt = P_avail,

  with the terms of ``oei.PowerMap``. The descent below the start height
  follows from this balance; it is not prescribed.
* **Rejected take-off** (``rejected_takeoff``). The path is prescribed
  (deceleration, descent, flare) and the rotor speed is the result, as for
  the landing (``oei.rejected_landing``).

Two procedures: a rolling take-off from the runway and a vertical take-off
from the helideck. Each decision point (TDP) is the lowest one on a grid
that meets the path rules. On the runway a faster TDP also makes the earlier
climb less steep, so the search includes the rejections from there (ADR 0034).
The engine fails at the TDP and the pilot reacts after the recognition time; in
29.55 the TDP is the end of that time.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from rotorcraft.common.constants import (
    CAT_A_CLEARANCE_M,
    CAT_A_NR_FLOOR,
    CAT_A_SCREEN_M,
    D_VALUE_LIMIT_M,
    G_M_S2,
    MAIN_GEAR_X_M,
    MR_HUB_STATION_M,
    OEI_RECOGNITION_S,
    TAIL_ARM_M,
    TAIL_DIAMETER_M,
    WHEELBASE_M,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.oei import PowerMap, rotor_speed_history

__all__ = [
    "ACCEL_M_S2",
    "DECK_CLIMB_M_S",
    "RUNWAY_TDP_HEIGHT_M",
    "TOUCHDOWN_SPEED_M_S",
    "V_CLIMB_M_S",
    "V_TOSS_M_S",
    "EnginePower",
    "FlightState",
    "Path",
    "deck_clearance_m",
    "deck_decision_height_m",
    "fly_away",
    "normal_takeoff",
    "rejected_takeoff",
    "runway_decision_speed_m_s",
    "takeoff_distance_m",
]

ACCEL_M_S2 = 1.5  # forward acceleration and deceleration, 8.7 deg of tilt, team choice
CLIMB_ACCEL_M_S2 = 1.2  # speed-up along the 200 ft segment, team choice
V_TOSS_M_S = 24.0  # take-off safety speed, equal to the LDP speed, team choice
V_CLIMB_M_S = 41.0  # final climb speed (80 kt), near the best climb speed
SEGMENT_HEIGHT_M = 60.96  # 200 ft [CFR14Part29, 29.59(b)]
END_HEIGHT_M = 304.8  # 1,000 ft [CFR14Part29, 29.59(a)]
RUNWAY_HOVER_M = 1.5  # wheel height at the start of the runway acceleration, team choice
RUNWAY_TDP_HEIGHT_M = 10.0  # wheel height at the runway TDP, team choice
DECK_CLIMB_M_S = 1.5  # vertical climb from the helideck (300 ft/min), team choice
TOUCHDOWN_SPEED_M_S = 10.0  # largest run-on speed on the runway (19 kt), team choice
TOUCHDOWN_SINK_M_S = 0.75  # as in the landing profile, limit 0.9144
MAX_SINK_M_S = 2.5  # rejected take-off (500 ft/min), team choice
_VERTICAL_ACCEL_M_S2 = 1.5  # largest change of climb rate, load factor 1 +- 0.15
_NR_STEP_ERROR = 0.003  # the explicit rotor speed step reads up to 0.3 % too high
_LAG_S = 1.0  # time scale of the climb-rate and rotor-speed control
_STEP_S = 0.05
_MAX_TIME_S = 300.0  # the 5-minute rating ends


@dataclass(frozen=True)
class FlightState:
    """Speed, wheel height above the take-off surface and climb rate at the failure (SI)."""

    speed_m_s: float
    height_m: float
    climb_m_s: float

    def __post_init__(self) -> None:
        """Refuse a point below the surface, a negative speed or a non-finite value."""
        values = (self.speed_m_s, self.height_m, self.climb_m_s)
        if not all(math.isfinite(v) for v in values) or min(values[:2]) < 0.0:
            raise ModelInputError(f"invalid flight state {values}")


@dataclass(frozen=True)
class EnginePower:
    """Net power of the remaining engine and rotor energy.

    ``limited_kw`` holds for ``limited_s`` after the failure (30-s rating), then
    ``sustained_kw`` (5-min rating, 110 % MCP: below the 2-min rating of 126.3 % MCP in DDN 6 of
    Brief Rev. 2, so the paths are conservative).
    """

    limited_kw: float
    sustained_kw: float
    rotor_energy_kj: float
    limited_s: float = 30.0

    def __post_init__(self) -> None:
        """All values positive."""
        if min(self.limited_kw, self.sustained_kw, self.rotor_energy_kj, self.limited_s) <= 0.0:
            raise ModelInputError(f"engine power and rotor energy must be positive: {self}")

    def at(self, time_s: float) -> float:
        """Net power at a time after the failure, kW."""
        return self.limited_kw if time_s < self.limited_s else self.sustained_kw


@dataclass(frozen=True)
class Path:
    """Time history of one path; time and distance start at the engine failure."""

    time_s: FloatArray
    distance_m: FloatArray
    height_m: FloatArray
    speed_m_s: FloatArray
    climb_m_s: FloatArray
    required_kw: FloatArray
    nr: FloatArray

    @property
    def nr_min(self) -> float:
        """Lowest rotor speed, fraction."""
        return float(np.min(self.nr))

    @property
    def height_min_m(self) -> float:
        """Lowest wheel height, m."""
        return float(np.min(self.height_m))

    def index_where(self, reached: NDArray[np.bool_]) -> int:
        """First index from which a condition holds to the end; raises SizingError if none."""
        failed = np.flatnonzero(~reached)
        first = 0 if failed.size == 0 else int(failed[-1]) + 1
        if first >= len(self.time_s):
            raise SizingError("the path never reaches the required condition")
        return first


def fly_away(table: PowerMap, start: FlightState, power: EnginePower) -> Path:
    """Continued flight to 1,000 ft: V_TOSS to 200 ft, then the final climb speed.

    Raises SizingError when the aircraft does not reach 1,000 ft within five minutes,
    and ConvergenceError when the rotor energy is used up.
    """
    t, x, h = 0.0, 0.0, start.height_m
    v, w, energy = start.speed_m_s, start.climb_m_s, power.rotor_energy_kj
    rows = []
    while h < END_HEIGHT_M:
        avail = power.at(t)
        a = wdot = 0.0
        if t >= OEI_RECOGNITION_S:
            high = h >= SEGMENT_HEIGHT_M
            limit, target = (CLIMB_ACCEL_M_S2, V_CLIMB_M_S) if high else (ACCEL_M_S2, V_TOSS_M_S)
            a = min(limit, max(0.0, target - v) / _LAG_S)
            recover = (power.rotor_energy_kj - energy) / _LAG_S
            goal = table.climb_m_s(v, avail - recover, a)
            wdot = float(np.clip((goal - w) / _LAG_S, -_VERTICAL_ACCEL_M_S2, _VERTICAL_ACCEL_M_S2))
        need = table.required_kw(v, w, a, wdot)
        rows.append((t, x, h, v, w, need, math.sqrt(energy / power.rotor_energy_kj)))
        energy = min(power.rotor_energy_kj, energy + (avail - need) * _STEP_S)
        if energy <= 0.0:
            raise ConvergenceError(f"rotor energy used up {t:.1f} s after the failure")
        if t > _MAX_TIME_S:
            raise SizingError(f"height {h:.0f} m after five minutes, 1,000 ft not reached")
        x += (v + 0.5 * a * _STEP_S) * _STEP_S
        h += (w + 0.5 * wdot * _STEP_S) * _STEP_S
        v, w, t = v + a * _STEP_S, w + wdot * _STEP_S, t + _STEP_S
    return Path(*np.array(rows).T)


def rejected_takeoff(
    table: PowerMap, start: FlightState, power: EnginePower, touchdown_speed_m_s: float
) -> Path:
    """Return to the surface: controls held, push over, steady descent, flare, touchdown.

    The climb rate changes at +-0.15 g. The descent rate w_s follows from the height,
    w_s^2 = A (h + w0 t_r) + (w0^2 + w_td^2) / 2, and is held at ``MAX_SINK_M_S`` from
    greater heights. Raises SizingError when the time is too short to slow down.
    """
    w0, wtd, acc = start.climb_m_s, TOUCHDOWN_SINK_M_S, _VERTICAL_ACCEL_M_S2
    height = start.height_m + w0 * OEI_RECOGNITION_S
    ends = (w0**2 + wtd**2) / 2.0
    sink = min(MAX_SINK_M_S, math.sqrt(max(0.0, acc * height + ends)))
    if sink < wtd:
        raise ModelInputError(f"height {start.height_m} m is too low for the rejected take-off")
    hold = (height + (ends - sink**2) / acc) / sink
    phases = [0.0, OEI_RECOGNITION_S, (w0 + sink) / acc, hold, (sink - wtd) / acc]
    knots = np.cumsum(phases)
    slow_s = float(knots[-1]) - OEI_RECOGNITION_S
    slow = max(0.0, start.speed_m_s - touchdown_speed_m_s)
    if slow > ACCEL_M_S2 * slow_s:
        raise SizingError(f"{slow_s:.1f} s is too short to slow down by {slow:.1f} m/s")
    t = np.linspace(0.0, knots[-1], math.ceil(knots[-1] / _STEP_S) + 1)
    w = np.interp(t, knots, [w0, w0, -sink, -sink, -wtd])
    v = np.interp(t, knots[[1, 4]], [start.speed_m_s, start.speed_m_s - slow])
    path = zip(v, w, np.gradient(v, t), np.gradient(w, t), strict=True)
    need = np.array([table.required_kw(*(float(q) for q in point)) for point in path])
    avail = np.array([power.at(float(q)) for q in t])
    nr = rotor_speed_history(t, need, avail, power.rotor_energy_kj)
    return Path(t, _integral(v, t), start.height_m + _integral(w, t), v, w, need, nr)


def _integral(rate: FloatArray, t: FloatArray) -> FloatArray:
    """Cumulative trapezoid integral that starts at zero."""
    return np.concatenate(([0.0], np.cumsum(0.5 * (rate[1:] + rate[:-1]) * np.diff(t))))


def normal_takeoff(speed_m_s: float) -> tuple[FloatArray, FloatArray, FloatArray, FloatArray]:
    """Runway path with both engines up to a speed: distance, height, speed, climb rate (SI).

    Constant acceleration; the wheel height rises from the hover height to the TDP height
    with zero climb rate at both ends.
    """
    if speed_m_s <= 0.0:
        raise ModelInputError(f"decision speed must be positive, got {speed_m_s}")
    v = np.linspace(0.0, speed_m_s, 41)
    q = v / speed_m_s
    rise = RUNWAY_TDP_HEIGHT_M - RUNWAY_HOVER_M
    h = RUNWAY_HOVER_M + rise * q * q * (3.0 - 2.0 * q)
    w = 6.0 * rise * q * (1.0 - q) * ACCEL_M_S2 / speed_m_s  # dh/dt = dh/dq a / V_TDP
    return v * v / (2.0 * ACCEL_M_S2), h, v, w


def takeoff_distance_m(path: Path) -> float:
    """Distance from the engine failure to the end of the runway take-off, m.

    The end is the first point from which the height stays above 35 ft and the speed at
    V_TOSS, and where the climb rate is positive [CFR14Part29, 29.61(a)]. The rule asks for
    an established climb, not for one that never dips while the aircraft speeds up later.
    """
    # 1 % of V_TOSS: the speed control reaches it asymptotically.
    held = path.index_where(
        (path.speed_m_s >= 0.99 * V_TOSS_M_S) & (path.height_m >= CAT_A_SCREEN_M)
    )
    climbing = np.flatnonzero(path.climb_m_s[held:] > 0.0)
    if climbing.size == 0:
        raise SizingError("no climb after the take-off safety speed is reached")
    return float(path.distance_m[held + climbing[0]])


def deck_clearance_m(path: Path) -> float:
    """Smallest gap between the nose wheels and the deck edge height while over the edge, m.

    The hub starts above the deck centre and the edge is half the largest D-value ahead. The
    interval ends when the tail rotor has passed the edge; the nose wheels are lowered by the
    forward tilt atan(a / g) [CFR14Part29, 29.60(a)(2)].
    """
    nose_arm = MR_HUB_STATION_M - (MAIN_GEAR_X_M - WHEELBASE_M)
    over = path.distance_m <= D_VALUE_LIMIT_M / 2.0 + TAIL_ARM_M + TAIL_DIAMETER_M / 2.0
    nose_drop = nose_arm * math.sin(math.atan(ACCEL_M_S2 / G_M_S2))
    return float(np.min(path.height_m[over])) - nose_drop


def _rejection_is_safe(table: PowerMap, start: FlightState, power: EnginePower) -> bool:
    """Rejected take-off that keeps the rotor speed above the floor, runway or deck."""
    speed = min(start.speed_m_s, TOUCHDOWN_SPEED_M_S)
    try:
        path = rejected_takeoff(table, start, power, speed)
    except (ConvergenceError, SizingError):  # the rotor stops or no time to slow down: unsafe
        return False
    return path.nr_min >= CAT_A_NR_FLOOR + _NR_STEP_ERROR


def _continues_safely(
    table: PowerMap, start: FlightState, power: EnginePower, gap_m: Callable[[Path], float]
) -> bool:
    """Continued take-off with 15 ft of clearance and the rotor speed above the floor."""
    try:
        path = fly_away(table, start, power)
    except (ConvergenceError, SizingError):  # rotor stops or no climb: not a decision point
        return False
    return gap_m(path) >= CAT_A_CLEARANCE_M and path.nr_min >= CAT_A_NR_FLOOR


def runway_decision_speed_m_s(table: PowerMap, power: EnginePower) -> tuple[float, bool]:
    """Lowest runway TDP speed, m/s, and whether every earlier failure can be rejected.

    From the TDP the wheels must stay 15 ft above the runway [CFR14Part29, 29.59(c)] and the
    rotor speed above the floor. If no speed also allows every earlier rejection, the lowest one
    for continued flight is returned with False. Grid 0.5 m/s; raises SizingError if no speed up
    to V_TOSS works.
    """
    lowest = None
    for speed in map(float, np.arange(4.0, V_TOSS_M_S + 0.1, 0.5)):
        start = FlightState(speed, RUNWAY_TDP_HEIGHT_M, 0.0)
        if not _continues_safely(table, start, power, lambda path: path.height_min_m):
            continue
        _, height, v, climb = normal_takeoff(speed)
        earlier = (
            FlightState(float(a), float(h), float(w))
            for a, h, w in zip(v, height, climb, strict=True)
        )
        if all(_rejection_is_safe(table, q, power) for q in earlier):
            return speed, True
        lowest = speed if lowest is None else lowest
    if lowest is None:
        raise SizingError(f"no runway decision speed up to {V_TOSS_M_S} m/s")
    return lowest, False


def deck_decision_height_m(table: PowerMap, power: EnginePower) -> tuple[float, bool]:
    """Lowest helideck TDP height, m, and whether every earlier failure can be rejected.

    From the TDP the aircraft must clear the deck edge by 15 ft [CFR14Part29, 29.60(a)(2)].
    Grid 0.5 m; raises SizingError if no height up to 40 m works.
    """
    earlier: list[FlightState] = []
    for height in np.arange(1.0, 40.1, 0.5):
        earlier.append(FlightState(0.0, float(height), DECK_CLIMB_M_S))
        if _continues_safely(table, earlier[-1], power, deck_clearance_m):
            return float(height), all(_rejection_is_safe(table, q, power) for q in earlier)
    raise SizingError("no helideck decision height up to 40 m")
