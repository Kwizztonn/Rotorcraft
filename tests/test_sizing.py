"""Mission ledger invariants and the Rev4.0 golden sizing (slow: one ~30 s run)."""

import pytest

from rotorcraft.common.constants import (
    HUB_DRAG_DESIGN_MASS_KG,
    M1_RADIUS_M,
    M2_RADIUS_M,
    OEI30_TO_MCP,
)
from rotorcraft.core.engine import power_lapse
from rotorcraft.core.mission import Conditions, _Ledger
from rotorcraft.core.sizing import mission_model

pytestmark = pytest.mark.slow


def test_golden_rev40_closure(baseline):
    # Rev3.4 regression (ADR 0004-0012): AFDD empty mass, CT7 fuel law, SC1095 / SC1094 R8 blade
    # data, hub +0.50 m, AFDD mean chord, H-force work, lecture power lapse, no tip masses and the
    # 20 deg swept, 20 deg anhedral tip (Rev3.3 straight tip: 9 650.80 kg; the tip takes 0.41 kg
    # because the sizing is fuel-driven and the anhedral credit is hover-only, ADR 0012).
    # Rev3.8 (ADR 0019): larger sponsons and the aft-body fairing add 14.2 m^2 of wetted area;
    # the AFDD body weight takes it: MGW 9 650.40 -> 9 676.41 kg, empty 6 336.48 -> 6 361.02 kg.
    # Prouty Ch. 4 drag build-up (ADR 0020): f 3.4 -> 2.82 m^2, V_LRC 157 -> 165 kt;
    # MGW 9 676.41 -> 9 613.66 kg, empty 6 361.02 -> 6 354.10 kg, M2 10-pax margin 25.5 -> 64.1 kg.
    # Rev3.9 (ADR 0034): hover download 3 -> 5 % W. The missions hover only for minutes, so
    # MGW 9 613.66 -> 9 613.86 kg; the hover power, not the mass, carries the change.
    # Rev4.0 (ADR 0037): cowling around the certified engine envelope (+37 kg shell), 244 rpm and
    # a 4.0 m^2 stabiliser: MGW 9 613.86 -> 9 669.54 kg, empty 6 354.13 -> 6 403.77 kg,
    # M2 10-pax margin 64.10 -> 59.16 kg.
    # 1e-6 kg: Brent xtol 1e-7 kg on MGW.
    assert baseline.mgw_kg == pytest.approx(9669.541032587302, abs=1e-6)
    assert baseline.empty_kg == pytest.approx(6403.769654068788, abs=1e-6)
    assert baseline.m2.pax == 10
    assert baseline.m2_ten.reserve_margin_kg == pytest.approx(59.16304296312666, abs=1e-5)
    assert baseline.m1.deck_mass_kg == pytest.approx(9238.142833475737, abs=1e-6)


def test_hub_drag_design_mass_matches_closure(baseline):
    # The hub drag k sqrt(W) is evaluated at HUB_DRAG_DESIGN_MASS_KG; a 1 % mass error moves f by
    # about 0.2 %, below the build-up's own accuracy, so 1 % is the consistency limit.
    assert baseline.mgw_kg == pytest.approx(HUB_DRAG_DESIGN_MASS_KG, rel=0.01)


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
    # +1 % fuel flow costs 17.9 kg of M2 reserve (Rev2 30 Nov summary: 17.04 kg); 0.01 kg rounding.
    # Rev4.0 base margin 59.16 kg (ADR 0037); Rev3.9 64.10 kg, 46.27 kg at +1 % (ADR 0034).
    assert worse.reserve_margin_kg == pytest.approx(41.24, abs=0.01)


def test_oei_rating_used(baseline):
    r = baseline.design.powerplant.ratings(0.0)
    assert r.oei30_kw == pytest.approx(1736.0 * 0.955 * power_lapse(0.0) * OEI30_TO_MCP, rel=1e-15)


def test_ledger_matches_fine_integration(baseline):
    # Mid-mass segments against a 200-step midpoint integration of dm/dt = -m_dot(P(m)).
    model = mission_model(baseline.design, baseline.mgw_kg)
    book = _Ledger(model, Conditions(), [], 0.0)
    pp, n = model.powerplant, 200
    for r in baseline.m1.segments:
        align = -1.0 if "outbound" in r.name else 1.0
        m = r.mass_start_kg
        for _ in range(n):
            mid = m
            for _ in range(2):
                p, t, *_ = book._state(r.kind, r.altitude_m, mid, r.distance_m / n, align)
                t = t if r.kind in ("LRC", "BR") else t / n
                burn = pp.fuel_flow_kg_h(p, r.altitude_m) * t / 3600.0
                mid = m - burn / 2.0
            m -= burn
        # 0.05 kg: the ledger's mid-mass rule is second order; cruise legs differ by < 0.01 kg.
        assert r.mass_start_kg - m == pytest.approx(r.fuel_kg, abs=0.05)
