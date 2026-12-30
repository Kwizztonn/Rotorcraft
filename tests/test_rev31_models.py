"""Rev3.1 models: layout areas, AFDD build-up, blade inputs and reference cards (fast)."""

import math

import numpy as np
import pytest

from rotorcraft.common.constants import AFDD_SYSTEMS_RANGE_LB
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.units import KG_PER_LB, M_PER_FT, W_PER_HP
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.airfoil import Sections, section_polar
from rotorcraft.core.airframe_weights import afdd_items, afdd_mass_groups
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.blade_design import AIRFOILS, UH60A_LAYOUT, AirfoilLayout, TipShape
from rotorcraft.core.forward import forward_bet
from rotorcraft.core.hover import hover_bemt
from rotorcraft.core.layout import (
    body_wetted_area_m2,
    ellipse_perimeter_m,
    section_perimeter_m,
)
from rotorcraft.core.reference_rotors import PROUTY_CARDS
from rotorcraft.core.rotor import RotorDesign, blade_mesh
from rotorcraft.core.sizing import Design, airframe_inputs, empty_mass_kg


def test_ellipse_perimeter_limits():
    assert ellipse_perimeter_m(1.0, 1.0) == pytest.approx(
        2 * math.pi, rel=1e-12
    )  # exact for a circle
    # Degenerate ellipse 4a; Ramanujan II is within 4e-4 there (its worst case).
    assert ellipse_perimeter_m(1.0, 0.0) == pytest.approx(4.0, rel=5e-4)


def test_section_perimeter_limits():
    # corner ratio 1 and a = b: a circle; ratio 0: a rectangle 4 (a + b) (exact algebra).
    assert section_perimeter_m(1.0, 1.0, 1.0) == pytest.approx(2 * math.pi, rel=1e-12)
    assert section_perimeter_m(1.4, 1.0, 0.0) == pytest.approx(9.6, rel=1e-12)


def test_body_area_of_a_prism():
    prism = ((0.0, 1.0, 0.0, 2.0), (5.0, 1.0, 0.0, 2.0))
    expected = 5.0 * section_perimeter_m(1.0, 1.0)
    assert body_wetted_area_m2(prism) == pytest.approx(expected, rel=1e-12)  # trapezoid exact
    with pytest.raises(ModelInputError):
        body_wetted_area_m2(((1.0, 1.0, 0.0, 1.0), (1.0, 1.0, 0.0, 1.0)))


def test_afdd_tail_rotor_equation_by_hand():
    # NDARC 1.6 §19-3: W_TR = 1.3778 R_TR^0.0897 (P_DS R / V_tip)^0.8951 in lb, ft, hp, ft/s.
    inp = airframe_inputs(Design(), 10_000.0)
    p_hp = inp.drive_power_kw * 1000.0 / W_PER_HP
    arg = p_hp * (inp.radius_m / M_PER_FT) / (inp.tip_speed_m_s / M_PER_FT)
    hand = 1.3778 * (inp.tail_radius_m / M_PER_FT) ** 0.0897 * arg**0.8951 * KG_PER_LB
    assert afdd_items(inp)["tail_rotor"] == pytest.approx(hand, rel=1e-12)  # same formula


def test_afdd_groups_sum_to_the_empty_mass_and_grow_with_mgw():
    d = Design()
    groups = afdd_mass_groups(airframe_inputs(d, 9500.0))
    assert sum(g.mass_kg for g in groups) == pytest.approx(empty_mass_kg(d, 9500.0), rel=1e-12)
    assert empty_mass_kg(d, 10_500.0) > empty_mass_kg(d, 9500.0)  # body, gear, controls ~ W^n
    # Team avionics group (410 kg) lies below the NDARC range and is clipped to its minimum.
    assert groups[8].mass_kg == pytest.approx(AFDD_SYSTEMS_RANGE_LB[0] * KG_PER_LB, rel=1e-12)


def test_team_budget_and_validation():
    team = Design(mass_budget="team")
    assert empty_mass_kg(team, 10_371.299026662422) > empty_mass_kg(Design(), 10_371.299026662422)
    with pytest.raises(ModelInputError):
        Design(mass_budget="statistics")


