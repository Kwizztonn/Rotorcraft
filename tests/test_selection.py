"""Engine screen: one rating basis with the installed power plant (Design Brief DDN 6)."""

import pytest

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.selection import (
    ALTERNATIVE_ENGINES,
    ENGINES,
    K_LOSS,
    certificate_oei30_kw,
    screen_engine,
)
from rotorcraft.core.sizing import Design


def test_selected_engine_screen_matches_the_installed_ratings() -> None:
    entry = next(e for e in ENGINES if e.name == "CT7-8A6")
    screen = screen_engine(entry, Design().aircraft, 9600.0, 9200.0, 8900.0, 15.0)
    ratings = Powerplant().ratings(0.0)
    # same losses and rating rule in both paths: round-off only
    assert screen.mcp_aeo_kw == pytest.approx(ratings.mcp_aeo_kw, rel=1e-9)
    assert screen.oei30_rfp_kw == pytest.approx(ratings.oei30_kw, rel=1e-9)
    # the certificate case differs from the brief case only by the 30 s power available
    gap = screen.oei30_rfp_kw - entry.oei30_tcds_kw * K_LOSS
    assert screen.heavy_rfp_margin_kw - screen.heavy_tcds_margin_kw == pytest.approx(gap, rel=1e-9)


def test_certificate_rating_of_the_selected_engine() -> None:
    # catalogue rating 2,122 kW with the K_LOSS factor; 0.1 kW is the rounding of the report value
    assert certificate_oei30_kw("CT7-8A6") == pytest.approx(1883.98, abs=0.1)
    with pytest.raises(ModelInputError, match="no engine 'X'"):
        certificate_oei30_kw("X")


def test_alternative_engines_are_found_but_stay_out_of_the_frozen_screen() -> None:
    for entry in ALTERNATIVE_ENGINES:
        # one engine, same losses as every other rating: round-off only
        assert certificate_oei30_kw(entry.name) == pytest.approx(
            entry.oei30_tcds_kw * K_LOSS, rel=1e-12
        )
    names = [e.name for e in (*ENGINES, *ALTERNATIVE_ENGINES)]
    assert len(set(names)) == len(names)
    assert {e.name for e in ALTERNATIVE_ENGINES}.isdisjoint(e.name for e in ENGINES)
