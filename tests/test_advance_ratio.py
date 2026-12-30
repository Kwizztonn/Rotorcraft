"""Advance ratio and Mach limits: textbook relations, disc map, cold-day speed limit."""

import math
from dataclasses import replace

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    ADVANCING_TIP_MACH_LIMIT,
    CRUISE_ALTITUDE_M,
    KNOT_M_S,
    MR_RPM,
    MR_TIP_START,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.advance_ratio import (
    advance_ratio_review,
    divergence_boundary,
    divergence_check,
    reverse_flow_area_ratio,
    rotor_speeds_m_s,
)
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.point_performance import tip_mach_speed_m_s
from rotorcraft.core.sizing import SizedDesign

_MASS_KG = 9669.54


@given(st.floats(0.01, 1.0))
def test_reverse_flow_circle_area_by_quadrature(mu: float) -> None:
    # r < -mu sin(psi) on the retreating half: integral of r dr dpsi over pi
    psi = np.pi + (np.arange(400) + 0.5) * np.pi / 400
    area = float(np.sum(0.5 * (mu * np.sin(psi)) ** 2) * np.pi / 400) / math.pi
    # the midpoint rule is exact for sin^2 over half a period: round-off only
    assert reverse_flow_area_ratio(mu) == pytest.approx(area, rel=1e-9)


@pytest.mark.parametrize("mu", [-0.01, 1.01, math.nan, math.inf])
def test_reverse_flow_area_rejects_mu_outside_the_circle_range(mu: float) -> None:
    with pytest.raises(ModelInputError):
        reverse_flow_area_ratio(mu)


def test_rotor_speeds_match_the_textbook_example() -> None:
    # Johnson 2013, §8.4: M_AT 0.9 and mu 0.5 give about 200 m/s tip speed and 200 kt at SL ISA
    v, tip = rotor_speeds_m_s(0.9, 0.5, 340.3)
    assert tip == pytest.approx(200.0, abs=5.0)  # the book rounds to the nearest ten
    assert v / KNOT_M_S == pytest.approx(200.0, abs=5.0)


@given(st.floats(0.1, 1.0), st.floats(0.0, 1.0), st.floats(250.0, 360.0))
def test_rotor_speeds_round_trip(mach: float, mu: float, sound: float) -> None:
    v, tip = rotor_speeds_m_s(mach, mu, sound)
    # algebraic inverse: round-off only
    assert (v + tip) / sound == pytest.approx(mach, rel=1e-12)
    assert v / tip == pytest.approx(mu, rel=1e-12, abs=1e-15)


@pytest.mark.parametrize(
    "args", [(0.0, 0.3, 340.0), (0.9, -0.1, 340.0), (0.9, 0.3, 0.0), (math.nan, 0.3, 340.0)]
)
def test_rotor_speeds_reject_bad_input(args: tuple[float, float, float]) -> None:
    with pytest.raises(ModelInputError):
        rotor_speeds_m_s(*args)


def test_divergence_boundary_on_the_advancing_side() -> None:
    psi = np.radians([0.0, 90.0, 270.0])
    r = divergence_boundary(psi, 0.4, 0.622, 0.80)
    # by hand: 0.80 / 0.622 - 0.4 = 0.886 at 90 deg; beyond the tip elsewhere
    assert r[1] == pytest.approx(0.80 / 0.622 - 0.4, rel=1e-12)  # round-off only
    assert np.isnan(r[[0, 2]]).all()
    # sweep moves the boundary outboard, here past the tip
    assert np.isnan(divergence_boundary(psi, 0.4, 0.622, 0.83, math.radians(20.0))).all()


@pytest.mark.parametrize(
    "args",
    [(-0.1, 0.6, 0.8, 0.0), (0.3, 0.0, 0.8, 0.0), (0.3, 0.6, 0.0, 0.0), (0.3, 0.6, 0.8, 1.6)],
)
def test_divergence_boundary_rejects_bad_input(args: tuple[float, float, float, float]) -> None:
    with pytest.raises(ModelInputError):
        divergence_boundary(np.zeros(1), *args)


def test_disc_check_grows_with_speed_and_cold_air() -> None:
    ac = AircraftModel()

    def check(kt: float, delta_k: float = 15.0):  # type: ignore[no-untyped-def]
        v = kt * KNOT_M_S
        state = level_flight(ac, _MASS_KG, 0.0, v, retain=True, delta_isa_k=delta_k)
        return divergence_check(ac.rotor, state.rotor)

    slow, fast, cold = check(100.0), check(193.7), check(193.7, -55.0)
    assert slow.margin < 0.0
    assert slow.area_fraction == 0.0
    assert 0.0 < fast.area_fraction < cold.area_fraction < 0.5  # advancing half only
    assert slow.margin < fast.margin < cold.margin
    assert fast.azimuth_deg == pytest.approx(90.0, abs=3.75)  # one azimuth cell is 3.75 deg


