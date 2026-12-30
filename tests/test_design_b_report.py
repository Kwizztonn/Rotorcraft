"""Design B report: headings, headline numbers and the comparison with the main design."""

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rotorcraft.app.charts_mach import stall_limit_kt
from rotorcraft.app.figures_comparison import certificate_margin_kw
from rotorcraft.common.constants import FUEL_DENSITY_KG_L
from rotorcraft.common.units import kg_to_lb, m_s_to_kt
from rotorcraft.io.results import read_json
from test_reports import GROUP, _text

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "output" / "review.json"
FULL_B = ROOT / "output" / "design_b" / "review.json"
STORED = read_json(ROOT / "assets" / "design_b.json")
B = STORED["review"]
EXTRAS = read_json(ROOT / "assets" / "report_extras.json")
COMPARISON = (
    "Comparison with the Main Design|Differences between the Designs|Results Side by Side|"
    "One Engine Inoperative|Disadvantages of Design B|Conclusion of the Comparison"
)
needs_review = pytest.mark.skipif(
    not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first"
)
Review = dict[str, Any]
KINDS = ("group", "design_b")

# Rows of tab:10-results: label, value of one design, number format
ROWS: list[tuple[str, Callable[[Review], float], str]] = [
    ("Maximum gross mass (kg)", lambda r: r["mgw_kg"], ",.0f"),
    ("Empty mass (kg)", lambda r: r["empty_kg"], ",.0f"),
    ("Length with rotors turning, limit 20.88 (m)", lambda r: r["turning_d_value_m"], ".2f"),
    ("Disc loading (kg/m$^2$)", lambda r: r["hover"]["disk_loading_kg_m2"], ".1f"),
    ("Blade loading $C_T/\\sigma$ in hover", lambda r: r["hover"]["ct_sigma"], ".3f"),
    ("Figure of merit", lambda r: r["hover"]["fm"], ".3f"),
    ("Hover power, sea level (kW)", lambda r: r["hover"]["installed_kw"], ",.0f"),
    ("Installed continuous power (kW)", lambda r: r["ratings"]["mcp_aeo_kw"], ",.0f"),
    ("Hover ceiling, continuous power (m)", lambda r: r["point"]["hover_ceiling_mcp_m"], ",.0f"),
    ("Hover ceiling, tail rotor (m)", lambda r: r["point"]["hover_ceiling_tail_m"], ",.0f"),
    ("Long-range cruise speed (kt)", lambda r: m_s_to_kt(r["speeds"]["vlrc_m_s"]), ".0f"),
    ("Speed limit, power (kt)", lambda r: r["point"]["cruise"]["vmax_kt"], ".0f"),
    ("Best climb at sea level (m/s)", lambda r: r["point"]["sea_level"]["best_climb_m_s"], ".1f"),
    (
        "Descent without engines, sea level (m/s)",
        lambda r: r["point"]["sea_level"]["min_descent_m_s"],
        ".1f",
    ),
    ("Fuel above the reserve, Mission 2 (kg)", lambda r: r["m2"]["margin_kg"], ".0f"),
    ("Fuel per day (kg)", lambda r: r["fleet"]["calm"]["fuel_per_day_kg"], ",.0f"),
    ("Price of one aircraft, 2025 (million \\$)", lambda r: r["cost"]["price_2025"] / 1e6, ".1f"),
    (
        "Price of the fleet, calm air, 2025 (million \\$)",
        lambda r: r["cost"]["fleet_price_2025"] / 1e6,
        ".0f",
    ),
    (
        "Fuel and maintenance per passenger, 2025 (\\$)",
        lambda r: r["cost"]["fuel_and_maintenance_2025_per_passenger"],
        ".0f",
    ),
]


def _signed(value: float, spec: str) -> str:
    text = format(abs(value), spec)
    if not re.search(r"[1-9]", text):
        return "0"
    return ("+" if value > 0 else "\\textminus") + text


