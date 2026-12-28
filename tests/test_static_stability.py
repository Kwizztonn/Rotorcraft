"""Static stability: rotor derivatives against first principles, tail and fuselage by hand."""

import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    FUSELAGE_PITCH_SLOPE_PER_RAD,
    FUSELAGE_YAW_SLOPE_PER_RAD,
    HORIZONTAL_TAIL_AREA_M2,
    KNOT_M_S,
    POLAR_LIFT_SLOPE_PER_RAD,
    STABILISER_DYNAMIC_PRESSURE_RATIO,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core import static_stability
from rotorcraft.core.aircraft import AircraftModel
from rotorcraft.core.static_stability import (
    induced_factor,
    pitch_stiffness,
    rotor_derivatives,
    surface_lift_slope,
    yaw_stiffness,
)

A = POLAR_LIFT_SLOPE_PER_RAD
S = 0.114
TC = 0.09
MASS_KG = 9600.0
V_M_S = 135.0 * KNOT_M_S


def _loads(mu: float, theta0: float, inflow_nf: float) -> tuple[float, float, float]:
    """t_c, a_1 and h_cD by integration over the disc (disc axes, no reverse flow)."""
    a1 = 2.0 * mu * (4.0 * theta0 / 3.0 + inflow_nf) / (1.0 - mu**2 / 2.0)
    lam = inflow_nf + mu * a1
    x, wx = np.polynomial.legendre.leggauss(8)
    x, wx = (x + 1.0) / 2.0, wx / 2.0
    psi = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)[:, None]
    ut = x + mu * np.sin(psi)
    lift = (theta0 - a1 * np.sin(psi)) * ut**2 + lam * ut
    drag = -((theta0 - a1 * np.sin(psi)) * ut + lam) * lam * np.sin(psi)
    return (
        A / 2.0 * float(np.mean(lift @ wx)),
        a1,
        A / 2.0 * float(np.mean(drag @ wx)),
    )


def _trim(mu: float, lam_d: float) -> tuple[float, float]:
    """Collective and no-feathering inflow that give TC and lam_d (linear, by Cramer)."""
    base = np.array(_loads(mu, 0.0, 0.0)[:2])
    col = np.array([np.array(_loads(mu, *e)[:2]) - base for e in ((1.0, 0.0), (0.0, 1.0))]).T
    system = np.array([col[0], [mu * col[1, 0], 1.0 + mu * col[1, 1]]])
    theta0, inflow = np.linalg.solve(system, [TC, lam_d])
    return float(theta0), float(inflow)


@pytest.mark.parametrize("mu", [0.15, 0.25, 0.33, 0.40])
def test_derivatives_match_a_gust_on_the_integrated_rotor(mu: float) -> None:
    lam_d = -0.03 - S * TC / (2.0 * mu)
    d = rotor_derivatives(mu, S, TC, lam_d)
    theta0, inflow = _trim(mu, lam_d)
    step = 1e-5
    # A gust w enters the no-feathering inflow; the induced velocity S t_c / (2 mu) reacts.
    tc_up = TC
    for _ in range(200):  # fixed point: contraction factor a s / (8 mu) < 0.6
        tc_up = _loads(mu, theta0, inflow + step - S * (tc_up - TC) / (2.0 * mu))[0]
    _, a1, hc = _loads(mu, theta0, inflow)
    tc_g, a1_g, hc_g = _loads(mu, theta0, inflow + step - S * (tc_up - TC) / (2.0 * mu))
    # rel 1e-6: the loads are linear (t_c, a_1), so only round-off over the step remains
    assert (tc_g - TC) / step == pytest.approx(d.thrust, rel=1e-6)
    assert (a1_g - a1) / step == pytest.approx(d.flapping, rel=1e-6)
    # Bramwell's (5.77) leaves out the disc tilt in the change of lambda_D (mu da_1/dw).
    left_out = A / 4.0 * (a1 / 2.0 - mu * theta0) * mu * d.flapping
    # abs 1e-4: h_c is quadratic, so the forward difference has an error of the step size
    assert (hc_g - hc) / step == pytest.approx(d.h_force + left_out, abs=1e-4)
    assert abs(left_out) < 0.2 * d.thrust  # small against the thrust change


