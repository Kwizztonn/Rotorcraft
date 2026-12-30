"""Hover BEMT, momentum inflow, forward trim and the level-flight balance."""

import math
from dataclasses import replace

import numpy as np
import pytest

from rotorcraft.common.constants import DOWNLOAD_FRACTION, KNOT_M_S, REV31_HUB_HEIGHT_M
from rotorcraft.common.exceptions import ConvergenceError, ModelInputError
from rotorcraft.core.aircraft import AircraftModel, TailRotor, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.closed_form import hover_cp, hover_fm
from rotorcraft.core.drag import forward_drag_area_m2
from rotorcraft.core.forward import _Disc, forward_bet, momentum_inflow, panel_stall_ratios
from rotorcraft.core.hover import hover_bemt
from rotorcraft.core.rotor import RotorDesign, blade_mesh

MGW = 10374.579262349642
MGW_REV40 = 9669.54
V_LRC_M_S = 163.5 * KNOT_M_S


def test_momentum_inflow_limits():
    rho, area, thrust = 1.164, 211.24, 1.0e5
    vh = math.sqrt(thrust / (2 * rho * area))
    # Hover: v_i = v_h exactly; high speed: v_i -> T / (2 rho A V) (Glauert) within 0.1 %.
    assert momentum_inflow(thrust, rho, area, 0.0) == pytest.approx(vh, rel=1e-12)
    assert momentum_inflow(thrust, rho, area, 80.0) == pytest.approx(
        thrust / (2 * rho * area * 80.0), rel=1e-3
    )


def test_bemt_meets_thrust_and_momentum_bound():
    d, atm = RotorDesign(), hot_day(0.0)
    s = hover_bemt(d, atm, 105_000.0)
    ideal = 105_000.0 * math.sqrt(105_000.0 / (2 * atm.density_kg_m3 * d.disk_area_m2)) / 1000
    assert s.thrust_n == pytest.approx(105_000.0, rel=1e-6)  # Brent xtol on collective
    assert ideal < s.induced_kw + s.profile_kw  # FM < 1
    assert 0.6 < ideal / (s.induced_kw + s.profile_kw) < 0.85


def test_forward_trim_converges_with_small_hub_moments():
    s = forward_bet(RotorDesign(), hot_day(1830.0), 104_000.0, 135 * KNOT_M_S, 0.0)
    assert s.converged
    assert s.residual < 1e-3  # normalised thrust error and first-harmonic hub moments


def test_linear_inflow_is_larger_behind_the_hub():
    # Glauert: lambda_i = lambda_0 (1 + k_x x cos psi), psi = 0 aft [Leishman2006, Eq. 3.175].
    design, atmos = RotorDesign(), hot_day(1830.0)
    speed = 80.0
    disc = _Disc(design, atmos, 97_000.0, speed, 0.0, 0.0)
    psi = blade_mesh(design).psi_rad
    aft, front = int(np.argmin(np.abs(psi))), int(np.argmin(np.abs(psi - np.pi)))
    # The blade meets the same U_T fore and aft, so the inflow angle orders the induced velocity.
    vz = np.tan(disc.cone) * disc.vt
    assert np.all(vz[:, aft] > disc.vi)
    assert np.all(vz[:, front] < disc.vi)
    gradient = design.skew * speed / np.hypot(speed, disc.vi)
    expected = disc.vi * (1.0 + gradient * blade_mesh(design).x * np.cos(psi[aft]))
    np.testing.assert_allclose(vz[:, aft], expected, rtol=1e-9)  # tan(arctan2) round-off only


