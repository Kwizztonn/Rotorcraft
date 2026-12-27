"""Rigid blade-model limits, fleet scheduling, cost and ditching floats."""

import math

import pytest

from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.core.ditching import size_floats
from rotorcraft.core.dynamics import (
    blade_mass_moments,
    hub_stiffness_nm_rad,
    lock_number,
    rigid_modes,
)
from rotorcraft.core.fleet import ctm_maintenance_usd_per_fh, plan_fleet


def test_rigid_modes_without_offset():
    modes = rigid_modes(0.0, 8.2, blade_mass_moments(100.0, 8.2, 0.0))
    assert modes.flap_per_rev == pytest.approx(1.0, abs=1e-15)  # centrally hinged: 1/rev
    assert modes.lag_per_rev == pytest.approx(0.0, abs=1e-15)


def test_rigid_modes_uniform_blade_limit():
    e = 0.05
    modes = rigid_modes(e, 8.2, blade_mass_moments(100.0, 8.2, e))
    term = 3.0 * e / (2.0 * (1.0 - e))  # uniform blade [Leishman2006, Ch. 4]
    assert modes.flap_per_rev**2 == pytest.approx(1.0 + term, rel=1e-12)  # closed form, round-off
    assert modes.lag_per_rev**2 == pytest.approx(term, rel=1e-12)
    assert hub_stiffness_nm_rad(6, 0.0, 8.2, 26.0, 70.0) == 0.0


def test_lock_number_definition():
    assert lock_number(1.2, 5.7, 0.5, 2.0, 10.0) == pytest.approx(
        1.2 * 5.7 * 0.5 * 16 / 10, rel=1e-15
    )


def test_fleet_respects_day_and_covers_sorties():
    plan = plan_fleet((115.69 * 60, 196.79 * 60), (986.9, 1696.5), 10)
    assert plan.sorties == (13, 20)
    assert sum(i for i, _ in plan.plans) >= 13 and sum(j for _, j in plan.plans) >= 20
    assert all(i * plan.cycle_s[0] + j * plan.cycle_s[1] <= 12 * 3600 for i, j in plan.plans)
    assert plan.aircraft == 10


def test_fleet_rejects_zero_passengers():
    with pytest.raises(SizingError):
        plan_fleet((3600.0, 3600.0), (100.0, 100.0), 0)


def test_ctm_maintenance_cost_by_hand():
    # c = 0.49885 W_E^0.3746 P^0.4635, 1994 $ per FH (lb, hp) [Johnson2012NDARC, §6-1]
    we_lb, p_hp = 10_000.0, 3_000.0
    kg, kw = we_lb * 0.45359237, p_hp * 0.745699872  # NIST SP 811 factors
    expected = 0.49885 * we_lb**0.3746 * p_hp**0.4635
    assert ctm_maintenance_usd_per_fh(kg, kw) == pytest.approx(expected, rel=1e-9)  # factor digits
    with pytest.raises(ModelInputError):
        ctm_maintenance_usd_per_fh(0.0, kw)


def test_floats_carry_the_mass_with_buoyancy_under_the_cg():
    f = size_floats(9650.0, 6.6)
    # Archimedes, 25 % excess in fresh water (AC 29-2C MG 10-4 item 5); rel 1e-12 is round-off
    assert f.total_m3 * 1000.0 == pytest.approx(1.25 * 9650.0, rel=1e-12)
    moment = f.nose_m3 * 1.75 + f.sponson_m3 * 7.35  # float-centre stations
    assert moment / f.total_m3 == pytest.approx(6.6, rel=1e-12)  # buoyancy centre under CG
    assert 2 * math.pi * f.sponson_diameter_m**2 / 4 * 3.9 == pytest.approx(f.sponson_m3, rel=1e-12)
    with pytest.raises(ModelInputError):
        size_floats(9650.0, 9.5)