def test_lift_slope_limits_and_prouty_fin() -> None:
    assert surface_lift_slope(1e6) == pytest.approx(2.0 * math.pi, rel=1e-5)  # 2D limit, 2/A left
    assert surface_lift_slope(1e-3) == pytest.approx(math.pi * 1e-3 / 2.0, rel=1e-3)  # slender wing
    # Prouty's example helicopter at 115 kt: fin 33 ft^2, A = 1.8, arm 35 ft, q = 44.8 lb/ft^2,
    # 101 290 ft lb/rad in App. A; 10 % for the lift slope that he reads from a chart.
    fin = 44.8 * STABILISER_DYNAMIC_PRESSURE_RATIO * 33.0 * surface_lift_slope(1.8) * 35.0
    assert fin == pytest.approx(101_290.0, rel=0.10)


def test_fuselage_slopes_reproduce_the_prouty_example() -> None:
    # body 57 x 8 x 10 ft; yaw 36 900 ft lb/rad at 115 kt (App. A), 1 %: rounded q
    assert pytest.approx(36_900.0, rel=0.01) == FUSELAGE_YAW_SLOPE_PER_RAD * 10.0 * 57.0**2 * 44.8
    # 0.0685 per rad from the slope of Fig. 8.24, read to three digits
    assert pytest.approx(0.0685, abs=5e-5) == FUSELAGE_PITCH_SLOPE_PER_RAD


@given(mu=st.floats(0.05, 0.45), s=st.floats(0.05, 0.2))
def test_induced_factor_is_a_fraction_that_grows_with_speed(mu: float, s: float) -> None:
    assert 0.0 < induced_factor(mu, s) < induced_factor(1.1 * mu, s) < 1.0


def test_pitch_build_up_signs_and_neutral_area(monkeypatch: pytest.MonkeyPatch) -> None:
    ac = AircraftModel()
    p = pitch_stiffness(ac, MASS_KG, V_M_S, 6.6, 1.95)
    assert p.stabiliser < 0.0 < min(p.fuselage, p.hub, p.thrust_tilt)
    aft = pitch_stiffness(ac, MASS_KG, V_M_S, 6.7, 1.95)
    assert aft.total > p.total  # an aft CG is less stable
    monkeypatch.setattr(
        static_stability, "HORIZONTAL_TAIL_AREA_M2", HORIZONTAL_TAIL_AREA_M2 * p.neutral_area_ratio
    )
    neutral = pitch_stiffness(ac, MASS_KG, V_M_S, 6.6, 1.95)
    assert abs(neutral.total) < 1e-9 * p.fuselage  # round-off of the sum


def test_yaw_is_weathercock_stable_and_fuselage_is_not() -> None:
    tail = AircraftModel().tail
    y = yaw_stiffness(tail, V_M_S, 6.6)
    assert y.fuselage < 0.0 < min(y.fin, y.tail_rotor)
    assert sum(y) > 0.0
    # rel 1e-12: dynamic pressure only, so exactly V^2
    assert yaw_stiffness(tail, 2.0 * V_M_S, 6.6).fin == pytest.approx(4.0 * y.fin, rel=1e-12)


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan])
def test_invalid_inputs_raise(bad: float) -> None:
    with pytest.raises(ModelInputError):
        surface_lift_slope(bad)
    with pytest.raises(ModelInputError):
        induced_factor(bad, S)
    with pytest.raises(ModelInputError):
        induced_factor(0.3, bad)
    with pytest.raises(ModelInputError):
        rotor_derivatives(1.0, S, TC, -0.05)
