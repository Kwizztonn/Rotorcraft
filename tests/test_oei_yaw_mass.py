"""OEI screens, yaw sweep, CG envelope and the characteristic speeds."""

import numpy as np
import pytest

from rotorcraft.common.constants import KNOT_M_S, REV31_HUB_HEIGHT_M
from rotorcraft.core.aircraft import AircraftModel, TailRotor
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.mass import cg_envelope, empty_groups
from rotorcraft.core.oei import LandingProfile, rejected_landing, static_oei_mass_limit
from rotorcraft.core.performance import SpeedSchedule, power_grid
from rotorcraft.core.rotor import RotorDesign
from rotorcraft.core.yaw import worst_heading, yaw_sweep

OEI = Powerplant().ratings(0.0).oei30_kw


REV2 = AircraftModel(  # Rev2 planform and surrogate polar (airfoils=None)
    RotorDesign(twist_deg=-14.0, taper=0.82, airfoils=None, tip=None, rpm=248.0),
    TailRotor(3.30, 25.0),
    REV31_HUB_HEIGHT_M,
)


def test_static_oei_limit_golden(rev38_download):
    # Rev2 results.json oei[0]: 9,461.04 kg at 0 kt (Rev2 rotor and tail) with the Rev2 OEI power,
    # 1.37 x 1736 kW x (1 - 0.045) x 0.96 (Rev2 hot-day factor; the lecture lapse replaced it,
    # ADR 0008).
    rev2_oei = 1.37 * 1736.0 * (1 - 0.045) * 0.96
    assert static_oei_mass_limit(REV2, rev2_oei, 0.0) == pytest.approx(9461.042878507391, rel=1e-6)
    assert static_oei_mass_limit(REV2, rev2_oei, 46.65 * KNOT_M_S) is None  # above the 12 t ceiling


def test_rejected_landing_profile():
    res = rejected_landing(AircraftModel(), 9915.9, OEI, 12_310.0, LandingProfile())
    # LDP geometry of the Rev2 common LDP (16.425 m, 132 m): profile integrals, 1e-3.
    assert res.ldp_height_m == pytest.approx(16.425, rel=1e-3)
    assert res.ldp_distance_m == pytest.approx(132.0, rel=1e-3)
    assert res.height_m[-1] == pytest.approx(0.0, abs=1e-9)
    # 9,916 kg (Rev2) is above the 9,439 kg hover limit of one engine: the rotor slows below
    # the 90 % floor. The Rev3.9 arrival mass stays above it.
    assert res.nr_min < 0.9
    assert rejected_landing(AircraftModel(), 9202.0, OEI, 11_101.0, LandingProfile()).nr_min > 0.9


def test_yaw_sweep_any_direction(rev38_download):
    pts = yaw_sweep(REV2, 10374.58, (35 * KNOT_M_S,), step_deg=30.0)
    assert len(pts) == 12
    worst = worst_heading(pts, 35 * KNOT_M_S)
    # Rev2 audit.json at 35 kt: 6,643.9 N; +0.23 % since the profile power
    # carries the H-force work (Rev3.2).
    assert worst.required_n == pytest.approx(6659.26, rel=1e-3)


def test_cg_envelope_single_seating_and_weighted_mean():
    groups = empty_groups(415.0, 100.0, 25.0, 0.0, 0.0)
    full = cg_envelope(groups, 16, [("TO", 10374.6)], 2007.0)[0]
    assert full.x_min_m == pytest.approx(
        full.x_max_m, abs=1e-12
    )  # all 16 seats occupied: one seating
    some = cg_envelope(groups, 10, [("TO", 10374.6)], 2007.0)[0]
    assert some.x_min_m < some.x_max_m


def test_speed_schedule_ordering():
    sched = SpeedSchedule(power_grid(AircraftModel(), 1830.0), Powerplant())
    vbr, vlrc = sched.best_range_and_lrc(10_000.0)
    vbe = sched.optimum(10_000.0, "END")
    assert vlrc is not None and vbe < vbr < vlrc
    sr = sched.specific_range_m_kg(10_000.0)
    speeds = np.asarray(power_grid(AircraftModel(), 1830.0).table_kw.shape)
    assert speeds[1] == len(sr)
