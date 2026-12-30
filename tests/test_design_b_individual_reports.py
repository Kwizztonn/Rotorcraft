"""Individual reports of Design B: headings, numbers and pictures of the final design."""

import re
from pathlib import Path

import pytest

from rotorcraft.app.figures_comparison import certificate_margin_kw
from rotorcraft.app.report import figure_names
from rotorcraft.common.constants import CRUISE_ALTITUDE_M, FUEL_DENSITY_KG_L
from rotorcraft.io.results import read_json
from test_design_b_report import _missing
from test_reports import INDIVIDUAL, PERFORMANCE, _text

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "docs" / "reports"
FULL_B = ROOT / "output" / "design_b" / "review.json"
PICTURES = ROOT / "assets" / "design_b"
B = read_json(ROOT / "assets" / "design_b.json")["review"]
LAYOUT, FLIGHT = "design_b_layout", "design_b_performance"
FINAL = ("design_b", LAYOUT, FLIGHT)
COMPARISON = {"cmp_outline", "cmp_results"}  # drawn for both designs in Chapter 10


@pytest.mark.parametrize(("kind", "headings"), [(LAYOUT, INDIVIDUAL), (FLIGHT, PERFORMANCE)])
def test_main_chapters_have_exactly_the_template_headings(kind: str, headings: str) -> None:
    found = re.findall(r"\\(?:sub)?section\{([^}]*)\}", _text(kind, "0[1-9]-*.tex"))
    assert found == headings.replace("\n", "|").split("|")


@pytest.mark.parametrize("kind", FINAL)
def test_every_picture_shows_design_b(kind: str) -> None:
    # Concept pictures of an earlier shape and drawings of Rev. 4.0 were left in the first draft.
    names = figure_names(sorted((REPORTS / kind).glob("*.tex")))
    allowed = COMPARISON if kind == "design_b" else set()
    assert {name for name in names if not name.startswith("b_")} == allowed
    files = {p.stem for p in PICTURES.iterdir()}
    assert {name for name in names if name.startswith("b_")} - files == set()


@pytest.mark.parametrize("kind", ["group", "individual", "performance"])
def test_reserve_reports_show_no_picture_of_design_b_or_of_an_earlier_shape(kind: str) -> None:
    names = figure_names(sorted((REPORTS / kind).glob("*.tex")))
    assert names
    assert {name for name in names if name.startswith(("b_", "concept_", "cmp_"))} == set()


@pytest.mark.parametrize("kind", [LAYOUT, FLIGHT])
def test_headline_numbers_match_the_stored_results(kind: str) -> None:
    text = _text(kind)
    expected = {
        "gross mass": f"{B['mgw_kg']:,.0f} kg",
        "empty mass": f"{B['empty_kg']:,.0f} kg",
        "fuel mass": f"{B['tank_kg']:,.0f} kg",
        "fuel volume": f"{B['tank_kg'] / FUEL_DENSITY_KG_L:,.0f} L",
        "rotor": f"{B['dimensions']['main_rotor_diameter_m']:.2f} m",
        "engine": "RTM322-01/9A",
        "mass limit": f"{B['oei']['mass_limit_kg'][0]:,.0f} kg",
    }
    assert _missing(expected, text) == {}


@pytest.mark.parametrize("kind", [LAYOUT, FLIGHT])
def test_numbers_of_the_first_design_are_not_presented_as_the_present_design(kind: str) -> None:
    # gross and empty mass, rotor, length, hover power and engine of Rev. 4.0
    old = r"9,67\d|6,404|16\.40|20\.10|2,222|244 rpm|[Nn]ine active aircraft"
    assert re.findall(old, _text(kind)) == []