def _missing(expected: dict[str, str], text: str) -> dict[str, str]:
    return {name: value for name, value in expected.items() if value not in text}


def test_design_b_report_has_the_group_chapters_and_the_comparison() -> None:
    found = re.findall(r"\\(?:sub)?section\{([^}]*)\}", _text("design_b", "[01][0-9]-*.tex"))
    assert found == [*GROUP.replace("\n", "|").split("|"), *COMPARISON.split("|")]


def test_design_b_report_has_the_same_appendices_as_the_group_report() -> None:
    reports = ROOT / "docs" / "reports"
    names = [sorted(p.name for p in (reports / kind).glob("[A-H]*.tex")) for kind in KINDS]
    assert names[0] == names[1]


def test_design_b_headline_numbers_match_the_stored_results() -> None:
    text = _text("design_b")
    fuel = B["tank_kg"]
    expected = {
        "gross mass": f"{B['mgw_kg']:,.0f} kg & {kg_to_lb(B['mgw_kg']):,.0f} lb",
        "empty mass": f"{B['empty_kg']:,.0f} kg & {kg_to_lb(B['empty_kg']):,.0f} lb",
        "fuel": f"{fuel:,.0f} kg ({fuel / FUEL_DENSITY_KG_L:,.0f} L)",
        "length": f"{B['turning_d_value_m']:.2f} m",
        "hover": f"{B['hover']['installed_kw']:,.0f} kW",
        "mass limit": f"{B['oei']['mass_limit_kg'][0]:,.0f} kg",
        "door frame": f"{B['door_surround']['mass_kg']:.1f} kg",
    }
    assert _missing(expected, text) == {}


@needs_review
@pytest.mark.parametrize(("label", "value", "spec"), ROWS, ids=[r[0] for r in ROWS])
def test_comparison_table_follows_both_results_files(
    label: str, value: Callable[[Review], float], spec: str
) -> None:
    main, other = value(read_json(REVIEW)), value(B)
    row = f"{label} & {main:{spec}} & {other:{spec}} & {_signed(other - main, spec)}\\\\"
    assert row in _text("design_b", "10-*.tex")


@needs_review
@pytest.mark.skipif(not FULL_B.exists(), reason="run `python scripts/design_b.py` first")
def test_stall_speed_of_the_comparison_follows_the_full_results() -> None:
    # the stall curve is too long for assets/design_b.json, so the full file is needed
    main, other = (stall_limit_kt(r) for r in (read_json(REVIEW), read_json(FULL_B)["data"]))
    row = f"blade stall (kt) & {main:.0f} & {other:.0f} & {_signed(other - main, '.0f')}\\\\"
    assert row in _text("design_b", "10-*.tex")


@needs_review
def test_comparison_of_one_engine_results_follows_both_results_files() -> None:
    text, reviews = _text("design_b", "10-*.tex"), (read_json(REVIEW), B)
    rows = {
        "30-second power, installed (kW)": [
            f"{r['oei'][k]:,.0f}" for r in reviews for k in ("oei30_kw", "certificate_oei30_kw")
        ]
    }
    for i, m in enumerate(("m1", "m2")):
        rows[f"Hover margin at arrival, Mission {i + 1} (kW)"] = [
            _signed(kw, ".0f")
            for r in reviews
            for kw in (r["oei"]["landing"][m]["hover_margin_kw"], certificate_margin_kw(r, m))
        ]
        rows[f"Lowest landing rotor speed, Mission {i + 1} (\\%)"] = [
            f"{100 * r['oei']['landing'][m][key]:.0f}"
            for r in reviews
            for key in ("nr_min", "nr_min_certificate")
        ]
    safe = [
        "yes" if r["cat_a"]["runway"][k]["all_rejections_safe"] else "no"
        for r in reviews
        for k in ("brief", "certificate")
    ]
    rows["All rejected take-offs on the runway safe"] = safe
    lines = {label: " & ".join([label, *cells]) + "\\\\" for label, cells in rows.items()}
    assert _missing(lines, text) == {}


