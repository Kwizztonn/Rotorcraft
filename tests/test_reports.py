"""LaTeX reports: template headings, headline numbers against the results file, figure lookup."""

import re
from pathlib import Path

import numpy as np
import pytest

from rotorcraft.app.report import build_reports, figure_names
from rotorcraft.common.constants import (
    FUEL_DENSITY_KG_L,
    FUEL_LATERAL_ARM_M,
    G_M_S2,
    INSTALLATION_LOSS,
    MAIN_GEAR_TRACK_M,
    OEI2_TO_MCP,
    SEAT_ROW_X_M,
)
from rotorcraft.common.units import kg_to_lb, kw_to_hp
from rotorcraft.core.engine import Powerplant
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "output" / "review.json"
REPORTS = ROOT / "docs" / "reports"

# Headings of the course templates (Grup_Raporu.docx, Bireysel_Rapor.docx), in order.
GROUP = """Introduction|Project Overview|Operating Concept|Team Roles and Responsibilities
Design Requirements and Configuration Selection|Mission One Requirements|Mission Two Requirements|Hard Requirements and Soft Objectives|Reference Aircraft and Benchmarking|Alternative Configurations|Configuration Decision Matrix|Rationale for the Selected Configuration
Aerodynamics|Aerodynamic Design Inputs and Assumptions|Main Rotor Sizing|Blade Geometry and Airfoil Selection|Hover Power Analysis|Climb and Forward Flight Power Analysis|Tail Rotor Aerodynamics|Rotor Structural and Dynamic Assessment
Configuration and Layout|Layout Requirements and Design Inputs|Reference Coordinate System|Cockpit and Passenger Cabin Arrangement|Baggage Compartment Sizing|Placement of Major Components|General Arrangement Drawings|Rotating Envelope and Helideck Compatibility|Geometric Clearances and Maintenance Access|Mass Estimation and Component Mass Breakdown|Centre of Gravity and Loading Analysis|Fuel Tank and Offshore Equipment Placement|Structural Attachment and Emergency Access
Powerplant and Transmission|Powerplant Requirements|Reference Engines and Comparison|Engine Selection and Number of Engines|Power Ratings and Installation Losses|Available Power at Operating Conditions|Fuel Flow Model|Main Gearbox and Transmission Architecture|Rotor Speed and Torque Compatibility|Engine Isolation and Failure Interfaces
Performance|Performance Analysis Inputs and Method|Hover Climb and Cruise Performance|Mission One Analysis|Mission Two Analysis|Reserve Fuel Analysis|Fuel Capacity and Passenger Capacity|Category A and One Engine Inoperative Performance|Landing Decision Point and Landing Profile|Daily Operations and Fleet Sizing|Mission Cost Factors
Systems|System Requirements and Architecture|Fuel Supply and Management System|Electrical System|Hydraulic System|Flight Control System|Offshore Safety Equipment|Equipment Mass and Power Budgets|Redundancy and Failure Separation|Ditching and Emergency Egress
Technical Integration|Common Design Baseline and Revision Control|Interfaces Between Technical Groups|Mass Power and Fuel Iteration|Integrated Wind Control and CG Assessment|Requirement Compliance Matrix|Design Decision Notifications|Sensitivity Studies and Critical Margins|Open Issues and Remaining Verification Tasks
Final Configuration and Conclusions|Final Aircraft Parameters|Mission Capability Summary|Main Design Findings|Limitations and Future Work"""  # noqa: E501
INDIVIDUAL = """Introduction and Scope|Project Overview|Scope of Individual Contribution|Interfaces with Other Team Members
Design Requirements and Inputs|Mission Requirements Affecting the Layout|Hard Requirements and Soft Objectives|Technical Inputs Received from the Team|Assumptions and Open Issues
Concept Evaluation and Configuration Selection|Reference Aircraft|Alternative Configurations|Layout Based Configuration Comparison|Decision Matrix|Rationale for the Selected Configuration
Aircraft Configuration and General Arrangement|Reference Coordinate System|Cockpit Arrangement|Passenger Seating and Cabin Dimensions|Baggage Compartment Sizing|Placement of Major Components|General Arrangement Drawings|Rotating Envelope and Helideck Compatibility|Geometric Clearances and Maintenance Access
Mass Estimation and Centre of Gravity|Mass Definitions and Estimation Methods|Component Mass Breakdown|Empty Mass and Fixed Mass Centre of Gravity|Passenger and Baggage Loading Cases|Fuel Burn and Tank Loading Cases|Critical Loading Conditions|Centre of Gravity Envelope|Uncertainty and Mass Growth Allowance
Subsystem Design and Integration|Main Rotor and Mast Integration|Engine and Transmission Installation|Tail Rotor and Empennage Integration|Fuel Tank Sizing and Placement|Landing Gear Arrangement|Offshore Equipment Placement|Structural Attachment Concept|Doors and Emergency Egress
Mission Performance and Operational Assessment|Mission Data Used in the Layout Analysis|Mission One Mass and Loading Conditions|Mission Two Mass and Loading Conditions|Mission Dependent Layout Constraints|Operational Access and Turnaround Considerations
Requirement Verification and Design Trade Studies|Layout Alternatives and Design Iterations|Cabin and Baggage Trade Studies|Tank Placement and Centre of Gravity Trade Studies|Geometric Requirement Verification|Comparison with Control Related Centre of Gravity Limits|Layout Requirement Compliance Matrix|Remaining Verification Tasks
Final Configuration and Conclusions|Final Layout Parameters|Summary of Individual Technical Contribution|Main Findings and Design Limitations|Future Work"""  # noqa: E501
# The course gives no template for this role; the individual one is adapted, chapter by chapter.
PERFORMANCE = """Introduction and Scope|Project Overview|Scope of Individual Contribution|Interfaces with Other Team Members
Design Requirements and Inputs|Mission Requirements Affecting the Performance|Hard Requirements and Soft Objectives|Technical Inputs Received from the Team|Assumptions and Open Issues
Performance Method and Power Model|Atmosphere and Available Power|Hover Power|Forward Flight Power|Fuel Flow|Checks of the Power Model
Point Performance|Hover and Hover Ceiling|Level Flight Speeds|Climb|Speed Limits|Autorotation
Mission Performance|Mission Profile and Fuel Calculation|Mission One|Mission Two|Reserve Fuel|Fuel and Passenger Capacity
One Engine Inoperative and Category A Performance|Ratings|Hover on One Engine|Category A Take-off|Landing Decision Point and Landing Profile|Continued Flight
Operational Assessment|Daily Operations and Fleet Sizing|Mission Cost Factors
Requirement Verification and Design Trade Studies|Sensitivity|Engine and Fuel Data|Performance Requirement Compliance Matrix|Remaining Verification Tasks
Final Configuration and Conclusions|Final Performance Parameters|Summary of Individual Technical Contribution|Main Findings and Design Limitations|Future Work"""  # noqa: E501
CASES = [("group", GROUP), ("individual", INDIVIDUAL), ("performance", PERFORMANCE)]
KINDS = [kind for kind, _ in CASES]
# numbers of the Design B reports: tests/test_design_b_report.py
TEXTS = [*KINDS, "design_b", "design_b_layout", "design_b_performance"]


