"""Rev3 additions: referred fuel law, flapping equilibrium, selection screens."""

import math

import pytest

from rotorcraft.common.constants import (
    CT7_FAMILY_MCP_SFC_KG_KWH,
    INSTALLATION_LOSS,
    OEI_SINK_LIMIT_M_S,
    T0_ISA_K,
)
from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.core.aircraft import AircraftModel, d_value_m, level_flight, tip_gap_m
from rotorcraft.core.dynamics import flapping_trim
from rotorcraft.core.engine import Powerplant, referred_flow_factor
from rotorcraft.core.fuel_audit import fuel_laws
from rotorcraft.core.oei import LandingProfile, static_oei_mass_limit
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.selection import HELICOPTERS
from rotorcraft.core.sizing import rotor_mass_delta_kg


def test_referred_factor_sea_level_hot_day():
    # delta = 1 at sea level, theta = (T0 + 15) / T0 exactly.
    assert referred_flow_factor(0.0) == pytest.approx(
        math.sqrt((T0_ISA_K + 15.0) / T0_ISA_K), rel=1e-12
    )
    assert referred_flow_factor(1830.0) < referred_flow_factor(915.0) < 1.0  # falls with altitude


def test_fuel_flow_intercept_scales_only():
    pp = Powerplant()
    f = referred_flow_factor(1830.0)
    expected = pp.flow_intercept_kg_h * f + pp.flow_slope_kg_kwh * 1600.0
    assert pp.fuel_flow_kg_h(1600.0, 1830.0) == pytest.approx(expected, rel=1e-12)


def test_adopted_law_returns_the_engine_mcp_fuel_flow():
    # RFP §6: at delta sqrt(theta) = 1 and catalogue MCP on both engines the law must give
    # N sfc_MCP P_MCP; exact by construction of a and b (round-off only).
    pp = Powerplant()
    installed = pp.count * pp.engine.mcp_kw * (1.0 - pp.installation_loss)
    flow = pp.flow_intercept_kg_h + pp.flow_slope_kg_kwh * installed
    assert flow == pytest.approx(pp.count * CT7_FAMILY_MCP_SFC_KG_KWH * pp.engine.mcp_kw, rel=1e-12)
    assert pytest.approx(0.452 * 0.608277, rel=1e-6) == CT7_FAMILY_MCP_SFC_KG_KWH  # GE datasheet


def test_lecture_law_passes_through_chart_points():
    a, b = fuel_laws(1736.0)["lecture_rtm322"]
    for p, sfc in ((550.0, 0.335), (1200.0, 0.300)):  # chart power is engine power
        installed = p * (1.0 - INSTALLATION_LOSS)
        assert (a / 2.0 + b * installed) / p == pytest.approx(sfc, rel=1e-12)  # one engine


def _hover(x_cg: float):
    return level_flight(AircraftModel(), 10_000.0, 0.0, 0.0, x_cg_m=x_cg, z_cg_m=1.9)


def test_flapping_limits():
    s = _hover(6.85)  # CG under the hub
    rigid = flapping_trim(s, 4.5, 1e12, 2.15)
    assert rigid.flap_aft_deg == pytest.approx(0.0, abs=1e-6)  # rigid hub: no flapping
    assert rigid.pitch_deg == pytest.approx(4.5, abs=1e-6)  # fuselage follows the shaft
    free = flapping_trim(s, 4.5, 0.0, 2.15)
    assert free.pitch_deg == pytest.approx(0.0, abs=1e-9)  # pendulum: hangs level
    assert free.flap_aft_deg == pytest.approx(4.5, abs=1e-9)  # disk stays level


def test_forward_cg_needs_aft_flapping():
    k, h = 2.2e5, 2.15
    ahead, under = flapping_trim(_hover(6.65), 0.0, k, h), flapping_trim(_hover(6.85), 0.0, k, h)
    assert ahead.flap_aft_deg > under.flap_aft_deg + 1.0
    assert ahead.pitch_deg < 0.0  # nose down
    # Analytic hover value (a W) / (K + h W) with a = 0.20 m.
    s = _hover(6.65)
    w = s.thrust_n * math.cos(math.radians(s.tilt_deg))
    assert ahead.flap_aft_deg == pytest.approx(math.degrees(0.20 * w / (k + h * w)), rel=1e-9)


def test_oei_limit_bounds():
    assert static_oei_mass_limit(AircraftModel(), 5000.0, 0.0) is None  # above 12 t
    with pytest.raises(SizingError):
        static_oei_mass_limit(AircraftModel(), 300.0, 0.0)


def test_landing_profile_rejects_rfp_sink():
    with pytest.raises(ModelInputError):
        LandingProfile(touchdown_sink_m_s=OEI_SINK_LIMIT_M_S + 0.01)


def test_d_value_matches_team_geometry():
    # Team summary gave D = 20.093 m with the tail rotor 0.25 m to port; ADR 0017 moves it to
    # 0.45 m: 8.20 + hypot(10.20 + 1.69, 0.45) = 20.0985 m by hand. 0.1 mm: 4-digit hand value.
    assert d_value_m(8.20, 1.69) == pytest.approx(20.0985, abs=1e-4)
    assert tip_gap_m(8.20, 1.69) == pytest.approx(0.31, abs=1e-12)


def test_rotor_mass_delta_zero_for_budget_planform():
    assert rotor_mass_delta_kg(RotorDesign(taper=0.82)) == pytest.approx(0.0, abs=1e-12)
    assert rotor_mass_delta_kg(RotorDesign(taper=0.68)) > 0.0  # wider inboard chord


def test_disk_loading_s92():
    s92 = next(h for h in HELICOPTERS if h.name == "S-92A")
    assert s92.disk_loading_kg_m2 == pytest.approx(51.9, abs=0.05)  # team table value
