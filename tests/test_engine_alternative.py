"""Engine alternative (ADR 0036): cases, committed results and the requirement they must meet."""

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

import rotorcraft.common.constants as const
from rotorcraft.common.units import kg_to_lb, kw_to_hp, m_s_to_kt

ROOT = Path(__file__).parents[1]
REV39_MGW_KG = 9613.858150084714  # tests/test_sizing.py


@pytest.fixture(scope="module")
def script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "engine_alternative", ROOT / "scripts/engine_alternative.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up while it is executed
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def data() -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads(
        (ROOT / "assets/engine_alternative.json").read_text("utf-8")
    )
    return loaded


def test_cases_replace_real_constants_of_the_same_shape(script: ModuleType) -> None:
    for case in script.CASES.values():
        for name, value in case.constants.items():
            old = getattr(const, name)
            assert type(value) is type(old), name
            if isinstance(value, tuple):
                assert len(value) == len(old), name


def test_loading_the_script_leaves_the_frozen_constants(script: ModuleType) -> None:
    assert const.MR_RADIUS_M == 8.2
    assert script.CASES["matched"].constants["MR_RADIUS_M"] == 8.58


def test_study_keeps_the_stabiliser_frame_of_its_base_design(script: ModuleType) -> None:
    """Regression: Rev4.0 moved frame F8, and the study took the new station."""

    def frames(constants: dict[str, Any]) -> dict[str, float]:
        return {name: x for x, name in constants["STRUCTURE_FRAMES_M"]}

    old = frames(script.REV39)
    new = frames(script.REV39 | script.CASES["matched"].constants)
    assert old["stabiliser spar"] == 14.62
    assert [new[n] for n in ("stabiliser spar", "fin front spar", "tail gearbox frame")] == [
        14.99,
        16.27,
        17.42,
    ]
    assert {n for n in old if old[n] != new[n]} == {
        "stabiliser spar",
        "fin front spar",
        "tail gearbox frame",
    }
    # Design B is built on Rev4.0 and takes the frame of the 4.0 m^2 stabiliser
    assert frames(script.AIRFRAME)["stabiliser spar"] == 14.89


def test_unknown_constant_is_refused(script: ModuleType) -> None:
    with pytest.raises(AttributeError, match="NOT_A_CONSTANT"):
        script.apply({"NOT_A_CONSTANT": 1.0}, {})
    assert not hasattr(const, "NOT_A_CONSTANT")


def test_compact_drops_only_long_number_series(script: ModuleType) -> None:
    long = list(range(script._LONGEST_LIST + 1))
    value = {"a": long, "b": long[:-1], "c": None, "d": [{"x": long, "y": 1}], "e": {}}
    kept = {"b": long[:-1], "c": None, "d": [{"y": 1}], "e": {}}
    assert script.compact(value) == kept
    records = [{"n": i} for i in long]
    assert script.compact(records) == records


def test_committed_results_match_the_script(script: ModuleType, data: dict[str, Any]) -> None:
    assert list(data["cases"]) == list(script.CASES)
    for name, case in script.CASES.items():
        assert data["cases"][name]["engine"]["name"] == case.engine.name
        assert data["cases"][name]["engine"]["mcp_kw"] == case.engine.mcp_kw
    assert [r["name"] for r in data["screen"]] == [e.name for e in script.SCREEN]
    assert [r["rotor"] for r in data["rotors"]] == [dict(r) for r in script.ROTORS]


def test_screen_starts_with_the_frozen_design(data: dict[str, Any]) -> None:
    row = data["screen"][0]
    assert row["mgw_kg"] == pytest.approx(REV39_MGW_KG, abs=1e-3)  # solver tolerance
    assert row["oei_published_margin_kw"] < 0.0 < row["oei_brief_margin_kw"]


def test_no_twin_meets_both_ratings_with_ten_passengers_on_the_old_rotor(
    data: dict[str, Any],
) -> None:
    good = [
        r["name"]
        for r in data["screen"]
        if r["closes"]
        and r["count"] == 2
        and r["m2_pax"] >= 10
        and min(r["oei_published_margin_kw"], r["oei_brief_margin_kw"]) >= 0.0
    ]
    assert good == []


def test_lightest_three_engine_option(data: dict[str, Any]) -> None:
    rows = [
        r
        for r in data["screen"]
        if r["closes"]
        and r["count"] == 3
        and min(r["oei_published_margin_kw"], r["oei_brief_margin_kw"]) >= 0.0
    ]
    assert min(rows, key=lambda r: r["mgw_kg"])["name"] == "CTS800-4N"


