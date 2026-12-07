"""Rating structure, fuel model and AFDD / lecture weight checks."""

import pytest

from rotorcraft.core.engine import Powerplant, power_lapse
from rotorcraft.core.weights import (
    DriveInputs,
    drive_weights,
    lecture_transmission_kg,
    rotor_weights,
)
from rotorcraft.core.yaw import ndarc_tail_diameter_m


def test_lecture_power_lapse_hand_values():
    # UUM527E-Systems p. 9: k_t 1.07, k_t2 5.4, k_h 1.14, k_h2 0.2.
    # SL ISA+15: theta = 303.15 / 288.15.
    x = 15.0 / 288.15
    assert power_lapse(0.0) == pytest.approx(1 - 1.07 * x - 5.4 * x * x, rel=1e-15)  # round-off
    t = 288.15 - 0.0065 * 1830.0
    dt, dp = (t + 15.0) / 288.15 - 1, (t / 288.15) ** (9.80665 / (287.05 * 0.0065)) - 1
    hand = (1 - 1.07 * dt - 5.4 * dt * dt) * (1 + 1.14 * dp + 0.2 * dp * dp)
    assert power_lapse(1830.0) == pytest.approx(hand, rel=1e-14)  # ISA pressure altitude, round-off
    assert 0.77 < power_lapse(1830.0) < power_lapse(915.0) < power_lapse(0.0) < 0.93


def test_rfp_rating_ratios():
    r = Powerplant().ratings(0.0)
    one = 1736.0 * (1 - 0.045) * power_lapse(0.0)
    assert r.mcp_aeo_kw == pytest.approx(2 * one, rel=1e-15)
    assert r.top_aeo_kw / r.mcp_aeo_kw == pytest.approx(1.10, rel=1e-15)  # RFP DDN 6
    assert r.oei30_kw / one == pytest.approx(1.37, rel=1e-15)  # RFP DDN 6


def test_psfc_falls_with_power():
    pp = Powerplant()
    assert pp.psfc_kg_kwh(300.0, 0.0) > pp.psfc_kg_kwh(1600.0, 0.0) > pp.psfc_kg_kwh(3183.0, 0.0)
    assert pp.fuel_flow_one_engine_kg_h(1000.0, 915.0) * 2 == pytest.approx(
        pp.fuel_flow_kg_h(2000.0, 915.0), rel=1e-15
    )


def test_ndarc_drive_weight_30_nov_values():
    # 30 Nov summary: 953.16 + 48.12 + 18.83 = 1,020.12 kg (rounded to 0.01 kg -> 1e-5).
    blades = rotor_weights(6, 8.2, 0.49, 248 * 3.141592653589793 / 30 * 8.2)
    w = drive_weights(
        DriveInputs(3183.1296, 21945.0, 248.0, 1200.0, 3, 2, 3.0, 10.2, blades.blades_kg, 212.9572)
    )
    assert w.gearbox_and_rotor_shaft_kg == pytest.approx(953.16, rel=1e-5)
    assert w.drive_shafts_kg == pytest.approx(48.12, rel=1e-4)
    assert w.rotor_brake_kg == pytest.approx(18.83, rel=1e-3)
    assert w.total_kg == pytest.approx(1020.12, rel=1e-5)


def test_lecture_regression():
    assert lecture_transmission_kg(3183.1296) == pytest.approx(
        0.3507 * 3183.1296 - 106.31, rel=1e-15
    )


def test_ndarc_tail_regression():
    # Rev2 calc.json: 3.382 m at MGW 10,374.6 kg.
    assert ndarc_tail_diameter_m(8.2, 10374.579262349642) == pytest.approx(3.382, abs=5e-4)
