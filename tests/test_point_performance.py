"""Point performance: energy-method climb and autorotation, ceilings, V_max (UUM527E-8)."""

import math

import numpy as np
import pytest

from rotorcraft.common.constants import (
    ACCESSORY_POWER_KW,
    ADVANCING_TIP_MACH_LIMIT,
    CEILING_SEARCH_TOP_M,
    CEILING_TOLERANCE_M,
    CLIMB_POWER_FACTOR,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    GAMMA_AIR,
    KNOT_M_S,
    R_AIR_J_KG_K,
    TAIL_WIND_EFFECTIVENESS,
    TURN_LOAD_FACTOR,
)
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.point_performance import (
    autorotation_descent_m_s,
    ceiling_m,
    climb_rate_m_s,
    max_speed_m_s,
    point_performance_review,
    tail_hover_margin,
    tip_mach_speed_m_s,
)
from rotorcraft.core.sizing import Design, SizedDesign


def test_climb_rate_is_excess_power_over_weight_by_hand() -> None:
    # V_c = dP eta / (k m g) [Johnson2013, §7.2.3]: 1,700 kW excess on 9,650.8 kg
    expected = 1700.0e3 * DRIVELINE_EFFICIENCY / (CLIMB_POWER_FACTOR * 9650.8 * G_M_S2)
    got = climb_rate_m_s(3000.0, np.array([1300.0]), 9650.8)
    np.testing.assert_allclose(got, [expected], rtol=1e-12)  # same arithmetic, round-off only


def test_autorotation_descent_is_rotor_power_over_weight_by_hand() -> None:
    # C_P = 0: W V_d = P_MR + P_TR = (P_inst - P_acc) eta [UUM527E-8]
    expected = (1263.0 - ACCESSORY_POWER_KW) * DRIVELINE_EFFICIENCY * 1e3 / (9650.8 * G_M_S2)
    got = autorotation_descent_m_s(np.array([1263.0]), 9650.8)
    np.testing.assert_allclose(got, [expected], rtol=1e-12)  # same arithmetic, round-off only


def test_ceiling_bisection_finds_a_linear_root() -> None:
    root = ceiling_m(lambda h: 2345.0 - h)
    assert root is not None
    assert 2345.0 - CEILING_TOLERANCE_M <= root <= 2345.0  # bisection keeps the feasible side
    assert ceiling_m(lambda h: 1.0) is None
    with pytest.raises(ModelInputError):
        ceiling_m(lambda h: -1.0)


def test_max_speed_interpolates_the_last_crossing() -> None:
    v = np.array([0.0, 10.0, 20.0, 30.0])
    req = np.array([5.0, 2.0, 4.0, 8.0])
    # excess at 6 kW available: 1, 4, 2, -2 -> zero halfway between 20 and 30
    assert max_speed_m_s(v, req, 6.0) == pytest.approx(25.0, abs=1e-12)  # exact linear root
    assert max_speed_m_s(v, req, 9.0) is None
    with pytest.raises(ModelInputError):
        max_speed_m_s(v, req, 1.0)


@pytest.mark.slow
def test_point_performance_invariants(baseline: SizedDesign) -> None:
    r = point_performance_review(baseline)
    ac, pp, m = baseline.design.aircraft, baseline.design.powerplant, baseline.mgw_kg
    sl, cr = r["sea_level"], r["cruise"]
    # best climb and minimum descent share the minimum-power speed [UUM527E-8]
    assert sl["best_climb_kt"] == sl["min_descent_kt"]
    assert cr["best_climb_m_s"] < sl["best_climb_m_s"]  # less power available aloft
    # hover ceiling: the rating covers the hover power at the ceiling, not one step above
    h = r["hover_ceiling_top_m"]
    assert h is not None
    assert pp.ratings(h).top_aeo_kw >= level_flight(ac, m, h, 0.0).installed_kw
    h_up = h + CEILING_TOLERANCE_M
    assert pp.ratings(h_up).top_aeo_kw < level_flight(ac, m, h_up, 0.0).installed_kw
    assert r["hover_ceiling_mcp_m"] < h  # MCP below TOP
    assert r["service_ceiling_m"] is None or r["service_ceiling_m"] > h
    assert r["service_ceiling_m"] is None or r["service_ceiling_m"] <= CEILING_SEARCH_TOP_M
    assert sl["vmax_kt"] is None or sl["vmax_kt"] > r["turn_stall_free_kt"]


def test_tip_mach_speed_by_hand() -> None:
    # V = 0.92 a - Omega R [Prouty1990, Ch. 10]; SL ISA+15: T = 303.15 K, a = sqrt(gamma R T)
    ac = AircraftModel()
    a = (GAMMA_AIR * R_AIR_J_KG_K * 303.15) ** 0.5
    expected = ADVANCING_TIP_MACH_LIMIT * a - ac.rotor.tip_speed_m_s
    assert tip_mach_speed_m_s(ac, 0.0) == pytest.approx(expected, rel=1e-12)  # round-off only
    assert tip_mach_speed_m_s(ac, 1830.0) < tip_mach_speed_m_s(ac, 0.0)  # colder air aloft


@pytest.mark.slow
def test_turn_limit_at_vlrc(baseline: SizedDesign) -> None:
    r = point_performance_review(baseline)
    t = r["turn_vlrc"]
    ac, m = baseline.design.aircraft, baseline.mgw_kg
    assert 1.0 < t["load_factor"] <= TURN_LOAD_FACTOR
    assert np.cos(np.radians(t["bank_deg"])) == pytest.approx(1.0 / t["load_factor"], rel=1e-12)
    # the reported factor is stall-free; 0.01 g above (5 x the bisection width) is not, if capped
    v = t["kt"] * KNOT_M_S
    assert level_flight(ac, t["load_factor"] * m, 1830.0, v).rotor.stall_fraction == 0.0
    if t["load_factor"] < TURN_LOAD_FACTOR:
        over = (t["load_factor"] + 0.01) * m
        assert level_flight(ac, over, 1830.0, v).rotor.stall_fraction > 0.0
    vne = r["tip_mach_speed_kt"]
    assert vne["cruise"] > (r["cruise"]["vmax_kt"] or 0.0)  # power limits before tip Mach


def test_tail_hover_margin_is_usable_minus_required_thrust() -> None:
    ac, mass = Design().aircraft, 9_614.0
    margin = tail_hover_margin(ac, mass)(0.0)
    usable = TAIL_WIND_EFFECTIVENESS * ac.tail.capacity_n(hot_day(0.0).density_kg_m3)
    assert margin == pytest.approx(usable - level_flight(ac, mass, 0.0, 0.0).tail_thrust_n)
    assert margin > 0.0  # ADR 0029: the tail rotor holds the calm hover at sea level


def test_tail_hover_margin_has_no_hover_where_the_main_rotor_stalls() -> None:
    ac = Design().aircraft
    with pytest.raises(ConvergenceError):
        level_flight(ac, 14_000.0, 6_000.0, 0.0)
    margin = tail_hover_margin(ac, 14_000.0)
    assert margin(6_000.0) == -math.inf
    assert margin(3_000.0) > margin(6_000.0)  # the ceiling search still sees one sign change
