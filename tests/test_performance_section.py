"""Performance section for the team's own LaTeX file: headings, numbers, figures and references."""

import re
from pathlib import Path
from typing import Any

import pytest

from rotorcraft.common.constants import (
    CAT_A_CLEARANCE_M,
    DEVELOPMENT_COST_RANGE_USD_2025,
    DEVELOPMENT_COST_USD_2025,
    FUEL_DENSITY_KG_L,
    JET_FUEL_USD_2025_PER_GAL,
    PROFIT_MARKUPS,
)
from rotorcraft.common.units import kg_to_lb, litre_to_us_gal, m_s_to_kt
from rotorcraft.core.cost import break_even_aircraft, profit_per_aircraft_usd
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "deliverables" / "performance_section"
SOURCE = (FOLDER / "performance_section.tex").read_text(encoding="utf-8")
ACTIVE = re.sub(r"(?m)^\s*%.*\n", "", SOURCE)  # without comments and the optional figures
PLAIN = re.sub(r"\s+", " ", ACTIVE.replace("~", " ").replace("\\%", "%"))
B: dict[str, Any] = read_json(ROOT / "assets" / "design_b.json")["review"]
EXTRAS: dict[str, Any] = read_json(ROOT / "assets" / "report_extras.json")["b"]
HEADINGS = (
    "Performance Analysis Inputs and Method",
    "Hover Climb and Cruise Performance",
    "Mission One Analysis",
    "Mission Two Analysis",
    "Reserve Fuel Analysis",
    "Fuel Capacity and Passenger Capacity",
    "Category A and One Engine Inoperative Performance",
    "Landing Decision Point and Landing Profile",
    "Daily Operations and Fleet Sizing",
    "Mission Cost Factors",
)


def _section(heading: str) -> str:
    return PLAIN.split(f"\\subsection{{{heading}}}")[1].split("\\subsection{")[0]


def test_headings_are_those_of_the_course_template() -> None:
    assert ACTIVE.count("\\section{Performance}") == 1
    assert re.findall(r"\\subsection\{(.*?)\}", ACTIVE) == list(HEADINGS)
    assert "\\guide" not in ACTIVE


def test_section_needs_no_label_or_file_of_the_reports() -> None:
    labels = re.findall(r"\\label\{(.*?)\}", ACTIVE)
    assert len(labels) == len(set(labels))
    assert set(re.findall(r"\\(?:eq)?ref\{(.*?)\}", ACTIVE)) <= set(labels)
    assert "\\input" not in ACTIVE
    for picture in re.findall(r"\\includegraphics\[.*?\]\{(.*?)\}", SOURCE):
        assert (FOLDER / picture).is_file(), picture


def test_every_citation_has_an_entry_and_no_internal_note() -> None:
    entries = (FOLDER / "performance_refs.bib").read_text(encoding="utf-8")
    keys = re.findall(r"@\w+\{(.*?),", entries)
    cited = {
        k for group in re.findall(r"\\cite(?:\[.*?\])?\{(.*?)\}", ACTIVE) for k in group.split(",")
    }
    assert cited == set(keys)
    assert not re.search(r"(?m)^\s*note\s*=", entries)


@pytest.mark.parametrize("index", range(13))
def test_segment_rows(index: int) -> None:
    cells = []
    for mission in ("m1", "m2"):
        s = B[mission]["segments"][index]
        far = f"{s['distance_m'] / 1e3:.1f}" if s["distance_m"] else "--"
        cells += [f"{s['time_s'] / 60:.1f}", far, f"{s['power_kw']:,.0f}", f"{s['fuel_kg']:.1f}"]
    row = next(r for r in PLAIN.split("\\\\") if re.search(rf"(^|rule) ?{index + 1} & ", r))
    assert [c.strip() for c in row.split("&")[2:]] == cells


@pytest.mark.parametrize("mission", ["m1", "m2"])
def test_trip_totals_and_reserve(mission: str) -> None:
    m = B[mission]
    trip = m["segments"][:11]
    for value in (
        f"{m['trip_time_s'] / 60:.1f}",
        f"{sum(s['distance_m'] for s in trip) / 1e3:.0f}",
        f"{m['trip_kg']:,.1f}",
        f"{m['margin_kg']:.1f}",
    ):
        assert f"\\textbf{{{value}}}" in PLAIN
    diversion, hold = m["segments"][11:]
    reserve = m["alternate_kg"] + m["final_kg"]
    hours = diversion["time_s"] / 3600.0
    text = (
        f"{diversion['fuel_flow_kg_h']:.1f}\\cdot{hours:.4f}+{hold['fuel_flow_kg_h']:.1f}\\cdot0.5"
        f"={reserve:.1f}"
    )
    assert text in PLAIN


