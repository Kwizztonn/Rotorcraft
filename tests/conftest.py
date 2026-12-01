"""Shared fixtures: one baseline sizing run per test session (about 30 s)."""

import pytest

from rotorcraft.core.sizing import SizedDesign, size_design


@pytest.fixture(scope="session")
def baseline() -> SizedDesign:
    """Rev3.1 baseline: 6 x 0.49 m rotor (-18 deg, 0.68), AFDD masses, CT7-8A6, calm air."""
    return size_design()
