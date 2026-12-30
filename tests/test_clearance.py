"""Blade-fuselage clearance and the mast extension (Rev3.2, ADR 0007)."""

import math

import numpy as np
import pytest

from rotorcraft.common.constants import (
    CABIN_WIDTH_M,
    COWLING_BOX_M,
    COWLING_SECTION_POWER,
    COWLING_SKIN_X_M,
    FLAPPING_STOP_DEG,
    MAIN_GEAR_X_M,
    MIN_AISLE_WIDTH_M,
    MIN_TAIL_DOWN_ANGLE_DEG,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    MR_RADIUS_M,
    REV31_HUB_HEIGHT_M,
    TAIL_ARM_M,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
    VERTICAL_TAIL_AREA_M2,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.aircraft import AircraftModel, d_value_m
from rotorcraft.core.airframe_weights import afdd_items
from rotorcraft.core.layout import (
    blade_clearance,
    fin_area_m2,
    mast_extension_drag_m2,
    mast_extension_kg,
    polygon_area_m2,
    principal_dimensions,
    stabiliser_planform_m,
    tail_down_angle_deg,
    tail_rotor_gaps_m,
    tail_rotor_strike_angle_deg,
)
from rotorcraft.core.sizing import Design, airframe_inputs


def test_level_blade_clears_the_cowling_nose_by_hand():
    # beta = 0: the forward blade (y = 0) is the line z = h - (x_hub - x) tan(tau). The cowling nose
    # is an ellipse of length L and height H above the roof, so the gap is least where the slopes
    # agree: (H / L) xi / sqrt(1 - xi^2) = tan(tau), xi the distance ahead of the full section / L.
    roof, z_top = COWLING_BOX_M[3], COWLING_BOX_M[4]
    length, height = COWLING_SKIN_X_M[1] - COWLING_SKIN_X_M[0], z_top - roof
    slope = math.tan(math.radians(MR_MAST_TILT_DEG))
    t = slope * length / height
    xi = t / math.sqrt(1.0 + t * t)
    x0 = COWLING_SKIN_X_M[1] - xi * length
    top = roof + height * math.sqrt(1.0 - xi * xi)
    gap = REV31_HUB_HEIGHT_M - (MR_HUB_STATION_M - x0) * slope - top
    c = blade_clearance(REV31_HUB_HEIGHT_M, 0.0)
    # Span grid 7.8 m / 199 = 0.039 m times the disc slope tan 4.5 deg = 0.003 m.
    assert c.gap_m == pytest.approx(gap, abs=0.005)
    assert c.x_m == pytest.approx(x0, abs=0.05)  # one span station
    # The crown is flat across, so a span station of a neighbour azimuth may meet x0 better than the
    # one on the centre line. There the crown must still be as high as in the middle: 0.01 mm.
    share = abs(c.y_m) / COWLING_BOX_M[2]
    drop = height * (1.0 - (1.0 - share**COWLING_SECTION_POWER) ** (1.0 / COWLING_SECTION_POWER))
    assert drop < 1e-5


def test_raising_the_hub_shifts_every_gap_by_the_same_height():
    for beta in (0.0, 6.3, FLAPPING_STOP_DEG):
        low, high = blade_clearance(4.05, beta), blade_clearance(4.30, beta)
        assert high.gap_m - low.gap_m == pytest.approx(0.25, abs=1e-12)  # rigid translation
        assert (high.x_m, high.y_m) == (low.x_m, low.y_m)


def test_flapping_down_reduces_the_gap():
    gaps = [blade_clearance(REV31_HUB_HEIGHT_M, b).gap_m for b in (0.0, 3.0, 6.0, 10.0)]
    assert gaps == sorted(gaps, reverse=True)


def test_rev32_hub_clears_the_stop_and_rev31_did_not():
    assert blade_clearance(REV31_HUB_HEIGHT_M, FLAPPING_STOP_DEG).gap_m < 0.0  # roof strike
    assert blade_clearance(MR_HUB_HEIGHT_M, FLAPPING_STOP_DEG).gap_m > 0.2  # design margin


def test_mast_tube_mass_equals_thin_wall_identity():
    # (D^2 - d^2) / 4 = t (D - t) exactly: 7850 pi 0.188 0.012 L.
    thin_wall = 7850.0 * math.pi * 0.188 * 0.012 * 0.5
    assert mast_extension_kg(0.5) == pytest.approx(thin_wall, rel=1e-12)  # float rounding only
    assert mast_extension_drag_m2(0.5) == pytest.approx(1.0 * 0.20 * 0.5, rel=1e-12)
    assert mast_extension_kg(0.0) == 0.0


def test_mast_extension_enters_the_drive_group_and_is_validated():
    design = Design()
    items = afdd_items(airframe_inputs(design, 9400.0))
    assert items["mast_extension"] == pytest.approx(mast_extension_kg(0.5), rel=1e-12)
    assert design.aircraft.mast_extension_m == pytest.approx(0.5, abs=1e-12)
    with pytest.raises(ModelInputError):
        AircraftModel(hub_height_m=4.0)
    with pytest.raises(ModelInputError):
        mast_extension_kg(-0.1)


def test_bumper_sets_the_tail_down_angle_by_hand():
    hand = math.degrees(math.atan2(TAIL_BUMPER_Z_M, TAIL_BUMPER_X_M - MAIN_GEAR_X_M))
    assert tail_down_angle_deg() == pytest.approx(hand, rel=1e-12)  # bumper is the first contact
    assert tail_down_angle_deg() >= MIN_TAIL_DOWN_ANGLE_DEG  # Prouty flare guidance


def test_tail_rotor_strike_angle_matches_a_sampled_disc():
    # Brute force over the disc rim: the minimum pitch angle of any rim point.
    r_tr = TAIL_DIAMETER_M / 2.0
    xc, zc = MR_HUB_STATION_M + TAIL_ARM_M - MAIN_GEAR_X_M, TAIL_HUB_HEIGHT_M
    th = np.linspace(0.0, 2.0 * np.pi, 200_001)
    rim = np.degrees(np.arctan2(zc + r_tr * np.sin(th), xc + r_tr * np.cos(th)))
    # Grid step 3.1e-5 rad gives an angle error below 1e-6 deg near the tangent.
    assert tail_rotor_strike_angle_deg(r_tr) == pytest.approx(rim.min(), abs=1e-6)
    assert tail_rotor_strike_angle_deg(r_tr) > tail_down_angle_deg()  # bumper protects the rotor


def test_tail_rotor_strike_rejects_a_radius_outside_the_hub_height():
    with pytest.raises(ModelInputError):
        tail_rotor_strike_angle_deg(0.0)
    with pytest.raises(ModelInputError):
        tail_rotor_strike_angle_deg(TAIL_HUB_HEIGHT_M)


def test_principal_dimensions_by_hand_and_against_d_value() -> None:
    dims = principal_dimensions()
    # 6.85 + 10.20 + 1.69 - (6.85 - 8.20) = 20.09 m; same arithmetic, round-off only.
    assert dims["length_rotors_turning_m"] == pytest.approx(20.09, abs=1e-9)
    d_value = d_value_m(MR_RADIUS_M, 0.5 * TAIL_DIAMETER_M)
    # D adds the 0.45 m lateral tail offset: hypot(11.89, 0.45) - 11.89 = 8.5 mm, so 10 mm bound.
    assert 0.0 <= d_value - dims["length_rotors_turning_m"] < 1e-2
    assert dims["fuselage_length_m"] == pytest.approx(TAIL_BUMPER_X_M)  # bumper at the last section
    assert dims["sponson_span_m"] > dims["track_m"]  # main wheels stow inside the sponsons


def test_cabin_aisle_meets_cs29_815() -> None:
    dims = principal_dimensions()
    # 2 x 0.48 - 0.44 = 0.52 m by hand; exact decimal inputs, round-off only.
    assert dims["aisle_width_m"] == pytest.approx(0.52, abs=1e-12)
    assert dims["aisle_width_m"] >= MIN_AISLE_WIDTH_M  # CS 29.815, 11-19 seats
    assert dims["seat_row_width_m"] < CABIN_WIDTH_M  # four seats fit inside the cabin wall


def test_polygon_area_of_a_unit_square_and_a_triangle() -> None:
    assert polygon_area_m2([(0, 0), (1, 0), (1, 1), (0, 1)]) == pytest.approx(1.0)  # exact sum
    assert polygon_area_m2([(0, 0), (2, 0), (0, 3)]) == pytest.approx(3.0)
    with pytest.raises(ModelInputError):
        polygon_area_m2([(0, 0), (1, 1)])


def test_drawn_tail_surfaces_match_the_weight_model_areas() -> None:
    # 1 %: the fin outline is rounded to 1 cm, which moves its area by ~0.02 m^2
    assert fin_area_m2() == pytest.approx(VERTICAL_TAIL_AREA_M2, rel=0.01)
    chord, span = stabiliser_planform_m()
    assert chord * span == pytest.approx(4.0)  # S = 4.0 m^2 by construction
    assert span / chord == pytest.approx(4.0)  # AR 4


def test_tail_rotor_plane_clears_the_boom_and_the_stabiliser() -> None:
    gaps = tail_rotor_gaps_m()
    assert gaps.boom_m > 0.05  # 5 cm minimum, conservative: half-widths at the section top
    assert gaps.stabiliser_m > 0.05
    assert tail_rotor_gaps_m(0.25).boom_m < 0.0  # the Rev2 0.25 m offset sat inside the boom