def test_surrogate_polar_reproduces_rev3_hover(rev38_download):
    # airfoils=None is the Rev3 polar (straight tip): the Rev3 golden hover power at the Rev3 MGW.
    ac = AircraftModel(RotorDesign(airfoils=None, tip=None, rpm=248.0))
    assert level_flight(ac, 10371.299026662422, 0.0, 0.0).installed_kw == pytest.approx(
        2446.658916730928, rel=1e-12
    )


def test_layout_arrays_follow_the_bousman_table():
    mesh = blade_mesh(RotorDesign(airfoils=UH60A_LAYOUT, tip=None))
    x, sec = mesh.x, mesh.sections
    mid = (x > 0.52) & (x < 0.80)
    outer = x > 0.87
    assert np.allclose(sec.clmax_offset[mid], 1.30 - 1.19, atol=1e-12)  # SC1094 R8, Table 8
    assert np.allclose(sec.mdd[mid], AIRFOILS["SC1094 R8"].mdd, atol=1e-12)
    assert np.allclose(sec.mdd[outer], AIRFOILS["SC1095"].mdd, atol=1e-12)  # Table 9
    assert np.all(sec.mach_factor == 1.0)
    with pytest.raises(ModelInputError):
        AirfoilLayout(((0.2, 1.0, "NACA 0015"),))


def test_swept_tip_uses_the_normal_mach_number():
    tip = TipShape(0.93, 20.0, 0.0)
    sec = blade_mesh(RotorDesign(tip=tip)).sections
    x = blade_mesh(RotorDesign(tip=tip)).x
    assert np.allclose(sec.mach_factor[x >= 0.93], math.cos(math.radians(20.0)), atol=1e-15)
    assert np.all(sec.mach_factor[x < 0.93] == 1.0)
    # Above M_dd the swept section has less wave drag at the same alpha and Mach.
    alpha, mach = np.array([0.02]), np.array([0.86])
    straight = Sections(np.zeros(1), np.full(1, 0.814), np.ones(1))
    swept = straight._replace(mach_factor=np.full(1, math.cos(math.radians(20.0))))
    assert (
        section_polar(alpha, mach, swept, 0.0095, 0.011).cd[0]
        < section_polar(alpha, mach, straight, 0.0095, 0.011).cd[0]
    )
    assert TipShape(0.95, 0.0, 20.0).droop_m(8.2) == pytest.approx(
        0.05 * 8.2 * math.tan(math.radians(20.0)),
        rel=1e-12,  # radius fixed; round-off only
    )
    with pytest.raises(ModelInputError):
        TipShape(0.4, 20.0)


def test_anhedral_tip_credits_hover_induced_power_only():
    # +2 % thrust at constant power [Sikorsky1987RD] -> induced factor (1.02)^-1.5
    drooped, flat = RotorDesign(), RotorDesign(tip=TipShape(299.0 / 322.0, 20.0))
    atm, thrust = hot_day(0.0), 100_000.0
    a, b = hover_bemt(drooped, atm, thrust), hover_bemt(flat, atm, thrust)
    assert a.induced_kw / b.induced_kw == pytest.approx(1.02**-1.5, rel=1e-9)  # same trim
    assert a.profile_kw == pytest.approx(b.profile_kw, rel=1e-9)  # geometry unchanged
    fwd = [forward_bet(r, hot_day(1830.0), thrust, 70.0, 0.0) for r in (drooped, flat)]
    assert fwd[0].induced_kw == pytest.approx(fwd[1].induced_kw, rel=1e-12)  # no cruise credit


def test_reference_card_units():
    uh60 = next(c for c in PROUTY_CARDS if c.name == "UH-60A")
    # 7,060 slug ft^2 x 1.355818 kg m^2 per slug ft^2 (NIST SP 811); 7 significant digits.
    assert uh60.inertia_kg_m2 == pytest.approx(7060.0 * 1.355818, rel=1e-6)
    assert uh60.radius_m == pytest.approx(26.83 * 0.3048, rel=1e-12)
    assert 0.010 < uh60.inertia_ratio < 0.020


def test_afdd_chord_is_the_span_mean_from_root_cutout():
    # NDARC §11-2: mean chord = average from root cutout to tip; a rectangular blade's chord.
    design = Design(aircraft=AircraftModel(RotorDesign(taper=1.0)))
    chord = blade_mesh(design.aircraft.rotor).chord_m
    assert airframe_inputs(design, 9400.0).mean_chord_m == pytest.approx(chord[0], rel=1e-12)