def test_inflow_gradient_sets_lateral_cyclic_and_rear_stall_peak(baseline):
    # More downwash over the tail needs more pitch there: A_1 > 0 with theta = ... + A_1 cos psi.
    s = level_flight(baseline.design.aircraft, MGW_REV40, 1830.0, V_LRC_M_S, retain=True).rotor
    mesh = blade_mesh(baseline.design.aircraft.rotor)
    assert s.cyclic_vec_deg[0] == pytest.approx(0.32, abs=0.01)  # printed to two decimals
    lifting = (mesh.x[:, None] >= 0.45) & (s.fields["vt"] > 0.0) & (s.fields["dt"] > 0.0)
    peak = np.unravel_index(np.argmax(np.where(lifting, s.fields["load"], 0.0)), lifting.shape)
    assert np.degrees(mesh.psi_rad[peak[1]]) == pytest.approx(246.0, abs=1.9)  # half a cell


REV2 = AircraftModel(  # Rev2 planform and surrogate polar (airfoils=None)
    RotorDesign(twist_deg=-14.0, taper=0.82, airfoils=None, tip=None, rpm=248.0),
    TailRotor(3.30, 25.0),
    REV31_HUB_HEIGHT_M,
)


def test_stall_screen_ignores_sections_that_carry_no_lift(baseline):
    # A station at the edge of the reverse-flow region (0.47R, psi ~ 268 deg) sees U_T of a few
    # m/s, so its C_l is large while its thrust is about zero; it must not set the stall ratio.
    s = level_flight(baseline.design.aircraft, MGW_REV40, 1830.0, V_LRC_M_S, retain=True).rotor
    f, x = s.fields, blade_mesh(baseline.design.aircraft.rotor).x
    screen = (x[:, None] >= 0.45) & (f["vt"] > 0.0)
    lifting = np.where(screen & (f["dt"] > 0.0), f["load"], 0.0)
    assert np.max(np.where(screen, f["load"], 0.0)) > 1.2  # the artefact is in the field
    assert s.stall_ratio_max == pytest.approx(np.max(lifting), rel=1e-12)  # same array maximum
    # 0.95 at 0.92R, psi 246 deg: report value, two decimals.
    assert s.stall_ratio_max == pytest.approx(0.95, abs=0.005)
    assert x[np.unravel_index(lifting.argmax(), lifting.shape)[0]] > 0.85


def test_panel_stall_curves_are_smooth_where_the_envelope_kinks(baseline):
    # Regression (instructor, 24 Dec 2026): the peak-over-the-disc curve bends sharply near 120 kt.
    # The peak jumps from the inner SC1095 end (0.47R) to the outer SC1095 panel (0.86R); the outer
    # panel alone is smooth and governs cruise.
    ac = baseline.design.aircraft
    kts = np.arange(100.0, 156.0, 5.0)
    states = [level_flight(ac, MGW_REV40, 1830.0, k * KNOT_M_S, retain=True).rotor for k in kts]
    panels = [panel_stall_ratios(ac.rotor, s) for s in states]
    inner, middle, outer = (np.array([p[i] for p in panels]) for i in range(3))
    peak = np.array([s.stall_ratio_max for s in states])
    # The panels cover the whole screened span, so their maximum is the disc maximum.
    np.testing.assert_allclose(np.max([inner, middle, outer], axis=0), peak, rtol=1e-12)
    assert np.all(peak[kts <= 115.0] == inner[kts <= 115.0])
    assert np.all(peak[kts >= 120.0] == outer[kts >= 120.0])
    # Slope change between 5-kt steps: 0.015 at the envelope kink; a smooth curve stays under a
    # third of that.
    bend = np.max(np.abs(np.diff(peak, 2)))
    assert bend > 0.012
    assert np.max(np.abs(np.diff(outer, 2))) < bend / 3.0


def test_panel_stall_ratios_need_a_retained_layout_state(baseline):
    ac = baseline.design.aircraft
    with pytest.raises(ModelInputError, match="retain"):
        panel_stall_ratios(ac.rotor, level_flight(ac, MGW_REV40, 1830.0, V_LRC_M_S).rotor)
    plain = replace(ac.rotor, airfoils=None)
    state = level_flight(replace(ac, rotor=plain), MGW_REV40, 1830.0, V_LRC_M_S, retain=True).rotor
    with pytest.raises(ModelInputError, match="layout"):
        panel_stall_ratios(plain, state)


