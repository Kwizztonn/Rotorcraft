"""Shared fixtures: one baseline sizing run per test session (about 30 s)."""

import pytest

from rotorcraft.core.sizing import SizedDesign, size_design


@pytest.fixture(scope="session")
def baseline() -> SizedDesign:
    """Rev4.0 baseline: 6 x 0.49 m, 244 rpm, -18 deg, 0.68, swept anhedral tip, AFDD, CT7-8A6."""
    return size_design()


@pytest.fixture
def rev38_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hover download up to Rev 3.8 (3 %, ADR 0034), for golden values of earlier revisions."""
    monkeypatch.setattr("rotorcraft.core.aircraft.DOWNLOAD_FRACTION", 0.03)
