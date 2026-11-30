"""Blade-dynamics limits, rotor droop consistency and fleet scheduling."""

import numpy as np
import pytest

from rotorcraft.common.exceptions import SizingError
from rotorcraft.core.dynamics import hub_stiffness_nm_rad, lock_number, rigid_modes
from rotorcraft.core.fleet import plan_fleet
from rotorcraft.core.oei import droop_history, required_inertia_kg_m2


def test_rigid_modes_without_offset():
    modes = rigid_modes(0.0)
    assert modes.flap_per_rev == pytest.approx(1.0, abs=1e-15)  # centrally hinged: 1/rev
    assert modes.lag_per_rev == pytest.approx(0.0, abs=1e-15)
    assert hub_stiffness_nm_rad(6, 0.0, 8.2, 26.0, 70.0) == 0.0


def test_lock_number_definition():
    assert lock_number(1.2, 5.7, 0.5, 2.0, 10.0) == pytest.approx(
        1.2 * 5.7 * 0.5 * 16 / 10, rel=1e-15
    )


def test_frozen_power_closed_form_matches_ode():
    load, avail, omega = 3352.7, 2071.4, 25.97
    inertia = required_inertia_kg_m2(load, avail, omega, 0.9, 0)
    n = droop_history(inertia, load, avail, omega, 0)[1]
    assert n[-1] == pytest.approx(0.9, abs=1e-6)  # ODE tolerance 1e-9 relative
    assert np.all(np.diff(n) < 0)


def test_relieving_load_needs_less_inertia():
    args = (3352.7, 2071.4, 25.97, 0.9)
    assert (
        required_inertia_kg_m2(*args, 3)
        < required_inertia_kg_m2(*args, 2)
        < required_inertia_kg_m2(*args, 0)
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
