"""ISA+15 atmosphere: sea-level values and monotonic lapse."""

import math

import pytest

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.atmosphere import hot_day


def test_sea_level_isa_plus_15():
    atm = hot_day(0.0)
    # rho = p0 / (R (288.15 + 15)), a = sqrt(1.4 R T); same constants, so 1e-12.
    assert atm.density_kg_m3 == pytest.approx(101325.0 / (287.05 * 303.15), rel=1e-12)
    assert atm.sound_speed_m_s == pytest.approx(math.sqrt(1.4 * 287.05 * 303.15), rel=1e-12)


def test_standard_day_matches_isa_table():
    # ISA sea level 1.2250 kg/m^3 and 340.29 m/s (ICAO Doc 7488); R = 287.05 vs 287.053 -> 1e-4.
    atm = hot_day(0.0, delta_isa_k=0.0)
    assert atm.density_kg_m3 == pytest.approx(1.2250, rel=1e-4)
    assert atm.sound_speed_m_s == pytest.approx(340.29, rel=1e-4)


def test_density_falls_with_altitude():
    values = [hot_day(h).density_kg_m3 for h in (0.0, 915.0, 1830.0, 3000.0)]
    assert values == sorted(values, reverse=True)


def test_rejects_stratosphere():
    with pytest.raises(ModelInputError):
        hot_day(12_000.0)
