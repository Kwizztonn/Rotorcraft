"""End-to-end review data set (slow: about one minute)."""

import pytest

from rotorcraft.core.review import run_review

pytestmark = pytest.mark.slow


def test_review_numbers_match_30_nov_summary():
    d = run_review()
    assert d["drive_scenario"]["mgw_kg"] == pytest.approx(10824.14, abs=0.01)  # 30 Nov summary
    assert d["drive_scenario"]["m2"]["pax"] == 9
    assert d["fleet"]["calm"]["aircraft"] == 10
    assert d["fleet"]["cross35"]["aircraft"] == 12
    assert d["fuel_study"]["kit_plus_8kg"]["margin_kg"] == pytest.approx(-6.22, abs=0.01)
    assert d["mass"]["drive"]["x_hub_10_20"]["total_kg"] == pytest.approx(1020.12, abs=0.01)
    assert d["speeds"]["vlrc_m_s"] > d["speeds"]["vbr_m_s"]