def test_only_design_b_has_a_certified_margin() -> None:
    assert min(certificate_margin_kw(B, m) for m in ("m1", "m2")) > 0.0
    # the certificate gives a little less than the 137 % rule of the Brief
    for m in ("m1", "m2"):
        assert certificate_margin_kw(B, m) < B["oei"]["landing"][m]["hover_margin_kw"]


def test_certificate_margin_is_rating_minus_hover_power() -> None:
    review = {"oei": {"certificate_oei30_kw": 1900.0, "landing": {"m1": {"hover_kw": 2000.0}}}}
    assert certificate_margin_kw(review, "m1") == -100.0  # exact in binary floating point
    with pytest.raises(KeyError):
        certificate_margin_kw(review, "m2")


@needs_review
def test_tail_thrust_reserve_and_free_tank_volume_of_the_comparison() -> None:
    text, reviews = _text("design_b", "10-*.tex"), (read_json(REVIEW), B)
    reserve = [EXTRAS[name]["tail"]["reserve_n"] / 1000.0 for name in ("main", "b")]
    free = [
        r["packaging"]["fuel_cell_usable_l"] - r["m2"]["fuel_kg"] / FUEL_DENSITY_KG_L
        for r in reviews
    ]
    gain = reserve[1] - reserve[0]
    expected = {
        "tail": f"reserve (kN) & {reserve[0]:.2f} & {reserve[1]:.2f} & +{gain:.2f}",
        "tank": f"Mission 2 (L) & {free[0]:.0f} & {free[1]:.0f} & +{free[1] - free[0]:.0f}",
    }
    assert _missing(expected, text) == {}


def test_audit_counts_of_design_b_follow_the_stored_audit() -> None:
    drop = B["oei"]["oei30_kw"] - B["oei"]["certificate_oei30_kw"]
    margins = [r["oei_hover_margin_kw"] for r in STORED["input_audit"] if r["case"] != "base"]
    words = {9: "Nine", 10: "ten"}
    brief, certified = (sum(kw < limit for kw in margins) for limit in (0.0, drop))
    assert len(margins) == 20
    text = _text("design_b", "10-*.tex")
    assert f"{words[brief]} of 20 input changes make the margin" in text
    assert f"with the certificate it is {words[certified]}" in text


@needs_review
def test_stability_and_fleet_cost_of_the_comparison_follow_both_results() -> None:
    main, text = read_json(REVIEW), _text("design_b", "10-*.tex")
    for r in (main, B):
        pitch = [row["pitch_nm_rad"]["total"] / 1e3 for row in r["static_stability"]]
        assert max(pitch) > 0.0  # positive is unstable
        assert f"+{max(pitch):.0f} kN m/rad" in text
        yaw = [row["yaw_nm_rad"]["total"] for row in r["static_stability"]]
        assert min(yaw) > 0.0  # positive is stable
    assert [r["fleet"][k]["aircraft"] for k in ("calm", "cross35") for r in (main, B)] == [
        9,
        10,
        10,
        10,
    ]
    calm = B["cost"]["fleet_price_2025"] - main["cost"]["fleet_price_2025"]
    daily = [
        r["cost"]["fuel_2025_per_day"] + r["cost"]["maintenance_2025_per_day"] for r in (main, B)
    ]
    saved = daily[0] - daily[1]
    wind = 10 * (main["cost"]["price_2025"] - B["cost"]["price_2025"])
    assert f"costs {calm / 1e6:.0f} million dollars more" in text
    assert f"cost {round(saved, -2):,.0f} dollars less per day" in text
    assert round(calm / saved / 365) == 8 and "eight years of daily service" in text
    assert f"costs {wind / 1e6:.0f} million dollars less" in text