def test_layout_report_uses_the_balance_of_design_b() -> None:
    text, hover, light = _text(LAYOUT), B["hover"], B["cg_minimum_weight"]
    share = 100 * hover["tail_kw"] / hover["installed_kw"]
    low, high = B["cg_x_band_m"]
    expected = {
        "length": f"{B['turning_d_value_m']:.2f} m",
        "door surround": f"{B['door_surround']['mass_kg']:.1f} kg",
        "tail rotor": f"takes {hover['tail_kw']:.0f} kW, which is {share:.1f} \\%",
        "hover power": f"{hover['installed_kw']:,.0f} kW",
        "flapping": f"{B['flapping']['aft_deg']:.1f}\\textdegree{{}} flapping",
        "minimum flight mass": f"{light['mass_kg']:,.1f} & {light['fuel_kg']:.1f}",
        "its CG": f"{light['x_max_m']:.3f} & {light['z_m']:.3f}",
        "forward CG": f"{low:.3f}",
        "aft CG": f"{high:.3f} m",
    }
    for m1, m2 in zip(B["cg"]["m1"], B["cg"]["m2"], strict=True):
        if m1["phase"] in {"Take-off", "FPSO landing", "Airport landing", "Final reserve 30 min"}:
            expected[f"M1 {m1['phase']}"] = f"{m1['x_min_m']:.3f} & {m1['z_m']:.3f}"
            expected[f"M2 {m2['phase']}"] = f"{m2['x_max_m']:.3f} & {m2['z_m']:.3f}"
    del expected["M2 Airport landing"]  # only in the burn table, which has a range and y_CG
    assert _missing(expected, text) == {}


def test_mass_table_of_the_layout_report_adds_up() -> None:
    # One moment was calculated from the rounded mass, so the column missed its total by one.
    table = _text(LAYOUT, "B-*.tex")
    rows = [
        (f"{g['mass_kg']:,.1f}", f"{g['mass_kg'] * g['x_m']:,.0f}") for g in B["mass"]["groups"]
    ]
    absent = [
        (mass, moment)
        for mass, moment in rows
        if not re.search(rf"& {re.escape(mass)} & [^\\]*& {re.escape(moment)}\\\\", table)
    ]
    assert absent == []


def test_performance_report_uses_the_flight_results_of_design_b() -> None:
    text, hover, landing = _text(FLIGHT), B["hover"], B["oei"]["landing"]
    first = B["m1"]["segments"][1]
    rate = CRUISE_ALTITUDE_M / first["time_s"]
    expected = {
        "hover power": f"{hover['installed_kw']:,.0f} kW",
        "figure of merit": f"{hover['fm']:.3f}",
        "OEI rating of the Brief": f"{B['oei']['oei30_kw']:,.0f} kW",
        "OEI rating of the certificate": f"{B['oei']['certificate_oei30_kw']:,.0f} kW",
        "OEI margin M1": f"{landing['m1']['hover_margin_kw']:.0f} kW",
        "OEI margin M2": f"+{landing['m2']['hover_margin_kw']:.0f}",
        "certificate margin M2": f"+{certificate_margin_kw(B, 'm2'):.0f}",
        "aircraft in the fleet": "ten aircraft",
        "mean rate of the first climb": f"at a mean rate of {rate:.1f} m/s",
        "fuel per day": f"{B['fleet']['calm']['fuel_per_day_kg']:,.0f}",
    }
    for name in ("m1", "m2"):
        minutes = round(B[name]["trip_time_s"] / 60)
        expected[f"time {name}"] = f"{minutes // 60} h {minutes % 60} min"
        expected[f"trip fuel {name}"] = f"{B[name]['trip_kg']:,.1f}"
    assert _missing(expected, text) == {}


@pytest.mark.skipif(not FULL_B.exists(), reason="run `python scripts/design_b.py` first")
def test_landing_power_follows_the_full_results() -> None:
    # the landing history is too long for assets/design_b.json, so the full file is needed
    power = max(read_json(FULL_B)["data"]["oei"]["landing"]["m1"]["required_kw"])
    assert f"{power:,.0f} kW" in _text(FLIGHT)


@pytest.mark.parametrize("kind", FINAL)
def test_real_engine_size_is_the_one_of_the_certificate(kind: str) -> None:
    # EASA TCDS E.009 issue 12, section 4: 689 mm wide and 648 mm high; the two were swapped once.
    assert not re.search(r"0\.65 m wide|0\.69 m high", _text(kind))