def test_disc_check_does_not_depend_on_the_radial_mesh() -> None:
    # The worst section sits just inboard of the swept tip, between two Gauss stations. By hand at
    # psi 90 deg: 163.5 kt = 84.11 m/s, a 341.9 m/s at 1,830 m ISA+15, M_dd 0.814 [Bousman2003]:
    # (209.52 x 0.9286 + 84.11) / 341.9 - 0.814 = 0.0011
    margins = []
    for stations in (20, 40, 80):
        base = AircraftModel()
        ac = replace(base, rotor=replace(base.rotor, radial_stations=stations))
        state = level_flight(ac, _MASS_KG, CRUISE_ALTITUDE_M, 163.5 * KNOT_M_S, retain=True).rotor
        check = divergence_check(ac.rotor, state)
        assert check.radius_ratio == pytest.approx(MR_TIP_START)
        margins.append(check.margin)
    assert margins == pytest.approx([margins[0]] * 3, abs=1e-4)  # the trim attitude moves slightly
    assert margins[0] == pytest.approx(0.0011, abs=1e-3)  # azimuth cell 1.9 deg off the peak


def test_disc_check_works_without_a_swept_tip() -> None:
    base = AircraftModel()
    ac = replace(base, rotor=replace(base.rotor, tip=None))
    state = level_flight(ac, _MASS_KG, 0.0, 150.0 * KNOT_M_S, retain=True).rotor
    assert divergence_check(ac.rotor, state).radius_ratio > 0.98  # the outermost station


def test_disc_check_needs_the_retained_mach_field() -> None:
    ac = AircraftModel()
    with pytest.raises(ModelInputError):
        divergence_check(ac.rotor, level_flight(ac, _MASS_KG, 0.0, 50.0).rotor)


def test_cold_day_lowers_the_tip_mach_speed() -> None:
    ac = AircraftModel()
    speeds = [tip_mach_speed_m_s(ac, 0.0, dt) for dt in (15.0, 0.0, -55.0)]
    assert speeds == sorted(speeds, reverse=True)
    # -40 degC: a = sqrt(1.4 x 287.05 x 233.15) = 306.1 m/s [ICAO1993Doc7488]
    expected = ADVANCING_TIP_MACH_LIMIT * 306.1 - ac.rotor.tip_speed_m_s
    assert speeds[2] == pytest.approx(expected, abs=0.1)  # sound speed rounded to 0.1 m/s


@pytest.mark.slow
def test_review_answers_the_sound_speed_question(baseline: SizedDesign) -> None:
    d = advance_ratio_review(baseline, 193.7, 188.0)
    hot = [day for label, day in d["days"].items() if label.endswith("ISA+15")]
    assert len(hot) == 2
    # design conditions: subsonic everywhere and inside the 0.92 tip limit up to V_max
    assert all(day["vmax"]["tip_mach"] < ADVANCING_TIP_MACH_LIMIT for day in hot)
    assert d["days"]["Sea level, -40 °C"]["vmax"]["tip_mach"] > 1.0
    lrc = next(r for r in d["sweep"] if r["speed_kt"] == pytest.approx(d["v_lrc_kt"]))
    assert lrc["mu"] == pytest.approx(0.40, abs=0.005)  # printed value on the slide
    # at M_dd at V_LRC, read at the start of the swept tip (r/R 0.9286). By hand from the
    # in-plane speed alone: (0.9286 + 0.4013) x 0.8582 / 1.4013 - 0.814 = 0.0005; the flow
    # through the disc adds 0.0006, hence the tolerance below 0.001. It was 0.0133 at 248 rpm.
    assert lrc["radius_ratio"] == pytest.approx(0.9286, abs=1e-4)
    assert lrc["margin"] == pytest.approx(0.0011, abs=5e-4)
    # each day is flown at its own V_max, and the sweep ends at V_max of the cruise altitude
    cruise_day = d["days"]["Cruise 1830 m, ISA+15"]
    assert cruise_day["vmax"]["speed_kt"] == pytest.approx(188.0)
    assert d["days"]["Sea level, ISA+15"]["vmax"]["speed_kt"] == pytest.approx(193.7)
    assert d["sweep"][-1]["speed_kt"] == pytest.approx(188.0)
    assert lrc["area_fraction"] < 0.01
    ac, v_lrc = baseline.design.aircraft, d["v_lrc_kt"] * KNOT_M_S
    state = level_flight(ac, baseline.mgw_kg, CRUISE_ALTITUDE_M, v_lrc, retain=True).rotor
    check = divergence_check(ac.rotor, state)
    assert check.mdd == pytest.approx(0.814, abs=0.001)  # SC1095 [Bousman2003], 3 decimals
    # the best lift-to-drag ratio lies inside the sweep, below V_LRC
    best = max(d["sweep"], key=lambda r: r["lift_to_drag"])
    assert 100.0 < best["speed_kt"] < d["v_lrc_kt"]


@pytest.mark.slow
def test_tip_speed_trade_has_stall_below_and_mach_above(baseline: SizedDesign) -> None:
    rows = advance_ratio_review(baseline, 193.7, 188.0)["tip_speed_trade"]
    stall = [r["stall_ratio"] for r in rows]
    mach = [r["tip_mach"] for r in rows]
    hover = [r["hover_kw"] for r in rows]
    assert stall == sorted(stall, reverse=True)
    assert mach == sorted(mach)
    assert hover == sorted(hover)
    adopted = next(r for r in rows if r["rpm"] == MR_RPM)
    ref = level_flight(
        baseline.design.aircraft, baseline.mgw_kg, CRUISE_ALTITUDE_M, baseline_v_lrc(baseline)
    )
    assert adopted["installed_kw"] == pytest.approx(ref.installed_kw, rel=1e-9)  # same call


def baseline_v_lrc(sized: SizedDesign) -> float:
    return next(s for s in sized.m1.segments if s.kind == "LRC").tas_m_s
