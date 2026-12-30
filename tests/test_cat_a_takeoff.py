"""Category A take-off paths: rules, limits, energy balance and invalid input."""

import math
from dataclasses import replace

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    CAT_A_CLEARANCE_M,
    CAT_A_CLIMB_200FT_M_S,
    CAT_A_CLIMB_1000FT_M_S,
    CAT_A_NR_FLOOR,
    CAT_A_SCREEN_M,
    G_M_S2,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.common.units import m_to_ft
from rotorcraft.core import cat_a_takeoff as cat
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.cat_a_takeoff import EnginePower, FlightState
from rotorcraft.core.oei import (
    LandingProfile,
    PowerMap,
    net_shaft_kw,
    power_map,
    rejected_landing,
    rotor_energy_kj,
    rotor_speed_history,
)

AIRCRAFT = AircraftModel()
BRIEF = EnginePower(2004.5, 1577.0, 3623.8)  # 137 % and 110 % MCP net, I = 11,101 kg m2
TDP = FlightState(0.0, 13.5, cat.DECK_CLIMB_M_S)  # Rev4.0 helideck TDP, M1


def flat_map(hover_kw: float = 1900.0, slope_kw: float = 45.0) -> PowerMap:
    """Hand-made map: power falls 20 kW per m/s and rises ``slope_kw`` per m/s of climb."""
    v, w = np.array([0.0, 20.0, 41.2]), np.linspace(-6.0, 9.0, 16)
    power = hover_kw - 20.0 * v[:, None] + slope_kw * w[None, :]
    return PowerMap(9000.0, v, w, power, np.full(3, 2000.0))


@pytest.fixture(scope="module")
def deck_map() -> PowerMap:
    """M1 take-off mass at the vessel."""
    return power_map(AIRCRAFT, 9170.9)


@pytest.fixture(scope="module")
def airport_map() -> PowerMap:
    """Maximum gross mass."""
    return power_map(AIRCRAFT, 9669.54)


# --- power map ---------------------------------------------------------------


def test_power_map_keeps_the_frozen_level_flight_model(deck_map):
    for speed in (0.0, 10.0, 24.0):
        frozen = net_shaft_kw(level_flight(AIRCRAFT, 9170.9, 0.0, speed).installed_kw)
        # Grid points: only float summation separates the two.
        assert deck_map.required_kw(speed, 0.0) == pytest.approx(frozen, rel=1e-12)


def test_hover_climb_power_follows_momentum_theory(deck_map):
    # Slow climb in hover: dP/dw = m g / 2 for the ideal rotor [Leishman2006, eq. 2.106 ff];
    # the forward model adds losses and the tail rotor, so 0.45 to 0.65 of m g w is accepted.
    weight_kw = 9170.9 * G_M_S2 / 1000.0
    up = deck_map.required_kw(0.0, 1.0) - deck_map.required_kw(0.0, 0.0)
    down = deck_map.required_kw(0.0, 0.0) - deck_map.required_kw(0.0, -1.0)
    assert 0.4 * weight_kw < down < up < 0.65 * weight_kw


def test_power_rises_with_climb_at_every_speed(deck_map):
    assert (np.diff(deck_map.power_kw, axis=1) > 0.0).all()
    assert (deck_map.load_kw > 0.0).all()


def test_manoeuvre_terms_by_hand():
    table = flat_map()
    n = math.hypot(1.0 + 1.0 / G_M_S2, 1.5 / G_M_S2)
    expected = (1900.0 - 200.0 + 90.0) + 2000.0 * (n - 1.0) + 9.0 * 10.0 * 1.5 + 9.0 * 2.0 * 1.0
    # Same closed form, float error only.
    assert table.required_kw(10.0, 2.0, 1.5, 1.0) == pytest.approx(expected, rel=1e-12)


@given(st.floats(0.0, 41.0), st.floats(-5.9, 8.9), st.floats(0.0, 1.5))
def test_climb_rate_inverts_required_power(speed, climb, accel):
    table = flat_map()
    power = table.required_kw(speed, climb, accel)
    # Linear map: the inverse is exact; 1e-9 m/s covers rounding.
    assert table.climb_m_s(speed, power, accel) == pytest.approx(climb, abs=1e-9)


@pytest.mark.parametrize(("speed", "climb"), [(-0.1, 0.0), (41.3, 0.0), (math.nan, 0.0)])
def test_power_map_refuses_speed_outside(speed, climb):
    with pytest.raises(ModelInputError, match="speed"):
        flat_map().required_kw(speed, climb)


