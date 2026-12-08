"""Tricycle gear against a taildragger (ADR 0017): statics by hand."""

import math

import pytest

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.gear_options import front_load_share, taildragger, tricycle


def test_front_share_is_the_lever_rule_and_shares_sum_to_one() -> None:
    # CG 1 m ahead of the rear point on a 4 m base: the front point carries 1/4 (exact).
    assert front_load_share(3.0, 0.0, 4.0) == pytest.approx(0.25)
    assert front_load_share(0.0, 0.0, 4.0) == pytest.approx(1.0)  # CG over the front point
    with pytest.raises(ModelInputError):
        front_load_share(5.0, 0.0, 4.0)


def test_tricycle_nose_share_falls_as_the_cg_moves_aft() -> None:
    option = tricycle((6.5, 6.7), 1.95, 8.15)
    assert option.front_share[0] == pytest.approx((8.15 - 6.5) / 6.2)  # same formula, round-off
    assert option.front_share[0] > option.front_share[1]
    assert option.pitch_deg == 0.0


def test_taildragger_geometry_by_hand() -> None:
    # z_cg 2.0 m at 45 deg puts the mains 2.0 m ahead of the forward CG (tan 45 = 1).
    option = taildragger((6.0, 6.0), 2.0, (14.0, 1.0), 45.0, 3.0)
    assert option.x_front_m == pytest.approx(4.0)
    assert option.front_share[0] == pytest.approx(0.8)  # (14 - 6) / (14 - 4)
    assert option.pitch_deg == pytest.approx(math.degrees(math.atan(0.1)))
    assert option.extension_m == pytest.approx(1.0 - 10.0 * math.tan(math.radians(3.0)))


def test_taildragger_needs_no_extension_when_the_contact_is_low_enough() -> None:
    option = taildragger((6.0, 6.0), 2.0, (14.0, 0.2), 45.0, 3.0)
    assert option.extension_m == 0.0  # 0.2 m < 10 m x tan 3 deg = 0.52 m
    with pytest.raises(ModelInputError):
        taildragger((6.0, 6.0), 2.0, (3.0, 0.2), 45.0, 3.0)  # tail contact ahead of the mains