def test_rev2_hover_golden(rev38_download):
    # Golden values from the 25 Nov Rev2 package (results.json); 1e-9 relative.
    s = level_flight(REV2, MGW, 0.0, 0.0)
    assert s.installed_kw == pytest.approx(2466.6205208985116, rel=1e-9)
    assert s.rotor.collective_deg == pytest.approx(9.82063822836037, rel=1e-9)
    assert s.tail_thrust_n == pytest.approx(7986.396128989184, rel=1e-9)


def test_force_balance_in_level_flight():
    s = level_flight(AircraftModel(), MGW, 1830.0, 135 * KNOT_M_S)
    weight = MGW * 9.80665
    # Thrust balances weight (download vanishes at 70 m/s) and drag: tilt = atan(D/W).
    # f = Prouty build-up airframe + 1.0 x 0.20 m x 0.50 m mast extension (C_d D L).
    f = forward_drag_area_m2() + 0.1
    drag = 0.5 * hot_day(1830.0).density_kg_m3 * f * (135 * KNOT_M_S) ** 2
    assert s.pitch_deg == pytest.approx(
        math.degrees(
            math.atan2(
                drag, weight * (1 + DOWNLOAD_FRACTION * math.exp(-((135 * KNOT_M_S / 25) ** 2)))
            )
        ),
        rel=1e-9,
    )
    assert s.thrust_n > weight


def test_tail_capacity_scales_with_cube_of_radius():
    rho = 1.164
    ratio = TailRotor(3.38).capacity_n(rho) / TailRotor(3.30).capacity_n(rho)
    assert ratio == pytest.approx((3.38 / 3.30) ** 3, rel=1e-12)


def test_tail_profile_increment_vanishes_at_reference_radius():
    on, off = TailRotor(3.10, 0.0, True), TailRotor(3.10, 0.0, False)
    assert on.power_kw(8000.0, 1.164) == pytest.approx(off.power_kw(8000.0, 1.164), rel=1e-12)


def test_closed_form_ideal_limit():
    # kappa = 1 and C_d0 = 0 give the ideal rotor, FM = 1.
    assert float(hover_fm(0.01, 0.1, kappa=1.0, cd0=0.0)) == pytest.approx(1.0, rel=1e-12)
    assert float(hover_cp(0.01, 0.1)) > 0.01**1.5 / math.sqrt(2)


def test_bet_profile_power_includes_the_h_force_work():
    # Constant C_d: P_0 ~ sum c (x^3 + 1.5 mu^2 x), i.e. (1 + 3 mu^2) on a uniform blade
    # [Leishman2006, Ch. 5]; torque alone would give (1 + mu^2).
    rotor = RotorDesign(airfoils=None, cd2=0.0)
    mesh = blade_mesh(rotor)
    atmos = hot_day(0.0)

    def shape(mu):
        return float(np.dot(mesh.weights, mesh.chord_m * (mesh.x**3 + 1.5 * mu**2 * mesh.x)))

    slow = forward_bet(rotor, atmos, 60_000.0, 1.0, 0.0)
    for speed in (40.0, 60.0):
        fast = forward_bet(rotor, atmos, 60_000.0, speed, 0.0)
        expected = shape(speed / rotor.tip_speed_m_s) / shape(1.0 / rotor.tip_speed_m_s)
        # cos(cone) and the inflow term of the dynamic pressure: below 0.5 %.
        assert fast.profile_kw / slow.profile_kw == pytest.approx(expected, rel=5e-3)


def test_hover_beyond_rotor_thrust_raises_convergence_error() -> None:
    # The design rotor peaks near 25 t of thrust at sea level (collective sweep); 40 t is out.
    with pytest.raises(ConvergenceError, match="not reached"):
        hover_bemt(RotorDesign(), hot_day(0.0), 40_000.0 * 9.80665)