def _text(kind: str, pattern: str = "*.tex") -> str:
    files = sorted((REPORTS / kind).glob(pattern))
    assert files, f"no LaTeX sources for {kind} {pattern}"
    text = "\n".join(re.sub(r"(?<!\\)%.*", "", f.read_text(encoding="utf-8")) for f in files)
    text = re.sub(
        r"\\input\{((?:shared|design_b)/[^}]*)\}",
        lambda m: (REPORTS / f"{m[1]}.tex").read_text(encoding="utf-8"),
        text,
    )
    return re.sub(r"\s+", " ", text.replace("{,}", ",").replace("~", " ").replace(r"\,", " "))


@pytest.mark.parametrize(("kind", "headings"), CASES)
def test_main_chapters_have_exactly_the_template_headings(kind: str, headings: str) -> None:
    found = re.findall(r"\\(?:sub)?section\{([^}]*)\}", _text(kind, "0[1-9]-*.tex"))
    assert found == headings.replace("\n", "|").split("|")


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
@pytest.mark.parametrize("kind", KINDS)
def test_headline_numbers_match_the_results_file(kind: str) -> None:
    d = read_json(REVIEW)
    text = _text(kind)
    expected = {
        "gross mass": f"{d['mgw_kg']:,.0f} kg",
        "empty mass": f"{d['empty_kg']:,.0f} kg",
        "fuel mass": f"{d['tank_kg']:,.0f} kg",
        "fuel volume": f"{d['tank_l']:,.0f} L",
    }
    if kind != "performance":
        expected["size with rotors turning"] = f"{d['turning_d_value_m']:.2f} m"
        expected["door surround mass"] = f"{d['door_surround']['mass_kg']:.1f} kg"
    missing = {name: value for name, value in expected.items() if value not in text}
    assert not missing


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_values_repeated_outside_their_own_chapter_follow_the_results_file() -> None:
    # Rev. 3.9 left these at the old values: the design choice, the final table, the engine table.
    d = read_json(REVIEW)
    text, hover = _text("group"), d["hover"]
    margin = next(o for o in d["engine_options"] if o["name"] == "CT7-2E1")
    share = 100 * hover["tail_kw"] / hover["installed_kw"]
    expected = {
        "tail rotor": f"takes {hover['tail_kw']:.0f} kW, or {share:.1f} \\%",
        "gross weight in lb": f"{kg_to_lb(d['mgw_kg']):,.0f} lb",
        "CT7-2E1 margin": f"${margin['oei_brief_margin_kw']:.0f}$",
    }
    assert {name: value for name, value in expected.items() if value not in text} == {}


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_corrected_statements_of_the_final_review_follow_the_results_file() -> None:
    d = read_json(REVIEW)
    group, layout = _text("group"), _text("individual")
    flap = d["flapping"]
    edge = {f"{d['cat_a']['deck'][m]['brief']['deck_clearance_m']:.1f} m" for m in ("m1", "m2")}
    assert len(edge) == 1  # Rev. 4.0: both missions round to one clearance, given once
    five, six = (
        next(r["stall_lrc"] for r in d["trades"]["count"] if (r["blades"], r["chord_m"]) == key)
        for key in ((5, 0.49), (6, 0.49))
    )
    cyclic = f"{flap['hover_cyclic_max_deg']:.1f}"
    expected = {
        "cyclic pitch": f"up to {cyclic}$^{{\\circ}}$ of cyclic pitch",
        "collective pitch": f"{flap['hover_collective_max_deg']:.1f}$^{{\\circ}}$ of collective",
        "blade number at cruise speed": f"{five:.2f} for five and {six:.2f} for six blades",
        "deck edge": f"clear the deck edge by {edge.pop()}, the same as in M2",
    }
    assert {name: value for name, value in expected.items() if value not in group} == {}
    assert f"{cyclic}\\textdegree{{}} cyclic pitch" in layout


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_pounds_of_the_cost_table_are_converted_from_the_unrounded_mass() -> None:
    # 1,228.7 kg are 2,709 lb; the table once converted the rounded 1,229 kg with a short factor.
    d, text = read_json(REVIEW), _text("group", "06-*.tex")
    masses = {
        "M1 fuel required": d["m1"]["fuel_kg"],
        "M1 fuel burned": d["m1"]["trip_kg"],
        "M2 fuel required": d["tank_kg"],
        "M2 fuel burned": d["m2"]["trip_kg"],
        "empty mass": d["empty_kg"],
    }
    expected = {k: f"{kg:,.0f} kg ({kg_to_lb(kg):,.0f} lb)" for k, kg in masses.items()}
    assert {name: value for name, value in expected.items() if value not in text} == {}


