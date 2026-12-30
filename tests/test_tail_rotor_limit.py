"""Tail rotor stall limit and fin loss against the charts of the Tail Rotor Design Guide.

Source: W. Wiesner and G. Kohler, "Tail Rotor Design Guide", USAAMRDL TR 73-99, Boeing Vertol,
1974, AD-775 391 [WiesnerKohler1974]. The points below were read from the scanned charts, so
they carry a reading error of about 0.003 in C_T/sigma and 0.02 in the thrust left by the fin.
"""

import math
from pathlib import Path as FilePath

import numpy as np
import pytest
from matplotlib.path import Path

import rotorcraft.common.constants as const
from rotorcraft.io.results import read_json

DATA = read_json(FilePath(__file__).resolve().parents[1] / "assets" / "report_extras.json")
# Fig. 14-3 (solidity 0.20, 20 kt): section C_l,max and C_T/sigma at stall of an isolated rotor
CHART_CL_MAX = (0.9, 1.2, 1.5)
CHART_CT_SIGMA = (0.1225, 0.157, 0.19)
READING_ERROR = 0.003
# Fig. 8-1 with a pusher or tractor at 0.27 radii from a fin that covers 30 to 36 % of the disc:
# share of the thrust that is left
LEFT_CALM = (0.78, 0.82)
LEFT_WORST_WIND = (0.66, 0.70)
THRUST_MARGIN = 1.10  # guide, ch. 14: thrust reserve of 10 % before stall
SC1095_CL_MAX_M046 = 1.14  # [Bousman2003], section of the main rotor tip at Mach 0.46
RADIUS_M = 0.5 * const.TAIL_DIAMETER_M

designs = pytest.mark.parametrize("name", ["main", "b"])


def _covered(*outlines: tuple[tuple[float, float], ...]) -> float:
    """Share of the tail rotor disc that the outlines cover, seen from the side."""
    hub = np.array([const.MR_HUB_STATION_M + const.TAIL_ARM_M, const.TAIL_HUB_HEIGHT_M])
    line = np.linspace(-RADIUS_M, RADIUS_M, 800)
    points = np.stack(np.meshgrid(line, line), axis=-1).reshape(-1, 2)
    disc = points[np.hypot(*points.T) <= RADIUS_M] + hub
    return float(np.any([Path(o).contains_points(disc) for o in outlines], axis=0).mean())


def _isolated_ct_sigma(name: str, left: float) -> float:
    """C_T/sigma of the rotor alone for the largest net thrust that yaw control asks for."""
    share = DATA[name]["tail"]["worst_n"] / DATA[name]["tail"]["usable_n"]
    return const.TAIL_WIND_EFFECTIVENESS * const.TAIL_CT_SIGMA_LIMIT * share / left


def _needed_cl_max(ct_sigma: float) -> float:
    return float(np.interp(ct_sigma, CHART_CT_SIGMA, CHART_CL_MAX))


def test_the_charts_fit_the_geometry_of_our_tail() -> None:
    solidity = const.TAIL_BLADES * const.TAIL_CHORD_M / (math.pi * RADIUS_M)
    assert solidity == pytest.approx(0.20, abs=0.005)  # chart is drawn for 0.20
    assert pytest.approx(0.27, abs=0.005) == const.TAIL_LATERAL_OFFSET_M / RADIUS_M
    fin = _covered(const.FIN_OUTLINE_M)
    both = _covered(const.FIN_OUTLINE_M, const.VENTRAL_FIN_OUTLINE_M)
    assert (fin, both) == pytest.approx((0.30, 0.36), abs=0.005)  # rounded as in the report


def test_our_stall_limit_is_the_chart_value_of_a_modest_section() -> None:
    assert abs(const.TAIL_CT_SIGMA_LIMIT - CHART_CT_SIGMA[0]) <= READING_ERROR


def test_our_fin_factor_lies_between_calm_air_and_the_worst_wind() -> None:
    assert max(LEFT_WORST_WIND) < const.TAIL_WIND_EFFECTIVENESS < min(LEFT_CALM)


@designs
def test_yaw_demand_in_the_worst_wind_stays_below_the_stall_of_a_real_section(name: str) -> None:
    # the fin factor is optimistic in the worst wind, so the product has to be checked
    worst = THRUST_MARGIN * _isolated_ct_sigma(name, min(LEFT_WORST_WIND))
    assert worst < CHART_CT_SIGMA[-1]
    assert _needed_cl_max(worst) < SC1095_CL_MAX_M046


@designs
def test_reports_print_the_required_section_lift(name: str) -> None:
    demand = [
        _isolated_ct_sigma(name, left) for left in (max(LEFT_WORST_WIND), min(LEFT_WORST_WIND))
    ]
    # numbers printed in Appendix H.7 (three digits; 0.004 covers the rounded chart values)
    printed = {"main": ((0.121, 0.127), 1.05), "b": ((0.114, 0.120), 1.0)}[name]
    assert demand == pytest.approx(printed[0], abs=0.002)
    assert _needed_cl_max(THRUST_MARGIN * demand[1]) == pytest.approx(printed[1], abs=0.04)


@pytest.mark.parametrize("factor", [0.5, 1.0, 1.4])
def test_needed_section_lift_grows_with_the_demand(factor: float) -> None:
    low, high = _needed_cl_max(0.10 * factor), _needed_cl_max(0.12 * factor)
    assert CHART_CL_MAX[0] <= low <= high <= CHART_CL_MAX[-1]
