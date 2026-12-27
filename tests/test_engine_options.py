"""Alternative engines: fuel law, three-engine OEI, closure and the no-closure case."""

from dataclasses import replace

import pytest

from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.engine_options import OPTIONS, engine_options_review, option_powerplant
from rotorcraft.core.selection import ENGINES
from rotorcraft.core.sizing import Design, SizedDesign, size_design

_BY_NAME = {o.name: o for o in OPTIONS}


def test_selected_engine_option_is_the_design_powerplant() -> None:
    got, ref = option_powerplant(_BY_NAME["CT7-8A6"]), Powerplant()
    assert got.engine == ref.engine
    # the same NDARC law written twice (constants and option): round-off only
    assert got.flow_intercept_kg_h == pytest.approx(ref.flow_intercept_kg_h, rel=1e-12)
    assert got.flow_slope_kg_kwh == pytest.approx(ref.flow_slope_kg_kwh, rel=1e-12)


def test_certified_options_agree_with_the_engine_catalogue() -> None:
    catalogue = {e.name: e for e in ENGINES}
    shared = [o for o in OPTIONS if o.name in catalogue]
    assert len(shared) >= 4
    for option in shared:
        entry = catalogue[option.name]
        assert (option.dry_mass_kg, option.mcp_kw, option.oei30_kw) == (
            entry.dry_mass_kg,
            entry.mcp_kw,
            entry.oei30_tcds_kw,
        )


@pytest.mark.parametrize("change", [{"count": 1}, {"sfc_kg_kwh": 0.0}])
def test_option_needs_a_remaining_engine_and_fuel_flow(change: dict[str, float]) -> None:
    with pytest.raises(ModelInputError):
        replace(OPTIONS[0], **change)  # type: ignore[arg-type]


@pytest.mark.slow
def test_too_heavy_powerplant_raises_a_sizing_error(baseline: SizedDesign) -> None:
    del baseline  # only warms the power-grid cache shared by both tests
    with pytest.raises(SizingError, match="does not close"):
        size_design(Design(powerplant=option_powerplant(_BY_NAME["T408"])))
    huge = replace(_BY_NAME["T408"], dry_mass_kg=3000.0)
    with pytest.raises(SizingError):
        size_design(Design(powerplant=option_powerplant(huge)))


@pytest.mark.slow
def test_options_review(baseline: SizedDesign) -> None:
    rows = {r["name"]: r for r in engine_options_review(baseline.design)}
    base = rows["CT7-8A6"]
    assert base["mgw_kg"] == pytest.approx(baseline.mgw_kg, abs=1e-3)  # brentq xtol 1e-7 kg
    assert rows["T408"]["closes"] is False
    assert "mgw_kg" not in rows["T408"]
    # better SFC at equal mass and power gives a lighter aircraft
    goal, bound = rows["T901, SFC goal -25 %"], rows["T901, SFC 0.40 lb/(hp h)"]
    assert goal["mgw_kg"] < bound["mgw_kg"] < base["mgw_kg"]
    assert base["oei_published_margin_kw"] < 0.0 < base["oei_brief_margin_kw"]
    # two of three engines remain after a failure
    three = rows["PT6C-67E"]
    assert three["oei_mgw_margin_kw"] == pytest.approx(
        three["mcp_aeo_kw"] * 2.0 / 3.0 * 1.37 - three["hover_kw"], rel=1e-9
    )  # same rating rule: round-off only
    assert goal["oei_published_margin_kw"] is None