def test_one_engine_sensitivity_table_follows_the_input_audit() -> None:
    rows = {r["case"]: r for r in read_json(ROOT / "assets" / "input_audit.json")}
    text = _text("performance", "08-*.tex")
    labels = {
        "None (design)": "base",
        "Empty mass +100 kg": "empty mass +100 kg",
        "Profile drag of the blades +10 \\%": "profile drag CD0 +10 %",
        "Induced power in hover +5 \\%": "kappa hover +5 %",
    }
    for label, case in labels.items():
        margin = rows[case]["oei_hover_margin_kw"]
        sign = "+" if margin > 0 else "\\textminus"
        row = f"{label} & {rows[case]['mgw_kg']:,.0f} & {sign}{abs(margin):.0f}\\\\"
        assert row in text, row


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_two_minute_rating_of_the_brief_is_reported() -> None:
    # Brief Rev. 2, DDN 6: 126.3 % of MCP for 2 min, with the fuel flow at each rating.
    pp, landing = Powerplant(), read_json(REVIEW)["oei"]["landing"]
    rated = OEI2_TO_MCP * pp.engine.mcp_kw
    kw = {h: OEI2_TO_MCP * pp.installed_mcp_one_kw(h) for h in (0.0, 915.0, 1830.0, 3000.0)}
    flow = {h: pp.fuel_flow_one_engine_kg_h(p, h) for h, p in kw.items()}
    assert kw[0.0] == pytest.approx(rated * (1.0 - INSTALLATION_LOSS) * 0.930, rel=1e-3)  # rounded
    group, performance = _text("group"), _text("performance")
    ddn = f"2 min (126.3 \\% MCP) & {rated:,.0f} & {kw_to_hp(rated):,.0f} & {kw[0.0]:,.0f}"
    assert f"{ddn} & {kw_to_hp(kw[0.0]):,.0f} & {flow[0.0]:.0f}\\\\" in group
    for values in (kw, flow):
        row = " & ".join(f"{v:,.0f}" for v in values.values())
        assert f"2 min OEI (Brief rule) & {row}" in group
    short = [kw[0.0] - landing[m]["hover_kw"] for m in ("m1", "m2")]
    for text in (group, performance):
        assert f"{kw[0.0]:,.0f} kW" in text
        assert f"{-short[0]:.0f} kW in M1 and {-short[1]:.0f} kW in M2" in text


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_reports_name_the_brief_version_and_the_design_rating() -> None:
    # Both versions of the Brief set 137 % of MCP for 30 s, so the margin is the design result;
    # the certificate rating is an additional check with its own (negative) margins.
    oei = read_json(REVIEW)["oei"]
    rating = oei["certificate_oei30_kw"]  # installed, sea level, ISA+15
    rule = oei["landing"]["m1"]["hover_margin_kw"]
    certified = {m: rating - oei["landing"][m]["hover_kw"] for m in ("m1", "m2")}
    assert rule > 0.0 > max(certified.values())
    group, performance = _text("group"), _text("performance")
    for text in (group, performance):
        assert re.search(r"Rev\. ?2 (of the Brief, dated|of) 19 November 2026", text)
        assert "137 \\%" in text
        assert "additional check" in text
    assert f"with {rule:.0f} kW of margin in Mission 1" in group
    fails = f"{-certified['m1']:.0f} kW in Mission 1 and {-certified['m2']:.0f} kW in Mission 2"
    assert f"the hover with one engine fails by {fails}" in group


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_full_tanks_and_the_spare_cell_volume_stay_apart() -> None:
    # 2,404 L is what the cells hold; full tanks are the Mission 2 fuel, so 37 L stay empty.
    d = read_json(REVIEW)
    cell_l, start = d["packaging"]["fuel_cell_usable_l"], d["cg"]["m2"][0]
    spare_kg = cell_l * FUEL_DENSITY_KG_L - start["fuel_kg"]
    moment = spare_kg * FUEL_LATERAL_ARM_M
    side_m = start["y_max_m"] + moment / start["mass_kg"]
    wheel_kn = start["main_wheel_max_kn"] + moment * G_M_S2 / MAIN_GEAR_TRACK_M / 1000.0
    group = _text("group")
    assert f"difference would be {spare_kg:.0f} kg" in group
    assert f"{side_m:.3f} m and the main wheel load {wheel_kn:.1f} kN" in group
    for kind in KINDS:
        assert not re.search(r"2,404 L usable|Usable fuel volume", _text(kind))