@pytest.mark.parametrize("climb", [-6.1, 9.1, math.nan])
def test_power_map_refuses_climb_outside(climb):
    with pytest.raises(ModelInputError, match="climb"):
        flat_map().required_kw(5.0, climb)


# --- rotor energy ------------------------------------------------------------


def test_rotor_energy_by_hand():
    # 1/2 * 11,101 kg m2 * (244 rpm * 2 pi / 60)^2 = 3,623.8 kJ; 0.1 kJ from the rounding.
    assert rotor_energy_kj(AIRCRAFT, 11_101.0) == pytest.approx(3623.8, abs=0.1)


def test_rotor_speed_history_constant_deficit():
    t = np.linspace(0.0, 5.0, 51)
    nr = rotor_speed_history(t, np.full(51, 1100.0), 1000.0, 2000.0)
    # 100 kW over 5 s takes 500 of 2,000 kJ: NR = sqrt(0.75); rounding only.
    assert nr[-1] == pytest.approx(math.sqrt(0.75), rel=1e-12)
    assert rotor_speed_history(t, np.full(51, 900.0), 1000.0, 2000.0).max() == 1.0


def test_rotor_speed_history_refuses_empty_rotor():
    with pytest.raises(ConvergenceError, match="used up"):
        rotor_speed_history(np.linspace(0.0, 5.0, 51), np.full(51, 2000.0), 1000.0, 2000.0)


# --- landing: regression of the descent credit --------------------------------


def test_landing_does_not_overstate_the_descent_credit():
    # Until 0.23 the landing took 1.12 m g w off the power near hover, about twice the value
    # of momentum theory, and left the flare out, so NR stayed at 100 %.
    res = rejected_landing(AIRCRAFT, 9202.0, 2111.5, 11_101.0, LandingProfile())
    hover = net_shaft_kw(level_flight(AIRCRAFT, 9202.0, 0.0, 0.0).installed_kw)
    credit = hover - res.required_kw[-1]
    assert 0.0 < credit < 0.65 * 9202.0 * G_M_S2 * 0.75 / 1000.0
    assert CAT_A_NR_FLOOR < res.nr_min < 0.99


# --- continued flight ----------------------------------------------------------


def test_continued_flight_from_the_deck_meets_the_rules(deck_map):
    path = cat.fly_away(deck_map, TDP, BRIEF)
    assert path.height_m[-1] == pytest.approx(cat.END_HEIGHT_M, abs=0.5)  # one time step
    assert cat.deck_clearance_m(path) >= CAT_A_CLEARANCE_M
    assert path.nr_min >= CAT_A_NR_FLOOR
    assert path.speed_m_s.max() <= cat.V_CLIMB_M_S
    assert (np.diff(path.distance_m) >= 0.0).all()


def test_controls_are_held_during_the_recognition_time(deck_map):
    path = cat.fly_away(deck_map, TDP, BRIEF)
    held = path.time_s < 1.0 - 1e-9
    assert (path.speed_m_s[held] == 0.0).all()
    assert (path.climb_m_s[held] == cat.DECK_CLIMB_M_S).all()


def test_power_steps_down_after_30_seconds():
    assert BRIEF.at(29.99) == BRIEF.limited_kw
    assert BRIEF.at(30.0) == BRIEF.sustained_kw


def test_continued_flight_energy_balance(deck_map):
    """Engine work + rotor energy given up = work asked for, while NR is below 100 %."""
    path = cat.fly_away(deck_map, TDP, BRIEF)
    end = int(np.argmin(path.nr))
    dt = np.diff(path.time_s[: end + 1])
    asked = float(np.sum(path.required_kw[:end] * dt))
    supplied = float(np.sum(BRIEF.limited_kw * dt))
    drawn = BRIEF.rotor_energy_kj * (1.0 - path.nr_min**2)
    # A rotor at 100 % cannot store more, so the drawn energy is at least the deficit.
    assert drawn >= asked - supplied - 1e-6
    assert drawn > 0.0


@settings(max_examples=15, deadline=None)
@given(st.floats(1500.0, 2200.0), st.floats(5.0, 200.0))
def test_more_power_never_loses_more_height(power, extra):
    table = flat_map(2000.0)
    low, high = (
        cat.fly_away(table, TDP, EnginePower(p, 1800.0, 3743.0)).height_min_m
        for p in (power, power + extra)
    )
    assert high >= low - 1e-9


