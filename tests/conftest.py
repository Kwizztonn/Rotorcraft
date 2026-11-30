"""Shared fixtures: one baseline sizing run per test session (about 30 s)."""

import pytest

from rotorcraft.core.sizing import SizedDesign, size_design


@pytest.fixture(scope="session")
def baseline() -> SizedDesign:
    """Rev2 baseline: 6 x 0.49 m rotor, 3.30 m tail, CT7-8A6, calm air."""
    return size_design()