@pytest.mark.parametrize("kind", TEXTS)
def test_generators_are_never_placed_on_the_gearbox(kind: str) -> None:
    # Section 7.3 has one starter-generator on each engine; only the pumps use the gearbox.
    assert not re.search(r"(?i)generators and hydraulic pumps (on|run from) the", _text(kind))


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_layout_report_uses_the_present_balance_and_power() -> None:
    # The layout report stayed at Rev. 3.8 while the group report moved to Rev. 3.9.
    d = read_json(REVIEW)
    text, hover, light = _text("individual"), d["hover"], d["cg_minimum_weight"]
    share = 100 * hover["tail_kw"] / hover["installed_kw"]
    expected = {
        "tail rotor": f"takes {hover['tail_kw']:.0f} kW, which is {share:.1f} \\%",
        "hover power": f"{hover['installed_kw']:,.0f} kW",
        "flapping": f"{d['flapping']['aft_deg']:.1f}\\textdegree{{}} flapping",
        "minimum flight mass": f"{light['mass_kg']:,.1f} & {light['fuel_kg']:.1f}",
        "its CG": f"{light['x_max_m']:.3f} & {light['z_m']:.3f}",
        "one-engine mass limit": f"{d['oei']['mass_limit_kg'][0]:,.0f} kg",
    }
    for m1, m2 in zip(d["cg"]["m1"], d["cg"]["m2"], strict=True):
        if m1["phase"] in {"Take-off", "FPSO landing", "Airport landing", "Final reserve 30 min"}:
            expected[f"M1 {m1['phase']}"] = f"{m1['x_min_m']:.3f} & {m1['z_m']:.3f}"
            expected[f"M2 {m2['phase']}"] = f"{m2['x_max_m']:.3f} & {m2['z_m']:.3f}"
    del expected["M2 Airport landing"]  # only in the burn table, which has a range and y_CG
    assert {name: value for name, value in expected.items() if value not in text} == {}


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_performance_numbers_match_the_results_file() -> None:
    d = read_json(REVIEW)
    text, hover, landing = _text("performance"), d["hover"], d["oei"]["landing"]
    expected = {
        "hover power": f"{hover['installed_kw']:,.0f} kW",
        "figure of merit": f"{hover['fm']:.3f}",
        "OEI rating of the Brief": f"{d['oei']['oei30_kw']:,.0f} kW",
        "OEI rating of the certificate": f"{d['oei']['certificate_oei30_kw']:,.0f} kW",
        "OEI margin M1": f"{landing['m1']['hover_margin_kw']:.0f} kW",
        "OEI margin M2": f"+{landing['m2']['hover_margin_kw']:.0f}",
        "one-engine mass limit": f"{d['oei']['mass_limit_kg'][0]:,.0f} kg",
        "landing power M1": f"{max(landing['m1']['required_kw']):,.0f} kW",
        "aircraft in the fleet": "nine aircraft",
    }
    for name in ("m1", "m2"):
        minutes = round(d[name]["trip_time_s"] / 60)
        expected[f"time {name}"] = f"{minutes // 60} h {minutes % 60} min"
        expected[f"trip fuel {name}"] = f"{d[name]['trip_kg']:,.1f}"
    # UH-60A flight tests: excess power of the model at our blade loading
    rows, loading = d["hover_validation"], hover["ct_sigma"]
    for fit in ("fm_without_fairings", "fm_with_fairings"):
        measured, model = (
            np.interp(loading, [r["ct_sigma"] for r in rows], [r[key] for r in rows])
            for key in (fit, "fm_model")
        )
        expected[f"UH-60A excess, {fit}"] = f"{100 * (measured / model - 1):.1f}"
    assert {name: value for name, value in expected.items() if value not in text} == {}


