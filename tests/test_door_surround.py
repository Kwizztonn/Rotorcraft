"""Aft-door surround: loads by hand, equilibrium, section formulas and positive margins."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    BAGGAGE_X_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    DOOR_EDGE_FRAME_X_M,
    DOOR_HEADER_Y_M,
    DOOR_MEMBERS_MM,
    F4_ROOF_BEAM_Z_M,
    FRAME_YIELD_PA,
    FUSELAGE_STATIONS_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SECTION_CORNER_RATIO,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.door_surround import IBeam, door_surround, f4_mount_load_n

_MASS_KG = 9613.66
_HUB_NM = 41507.0  # 4150.7 N m/deg at the 10 deg flapping stop
_BEAM = IBeam(0.18, 0.06, 0.014, 0.005)


def test_f4_mount_load_by_hand() -> None:
    # 3.5 x 9613.66 x 9.80665 = 329,970 N; forward part 329,970 sin(14.5 deg) = 82,618 N at
    # 4.55 - 3.20 = 1.35 m; (329,970 x 0.50 + 82,618 x 1.35 + 41,507) / 0.95 x 1.5 = 502.2 kN
    assert f4_mount_load_n(_MASS_KG, _HUB_NM) == pytest.approx(502_150.0, rel=1e-4)  # hand rounding


@pytest.mark.parametrize("args", [(0.0, 1.0), (-1.0, 1.0), (1000.0, -1.0), (math.nan, 1.0)])
def test_f4_mount_load_rejects_bad_input(args: tuple[float, float]) -> None:
    with pytest.raises(ModelInputError):
        f4_mount_load_n(*args)


def test_section_stress_by_hand() -> None:
    margins = _BEAM.margins(40_000.0, 50_000.0, 100_000.0)
    # cap 60 x 14 = 840 mm^2, h = 166 mm: (40,000 / 0.166 + 25,000) / 840e-6 = 316.6 MPa
    assert FRAME_YIELD_PA / (margins["cap"] + 1.0) == pytest.approx(316.6e6, rel=1e-3)
    # web 100 kN / (5 x 166 mm^2) = 120.5 MPa
    tau = FRAME_YIELD_PA / math.sqrt(3.0) / (margins["web"] + 1.0)
    assert tau == pytest.approx(120.5e6, rel=1e-3)  # hand rounding
    # tau_cr = 5.34 pi^2 71e9 / (12 x 0.8911) (5 / 152)^2 = 378.7 MPa
    assert (margins["web_buckling"] + 1.0) * tau == pytest.approx(378.7e6, rel=2e-3)


@given(st.floats(1.1, 5.0))
def test_margins_fall_in_proportion_to_the_load(k: float) -> None:
    one, more = _BEAM.margins(1e4, 1e4, 1e4), _BEAM.margins(k * 1e4, k * 1e4, k * 1e4)
    for name, value in one.items():
        assert (value + 1.0) / (more[name] + 1.0) == pytest.approx(k, rel=1e-9)  # linear statics


@pytest.mark.parametrize("load", [(0.0, 0.0, 1.0), (1.0, -1.0, 1.0), (1.0, 0.0, 0.0)])
def test_margins_reject_bad_loads(load: tuple[float, float, float]) -> None:
    with pytest.raises(ModelInputError):
        _BEAM.margins(*load)


@pytest.mark.parametrize("size", [(0.02, 0.06, 0.014, 0.005), (0.18, 0.0, 0.014, 0.005)])
def test_impossible_section_is_rejected(size: tuple[float, float, float, float]) -> None:
    with pytest.raises(ModelInputError):
        IBeam(*size)


def test_door_surround_carries_the_load() -> None:
    d = door_surround(_MASS_KG, _HUB_NM)
    # vertical and moment balance of the header about F4A (round-off only)
    assert d["forward_reaction_n"] + d["aft_reaction_n"] == pytest.approx(d["f4_load_n"] / 2)
    assert d["aft_reaction_n"] * 0.95 == pytest.approx(d["f4_load_n"] / 2 * 0.55)
    for name, member in d["members"].items():
        assert min(member["margins"].values()) > 0.0, name
    # gross mass inside the 125 kg left of the maturity allowance after the 40 kg float item
    assert 60.0 < d["mass_kg"] < 125.0


def test_edge_legs_bend_about_their_strong_axis() -> None:
    # the panel moment bends the legs in the x-z plane: with the depth along x the caps carry it
    leg = door_surround(_MASS_KG, _HUB_NM)["members"]["edge_leg"]
    depth, width, cap, _ = (v / 1000.0 for v in leg["size_mm"])
    turned = 2.0 * cap * width**2 / 6.0  # section modulus of the two caps about the other axis
    weak = leg["moment_nm"] / turned + leg["axial_n"] / (2.0 * cap * width)
    assert depth > width
    assert leg["margins"]["cap"] > 0.0 > FRAME_YIELD_PA / weak - 1.0


def _skin_z(y: float) -> float:
    """Height of the rounded cabin roof skin at half-breadth y, m."""
    _, a, belly, top = next(row for row in FUSELAGE_STATIONS_M if row[0] == 7.70)
    r = SECTION_CORNER_RATIO * min(a, (top - belly) / 2)
    return top - r + math.sqrt(r**2 - max(y - (a - r), 0.0) ** 2)


def test_members_fit_around_the_opening_and_the_seats() -> None:
    x0, x1, clear = CABIN_DOOR_M
    leg = DOOR_MEMBERS_MM["edge_leg"]
    half_width = leg[0] / 2000.0  # depth along x
    assert max(SEAT_ROW_X_M) + SEAT_DEPTH_M / 2 <= DOOR_EDGE_FRAME_X_M - half_width
    assert DOOR_EDGE_FRAME_X_M + half_width <= x0 < x1 < 7.70 - half_width < BAGGAGE_X_M
    assert F4_ROOF_BEAM_Z_M[0] - CABIN_FLOOR_Z_M >= clear
    assert (F4_ROOF_BEAM_Z_M[1] - F4_ROOF_BEAM_Z_M[0]) * 1000 == pytest.approx(
        DOOR_MEMBERS_MM["f4_roof"][0]
    )
    # header and F4 roof beam stay inside the rounded roof skin at their outer top corners
    assert F4_ROOF_BEAM_Z_M[1] < _skin_z(DOOR_HEADER_Y_M)
    head = CABIN_FLOOR_Z_M + clear + 0.01 + DOOR_MEMBERS_MM["header"][0] / 1000.0
    outer = DOOR_HEADER_Y_M + DOOR_MEMBERS_MM["header"][1] / 2000.0
    assert head < _skin_z(outer)
