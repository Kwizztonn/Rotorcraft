"""Limits of the models: no trim solution, short radius, strong wind, invalid input, engine mass."""

import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    CT7_8A6_DRY_MASS_KG,
    KNOT_M_S,
    RESERVE_ALTITUDE_M,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError, SizingError
from rotorcraft.core import advance_ratio, envelope, forward, point_performance, sizing
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.engine import EngineSpec, Powerplant
from rotorcraft.core.envelope import radius_payload, speed_altitude_envelope
from rotorcraft.core.mission import Conditions, MissionModel, fly_mission
from rotorcraft.core.performance import (
    GRID_MASSES_KG,
    GRID_SPEEDS_M_S,
    PowerGrid,
    SpeedSchedule,
)
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.sizing import (
    Design,
    SizedDesign,
    empty_mass_kg,
    mass_groups,
    size_design,
)

MASS, SPEED = np.meshgrid(GRID_MASSES_KG, GRID_SPEEDS_M_S / KNOT_M_S, indexing="ij")
# Hand-made bucket curve, kW: minimum at 80 kt, 1,000 kW at 9,000 kg, close to the real aircraft.
BUCKET_KW = 1000.0 * MASS / 9000.0 + 0.11 * (SPEED - 80.0) ** 2


def grid(altitude_m: float, table_kw=BUCKET_KW, converged=None) -> PowerGrid:
    ok = np.ones_like(table_kw, dtype=bool) if converged is None else converged
    return PowerGrid(altitude_m, table_kw, ok)


def model(table_kw=BUCKET_KW) -> MissionModel:
    pair = (grid(RESERVE_ALTITUDE_M, table_kw), grid(CRUISE_ALTITUDE_M, table_kw))
    return MissionModel(6354.0, Powerplant(), *pair)


# --- rotor states without a trim solution -----------------------------------------------


def test_max_speed_needs_a_solved_point_on_both_sides():
    speed = np.array([50.0, 60.0, 70.0])
    # 70 m/s has no trim solution: there is no crossing to interpolate.
    assert point_performance.max_speed_m_s(speed, np.array([1.0, 2.0, math.nan]), 3.0) is None
    # The crossing lies between two solved points, so the last one does not matter.
    solved = point_performance.max_speed_m_s(speed, np.array([1.0, 4.0, math.nan]), 3.0)
    assert solved == pytest.approx(50.0 + 10.0 * 2.0 / 3.0)


def test_grid_refuses_a_power_from_an_unsolved_node():
    ok = np.ones_like(BUCKET_KW, dtype=bool)
    ok[-1, -1] = False
    table = grid(CRUISE_ALTITUDE_M, converged=ok)
    m, v = GRID_MASSES_KG, GRID_SPEEDS_M_S
    assert table.power_kw(m[-2], v[-2]) == pytest.approx(BUCKET_KW[-2, -2])
    with pytest.raises(ConvergenceError, match="no rotor trim"):
        table.power_kw(0.5 * (m[-1] + m[-2]), 0.5 * (v[-1] + v[-2]))


def test_power_curve_refuses_an_unsolved_point(monkeypatch):
    real = point_performance.level_flight

    def unsolved(*args):
        state = real(*args)
        return replace(state, rotor=replace(state.rotor, converged=False))

    monkeypatch.setattr(point_performance, "level_flight", unsolved)
    monkeypatch.setattr(point_performance, "_CURVE_KT", np.array([60.0, 80.0]))
    with pytest.raises(ConvergenceError, match="60 kt"):
        point_performance._curve(AircraftModel(), Powerplant(), 9600.0, 0.0)


@pytest.mark.slow
def test_no_power_limited_speed_without_a_trim_solution(baseline: SizedDesign, monkeypatch):
    # Regression: 4,000 m gave 173.4 kt and 4,500 m gave 169.3 kt from points where the rotor
    # misses 227 N and 1,118 N of force (Rev3.9). At 244 rpm the rotor ends before the power
    # already at 3,500 m. Coarse grid around the crossing: 7 of 91 speeds.
    monkeypatch.setattr(
        envelope, "_ENVELOPE_KT", np.array([100.0, 150.0, 172.0, 178.0, 180.0, 182.0, 184.0])
    )
    low, high, top = speed_altitude_envelope(baseline, [3000.0, 3500.0, 4000.0])
    assert low["vmax_power_kt"] == pytest.approx(181.4, abs=0.1)  # printed with 0.1 kt
    assert high["vmax_power_kt"] is None and top["vmax_power_kt"] is None
    assert [r["trim_kt"] for r in (low, high, top)] == [184.0, 172.0, 150.0]


