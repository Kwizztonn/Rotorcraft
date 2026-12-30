"""Hand checks of ``assets/report_extras.json``, the numbers that only the reports print."""

import math
from pathlib import Path
from typing import Any

import pytest

import rotorcraft.common.constants as const
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
DATA = read_json(ROOT / "assets" / "report_extras.json")
STUDIES = {
    "main": read_json(ROOT / "assets" / "stabiliser_study.json"),
    "b": read_json(ROOT / "assets" / "design_b.json")["stabiliser_study"],
}
RADIUS_M = {"main": const.MR_RADIUS_M, "b": 8.58}
designs = pytest.mark.parametrize("name", ["main", "b"])


@designs
def test_the_extras_belong_to_the_committed_design(name: str) -> None:
    takeoff = DATA[name]["balance"]["cases"]["m1_takeoff"]["mass_kg"]
    assert takeoff == pytest.approx(STUDIES[name][0]["mgw_kg"], abs=1e-3)  # closure tolerance
    margin = DATA[name]["missions"]["left"]["design"]["margin_kg"]
    assert margin == pytest.approx([0.0, STUDIES[name][0]["m2_margin_kg"]], abs=1e-3)


@designs
def test_hover_table_obeys_momentum_theory(name: str) -> None:
    for key in ("hover_sl", "hover_1830"):
        h = DATA[name]["rotor"][key]
        area = math.pi * RADIUS_M[name] ** 2
        rho = h["thrust_n"] / (2.0 * area * h["v_h_m_s"] ** 2)
        # Brief atmosphere: 1.164 kg/m^3 at sea level, 0.971 at 1,830 m; both have three digits
        assert rho == pytest.approx({"hover_sl": 1.164, "hover_1830": 0.971}[key], abs=6e-4)
        assert h["fm"] == pytest.approx(h["ideal_kw"] / (h["induced_kw"] + h["profile_kw"]))
        installed = (h["main_kw"] + h["tail_kw"]) / const.DRIVELINE_EFFICIENCY
        assert h["installed_kw"] == pytest.approx(installed + const.ACCESSORY_POWER_KW)
        assert 0.0 < h["cp_hand_excess"] < 0.05  # the hand formula is a little pessimistic


@designs
def test_every_loading_case_is_a_moment_sum(name: str) -> None:
    cases = DATA[name]["balance"]["cases"]
    empty, crew = cases["empty"], cases["crew"]
    pilots = const.CREW_COUNT * const.CREW_MEMBER_MASS_KG
    assert crew["mass_kg"] - empty["mass_kg"] == pytest.approx(pilots)
    moment = crew["moment_kg_m"] - empty["moment_kg_m"]
    assert moment == pytest.approx(pilots * const.CREW_STATION_X_M)
    for case in cases.values():
        assert case["x_m"] == pytest.approx(case["moment_kg_m"] / case["mass_kg"])
        nose = case["mass_kg"] * const.G_M_S2 * (const.MAIN_GEAR_X_M - case["x_m"])
        assert case["nose_kn"] == pytest.approx(nose / const.WHEELBASE_M / 1000.0)
        # hover flapping limits of the layout report bound every flying case
        assert DATA[name]["balance"]["x_limit_m"] < case["x_m"]
        assert case["x_m"] < DATA[name]["balance"]["x_forward_stop_m"]


@designs
def test_tank_position_follows_the_fuel_burn_equation(name: str) -> None:
    balance = DATA[name]["balance"]
    takeoff = balance["cases"]["m1_takeoff"]
    for x_tank, row in balance["tanks"].items():
        x, fuel, mass = row["takeoff_x_m"][0], takeoff["fuel_kg"], takeoff["mass_kg"]
        shift = 1000.0 * fuel * (x - float(x_tank)) / (mass - fuel)  # Eq. 5-burn
        assert row["shift_mm"][0] == pytest.approx(shift, rel=1e-9)


@designs
def test_landing_energy_and_mass_limits(name: str) -> None:
    d = DATA[name]["engine_failure"]
    for mission in ("m1", "m2"):
        m = d[mission]
        share = 1.0 - m["rotor_gives_kj"] / d["energy_kj"]
        assert m["nr_min"] == pytest.approx(math.sqrt(share))
        assert m["nr_min_certificate"] <= m["nr_min"]
        ratings = {m["brief_kw"][k] + m["hover_kw"][k] for k in m["hover_kw"]}
        assert max(ratings) - min(ratings) < 1e-6  # one rating for every phase
        # a positive margin at arrival and an arrival below the mass limit are the same statement
        assert (m["brief_kw"]["arrival"] > 0) == (m["mass_kg"]["arrival"] < d["brief_mass_kg"])


@designs
def test_deck_limit_and_speed_window(name: str) -> None:
    rotor = DATA[name]["rotor"]
    assert rotor["deck_limit_diameter_m"] > 2.0 * RADIUS_M[name]
    # the disc and the boom grow together, so the length grows with the diameter
    spare = rotor["deck_limit_diameter_m"] - 2.0 * RADIUS_M[name]
    assert rotor["deck_margin_m"] == pytest.approx(spare, rel=0.01)  # offset tail rotor
    speeds = [row["kt"] for row in rotor["level"]]
    assert speeds == sorted(speeds)
    assert rotor["level"][-1]["parasite_kw"] > rotor["level"][0]["parasite_kw"]


def test_mast_stress_by_hand() -> None:
    d, inner = const.MAST_OUTER_DIAMETER_M, const.MAST_OUTER_DIAMETER_M - 2 * const.MAST_WALL_M
    polar = math.pi / 32.0 * (d**4 - inner**4)
    bend, shear, mises = DATA["main"]["missions"]["mast_mpa"]
    # 3,974 N m per degree of flapping up to the stop, 115.3 kN m from both engines (review)
    assert bend == pytest.approx(3974.0 * const.FLAPPING_STOP_DEG * d / polar / 1e6, rel=1e-3)
    assert shear == pytest.approx(115.3e3 * d / 2.0 / polar / 1e6, rel=1e-3)
    assert mises == pytest.approx(math.hypot(bend, math.sqrt(3.0) * shear))


def test_values_are_finite() -> None:
    def numbers(value: Any) -> list[float]:
        if isinstance(value, dict):
            return [n for v in value.values() for n in numbers(v)]
        if isinstance(value, list):
            return [n for v in value for n in numbers(v)]
        return [] if value is None else [float(value)]

    assert all(math.isfinite(n) for n in numbers(DATA))


@designs
def test_speed_table_holds_the_definitions(name: str) -> None:
    rows = DATA[name]["speeds"]
    assert len(rows) == 12
    for row in rows:
        assert row["v_be_kt"] < row["v_br_kt"] < row["v_lrc_kt"]
        best = row["v_br_kt"] / row["flow_br_kg_h"]
        long_range = row["v_lrc_kt"] / row["flow_lrc_kg_h"]
        # 99 % of the best specific range [BellVFS2026RFP, section 3]; grid interpolation error
        assert long_range / best == pytest.approx(const.VLRC_SPECIFIC_RANGE_RATIO, rel=2e-4)
        assert row["flow_be_kg_h"] < row["flow_br_kg_h"]
