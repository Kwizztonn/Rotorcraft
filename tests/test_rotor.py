"""Planform invariants and blade inertia (analytic limits)."""

import math

import numpy as np
import pytest

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.rotor import RotorDesign, blade_flap_inertia, blade_mesh, planform_geometry


def test_thrust_weighted_chord_is_design_value():
    geo = planform_geometry(RotorDesign())
    # Gauss quadrature of a piecewise-linear integrand: 1e-12 is machine level.
    assert geo.thrust_weighted_chord_m == pytest.approx(0.49, rel=1e-12)


def test_rectangular_blade_chord():
    # c_e = 3 c ∫_{x0}^1 x^2 dx = c (1 - x0^3)  ->  c = c_e / (1 - x0^3)
    d = RotorDesign(taper=1.0)
    mesh = blade_mesh(d)
    assert np.allclose(mesh.chord_m, 0.49 / (1.0 - 0.2**3), rtol=1e-12)


def test_equivalent_solidity():
    d = RotorDesign()
    assert d.equivalent_solidity == pytest.approx(6 * 0.49 / (math.pi * 8.2), rel=1e-15)
    assert d.tip_speed_m_s == pytest.approx(248.0 * 2 * math.pi / 60 * 8.2, rel=1e-15)


def test_uniform_rod_inertia_limit():
    # x0 = 0: I = m R^2 / 3 (uniform rod about one end).
    assert blade_flap_inertia(10.0, 3.0, 0.0) == pytest.approx(30.0, rel=1e-15)


def test_inertia_rejects_bad_input():
    with pytest.raises(ModelInputError):
        blade_flap_inertia(-1.0, 8.2, 0.2)


def test_design_validation():
    with pytest.raises(ModelInputError):
        RotorDesign(root_cut=0.8)