def test_point_performance() -> None:
    text, p, v = _section(HEADINGS[1]), B["point"], B["speeds"]
    for level in ("sea_level", "cruise"):
        q = p[level]
        assert f"{q['best_climb_m_s']:.1f} m/s at" in text
        assert f"({q['best_climb_kt']:.0f} kt)" in text
        assert f"{q['vmax_kt']:.0f} kt at" in text
    for key in ("vbe_m_s", "vbr_m_s", "vlrc_m_s"):
        assert f"is {m_s_to_kt(v[key]):.0f} kt with" in text
    assert f"{p['hover_ceiling_top_m']:,.0f} m with take-off power" in text
    assert f"{p['hover_ceiling_mcp_m']:,.0f} m with MCP" in text
    tail = p["hover_ceiling_tail_m"]
    assert f"about {round(tail / 10.0) * 10:,.0f} m" in text
    assert f"{B['hover']['installed_kw']:,.0f} kW" in text


def test_one_engine_table() -> None:
    text, oei = _section(HEADINGS[6]), B["oei"]
    for mission in ("m1", "m2"):
        powers = [
            EXTRAS["engine_failure"][mission]["hover_kw"][k] for k in ("arrival", "deck_takeoff")
        ]
        masses = [oei["landing"][mission]["mass_kg"], B["cat_a"]["deck"][mission]["mass_kg"]]
        cells = [" / ".join(f"{x:,.0f}" for x in pair) for pair in (masses, powers)]
        for rating in (oei["oei30_kw"], oei["certificate_oei30_kw"]):
            cells.append(" / ".join(f"{rating - x:+.0f}" for x in powers))
        assert f"{mission.upper()}, arrival / take-off & {' & '.join(cells)}" in text
    limits = dict(zip(oei["speeds_kt"], oei["mass_limit_kg"], strict=True))
    for speed in (0.0, 10.0, 20.0):
        assert f"{limits[speed]:,.0f} kg" in text
    assert limits[10.0] < oei["landing"]["m1"]["mass_kg"] < limits[0.0] < B["mgw_kg"] < limits[20.0]


def test_decision_points() -> None:
    text, a = _section(HEADINGS[6]), B["cat_a"]
    runway, deck = a["runway"]["brief"], a["deck"]["m1"]["brief"]
    assert f"at {runway['tdp_height_m']:.0f} m and {runway['tdp_speed_m_s']:.0f} m/s" in text
    assert f"stops after {runway['rejected_distance_m']:.0f} m" in text
    assert f"TDP is {deck['tdp_height_m']:.1f} m above the deck" in text
    assert f"dips {-deck['continued']['height_min_m']:.1f} m below" in text
    assert f"edge by {deck['deck_clearance_m']:.1f} m" in text
    text, land = _section(HEADINGS[7]), B["oei"]["landing"]["m1"]
    speed = B["oei"]["ldp_speed_m_s"]
    assert f"{land['ldp_height_m']:.1f} m above the helideck at {speed:.0f} m/s" in text
    assert f"({m_s_to_kt(speed):.0f} kt), {land['ldp_distance_m']:.0f} m before" in text
    assert f"one engine gives them {land['available_kw']:,.0f} kW" in text
    assert f"falls to {100 * land['nr_min']:.0f} %" in text
    assert f"stays {a['balked']['m1']['brief']['height_min_m']:.1f} m above" in text
    assert f"(rule: {CAT_A_CLEARANCE_M:.1f} m)" in text