def test_matched_case_meets_the_requirements(data: dict[str, Any]) -> None:
    r = data["cases"]["matched"]["review"]
    assert "incomplete" not in r
    assert r["mgw_kg"] < REV39_MGW_KG
    assert r["m2"]["pax"] == 10
    assert r["turning_d_value_m"] <= 20.88  # Brief, helideck
    assert all(row["fits"] for row in r["packaging"]["rows"])
    assert r["tank_l"] <= r["packaging"]["fuel_cell_usable_l"]


def _day(cycle_s: tuple[float, float], speeds_m_s: list[float]) -> dict[str, Any]:
    """Small review: two 10,000 s Mission 2 cruise legs at 80 m/s, range falling with speed."""
    leg = {"kind": "LRC", "time_s": 5_000.0, "fuel_kg": 500.0, "tas_m_s": 80.0}
    climb = {"kind": "climb", "time_s": 1e6, "fuel_kg": 1e6, "tas_m_s": 1.0}  # must be ignored
    return {
        "fleet": {"calm": {"cycle_s": list(cycle_s)}},
        "m2": {"segments": [climb, leg, leg]},
        "speeds": {"speeds_m_s": speeds_m_s, "sr_m_kg": [200.0 - v for v in speeds_m_s]},
    }


def test_mixed_day_speeds_up_the_cruise_by_the_missing_time(script: ModuleType) -> None:
    # 2 x (8,000 + 14,000) - 43,200 = 800 s too long; each Mission 2 cruise must save 400 s.
    day = script.mixed_day(_day((8_000.0, 14_000.0), [60.0, 80.0, 100.0]))
    new = 80.0 * 10_000.0 / 9_600.0
    assert day["over_s"] == pytest.approx(800.0)
    assert day["vlrc_kt"] == pytest.approx(80.0 * 3600.0 / 1852.0)
    assert day["speed_kt"] == pytest.approx(new * 3600.0 / 1852.0)
    assert day["extra_fuel_kg"] == pytest.approx(1_000.0 * (120.0 / (200.0 - new) - 1.0))


def test_mixed_day_that_fits_needs_no_extra_speed_or_fuel(script: ModuleType) -> None:
    day = script.mixed_day(_day((7_000.0, 14_000.0), [60.0, 80.0, 100.0]))
    assert day["over_s"] == pytest.approx(-1_200.0)
    assert day["speed_kt"] < day["vlrc_kt"]
    assert day["extra_fuel_kg"] < 0.0


@pytest.mark.parametrize("cycle_s", [(20_000.0, 5_000.0), (1.0, 1.0)])
def test_mixed_day_refuses_a_speed_outside_the_grid(
    script: ModuleType, cycle_s: tuple[float, float]
) -> None:
    with pytest.raises(ValueError, match="outside the speed grid"):
        script.mixed_day(_day(cycle_s, [79.0, 80.0, 81.0]))


def test_faster_mission_two_keeps_nine_aircraft_within_its_fuel_margin(
    data: dict[str, Any],
) -> None:
    case = data["cases"]["matched"]
    day, review = case["mixed_day"], case["review"]
    assert day["over_s"] > 0.0  # at V_LRC the mixed day does not fit: ten aircraft
    assert review["fleet"]["calm"]["aircraft"] == 10
    assert 0.0 < day["extra_fuel_kg"] < review["m2"]["margin_kg"]


REPORT = ROOT / "docs" / "reports" / "alternative"


def _rows(chapter: str) -> str:
    """Report chapter without markup, so that a table row reads "name & value & value"."""
    text = (REPORT / f"{chapter}.tex").read_text(encoding="utf-8")
    text = text.replace(r"\textminus", "-").replace("~", " ").replace(r"$\times$", "x")
    text = re.sub(r"\\textbf\{([^}]*)\}", r"\1", text)
    text = re.sub(r" ?\\cite\{[^}]*\}|\$\^\{[abc]\}\$", "", text)
    return re.sub(r"\s+", " ", text)


def _missing(chapter: str, expected: list[str]) -> list[str]:
    text = _rows(chapter)
    return [row for row in expected if row not in text]


def _signed(value: float) -> str:
    return f"{value:+,.0f}"


