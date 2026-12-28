"""Dollar estimate and landing-gear drop: hand calculations and limits."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import OLEO_EFFICIENCY
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.cost import base_price_usd_1994, cost_review
from rotorcraft.core.fleet import ctm_maintenance_usd_per_fh, plan_fleet
from rotorcraft.core.gear_drop import gear_drop, ground_load_factor

KG_PER_LB, KW_PER_HP = 0.45359237, 0.745699872  # NIST SP 811


def test_base_price_by_hand() -> None:
    # [HarrisScully1998, eqs. (7)-(8)]: turbine 1.794, multi-engine 1.344, US 1.000,
    # single rotor 1.000, retractable gear 1.115
    expected = 269.0 * 1.794 * 1.344 * 1.115 * 14_000.0**0.4638 * 4_500.0**0.5945 * 6**0.1643
    price = base_price_usd_1994(14_000.0 * KG_PER_LB, 4_500.0 * KW_PER_HP, 6)
    assert price == pytest.approx(expected, rel=1e-9)  # digits of the unit factors


@pytest.mark.parametrize("bad", [(0.0, 3e3, 6), (6e3, math.nan, 6), (6e3, 3e3, 0)])
def test_base_price_rejects_bad_input(bad: tuple[float, float, int]) -> None:
    with pytest.raises(ModelInputError):
        base_price_usd_1994(*bad)


def test_cost_review_uses_one_price_level_and_adds_up() -> None:
    fleet = plan_fleet((6180.0, 10_260.0), (915.0, 1556.0), 10)
    c = cost_review(6354.0, 3391.0, 6, fleet, 400)
    assert c["inflation"] == pytest.approx(2.172, abs=5e-4)  # 321.943 / 148.2, three decimals
    assert c["price_2025"] == pytest.approx(c["base_price_1994"] * 1.10 * c["inflation"])
    assert c["price_2025_range"][0] < c["price_2025"] < c["price_2025_range"][1]
    assert c["maintenance_2025_per_fh"] == pytest.approx(
        ctm_maintenance_usd_per_fh(6354.0, 3391.0) * c["inflation"]
    )
    # 0.81482 kg/L and 3.785411784 L/US gal, 2.114 $/US gal
    fuel = fleet.fuel_per_day_kg / 0.81482 / 3.785411784 * 2.114
    assert c["fuel_2025_per_day"] == pytest.approx(fuel, rel=1e-9)  # digits of the unit factor
    per_pax = (fuel + c["maintenance_2025_per_day"]) / 400
    assert c["fuel_and_maintenance_2025_per_passenger"] == pytest.approx(per_pax, rel=1e-9)
    with pytest.raises(ModelInputError):
        cost_review(6354.0, 3391.0, 6, fleet, 0)


def test_gear_drop_by_hand() -> None:
    d = gear_drop()
    # (0.2032 / 0.25 + 1 - 2/3) / 0.80 and (0.3048 / 0.25 + 1 - 1) / 0.80; exact arithmetic
    assert d.limit == pytest.approx((0.8128 + 1.0 / 3.0) / 0.8, rel=1e-12)
    assert d.reserve == pytest.approx(1.2192 / 0.8, rel=1e-12)
    assert d.inertia == pytest.approx(d.limit + 2.0 / 3.0, rel=1e-12)


@given(h=st.floats(0.0, 1.0), lift=st.floats(0.0, 1.0), stroke=st.floats(0.05, 0.6))
def test_gear_energy_balance_closes(h: float, lift: float, stroke: float) -> None:
    n = ground_load_factor(h, lift, stroke)
    # abs 1e-12 m: round-off of the energy over the weight
    assert OLEO_EFFICIENCY * n * stroke == pytest.approx(h + (1.0 - lift) * stroke, abs=1e-12)
    assert ground_load_factor(h, lift, 2.0 * stroke) <= n


@pytest.mark.parametrize("bad", [(-0.1, 0.5, 0.2), (0.2, 1.1, 0.2), (0.2, 0.5, 0.0)])
def test_gear_drop_rejects_bad_input(bad: tuple[float, float, float]) -> None:
    with pytest.raises(ModelInputError):
        ground_load_factor(*bad)