# --- radius shorter than climb and descent ----------------------------------------------


def test_short_radius_is_refused():
    # Regression: 25 km gave a cruise of -25 km that returned about 100 kg of fuel.
    with pytest.raises(SizingError, match="shorter than the climb and the descent"):
        fly_mission(model(), 25_000.0, 16, 1000.0, Conditions())


@pytest.mark.parametrize("radius_m", [80_000.0, 193_000.0, 362_000.0])
def test_no_segment_gives_time_distance_or_fuel_back(radius_m):
    result = fly_mission(model(), radius_m, 10, 1900.0, Conditions())
    for s in result.segments:
        assert min(s.time_s, s.distance_m, s.fuel_kg) >= 0.0 and s.time_s > 0.0
    outbound = sum(s.distance_m for s in result.segments[:4])
    assert outbound == pytest.approx(radius_m, rel=1e-12)  # sum of three floats


def test_radius_payload_refuses_a_fuel_that_does_not_reach_the_first_step(monkeypatch):
    monkeypatch.setattr(envelope, "mission_model", lambda design, mgw: model())
    sized = SimpleNamespace(
        design=None, mgw_kg=9600.0, usable_fuel_kg=300.0, conditions=Conditions()
    )
    with pytest.raises(SizingError, match="75 km"):
        radius_payload(sized, [10])


# --- wind near the airspeed --------------------------------------------------------------


@pytest.mark.parametrize("head_kt", [89.0, 90.0, 91.0, 96.0, 119.9, 144.9])
def test_best_range_speed_is_faster_than_the_headwind(head_kt):
    # Regression: 96 kt of headwind gave 95 kt of airspeed, because m_dot / (V - V_w) was negative.
    sched = SpeedSchedule(grid(RESERVE_ALTITUDE_M), Powerplant())
    speed = sched.optimum(9000.0, "BR", head_kt * KNOT_M_S, 145.0 * KNOT_M_S)
    assert speed > head_kt * KNOT_M_S


@pytest.mark.parametrize("head_kt", [145.0, 145.1, 200.0])
def test_headwind_that_stops_the_aircraft_is_refused(head_kt):
    sched = SpeedSchedule(grid(RESERVE_ALTITUDE_M), Powerplant())
    with pytest.raises(SizingError, match="headwind"):
        sched.optimum(9000.0, "BR", head_kt * KNOT_M_S, 145.0 * KNOT_M_S)


def test_cruise_refuses_a_wind_faster_than_the_aircraft():
    m = model()
    tas = m.speeds(CRUISE_ALTITUDE_M).best_range_and_lrc(9000.0)[1]
    assert tas is not None
    for cond in (Conditions(crosswind_m_s=1.1 * tas), Conditions(along_wind_m_s=1.1 * tas)):
        with pytest.raises(SizingError, match="ground speed"):
            fly_mission(m, 193_000.0, 10, 1500.0, cond)
    assert fly_mission(m, 193_000.0, 10, 1500.0, Conditions(along_wind_m_s=0.3 * tas)).pax == 10


# --- mission error paths ----------------------------------------------------------------


def test_cruise_speed_beyond_the_grid_is_refused():
    flat = np.full_like(BUCKET_KW, 1000.0)  # constant power: the specific range never falls
    with pytest.raises(SizingError, match="V_LRC above"):
        fly_mission(model(flat), 193_000.0, 10, 1500.0, Conditions())


def test_no_climb_power_is_refused():
    with pytest.raises(SizingError, match="no positive climb rate"):
        fly_mission(model(BUCKET_KW + 5000.0), 193_000.0, 10, 1500.0, Conditions())


# --- engine mass in the team budget -----------------------------------------------------