def test_report_engine_table_repeats_every_screened_engine(data: dict[str, Any]) -> None:
    expected = []
    for row in data["screen"]:
        if not row["closes"]:
            continue
        name = row["name"].replace(" C3098", " with C3098")
        if row["name"] == "CT7-8A6" and row["count"] == 2:
            name = "CT7-8A6 (Rev. 3.9)"
        margins = _signed(row["oei_brief_margin_kw"]), _signed(row["oei_published_margin_kw"])
        tail = f"{row['mgw_kg']:,.0f} & {row['m2_pax']} & {margins[0]} & {margins[1]}"
        expected.append((name, tail))
    text = _rows("02-engines")
    missing = [
        e for e in expected if not re.search(rf"{re.escape(e[0])} &[^\\]*{re.escape(e[1])}", text)
    ]
    assert missing == []


def test_report_rotor_table_repeats_the_variants(data: dict[str, Any]) -> None:
    expected = []
    for r in data["rotors"]:
        margins = r["row"]["oei_brief_margin_kw"], r["row"]["oei_published_margin_kw"]
        expected.append(
            f"{r['row']['mgw_kg']:,.0f} & {_signed(margins[0])} & {_signed(margins[1])}"
            f" & {r['stall_160kt_mgw']:.2f},"
        )
    assert len(expected) == 7
    assert _missing("03-design", expected) == []


def test_report_repeats_the_results_of_the_matched_design(data: dict[str, Any]) -> None:
    r = data["cases"]["matched"]["review"]
    landing, m2 = r["oei"]["landing"]["m1"], r["m2"]
    certificate = (
        landing["hover_margin_kw"] + r["oei"]["certificate_oei30_kw"] - r["oei"]["oei30_kw"]
    )
    summary = [
        f"-96 kW & {_signed(certificate)} kW",
        f"-93 kW & {_signed(landing['hover_margin_kw'])} kW",
        f"9,457 kg & {r['mgw_kg']:,.0f} kg",
        f"{m2['pax']}, {_signed(m2['margin_kg'])} kg",
        f"{m_s_to_kt(r['speeds']['vlrc_m_s']):.0f} kt",
        f"{r['turning_d_value_m']:.2f} m",
    ]
    assert _missing("01-summary", summary) == []
    design = [f"& {group['mass_kg']:,.1f} &" for group in r["mass"]["groups"]]
    design += [f"{r['empty_kg']:,.1f}", f"{r['mgw_kg']:,.1f}", f"{r['m1']['fuel_kg']:,.1f}"]
    assert _missing("03-design", design) == []
    missions = [f"{r[m][key]:,.1f}" for m in ("m1", "m2") for key in ("trip_kg", "final_kg")]
    assert _missing("04-performance", missions) == []


def test_report_repeats_systems_and_final_parameters(data: dict[str, Any]) -> None:
    r = data["cases"]["matched"]["review"]
    systems = [
        f"1,922 kg & {r['tank_kg']:,.0f} kg",
        f"2,359 L & {r['tank_l']:,.0f} L",
        f"& {r['packaging']['fuel_cell_usable_l']:,.0f} L & unchanged",
        f"{r['drivetrain']['ratio_main']:.1f}:1",
        f"{r['drivetrain']['ratio_tail']:.1f}:1",
    ]
    assert _missing("05-systems", systems) == []
    si_us = [
        (r["mgw_kg"], "kg", kg_to_lb, "lb"),
        (r["empty_kg"], "kg", kg_to_lb, "lb"),
        (r["tank_kg"], "kg", kg_to_lb, "lb"),
        (r["ratings"]["mcp_aeo_kw"], "kW", kw_to_hp, "hp"),
        (r["ratings"]["top_aeo_kw"], "kW", kw_to_hp, "hp"),
        (r["ratings"]["oei30_kw"], "kW", kw_to_hp, "hp"),
        (r["hover"]["ideal_kw"], "kW", kw_to_hp, "hp"),
    ]
    final = [f"{v:,.0f} {si} & {to_us(v):,.0f} {us}" for v, si, to_us, us in si_us]
    assert _missing("07-compliance", final) == []


def test_report_text_has_no_placeholder_or_internal_name() -> None:
    files = [REPORT.parent / "Team3_Engine_Alternative_Report.tex", *sorted(REPORT.glob("*.tex"))]
    assert len(files) == 8
    for file in files:
        text = file.read_text(encoding="utf-8")
        assert not re.search(r"@@|TODO|ADR|review\.json|Rev3|Claude|Codex", text), file.name
