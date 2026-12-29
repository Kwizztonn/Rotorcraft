"""Layout: sponson fuel cells, floats, gear bays, tail shaft, aft-body upsweep (ADR 0019, 0022)."""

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
    FLOAT_BOTTLE_PRESSURE_PA,
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FLOAT_PRESSURE_PA,
    FUEL_CELL_CORNER_RADIUS_M,
    FUEL_LATERAL_ARM_M,
    FUEL_TANK_BOX_M,
    FUEL_X_M,
    FUSELAGE_STATIONS_M,
    MAIN_GEAR_STRUT_RADIUS_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MR_HUB_STATION_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SPONSON_BOX_M,
    TAIL_ARM_M,
    TAIL_SHAFT_MIN_GAP_M,
    TANK_DESIGN_CAPACITY_L,
    UPSWEEP_ATTACHED_LIMIT_DEG,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.ditching import bottle_gas_m3, size_floats, stowed_float_pack_m3
from rotorcraft.core.layout import belly_upsweep_deg
from rotorcraft.core.mass import cg_envelope, empty_groups
from rotorcraft.core.packaging import (
    FitRow,
    bottle_wheel_gap_m,
    fit_table,
    float_bay_x_m,
    fuel_burn_cg_shift_m,
    fuel_cell_usable_l,
    main_wheel_stowed_box_m,
    nose_wheel_stowed_box_m,
    tail_shaft_gap_m,
    tail_shaft_path_m,
)

FLOAT_PACK_M3 = 0.1507  # one sponson, close to the sized aircraft's pack
BOTTLE_GAS_M3 = 0.0354  # bottle volume that inflates it at -10 degC
# Trimmed fuselage attitude at 145 kt from output/review.json (flapping.cruise145_pitch_deg, Rev3.8)
CRUISE_145_PITCH_DEG = -6.44


def test_fuel_cell_usable_volume_by_hand() -> None:
    # full section 0.69 x 0.84 - (4 - pi) 0.10^2 = 0.5710159 m^2 over 5.60-7.82 m; front face at
    # x 5.45: w = 0.75 (0.70 + 0.30/4) - 0.06 = 0.52125, h = 0.90 (0.75 + 0.25/4) - 0.06 = 0.67125 m
    corner = (4.0 - math.pi) * 0.10**2
    x = np.linspace(5.45, 5.60, 2001)
    w, h = np.interp(x, [5.45, 5.60], [0.52125, 0.69]), np.interp(x, [5.45, 5.60], [0.67125, 0.84])
    volume = 2.22 * (0.69 * 0.84 - corner) + np.trapezoid(w * h - corner, x)
    # rel 1e-8: trapezoid error of the 2001-point reference
    assert fuel_cell_usable_l() == pytest.approx(2 * volume * 900.0, rel=1e-8)
    assert fuel_cell_usable_l() < 2 * 2.37 * 0.69 * 0.84 * 900.0  # less than the plain box
    # the weight input keeps the 1 % larger Rev3 tank, so the tank mass is on the safe side
    assert 0.985 * TANK_DESIGN_CAPACITY_L < fuel_cell_usable_l() < TANK_DESIGN_CAPACITY_L


def test_a_long_sponson_nose_taper_leaves_too_little_fuel(monkeypatch: pytest.MonkeyPatch) -> None:
    # the first 3D model tapered over 0.45 m to 45 % x 55 %: about 2,300 L, below the 2,359 L need
    monkeypatch.setattr("rotorcraft.core.packaging.FUEL_CELL_NOSE_TAPER", (0.45, 0.45, 0.55))
    assert fuel_cell_usable_l() < 2359.0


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
    rows = fit_table(1922.15, FLOAT_PACK_M3, BOTTLE_GAS_M3)
    assert all(r.fits for r in rows), [r for r in rows if not r.fits]
    by_item = {r.item: r for r in rows}
    # 16 x 0.08 x 1.15 = 1.472 m^3 against 1.25 x 1.70 x 0.70 = 1.4875 m^3 (round-off tolerance)
    assert by_item["Baggage volume"].need == pytest.approx(1.472, rel=1e-12)
    bx0, bx1, hw, bz0, bz1 = BAGGAGE_BAY_M
    assert by_item["Baggage volume"].have == pytest.approx(1.4875, rel=1e-12)
    assert (bx1 - bx0) * 2 * hw * (bz1 - bz0) == pytest.approx(1.4875, rel=1e-12)
    assert by_item["Cabin aisle width"].have == pytest.approx(0.52, abs=1e-12)  # 0.96 - 0.44
    assert by_item["Fuel volume, sponson cells"].need == pytest.approx(1922.15 / 0.81482, rel=1e-12)


def _row(fuel: float, pack: float, item: str) -> FitRow:
    return next(r for r in fit_table(fuel, pack, BOTTLE_GAS_M3) if r.item.startswith(item))


def test_fit_row_boundary_and_failure() -> None:
    assert FitRow("x", 1.0, 1.0, "m").fits
    assert not FitRow("x", 1.0 + 1e-9, 1.0, "m").fits
    assert not _row(3000.0, FLOAT_PACK_M3, "Fuel volume").fits  # 3682 L > 2404 L
    assert _row(1922.15, 0.154, "Float pack").fits
    assert not _row(1922.15, 0.155, "Float pack").fits  # bay 154.2 L