def test_cover_revision_is_the_frozen_revision() -> None:
    cover = re.search(r"\\revision\}\{([\d.]+)\}", (REPORTS / "details.tex").read_text("utf-8"))
    frozen = re.search(r"design Rev\. ([\d.]+), frozen on", _text("group", "08-*.tex"))
    assert cover and frozen
    assert cover.group(1) == frozen.group(1)


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_category_a_numbers_match_the_results_file() -> None:
    d = read_json(REVIEW)
    cat, landing = d["cat_a"], d["oei"]["landing"]
    text = _text("group")
    runway, deck = cat["runway"]["brief"], cat["deck"]["m1"]
    # Rev. 4.0: the faster decision point (17.5 m/s) removes the dip below the point itself.
    assert runway["continued"]["height_min_m"] == pytest.approx(runway["tdp_height_m"])
    expected = {
        "runway TDP speed": f"{runway['tdp_speed_m_s']:.1f} m/s",
        "runway lowest height": f"TDP is at {runway['tdp_height_m']:.0f} m and "
        f"{runway['tdp_speed_m_s']:.1f} m/s. In continued flight the aircraft does not sink below",
        "rejected distance": f"stops {runway['rejected_distance_m']:.0f} m",
        "deck TDP": f"{deck['brief']['tdp_height_m']:.1f} m above the deck",
        "certificate descent": f"{-deck['certificate']['continued']['height_min_m']:.0f} m below",
        "balked landing": f"{cat['balked']['m1']['brief']['height_min_m']:.1f} m above",
        "landing power M1": f"{max(landing['m1']['required_kw']):,.0f} kW",
        "landing rotor speed, certificate": f"{100 * landing['m1']['nr_min_certificate']:.0f} \\%",
    }
    assert {name: value for name, value in expected.items() if value not in text} == {}


