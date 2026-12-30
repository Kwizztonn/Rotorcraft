"""Parasite drag build-up: geometry, the Johnson hub law and the Prouty totals (ADR 0020)."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import DRAG_GROWTH_FACTOR, REARWARD_DRAG_RATIO
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.units import ft2_to_m2, kg_to_lb, m2_to_ft2
from rotorcraft.core.drag import (
    drag_build_up,
    fineness_ratio,
    forward_drag_area_m2,
    frontal_area_m2,
    hub_drag_area_m2,
    rearward_drag_area_m2,
    sponson_frontal_area_m2,
)
from rotorcraft.core.layout import section_area_m2

FINITE = st.floats(min_value=0.0, max_value=10.0, allow_nan=False)


def test_section_area_limits():
    assert section_area_m2(1.4, 1.29, 0.0) == pytest.approx(4 * 1.4 * 1.29, rel=1e-12)  # rectangle
    assert section_area_m2(0.7, 0.7, 1.0) == pytest.approx(math.pi * 0.49, rel=1e-12)  # circle
    assert section_area_m2(0.0, 2.0) == 0.0


@pytest.mark.parametrize(
    "args", [(-0.1, 1.0, 0.3), (1.0, -0.1, 0.3), (1.0, 1.0, -0.01), (1.0, 1.0, 1.01)]
)
def test_section_area_rejects_bad_input(args):
    with pytest.raises(ModelInputError):
        section_area_m2(*args)


@given(FINITE, FINITE, st.floats(min_value=0.0, max_value=1.0))
def test_section_area_between_inscribed_and_box(a, b, k):
    area = section_area_m2(a, b, k)
    # Rounding the corners removes at most (4 - pi) min(a, b)^2 from the 4 a b box.
    assert 4 * a * b - (4 - math.pi) * min(a, b) ** 2 - 1e-12 <= area <= 4 * a * b + 1e-12


@given(FINITE, FINITE, st.floats(min_value=0.0, max_value=0.99))
def test_section_area_falls_with_corner_radius(a, b, k):
    assert section_area_m2(a, b, k + 0.01) <= section_area_m2(a, b, k) + 1e-12


def test_frontal_area_by_hand():
    # Station x 2.6-7.7 m: a = 1.40, b = (3.20 - 0.62) / 2 = 1.29, r = 0.35 x 1.29 = 0.4515
    # -> 4 a b - (4 - pi) r^2 = 7.224 - 0.17500 = 7.04900; cowling pi x 1.30 x 0.80 / 2 = 1.63363.
    assert frontal_area_m2() == pytest.approx(7.04900 + 1.63363, abs=1e-4)  # 5-digit hand sums
    assert sponson_frontal_area_m2() == pytest.approx(2 * 0.75 * 0.90, rel=1e-12)


def test_fineness_ratio_sits_where_fig_4_17_was_read():
    # C_D 0.080 is the Bell UH-1 point at l/d 5 in Prouty Fig. 4.17; ours must be close to it.
    assert 4.5 < fineness_ratio() < 6.0
    assert fineness_ratio() == pytest.approx(17.3 / math.sqrt(4 * frontal_area_m2() / math.pi))


def test_hub_law_reproduces_johnson_coefficient():
    # Johnson (2013) §8.6: f_hub = 0.074 sqrt(W lb) ft^2; 20 000 lb -> 10.465 ft^2.
    mass_kg = 20_000 * 0.45359237
    assert m2_to_ft2(hub_drag_area_m2(mass_kg)) == pytest.approx(
        0.074 * math.sqrt(20_000), rel=1e-12
    )


@given(st.floats(min_value=100.0, max_value=50_000.0))
def test_hub_law_scales_with_root_mass(mass):
    assert hub_drag_area_m2(4.0 * mass) == pytest.approx(2.0 * hub_drag_area_m2(mass), rel=1e-12)


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_hub_law_rejects_bad_mass(bad):
    with pytest.raises(ModelInputError):
        hub_drag_area_m2(bad)


def test_build_up_totals_and_shares():
    b = drag_build_up(9600.0)
    assert b.subtotal_m2 == pytest.approx(sum(b), rel=1e-15)
    assert b.total_m2 == pytest.approx(DRAG_GROWTH_FACTOR * b.subtotal_m2, rel=1e-15)
    assert b.cooling_leakage == pytest.approx(0.15 * b.fuselage, rel=1e-12)
    # Johnson §8.6: the hub is 25-50 % of the total parasite area.
    assert 0.25 < b.main_hub / b.subtotal_m2 < 0.50
    # Regression: 2.820 m^2 at 9 600 kg up to Rev3.9 (ADR 0020); the wider cowling and the
    # larger stabiliser of Rev4.0 make it 2.925 m^2 (ADR 0037); 1e-3 m^2 rounding.
    assert b.total_m2 == pytest.approx(2.925, abs=1e-3)


def test_build_up_against_johnson_weight_trend():
    # f = k (W / 1000 lb)^(2/3) ft^2, k 2.5 (current low drag) to 9 (old) [Johnson2013, Fig. 8.8].
    w_lb = kg_to_lb(9600.0)
    k = m2_to_ft2(forward_drag_area_m2(9600.0)) / (w_lb / 1000.0) ** (2.0 / 3.0)
    assert 2.5 < k < 9.0
    # Same check against the disk-area form, C_D 0.008-0.020 on pi R^2 (R = 8.2 m).
    assert 0.008 < forward_drag_area_m2(9600.0) / (math.pi * 8.2**2) < 0.020


def test_rearward_area_keeps_team_ratio():
    assert rearward_drag_area_m2() / forward_drag_area_m2() == pytest.approx(4.1 / 3.4, rel=1e-12)
    assert REARWARD_DRAG_RATIO > 1.0


def test_ft2_round_trip():
    assert ft2_to_m2(m2_to_ft2(2.82)) == pytest.approx(2.82, rel=1e-15)