def test_heavier_aircraft_loses_more_height(deck_map, airport_map):
    light, heavy = (cat.fly_away(m, TDP, BRIEF).height_min_m for m in (deck_map, airport_map))
    assert heavy < light


def test_continued_flight_time_step(deck_map, monkeypatch):
    coarse = cat.fly_away(deck_map, TDP, BRIEF)
    monkeypatch.setattr(cat, "_STEP_S", 0.0125)
    fine = cat.fly_away(deck_map, TDP, BRIEF)
    # A quarter of the step moves the lowest height by less than 0.15 m, 2 % of the TDP height.
    assert fine.height_min_m == pytest.approx(coarse.height_min_m, abs=0.15)
    assert fine.nr_min == pytest.approx(coarse.nr_min, abs=0.002)


def test_continued_flight_fails_without_climb_power():
    with pytest.raises(SizingError, match="five minutes"):
        cat.fly_away(flat_map(2400.0, 200.0), TDP, EnginePower(1920.0, 1920.0, 3743.0))


def test_continued_flight_raises_when_the_rotor_stops():
    with pytest.raises(ConvergenceError, match="used up"):
        cat.fly_away(flat_map(6000.0), TDP, EnginePower(500.0, 500.0, 300.0))


# --- rejected take-off -----------------------------------------------------------


@settings(max_examples=40, deadline=None)
@given(st.floats(0.5, 30.0), st.floats(0.0, 1.5), st.floats(0.0, 12.0))
def test_rejected_takeoff_ends_on_the_surface(height, climb, speed):
    # Below 1.1 m there is no time to slow down to 10 m/s; the next test but one checks the error.
    assume(speed <= 10.0 or height >= 1.1)
    path = cat.rejected_takeoff(
        flat_map(1500.0), FlightState(speed, height, climb), BRIEF, min(speed, 10.0)
    )
    # Trapezoid rule on straight segments with knots between grid points: under 1 cm.
    assert path.height_m[-1] == pytest.approx(0.0, abs=0.01)
    assert path.climb_m_s[-1] == pytest.approx(-cat.TOUCHDOWN_SINK_M_S, rel=1e-12)
    assert path.climb_m_s.min() >= -cat.MAX_SINK_M_S - 1e-12
    assert path.speed_m_s[-1] == pytest.approx(min(speed, 10.0), rel=1e-12)


def test_rejected_takeoff_from_the_tdp_keeps_rotor_speed(deck_map, airport_map):
    deck = cat.rejected_takeoff(deck_map, TDP, BRIEF, 0.0)
    runway = cat.rejected_takeoff(airport_map, FlightState(14.0, 10.0, 0.0), BRIEF, 10.0)
    assert min(deck.nr_min, runway.nr_min) > CAT_A_NR_FLOOR
    assert deck.distance_m[-1] == 0.0


def test_rejected_takeoff_refuses_impossible_paths():
    with pytest.raises(ModelInputError, match="too low"):
        cat.rejected_takeoff(flat_map(), FlightState(0.0, 0.0, 0.0), BRIEF, 0.0)
    with pytest.raises(SizingError, match="too short"):
        cat.rejected_takeoff(flat_map(1500.0), FlightState(24.0, 2.0, 0.0), BRIEF, 0.0)
    with pytest.raises(SizingError, match="too short"):
        cat.rejected_takeoff(flat_map(1500.0), FlightState(12.0, 1.0, 0.0), BRIEF, 10.0)


# --- decision points --------------------------------------------------------------


def test_runway_decision_speed_is_the_lowest_safe_one(airport_map):
    speed, all_safe = cat.runway_decision_speed_m_s(airport_map, BRIEF)
    assert (speed, all_safe) == (17.0, True)
    at = cat.fly_away(airport_map, FlightState(speed, 10.0, 0.0), BRIEF)
    assert at.height_min_m >= CAT_A_CLEARANCE_M
    # Continued flight already works from 10.5 m/s, but the steeper climb before that TDP leaves
    # 88.4 % rotor speed after an earlier failure (ADR 0034). At 244 rpm the rotor holds 3 % less
    # energy than in Rev3.9, which moved this speed from 14.0 m/s (ADR 0037).
    assert min(_rejections(airport_map, BRIEF, 10.5)) < CAT_A_NR_FLOOR
    limit = CAT_A_NR_FLOOR + 0.003  # time-step error, see the smaller-step test
    assert min(_rejections(airport_map, BRIEF, speed - 0.5)) < limit
    assert min(_rejections(airport_map, BRIEF, speed)) >= limit


