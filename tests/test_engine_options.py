"""Alternative engines: fuel law, three-engine OEI, closure and the no-closure case."""

import re
from dataclasses import replace

import pytest

from rotorcraft.common.exceptions import ModelInputError, SizingError
from rotorcraft.core.engine import EngineSpec, Powerplant
from rotorcraft.core.engine_options import OPTIONS, engine_options_review, option_powerplant
from rotorcraft.core.rotor_review import cat_a_review, oei_review
from rotorcraft.core.selection import ENGINES
from rotorcraft.core.sizing import Design, SizedDesign, airframe_inputs, size_design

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


@pytest.mark.parametrize("bad", [0.0, -21_945.0, float("nan")])
@pytest.mark.parametrize("field", ["dry_mass_kg", "mcp_kw", "output_rpm"])
def test_engine_needs_positive_mass_power_and_speed(field: str, bad: float) -> None:
    with pytest.raises(ModelInputError, match="invalid engine data"):
        EngineSpec(**{field: bad})  # type: ignore[arg-type]


@pytest.mark.parametrize("altitude_m", [0.0, 1830.0])
@pytest.mark.parametrize("count", [2, 3, 4])
def test_ratings_after_one_failure_count_the_remaining_engines(
    count: int, altitude_m: float
) -> None:
    pp = Powerplant(count=count)
    one, rate = pp.installed_mcp_one_kw(altitude_m), pp.ratings(altitude_m)
    # rules of the Brief written out for one engine: round-off only
    assert rate.mcp_aeo_kw == pytest.approx(count * one, rel=1e-12)
    assert rate.top_aeo_kw == pytest.approx(count * 1.10 * one, rel=1e-12)
    assert rate.oei30_kw == pytest.approx((count - 1) * 1.37 * one, rel=1e-12)


def test_output_speed_of_the_option_reaches_the_gearbox_mass() -> None:
    slow = replace(_BY_NAME["CT7-8A6"], output_rpm=10_000.0)
    assert option_powerplant(slow).engine.output_rpm == 10_000.0
    fast = airframe_inputs(Design(), 9600.0)
    assert fast.engine_rpm == Powerplant().engine.output_rpm
    assert airframe_inputs(Design(powerplant=option_powerplant(slow)), 9600.0).engine_rpm == 1e4


@pytest.mark.slow
@pytest.mark.parametrize(
    ("engine", "dry_mass_kg", "message"),
    [
        # The engine of the design, only heavier: 1,200 kg each leaves the reserve 565 kg short
        # at the 11.8 t search limit; with 3,000 kg each the cabin load itself does not fit.
        ("CT7-8A6", 1200.0, "Mission 1 does not close below 11800 kg: -565 kg"),
        ("CT7-8A6", 3000.0, "payload exceeds MGW 11800.0 kg with 16 passengers"),
        # At part load the fuel flow of the T408 hardly rises with power, so the best-range
        # speed runs out of the speed grid of the model before the mass question is reached.
        ("T408", None, "V_LRC above the 100.3 m/s power grid"),
    ],
)
def test_too_heavy_powerplant_raises_a_sizing_error(
    baseline: SizedDesign, engine: str, dry_mass_kg: float | None, message: str
) -> None:
    del baseline  # only warms the power-grid cache shared by the cases
    option = _BY_NAME[engine]
    if dry_mass_kg is not None:
        option = replace(option, dry_mass_kg=dry_mass_kg)
    with pytest.raises(SizingError, match=re.escape(message)):
        size_design(Design(powerplant=option_powerplant(option)))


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


@pytest.mark.slow
def test_options_review_uses_the_given_engines_only(baseline: SizedDesign) -> None:
    rows = engine_options_review(baseline.design, [_BY_NAME["CT7-8A6"]])
    assert [r["name"] for r in rows] == ["CT7-8A6"]
    assert rows[0]["mgw_kg"] == pytest.approx(baseline.mgw_kg, abs=1e-3)  # brentq xtol 1e-7 kg
    assert engine_options_review(baseline.design, []) == []


@pytest.mark.slow
def test_engine_failure_reviews_use_every_remaining_engine(baseline: SizedDesign) -> None:
    three = replace(
        baseline,
        design=replace(baseline.design, powerplant=replace(Powerplant(), count=3)),
    )
    two_engines, one_engine = oei_review(three), oei_review(baseline)
    # power after the failure is proportional to the engines left: round-off only
    for key in ("oei30_kw", "certificate_oei30_kw"):
        assert two_engines[key] == pytest.approx(2.0 * one_engine[key], rel=1e-12)
    margin = two_engines["landing"]["m1"]["hover_margin_kw"]
    assert margin == pytest.approx(
        2.0 * one_engine["oei30_kw"] - one_engine["landing"]["m1"]["hover_kw"], rel=1e-12
    )
    assert one_engine["mass_limit_kg"][0] is not None
    assert two_engines["mass_limit_kg"][0] is None  # no limit up to the end of the mass range
    assert cat_a_review(three)["climb_200ft_m_s"] > cat_a_review(baseline)["climb_200ft_m_s"]