@pytest.mark.parametrize("fuel", [0.0, -1.0, math.nan])
def test_fit_table_rejects_non_positive_or_nan_fuel(fuel: float) -> None:
    with pytest.raises(ModelInputError):
        fit_table(fuel, FLOAT_PACK_M3, BOTTLE_GAS_M3)
    with pytest.raises(ModelInputError):
        fit_table(1976.5, fuel, BOTTLE_GAS_M3)
    with pytest.raises(ModelInputError):
        fit_table(1976.5, FLOAT_PACK_M3, fuel)


@given(st.floats(min_value=1.0, max_value=5000.0))
def test_fuel_need_grows_linearly_and_fits_up_to_the_cells(fuel: float) -> None:
    row = _row(fuel, FLOAT_PACK_M3, "Fuel volume")
    assert row.need == pytest.approx(fuel / 0.81482, rel=1e-12)  # density, round-off only
    assert row.fits == (row.need <= fuel_cell_usable_l())


def test_belly_upsweep_keeps_cruise_flow_attached() -> None:
    phi = belly_upsweep_deg()
    # steepest: 11.70 -> 15.90 m, rise 0.91 m; blending the knuckles keeps the straight part.
    chord = math.degrees(math.atan2(0.91, 4.2))
    assert belly_upsweep_deg(FUSELAGE_STATIONS_M) == pytest.approx(chord, abs=1e-9)  # round-off
    assert phi == pytest.approx(chord, abs=1e-3)  # 5 mm integration grid of the smooth line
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
    assert f.total_m3 * 1000.0 == pytest.approx(1.25 * mass, rel=1e-12)  # round-off only
    assert f.nose_m3 + f.sponson_m3 == pytest.approx(f.total_m3, rel=1e-12)
    centre = (f.nose_m3 * 1.75 + f.sponson_m3 * 7.35) / f.total_m3
    assert centre == pytest.approx(x_cg, rel=1e-9)  # moment balance, round-off


def test_fuel_imbalance_is_capped_by_cross_feed() -> None:
    groups = empty_groups(415.0, 100.0, 25.0, 0.0, 0.0)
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


def test_nose_wheel_swings_aft_under_the_floor_but_would_not_fit_forward() -> None:
    x0, x1, z0, z1 = nose_wheel_stowed_box_m()
    # wheel at 8.15 - 6.20 = 1.95 m, strut 0.95 - 0.30 = 0.65 m; abs 1e-12 is round-off only
    assert (x0, x1, z0, z1) == pytest.approx((2.30, 2.90, 0.65, 1.25), abs=1e-12)
    xs, belly = [s[0] for s in FUSELAGE_STATIONS_M], [s[2] for s in FUSELAGE_STATIONS_M]
    assert np.interp([x0, x1], xs, belly).max() < z0
    # the same swing forward puts the wheel at x 1.00-1.60, below the rising nose belly
    assert np.interp(2.0 * 1.95 - x1, xs, belly) > z0


def test_tail_shaft_runs_from_the_main_to_the_tail_gearbox_inside_the_boom() -> None:
    path = tail_shaft_path_m()
    assert path[0] == (7.30, 3.28)
    # tail hub (6.85 + 10.20, 3.10) minus the 0.20 m gearbox; round-off only
    assert path[-1] == pytest.approx((MR_HUB_STATION_M + TAIL_ARM_M - 0.20, 3.10), abs=1e-12)
    xs = [p[0] for p in path]
    assert xs == sorted(xs)
    # Smallest gap at the fin root, x 15.90 m: the straight roof lines (slopes -0.07/4.20 and
    # -0.15/1.40) are blended over +-0.40 m, so the smooth roof there is
    # 2.90 + 0.40 / 4 x (0.07/4.20 - 0.15/1.40) = 2.89095 m; minus tube centre 2.75 and radius 0.05.
    # abs 1e-6: the running mean of the skin is interpolated in a table
    assert tail_shaft_gap_m(path) == pytest.approx(0.0909524, abs=1e-6)
    assert tail_shaft_gap_m(path) >= TAIL_SHAFT_MIN_GAP_M


def test_shaft_drawn_before_adr_0022_was_too_close_to_the_boom_skin() -> None:
    # Rev3.8 model: one straight tube from 0.10 m under the cowling end to 0.08 m under the fin root
    old = [(7.30, 3.28), (9.30, 2.968), (15.90, 2.82), (16.85, 3.10)]
    # Smooth roof d behind the knuckle at x 11.70 m: 2.97 - d/60 + (0.40 - d)^2 / (1.6 x 60).
    # Its slope equals the tube slope -0.148/6.60 at d = 0.12364 m: roof 2.968735, tube 2.911409.
    # abs 1e-5: 13 mm sampling grid around a flat minimum
    assert tail_shaft_gap_m(old) == pytest.approx(0.0073256, abs=1e-5)
    assert tail_shaft_gap_m(old) < TAIL_SHAFT_MIN_GAP_M
    raised = [(x, z + 0.05) for x, z in old]
    assert tail_shaft_gap_m(raised) < 0.0  # tube through the skin