def test_runway_decision_speed_without_safe_rejections_is_the_continued_flight_one(airport_map):
    weak = replace(BRIEF, limited_kw=1784.0)  # certificate rating, net
    speed, all_safe = cat.runway_decision_speed_m_s(airport_map, weak)
    assert not all_safe
    at = cat.fly_away(airport_map, FlightState(speed, 10.0, 0.0), weak)
    below = cat.fly_away(airport_map, FlightState(speed - 0.5, 10.0, 0.0), weak)
    assert below.height_min_m < CAT_A_CLEARANCE_M <= at.height_min_m


def test_deck_decision_height_is_the_lowest_safe_one(deck_map):
    height, all_safe = cat.deck_decision_height_m(deck_map, BRIEF)
    assert all_safe
    low = FlightState(0.0, height - 0.5, cat.DECK_CLIMB_M_S)
    assert cat.deck_clearance_m(cat.fly_away(deck_map, low, BRIEF)) < CAT_A_CLEARANCE_M


def test_decision_points_do_not_exist_for_a_weak_engine():
    weak = EnginePower(1700.0, 1700.0, 3743.0)
    table = flat_map(2600.0)
    with pytest.raises(SizingError, match="runway"):
        cat.runway_decision_speed_m_s(table, weak)
    with pytest.raises(SizingError, match="helideck"):
        cat.deck_decision_height_m(table, weak)


def test_rejection_that_stops_the_rotor_is_unsafe():
    start = FlightState(5.0, 10.0, 0.0)
    weak = EnginePower(1.0, 1.0, 100.0)  # almost no power and little stored energy
    with pytest.raises(ConvergenceError):
        cat.rejected_takeoff(flat_map(), start, weak, 5.0)
    assert not cat._rejection_is_safe(flat_map(), start, weak)
    fast = FlightState(24.0, 2.0, 0.0)  # no time to slow down to the run-on speed
    assert not cat._rejection_is_safe(flat_map(1500.0), fast, BRIEF)


def test_deck_clearance_by_hand():
    x = np.array([0.0, 10.0, 20.0, 30.0])
    flat = np.ones(4)
    path = cat.Path(x, x, np.array([9.0, 6.0, 5.0, -8.0]), flat, flat, flat, flat)
    # 30 m is past D/2 + tail arm + tail radius = 10.44 + 10.20 + 1.69 = 22.33 m, so 5 m counts;
    # the nose wheels are 6.85 - 1.95 = 4.90 m ahead of the hub: 4.90 sin(atan(1.5/9.80665)).
    drop = 4.90 * 1.5 / math.hypot(1.5, G_M_S2)
    assert cat.deck_clearance_m(path) == pytest.approx(5.0 - drop, abs=1e-9)  # rounding


def test_takeoff_distance_ends_where_the_climb_is_established():
    """29.61(a): speed and height must hold; a later dip of the climb rate does not count."""
    x = np.array([0.0, 50.0, 100.0, 150.0, 200.0, 250.0])
    ones = np.ones(6)
    height = np.array([12.0, 9.0, 11.0, 12.0, 60.0, 59.9])  # the first 12 m does not hold
    speed = np.full(6, cat.V_TOSS_M_S)
    climb = np.array([1.0, 1.0, 0.0, 2.0, 1.0, -0.1])  # still level at 100 m, dip at the end
    path = cat.Path(x, x, height, speed, climb, ones, ones)
    assert cat.takeoff_distance_m(path) == 150.0
    slow = cat.Path(x, x, height, 0.98 * speed, climb, ones, ones)
    level = cat.Path(x, x, height, speed, 0.0 * climb, ones, ones)
    for never in (slow, level):
        with pytest.raises(SizingError):
            cat.takeoff_distance_m(never)


def test_path_index_where():
    x = np.arange(4.0)
    path = cat.Path(x, x, x, x, x, x, x)
    assert path.index_where(np.array([True, False, True, True])) == 2
    assert path.index_where(np.ones(4, dtype=bool)) == 0
    with pytest.raises(SizingError):
        path.index_where(np.array([True, True, True, False]))