@pytest.mark.parametrize("count", [2, 3])
@pytest.mark.parametrize("budget", ["team", "afdd"])
def test_empty_mass_is_the_group_sum_for_other_engines(budget, count):
    # Regression: the team budget changed the empty mass but not the engine group (46.4 kg).
    engine = EngineSpec("CT7-2E1", 222.7, 1324.0)
    pp = replace(Powerplant(), engine=engine, count=count)
    design = Design(powerplant=pp, mass_budget=budget, extra_empty_kg=50.0)
    groups = mass_groups(design, 9600.0)
    # 1e-12: rounding of a sum of twelve floats.
    assert sum(g.mass_kg for g in groups) == pytest.approx(empty_mass_kg(design, 9600.0), rel=1e-12)


@pytest.mark.parametrize("count", [2, 3])
def test_team_engine_group_follows_count_and_dry_mass(count):
    engine = replace(Powerplant().engine, dry_mass_kg=200.0)
    pp = replace(Powerplant(), engine=engine, count=count)
    group = mass_groups(Design(powerplant=pp, mass_budget="team"), 9600.0)[4]
    base = mass_groups(Design(mass_budget="team"), 9600.0)[4]
    assert base.mass_kg == 650.0  # team estimate with two CT7-8A6
    assert group.mass_kg == pytest.approx(650.0 - 2 * CT7_8A6_DRY_MASS_KG + count * 200.0)


# --- input validation -------------------------------------------------------------------


@pytest.mark.parametrize(
    "field", [{"blades": 1}, {"radius_m": 0.0}, {"rpm": -1.0}, {"c_eq_m": 0.0}, {"taper": 0.0}]
)
def test_rotor_design_refuses_invalid_values(field):
    with pytest.raises(ModelInputError):
        RotorDesign(**field)


@pytest.mark.parametrize("field", [{"dry_mass_kg": 0.0}, {"mcp_kw": -1.0}])
def test_engine_refuses_invalid_values(field):
    with pytest.raises(ModelInputError):
        replace(Powerplant().engine, **field)


@pytest.mark.parametrize("power_kw", [0.0, -10.0])
def test_specific_fuel_consumption_needs_positive_power(power_kw):
    with pytest.raises(ModelInputError):
        Powerplant().psfc_kg_kwh(power_kw, 0.0)


def test_a_rotor_speed_without_trim_gives_no_row():
    # Regression: 220 rpm at V_LRC has no trim solution, but its power and stall ratio were used.
    base = AircraftModel()
    slow = replace(base, rotor=replace(base.rotor, rpm=220.0))
    state = level_flight(slow, 9613.66, CRUISE_ALTITUDE_M, 165.4 * KNOT_M_S, retain=True)
    assert not state.rotor.converged
    with pytest.raises(ConvergenceError, match="220 rpm"):
        advance_ratio._row(slow, 9613.66, 165.4 * KNOT_M_S, state)


def test_sizing_search_starts_at_the_heaviest_mass_with_a_trim_solution(monkeypatch):
    # Regression: an engine that closes at 9.3 t was refused because 11.8 t has no trim solution.
    def fly(design, mass, *args):
        if mass > limit_kg:
            raise ConvergenceError("no rotor trim")
        return SimpleNamespace(reserve_margin_kg=mass - 9300.0)

    monkeypatch.setattr(sizing, "_fly", fly)
    limit_kg = 11250.0
    assert sizing._search_top(Design(), Conditions()) == (11200.0, 1900.0)  # exact 100 kg steps
    limit_kg = 0.0
    with pytest.raises(SizingError, match="no search mass"):
        size_design(Design())


def test_rotor_trim_recovers_when_the_first_start_stalls(monkeypatch):
    # The second start must reach the same solution and stop there: one extra solver call.
    calls, solve, stall = [], forward.root, False

    def counted(residual, guess, tol):
        calls.append(guess)
        first = stall and len(calls) == 1
        return SimpleNamespace(x=guess) if first else solve(residual, guess, tol=tol)

    monkeypatch.setattr(forward, "root", counted)
    flight = AircraftModel(), 9600.0, CRUISE_ALTITUDE_M, 165.0 * KNOT_M_S
    expected = level_flight(*flight)
    normal_calls = len(calls)
    calls.clear()
    stall = True
    state = level_flight(*flight)
    assert state.rotor.converged
    assert len(calls) == normal_calls + 1
    # 0.1 %: both starts stop inside the 0.001 thrust and moment tolerance of the trim.
    assert state.installed_kw == pytest.approx(expected.installed_kw, rel=1e-3)
