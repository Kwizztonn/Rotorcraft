"""Mission ledger invariants and the Rev2 golden sizing (slow: one ~30 s run)."""

import pytest

from rotorcraft.common.constants import M1_RADIUS_M, M2_RADIUS_M, OEI30_TO_MCP
from rotorcraft.core.mission import Conditions

pytestmark = pytest.mark.slow


def test_golden_rev2_closure(baseline):
    # Rev2 revision_model.py asserts these to 1e-4 / 1e-5 kg; the port reproduces them.
    assert baseline.mgw_kg == pytest.approx(10374.579262349642, abs=1e-6)
    assert baseline.empty_kg == pytest.approx(7030.128414603659, abs=1e-6)
    assert baseline.m2.pax == 10
    assert baseline.m2.reserve_margin_kg == pytest.approx(1.78214677186, abs=1e-5)
    assert baseline.m1.deck_mass_kg == pytest.approx(9897.38313842284, abs=1e-6)


def test_m1_margin_is_zero(baseline):
    assert baseline.m1.reserve_margin_kg == pytest.approx(
        0.0, abs=1e-4
    )  # Brent xtol 1e-7 kg on MGW


def test_fuel_ledger_conservation(baseline):
    for res in (baseline.m1, baseline.m2):
        burnt = sum(s.fuel_kg for s in res.segments)
        assert burnt == pytest.approx(
            res.trip_fuel_kg + res.alternate_fuel_kg + res.final_reserve_fuel_kg, rel=1e-12
        )
        for a, b in zip(res.segments, res.segments[1:], strict=False):
            assert b.mass_start_kg == a.mass_end_kg  # mass continuity
        assert res.fuel_loaded_kg == pytest.approx(burnt + res.reserve_margin_kg, abs=1e-9)


def test_legs_cover_the_radius(baseline):
    for res, radius in ((baseline.m1, M1_RADIUS_M), (baseline.m2, M2_RADIUS_M)):
        out = sum(s.distance_m for s in res.segments[1:4])
        back = sum(s.distance_m for s in res.segments[7:10])
        assert out == pytest.approx(radius, rel=1e-12)
        assert back == pytest.approx(radius, rel=1e-12)


def test_deck_mass_and_tank(baseline):
    assert baseline.m1.deck_mass_kg < 12_000.0 and baseline.m2.deck_mass_kg < 12_000.0
    assert baseline.usable_fuel_kg > baseline.m1.fuel_loaded_kg  # M2 sizes the tank (RFP §2.3)


def test_fuel_flow_sensitivity_sign(baseline):
    tank = baseline.usable_fuel_kg
    worse = baseline.fly(M2_RADIUS_M, 10, Conditions(flow_scale=1.01), tank)
    assert worse.reserve_margin_kg == pytest.approx(-17.04, abs=0.01)  # 30 Nov summary value


def test_oei_rating_used(baseline):
    r = baseline.design.powerplant.ratings(0.0)
    assert r.oei30_kw == pytest.approx(1736.0 * 0.955 * 0.96 * OEI30_TO_MCP, rel=1e-15)