def test_normal_takeoff_path():
    x, h, v, w = cat.normal_takeoff(9.5)
    assert x[-1] == pytest.approx(9.5**2 / 3.0)  # V^2 / (2 a) with a = 1.5 m/s2
    assert (h[0], h[-1], v[0], v[-1]) == (cat.RUNWAY_HOVER_M, cat.RUNWAY_TDP_HEIGHT_M, 0.0, 9.5)
    # The climb rate is the time derivative of the height: dh/dt = dh/dV a. Central differences on
    # 41 points of this cubic are off by h''' dV^2 / 6 = 0.0017 m/s.
    np.testing.assert_allclose(w[1:-1], np.gradient(h, v)[1:-1] * 1.5, rtol=0.0, atol=0.002)
    assert (w[0], w[-1]) == (0.0, 0.0)
    assert w[20] == pytest.approx(6.0 * 8.5 * 0.25 * 1.5 / 9.5)  # by hand at half the speed: 2.01
    with pytest.raises(ModelInputError):
        cat.normal_takeoff(0.0)


def _rejections(table: PowerMap, power: EnginePower, speed: float) -> list[float]:
    _, h, v, w = cat.normal_takeoff(speed)
    starts = [FlightState(*map(float, s)) for s in zip(v, h, w, strict=True)]
    return [cat.rejected_takeoff(table, s, power, min(s.speed_m_s, 10.0)).nr_min for s in starts]


def test_earlier_runway_failures_start_with_the_climb_rate(airport_map):
    # Regression: the climb rate at the failure was set to zero, which gave 1 % more.
    lowest = min(_rejections(airport_map, BRIEF, 17.0))
    assert lowest == pytest.approx(0.904, abs=0.001)  # regression value, three decimals
    _, h, v, _ = cat.normal_takeoff(17.0)
    level = [FlightState(float(a), float(b), 0.0) for a, b in zip(v, h, strict=True)]
    still = [cat.rejected_takeoff(airport_map, s, BRIEF, min(s.speed_m_s, 10.0)) for s in level]
    assert min(p.nr_min for p in still) > lowest + 0.005


def test_rejection_margin_holds_with_a_smaller_time_step(airport_map, monkeypatch):
    coarse = min(_rejections(airport_map, BRIEF, 17.0))
    monkeypatch.setattr(cat, "_STEP_S", 0.0125)
    fine = min(_rejections(airport_map, BRIEF, 17.0))
    assert fine > CAT_A_NR_FLOOR
    assert fine == pytest.approx(coarse, abs=cat._NR_STEP_ERROR)


@pytest.mark.parametrize("limited_s", [1.0, 1.02, 3.0])  # on a step, inside a step, later
def test_rejection_loses_the_30_second_power_when_the_time_ends(limited_s):
    power = EnginePower(2000.0, 1000.0, 1e6, limited_s)
    table, start = flat_map(2600.0), FlightState(5.0, 10.0, 0.0)  # always needs more than 2,000 kW
    path = cat.rejected_takeoff(table, start, power, 5.0)
    full = cat.rejected_takeoff(table, start, replace(power, limited_s=99.0), 5.0)
    lost = (full.nr[-1] ** 2 - path.nr[-1] ** 2) * power.rotor_energy_kj
    late = path.time_s[-1] - limited_s
    # Explicit step: the change comes up to one step late, 0.05 s of 1,000 kW.
    assert full.nr[1:].max() < 1.0  # never capped, so the energy difference is exact
    assert 1000.0 * (late - 0.05) - 1.0 <= lost <= 1000.0 * late + 1.0


# --- input and rule constants --------------------------------------------------------


@pytest.mark.parametrize(
    "state", [(-1.0, 5.0, 0.0), (0.0, -0.1, 0.0), (0.0, 5.0, math.inf), (math.nan, 5.0, 0.0)]
)
def test_flight_state_refuses_invalid_values(state):
    with pytest.raises(ModelInputError):
        FlightState(*state)


@pytest.mark.parametrize("index", range(4))
def test_engine_power_refuses_zero(index):
    values = [2000.0, 1500.0, 3700.0, 30.0]
    values[index] = 0.0
    with pytest.raises(ModelInputError):
        EnginePower(*values)


def test_rule_constants_match_the_regulation():
    # 14 CFR 29.59, 29.61 and 29.67 in feet and ft/min; the constants are exact conversions.
    pairs = {
        15.0: CAT_A_CLEARANCE_M,
        35.0: CAT_A_SCREEN_M,
        200.0: cat.SEGMENT_HEIGHT_M,
        1000.0: cat.END_HEIGHT_M,
        100.0: 60.0 * CAT_A_CLIMB_200FT_M_S,
        150.0: 60.0 * CAT_A_CLIMB_1000FT_M_S,
    }
    for feet, value in pairs.items():
        assert m_to_ft(value) == pytest.approx(feet, rel=1e-12)