def test_cost_in_dollars_adds_up_to_the_daily_cost() -> None:
    text, cost, fleet = _section(HEADINGS[9]), B["cost"], B["fleet"]["calm"]
    per_kg = litre_to_us_gal(1.0 / FUEL_DENSITY_KG_L) * JET_FUEL_USD_2025_PER_GAL
    day, flights, passengers = 0.0, [], []
    for mission, sorties in zip(("m1", "m2"), fleet["sorties"], strict=True):
        m = B[mission]
        waiting = m["segments"][5]["time_s"]  # passenger exchange at the vessel
        hours = (m["trip_time_s"] - waiting) / 3600.0
        fuel, work = m["trip_kg"] * per_kg, hours * cost["maintenance_2025_per_fh"]
        flights.append(f"{fuel:,.0f} / {work:,.0f}")
        passengers.append(sorties * (fuel + work) / 200.0)
        day += sorties * (fuel + work)
    # same prices and hours as the daily sum of the review, so only rounding may differ
    assert day == pytest.approx(
        cost["maintenance_2025_per_day"] + cost["fuel_2025_per_day"], rel=1e-9
    )
    assert f"Fuel / maintenance per flight & {' & '.join(flights)}" in text
    assert f"per passenger & {passengers[0]:.0f} & {passengers[1]:.0f}" in text
    assert f"{round(day, -3):,.0f} per day" in text
    low, high = (x / 1e6 for x in cost["price_2025_range"])
    assert f"{cost['price_2025'] / 1e6:.1f} million (range {low:.0f} to {high:.0f})" in text
    assert f"Ten aircraft cost {cost['fleet_price_2025'] / 1e6:.0f} million" in text


def test_cost_factors_of_the_brief() -> None:
    text, fleet = _section(HEADINGS[9]), B["fleet"]["calm"]
    required = []
    for mission in ("m1", "m2"):
        m = B[mission]
        kg = m["trip_kg"] + m["alternate_kg"] + m["final_kg"]
        required.append(f"{kg:,.0f} kg ({kg_to_lb(kg):,.0f} lb)")
    assert f"Fuel required with reserve & {' & '.join(required)}" in text
    for kg in (fleet["fuel_per_day_kg"], B["empty_kg"]):
        assert f"{kg:,.0f} kg ({kg_to_lb(kg):,.0f} lb)" in text
    assert f"{fleet['aircraft']} / {fleet['flight_hours_per_day']:.1f} h" in text
    share = fleet["sorties"][1] * B["m2"]["trip_kg"] / fleet["fuel_per_day_kg"]
    assert f"but {100 * share:.0f} % of the fuel" in text


def _fewest_aircraft(sorties: list[int], cycles_s: list[float], day_s: float) -> int:
    """Fewest aircraft that fly at least these sorties, from all plans of one aircraft."""
    plans = [
        (i, j) for i in range(9) for j in range(9) if 0 < i * cycles_s[0] + j * cycles_s[1] <= day_s
    ]
    done, aircraft = {(0, 0)}, 0
    while tuple(sorties) not in done:
        done = {(min(sorties[0], a + i), min(sorties[1], b + j)) for a, b in done for i, j in plans}
        aircraft += 1
    return aircraft


def test_fleet_with_and_without_the_last_stop_at_the_airport() -> None:
    text, fleet = _section(HEADINGS[8]), B["fleet"]["calm"]
    day, stop = 12 * 3600.0, 40 * 60.0
    assert _fewest_aircraft(fleet["sorties"], fleet["cycle_s"], day) == fleet["aircraft"] == 10
    assert _fewest_aircraft(fleet["sorties"], fleet["cycle_s"], day + stop) == 9
    assert (
        "needs ten aircraft" in text
        and "fail only because the 40 minutes after the last landing count" in text
    )
    two_each = 2 * sum(fleet["cycle_s"])
    assert f"{two_each // 3600:.0f} h {two_each % 3600 / 60:.0f} min" in text


def test_break_even_of_the_manufacturer() -> None:
    text, price, fleet = _section(HEADINGS[9]), B["cost"]["price_2025"], B["fleet"]["calm"]
    low, high = PROFIT_MARKUPS
    profits = [profit_per_aircraft_usd(price, m) / 1e6 for m in (low, high)]
    sales = [break_even_aircraft(DEVELOPMENT_COST_USD_2025, price, m) for m in (low, high)]
    fleets = [-(-n // fleet["aircraft"]) for n in sales]  # whole fleets, rounded up
    assert f"plus {100 * low:.0f} or {100 * high:.0f} % profit" in text
    assert f"one sale brings {profits[0]:.1f} or {profits[1]:.1f} million" in text
    assert f"{DEVELOPMENT_COST_USD_2025 / 1e9:.1f} billion dollars (team assumption)" in text
    assert f"needs {sales[0]} or {sales[1]} sales" in text
    assert f"which is {fleets[0]} or {fleets[1]} fleets like this one" in text
    first, last = (x / 1e9 for x in DEVELOPMENT_COST_RANGE_USD_2025)
    assert f"brackets: {first:.1f} to {last:.1f} billion" in text