def test_stowed_float_pack_and_gas_by_hand_and_invalid_input() -> None:
    # CH-46 system: 136 ft^3 (3.8511 m^3) in a 3 x 23 x 100 in pod envelope (0.113071 m^3)
    assert stowed_float_pack_m3(3.8511) == pytest.approx(0.113071, rel=1e-4)  # 5-digit inputs
    # nitrogen, bottle full at 207 bar and 21 degC (rho 224.1 kg/m^3 with Z 1.058), float at
    # 1.2 bar and -10 degC (1.536 kg/m^3), the same density left in the bottle:
    # 1.536 / (224.1 - 1.536) = 0.006903
    assert bottle_gas_m3(1.0) == pytest.approx(0.006903, rel=1e-3)  # 4-digit densities
    for volume in (0.0, -1.0, math.nan):
        with pytest.raises(ModelInputError):
            stowed_float_pack_m3(volume)
        with pytest.raises(ModelInputError):
            bottle_gas_m3(volume)


def test_bottle_law_needs_more_gas_than_boyle_and_stays_near_the_s76_bottles() -> None:
    boyle = FLOAT_PRESSURE_PA / FLOAT_BOTTLE_PRESSURE_PA
    assert bottle_gas_m3(1.0) > boyle
    # S-76: 49.5 ft^3 of float per 490 in^3 bottle, 175:1 [FAA1996Ditching]; the cold day of the
    # model asks for up to a quarter more bottle volume than that measured ratio
    s76 = 490.0 / (49.5 * 1728.0)
    assert 1.0 < bottle_gas_m3(1.0) / s76 < 1.25


def test_sized_sponson_float_and_its_bottle_fit() -> None:
    one = size_floats(9613.66, 6.53).sponson_m3 / 2.0
    rows = fit_table(1922.15, stowed_float_pack_m3(one), bottle_gas_m3(one))
    pack = next(r for r in rows if r.item.startswith("Float pack"))
    gas = next(r for r in rows if r.item.startswith("Float gas"))
    assert pack.fits and gas.fits
    assert pack.need / pack.have > 0.95  # the bay is nearly full: no room for a larger float
    # the bay has the rounded section of the cell: 0.27 x 0.5710159 m^2 = 154.17 L, not 156.5 L
    assert pack.have == pytest.approx(154.17, abs=0.01)  # hand rounding


def test_bottle_lies_inside_the_sponson_above_the_strut_and_behind_the_pack() -> None:
    _, _, y0, y1, _, z1 = FUEL_TANK_BOX_M  # same wall gap as the cell
    r = FUEL_CELL_CORNER_RADIUS_M
    by0, by1 = FLOAT_BOTTLE_Y_M
    top = FLOAT_BOTTLE_Z_M[1]
    assert y0 < by0 < by1 < y1 and top < z1
    for corner in (y0 + r - by0, by1 - (y1 - r)):  # flat bottle ends in the rounded top corners
        assert math.hypot(corner, top - (z1 - r)) <= r
    assert FLOAT_BOTTLE_Z_M[0] > MAIN_GEAR_TRUNNION_Z_M + MAIN_GEAR_STRUT_RADIUS_M
    assert float_bay_x_m()[1] < FLOAT_BOTTLE_X_M[0]
    diameter = FLOAT_BOTTLE_X_M[1] - FLOAT_BOTTLE_X_M[0]
    assert top - FLOAT_BOTTLE_Z_M[0] == pytest.approx(diameter)  # round-off only


def test_bottle_clears_the_swinging_wheel() -> None:
    # nearest point: lower aft edge (8.43, 1.13) with the wheel stowed at (8.90, 1.05):
    # hypot(0.47, 0.08) - 0.30 = 0.1768 m
    assert bottle_wheel_gap_m() == pytest.approx(0.1768, abs=1e-4)  # hand rounding


def test_bottle_moved_aft_would_be_hit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("rotorcraft.core.packaging.FLOAT_BOTTLE_X_M", (8.45, 8.78))
    assert bottle_wheel_gap_m() < 0.0
    assert not _row(1922.15, FLOAT_PACK_M3, "Gas bottle to").fits


def test_stowed_wheel_is_checked_against_the_tapered_sponson_tail() -> None:
    """The tail tapers from x 8.10 to 10.00 m, so the skin at the wheel is inside the box."""
    rows = {r.item: r for r in fit_table(1922.0, 0.1506, 0.0354)}
    # hand calculation: scale 1 - ((8.90 - 8.10) / 1.90)^2 on the half height 0.45 m about z 1.07 m
    half = 0.45 * (1.0 - (0.80 / 1.90) ** 2)
    top = rows["Stowed wheel top under the sponson top"]
    floor = rows["Stowed wheel bottom over the sponson floor"]
    assert top.have == pytest.approx(1.07 + half, abs=1e-6)  # both sides are closed formulas
    assert floor.need == pytest.approx(1.07 - half, abs=1e-6)
    assert top.fits and floor.fits