@pytest.mark.parametrize("kind", TEXTS)
def test_no_internal_or_superseded_wording(kind: str) -> None:
    # Rev2/Rev3.x and ADR are repository names; the numbers belong to the December review draft.
    banned = r"Rev2|Rev3|\bADR\b|sliding door|9,650|1,976\.5|2,434|review\.json|TODO|Claude|Codex"
    assert re.findall(banned, _text(kind)) == []


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_dimensions_printed_inside_the_concept_pictures_are_current() -> None:
    # The labels are pixels in assets/renders/concept_*.jpg: redraw the picture when this fails.
    dims = read_json(REVIEW)["dimensions"]
    elevation = {
        "tail_arm_m": 10.20,
        "wheelbase_m": 6.20,
        "fuselage_length_m": 17.30,
        "length_rotors_turning_m": 20.09,
        "main_rotor_diameter_m": 16.40,
        "hub_height_m": 4.55,
        "tail_rotor_top_m": 4.79,
        "fuselage_width_m": 2.80,
        "sponson_span_m": 4.30,
        "track_m": 3.70,
    }
    seating = {"cabin_length_m": 4.40, "aisle_width_m": 0.52}
    labels = elevation | seating
    # the labels have two decimals
    assert {key: round(dims[key], 2) for key in labels} == labels
    assert SEAT_ROW_X_M == (3.80, 4.69, 5.58, 6.47)
    occupied = (2, 3, 3, 2)  # filled seats per row in concept_seating_m2
    mean = np.average(SEAT_ROW_X_M, weights=occupied)
    assert mean == pytest.approx(5.135, abs=5e-4)  # three decimals in the caption


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_statements_that_contradicted_each_other_follow_the_results_file() -> None:
    d = read_json(REVIEW)
    group, layout = _text("group"), _text("individual")
    tail = d["gear_options"]["taildragger"]
    assert f"Main wheels at {tail['x_front_m']:.2f} m" in group
    assert f"stand at $x={tail['x_front_m']:.2f}$ m" in layout
    assert f"{tail['pitch_deg']:.1f}$^{{\\circ}}$ nose up" in group
    assert f"tilt {tail['pitch_deg']:.1f}\\textdegree{{}} nose-up" in layout
    rotor: dict[float, list[float]] = {}  # the rotor as a whole at the CG limits, kN m/rad
    for case in d["static_stability"]:
        parts = case["pitch_nm_rad"]
        assert parts["fuselage"] > 0.0
        if case["mass_kg"] == pytest.approx(d["mgw_kg"]):
            whole = sum(parts[k] for k in ("thrust_offset", "thrust_tilt", "h_force", "hub"))
            rotor.setdefault(case["x_cg_m"], []).append(whole / 1000.0)
    front, rear = rotor[min(rotor)], rotor[max(rotor)]
    assert f"\\textminus{-max(front):.0f} to \\textminus{-min(front):.0f} kN m/rad" in group
    assert f"\\textminus{-min(rear):.0f} to +{max(rear):.0f} kN m/rad" in group
    matrix = group[group.index("label{tab:8-matrix}") :].split("bottomrule")[0]
    counts = [matrix.count(f"& {status} &") for status in ("Met", "Analysis", "Concept")]
    assert counts == [6, 13, 1]
    assert "six are met directly, thirteen by analysis and one as a concept" in group
    # The aircraft arrives with 9,254 kg; 9,238 kg is the mass after the landing minute.
    m1, m2 = (f"{d[m]['deck_kg']:,.0f} kg" for m in ("m1", "m2"))
    assert f"After the landing the aircraft has {m1} in M1 and {m2} in M2" in layout
    assert f"triangles mark the mass after the landing on the vessel, {m1} and {m2}" in _text(
        "performance"
    )


def test_figure_names_reads_every_figure_command_and_skips_comments(tmp_path: Path) -> None:
    source = tmp_path / "a.tex"
    source.write_text(
        "\\fig[0.85]{stall}{3-stall}{Text.}\n% \\fig{old}{x}{y}\n"
        "50\\% \\includegraphics[width=1in]{cg} \\sheet{cad_side}{a}{b}"
    )
    assert figure_names([source]) == {"stall", "cg", "cad_side"}


def test_build_stops_on_a_missing_figure(tmp_path: Path) -> None:
    source = tmp_path / "src"
    source.mkdir()
    (source / "Team3_X.tex").write_text(r"\fig{nowhere}{a}{b}")
    bib = tmp_path / "references.bib"
    bib.write_text("")
    with pytest.raises(FileNotFoundError, match="nowhere"):
        build_reports(source, bib, [tmp_path], tmp_path / "out")
