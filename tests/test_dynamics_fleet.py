"""Rigid blade-model limits and fleet scheduling."""

import pytest

from rotorcraft.common.exceptions import SizingError
from rotorcraft.core.dynamics import (
    blade_mass_moments,
    hub_stiffness_nm_rad,
    lock_number,
    rigid_modes,
)
from rotorcraft.core.fleet import plan_fleet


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
