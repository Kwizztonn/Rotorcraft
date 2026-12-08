"""Shared fixtures: one baseline sizing run per test session (about 30 s)."""

import pytest

from rotorcraft.core.sizing import SizedDesign, size_design


@pytest.fixture(scope="session")
def baseline() -> SizedDesign:
    """Rev3.4 baseline: 6 x 0.49 m rotor (-18 deg, 0.68, swept anhedral tip), AFDD, CT7-8A6."""
    return size_design()
