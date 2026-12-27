"""Error paths of the MGW closure, with a stand-in mission so that no rotor model runs."""

from types import SimpleNamespace

import pytest

from rotorcraft.common.constants import M1_RADIUS_M
from rotorcraft.common.exceptions import ConvergenceError, SizingError
from rotorcraft.core import sizing


def _mission(m2_margin_kg: float):  # type: ignore[no-untyped-def]
    """Mission 1 closes at 9 600 kg; Mission 2 always ends with the given margin."""

    def fly(design, mgw, radius, pax, cond, tank):  # type: ignore[no-untyped-def]
        del design, pax, cond, tank
        margin = 0.1 * (mgw - 9600.0) if radius == M1_RADIUS_M else m2_margin_kg
        return SimpleNamespace(reserve_margin_kg=margin, fuel_loaded_kg=1900.0)

    return fly


def test_closure_finds_the_root_of_the_reserve_margin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sizing, "_fly", _mission(5.0))
    sized = sizing.size_design()
    assert sized.mgw_kg == pytest.approx(9600.0, abs=1e-6)  # Brent xtol is 1e-7 kg
    assert sized.usable_fuel_kg == 1900.0


def test_mission_2_without_any_feasible_payload_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sizing, "_fly", _mission(-5.0))
    with pytest.raises(SizingError, match="Mission 2"):
        sizing.size_design()


def test_unconverged_root_search_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def stopped(*args, **kwargs):  # type: ignore[no-untyped-def]
        del args, kwargs
        return 9600.0, SimpleNamespace(converged=False, flag="iteration limit")

    monkeypatch.setattr(sizing, "_fly", _mission(5.0))
    monkeypatch.setattr(sizing, "brentq", stopped)
    with pytest.raises(ConvergenceError, match="iteration limit"):
        sizing.size_design()
