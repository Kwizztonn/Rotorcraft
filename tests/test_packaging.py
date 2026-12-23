"""Round-18 layout: sponson fuel cells, aft-retracting gear, float reserve, aft-body upsweep."""

import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_HEIGHT_M,
    CABIN_X_M,
    FUEL_LATERAL_ARM_M,
    FUEL_TANK_BOX_M,
    FUEL_X_M,
    FUSELAGE_STATIONS_M,
    MAIN_GEAR_TRACK_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SPONSON_BOX_M,
    TANK_DESIGN_CAPACITY_L,
    UPSWEEP_ATTACHED_LIMIT_DEG,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.ditching import size_floats
from rotorcraft.core.layout import belly_upsweep_deg
from rotorcraft.core.mass import cg_envelope, empty_groups
from rotorcraft.core.packaging import (
    FitRow,
    fit_table,
    fuel_burn_cg_shift_m,
    fuel_cell_usable_l,
    main_wheel_stowed_box_m,
)

# Trimmed fuselage attitude at 145 kt from output/review.json (flapping.cruise145_pitch_deg, Rev3.8)
CRUISE_145_PITCH_DEG = -6.44


def test_fuel_cell_usable_volume_by_hand() -> None:
    # 2 x 2.40 x 0.69 x 0.84 m x 0.90 = 2.503872 m^3; rel 1e-12 is round-off only
    assert fuel_cell_usable_l() == pytest.approx(2503.872, rel=1e-12)
    assert fuel_cell_usable_l() >= TANK_DESIGN_CAPACITY_L


def test_fuel_cell_sits_inside_the_sponson_and_over_the_cg_band() -> None:
    x0, x1, y0, y1, z0, z1 = FUEL_TANK_BOX_M
    sx0, sx1, sy0, sy1, sz0, sz1 = SPONSON_BOX_M
    assert sx0 < x0 < x1 < sx1 and sy0 < y0 < y1 < sy1 and sz0 < z0 < z1 < sz1
    assert 6.515 <= FUEL_X_M <= 6.710  # Rev3.4 CG band: fuel burn barely moves the CG
    assert pytest.approx(1.775, abs=1e-12) == FUEL_LATERAL_ARM_M  # box centre, round-off


def test_main_wheel_swings_aft_into_the_sponson_behind_the_cell() -> None:
    x0, x1, z0, z1 = main_wheel_stowed_box_m()
    # strut 1.05 - 0.30 = 0.75 m: centre (8.90, 1.05); abs 1e-12 is round-off only
    assert (x0, x1, z0, z1) == pytest.approx((8.60, 9.20, 0.75, 1.35), abs=1e-12)
    assert FUEL_TANK_BOX_M[1] < x0 and x1 < SPONSON_BOX_M[1]
    assert SPONSON_BOX_M[4] < z0 and z1 < SPONSON_BOX_M[5]
    assert SPONSON_BOX_M[2] < MAIN_GEAR_TRACK_M / 2 < SPONSON_BOX_M[3]  # wheel inside in y


def test_cabin_door_opens_behind_the_last_seat_row() -> None:
    # door 6.80-7.55 m: no seat stands in the opening (last row ends at 6.47 + 0.46 / 2 = 6.70 m)
    x0, x1, height = CABIN_DOOR_M
    assert max(SEAT_ROW_X_M) + SEAT_DEPTH_M / 2 < x0 < x1 < CABIN_X_M[1]
    assert height < CABIN_HEIGHT_M


def test_every_item_fits_with_the_sized_tank() -> None:
    rows = fit_table(1976.5)
    assert all(r.fits for r in rows), [r for r in rows if not r.fits]
    by_item = {r.item: r for r in rows}
    # 16 x 0.08 x 1.15 = 1.472 m^3 against 1.25 x 1.70 x 0.70 = 1.4875 m^3 (round-off tolerance)
    assert by_item["Baggage volume"].need == pytest.approx(1.472, rel=1e-12)
    bx0, bx1, hw, bz0, bz1 = BAGGAGE_BAY_M
    assert by_item["Baggage volume"].have == pytest.approx(1.4875, rel=1e-12)
    assert (bx1 - bx0) * 2 * hw * (bz1 - bz0) == pytest.approx(1.4875, rel=1e-12)
    assert by_item["Cabin aisle width"].have == pytest.approx(0.52, abs=1e-12)  # 0.96 - 0.44
    assert by_item["Usable fuel, sponson cells"].need == pytest.approx(1976.5 / 0.81482, rel=1e-12)


def test_fit_row_boundary_and_failure() -> None:
    assert FitRow("x", 1.0, 1.0, "m").fits
    assert not FitRow("x", 1.0 + 1e-9, 1.0, "m").fits
    assert not next(r for r in fit_table(3000.0) if r.unit == "L").fits  # 3682 L > 2504 L


@pytest.mark.parametrize("fuel", [0.0, -1.0, math.nan])
def test_fit_table_rejects_non_positive_or_nan_fuel(fuel: float) -> None:
    with pytest.raises(ModelInputError):
        fit_table(fuel)


