"""Hover model against the UH-60A flight tests [Bousman2001, Shinoda2002] (ADR 0035)."""

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.hover_validation import (
    CW_RANGE,
    MEASURED_FITS,
    download_fraction,
    hover_check,
    hover_validation,
    measured_engine_cp,
    uh60a_rotor,
)


def test_rotor_is_the_published_uh60a() -> None:
    rotor = uh60a_rotor()
    # 725 ft/s and the chord of 20.76 to 20.965 in are printed in [Shinoda2002, Table 1]
    assert rotor.tip_speed_m_s / 0.3048 == pytest.approx(725.0, abs=0.5)  # printed to 1 ft/s
    chord_in = rotor.c_eq_m / (1.0 - rotor.root_cut**3) / 0.0254
    assert 20.76 <= chord_in <= 20.965
    assert rotor.tip is not None
    assert rotor.tip.anhedral_deg == 0.0


def test_measured_fit_matches_the_printed_chart() -> None:
    # [Bousman2001, Fig. 1] shows C_P = 0.00066 at C_T = 0.0070; the misprinted 6e-6 gives 0.00061
    assert measured_engine_cp(0.0070, "without_fairings") == pytest.approx(6.6e-4, abs=1e-5)
    # Hand calculation of the second branch: 2.57292e-4 + 0.42384 x 7.1554e-4 + 515 x 5.12e-7
    assert measured_engine_cp(0.0080, "with_fairings") == pytest.approx(8.2425e-4, rel=1e-4)


def test_the_two_test_groups_differ_by_three_percent() -> None:
    # Conclusion 2 of [Bousman2001]: "approximately 3% increase in power"
    ratio = measured_engine_cp(0.0070, "with_fairings") / measured_engine_cp(
        0.0070, "without_fairings"
    )
    assert ratio == pytest.approx(1.03, abs=0.005)  # "approximately"


def test_fit_with_fairings_is_continuous_at_its_break() -> None:
    low = measured_engine_cp(0.0070, "with_fairings")
    high = measured_engine_cp(math.nextafter(0.0070, 1.0), "with_fairings")
    assert high == pytest.approx(low, rel=5e-3)  # two separate least-squares fits


@pytest.mark.parametrize("fit", MEASURED_FITS)
@given(cw=st.floats(CW_RANGE[0], CW_RANGE[1] - 1e-4))
def test_measured_power_grows_with_thrust(fit: str, cw: float) -> None:
    assert measured_engine_cp(cw + 1e-4, fit) > measured_engine_cp(cw, fit)


@pytest.mark.parametrize("cw", [0.0, -0.007, 0.0054, 0.0086, math.nan, math.inf])
def test_outside_the_tests_is_refused(cw: float) -> None:
    with pytest.raises(ModelInputError, match="C_W must be within"):
        measured_engine_cp(cw, "with_fairings")
    with pytest.raises(ModelInputError):
        hover_check(cw)


def test_unknown_fit_is_refused() -> None:
    with pytest.raises(ModelInputError, match="unknown fit"):
        measured_engine_cp(0.007, "other")


def test_download_goes_through_the_printed_points() -> None:
    assert download_fraction(0.05) == pytest.approx(0.045, rel=1e-12)  # rounding only
    assert download_fraction(0.10) == pytest.approx(0.030, rel=1e-12)


def test_figure_of_merit_by_hand() -> None:
    # C_W 0.007: k = 0.045 - 0.3 (0.007/0.0826 - 0.05) = 0.034576, C_T = 0.0072507,
    # C_P = 0.87 x 6.64365e-4 = 5.77998e-4, FM = C_T^1.5 / sqrt(2) / C_P = 0.7553
    row = hover_check(0.0070)
    assert row.ct_sigma == pytest.approx(0.08778, rel=1e-4)
    assert row.fm_without_fairings == pytest.approx(0.7553, abs=1e-4)  # four printed digits


def test_model_asks_for_more_power_than_was_measured() -> None:
    """The model stands on the safe side of both groups in the whole range (ADR 0035)."""
    rows = hover_validation()
    assert (rows[0]["cw"], rows[-1]["cw"]) == CW_RANGE
    for row in rows:
        assert 0.0 < row["excess_with_fairings"] < row["excess_without_fairings"] < 0.10
        assert 0.65 < row["fm_model"] < row["fm_with_fairings"] < 0.80


@settings(max_examples=8, deadline=None)  # each example solves the rotor
@given(cw=st.floats(CW_RANGE[0], CW_RANGE[1]))
def test_power_excess_and_figure_of_merit_agree(cw: float) -> None:
    row = hover_check(cw)
    # Same thrust, so the power ratio is the inverse ratio of the figures of merit
    for fm, excess in (
        (row.fm_without_fairings, row.excess_without_fairings),
        (row.fm_with_fairings, row.excess_with_fairings),
    ):
        assert (1.0 + excess) * row.fm_model == pytest.approx(fm, rel=1e-12)  # rounding only
