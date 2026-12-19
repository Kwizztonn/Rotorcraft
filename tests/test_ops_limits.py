"""Operating limits from Prouty Ch. 2 and the tail-drive torque rule (p. 116)."""

import math

import pytest

from rotorcraft.common.constants import TAIL_RPM
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.ops_limits import hover_induced_velocity_m_s, ops_limits, seddon_vmax_m_s


def test_hover_induced_velocity_momentum_theory():
    # v_h = sqrt(T / (2 rho A)); 1e-12: closed form, round-off only.
    assert hover_induced_velocity_m_s(2.0, 1.0, 1.0) == pytest.approx(1.0, rel=1e-12)
    assert hover_induced_velocity_m_s(97360.15, 1.1644, math.pi * 8.2**2) == pytest.approx(
        14.068,
        abs=1e-3,  # review.json hover vi_m_s at Rev3.8 MGW, printed to 3 decimals
    )


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_hover_induced_velocity_rejects_bad_input(bad):
    for args in ((bad, 1.0, 1.0), (1.0, bad, 1.0), (1.0, 1.0, bad)):
        with pytest.raises(ModelInputError):
            hover_induced_velocity_m_s(*args)


def test_ops_limits_scale_with_v_h():
    o = ops_limits(2.0, 1.0, 1.0, 0.0)  # v_h = 1 m/s
    # Prouty Ch. 2 ratios; exact multiples of v_h.
    assert (o["vrs_low_m_s"], o["vrs_high_m_s"]) == pytest.approx((0.23, 1.25), rel=1e-12)
    assert o["autorotation_vertical_m_s"] == pytest.approx(2.0, rel=1e-12)
    assert o["vrs_low_m_s"] < o["v_h_m_s"] < o["vrs_high_m_s"] < o["autorotation_vertical_m_s"]


def test_tail_drive_torque_is_twice_hover_torque():
    o = ops_limits(97360.15, 1.1644, math.pi * 8.2**2, 191.325)
    q = 191.325e3 / (TAIL_RPM * 2.0 * math.pi / 60.0)
    # Q = P / Omega and the factor 2 [Prouty1990, p. 116]; 1e-12 round-off.
    assert o["tail_hover_torque_nm"] == pytest.approx(q, rel=1e-12)
    assert o["tail_drive_design_torque_nm"] == pytest.approx(2.0 * q, rel=1e-12)
    assert o["tail_hover_torque_nm"] == pytest.approx(1522.5, abs=0.1)  # hand value, 0.1 N m


@pytest.mark.parametrize("bad", [-1.0, math.nan, math.inf])
def test_ops_limits_rejects_bad_tail_power(bad):
    with pytest.raises(ModelInputError):
        ops_limits(2.0, 1.0, 1.0, bad)


def test_seddon_vmax_cube_root():
    # P = rho f V^3 inverted; 1e-12 round-off.
    assert seddon_vmax_m_s(8.0, 1.0, 1.0) == pytest.approx(20.0, rel=1e-12)
    # Doubling f lowers V by 2^(1/3).
    ratio = seddon_vmax_m_s(3082.6, 1.1644, 2.82) / seddon_vmax_m_s(3082.6, 1.1644, 5.64)
    assert ratio == pytest.approx(2.0 ** (1.0 / 3.0), rel=1e-12)
    assert seddon_vmax_m_s(3082.6, 1.1644, 2.82) == pytest.approx(97.92, abs=0.01)  # hand, 190 kt


@pytest.mark.parametrize("bad", [0.0, -5.0, math.nan, math.inf])
def test_seddon_vmax_rejects_bad_input(bad):
    for args in ((bad, 1.0, 1.0), (1.0, bad, 1.0), (1.0, 1.0, bad)):
        with pytest.raises(ModelInputError):
            seddon_vmax_m_s(*args)