@given(st.floats(min_value=1.0, max_value=5000.0))
def test_fuel_need_grows_linearly_and_fits_up_to_the_cells(fuel: float) -> None:
    row = next(r for r in fit_table(fuel) if r.unit == "L")
    assert row.need == pytest.approx(fuel / 0.81482, rel=1e-12)  # density, round-off only
    assert row.fits == (row.need <= fuel_cell_usable_l())


def test_belly_upsweep_keeps_cruise_flow_attached() -> None:
    phi = belly_upsweep_deg()
    # steepest: 11.70 -> 15.90 m, rise 0.91 m; abs 1e-9 is round-off only
    assert phi == pytest.approx(math.degrees(math.atan2(0.91, 4.2)), abs=1e-9)
    assert phi - CRUISE_145_PITCH_DEG < UPSWEEP_ATTACHED_LIMIT_DEG


def test_belly_upsweep_edge_cases() -> None:
    flat = [(0.0, 1.0, 0.5, 2.0), (1.0, 1.0, 0.5, 2.0)]
    assert belly_upsweep_deg(flat) == 0.0
    assert belly_upsweep_deg([(0.0, 1, 1.0, 2), (1.0, 1, 0.0, 2)]) == 0.0  # only a descent
    assert belly_upsweep_deg([(0.0, 1, 0.0, 2), (1.0, 1, 1.0, 2)]) == pytest.approx(45.0)
    with pytest.raises(ModelInputError):
        belly_upsweep_deg(flat[:1])


@given(st.floats(min_value=0.0, max_value=5.0), st.floats(min_value=0.1, max_value=5.0))
def test_belly_upsweep_is_the_slope_angle_of_one_ramp(rise: float, run: float) -> None:
    ramp = [(0.0, 1.0, 0.0, 3.0), (run, 1.0, rise, 3.0)]
    assert belly_upsweep_deg(ramp) == pytest.approx(math.degrees(math.atan2(rise, run)))


def test_baggage_bay_stays_inside_the_faired_tail_cone() -> None:
    x0, x1, hw, z0, _ = BAGGAGE_BAY_M
    xs = [s[0] for s in FUSELAGE_STATIONS_M]
    for x in (x0, x1):
        belly = float(np.interp(x, xs, [s[2] for s in FUSELAGE_STATIONS_M]))
        half = float(np.interp(x, xs, [s[1] for s in FUSELAGE_STATIONS_M]))
        assert belly < z0 and hw < half


@given(st.floats(min_value=1.0, max_value=20000.0), st.floats(min_value=1.80, max_value=7.30))
def test_floats_carry_mass_plus_reserve_with_buoyancy_under_cg(mass: float, x_cg: float) -> None:
    f = size_floats(mass, x_cg)
    assert f.total_m3 * 1025.0 == pytest.approx(1.25 * mass, rel=1e-12)  # round-off only
    assert f.nose_m3 + f.sponson_m3 == pytest.approx(f.total_m3, rel=1e-12)
    centre = (f.nose_m3 * 1.75 + f.sponson_m3 * 7.35) / f.total_m3
    assert centre == pytest.approx(x_cg, rel=1e-9)  # moment balance, round-off


def test_fuel_imbalance_is_capped_by_cross_feed() -> None:
    groups = empty_groups(415.0, 100.0, 25.0, 0.0)
    balanced = cg_envelope(groups, 16, [("TO", 9650.0)], 1976.5, balanced=True)[0]
    worst = cg_envelope(groups, 16, [("TO", 9650.0)], 1976.5)[0]
    # all 16 seats occupied: seat moments cancel, baggage arm 16 x 13.6 x 0.40 plus 100 kg x 1.775
    expected = (16 * 13.6 * 0.40 + 100.0 * 1.775) / 9650.0
    assert worst.y_max_m - balanced.y_max_m == pytest.approx(expected, rel=1e-9)  # round-off


def test_fuel_burn_cg_shift_by_hand_and_invariants() -> None:
    # 1000 kg at 6.0 m in a 10 000 kg aircraft at 6.6 m: empty CG (66 000 - 6000) / 9000 = 6.6667
    assert fuel_burn_cg_shift_m(10000.0, 6.6, 1000.0, 6.0) == pytest.approx(0.6 / 9.0, rel=1e-12)
    assert fuel_burn_cg_shift_m(10000.0, 6.6, 1000.0, 6.6) == 0.0  # fuel on the CG
    assert fuel_burn_cg_shift_m(10000.0, 6.6, 0.0, 9.0) == 0.0  # no fuel
    for fuel, mass in ((-1.0, 10000.0), (10000.0, 10000.0), (math.nan, 10000.0)):
        with pytest.raises(ModelInputError):
            fuel_burn_cg_shift_m(mass, 6.6, fuel, 6.0)


@given(
    st.floats(min_value=0.0, max_value=4000.0),
    st.floats(min_value=4.0, max_value=10.0),
    st.floats(min_value=4.0, max_value=10.0),
)
def test_fuel_burn_shift_keeps_the_moment(fuel: float, x_cg: float, x_fuel: float) -> None:
    mass = 9675.0
    dx = fuel_burn_cg_shift_m(mass, x_cg, fuel, x_fuel)
    # moment of the empty-fuel aircraft plus the fuel equals the full moment (statics)
    assert (mass - fuel) * (x_cg + dx) + fuel * x_fuel == pytest.approx(mass * x_cg, rel=1e-12)
