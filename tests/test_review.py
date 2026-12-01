"""End-to-end review data set (slow: about one minute)."""

import pytest

from rotorcraft.core.review import run_review

pytestmark = pytest.mark.slow


def test_review_rev3_numbers():
    d = run_review()
    # Rev3 regression (ADR 0003); Rev2 30 Nov summary: 10 824.14 kg, 9 pax, 12 aircraft.
    assert d["drive_scenario"]["mgw_kg"] == pytest.approx(10814.76, abs=0.01)
    assert d["drive_scenario"]["m2"]["pax"] == 10
    assert d["fleet"]["calm"]["aircraft"] == 10
    assert d["fleet"]["cross35"]["aircraft"] == 11
    assert d["fuel_study"]["kit_plus_8kg"]["margin_kg"] == pytest.approx(18.44, abs=0.01)
    assert d["rev3"]["waterfall"][-1]["mgw_kg"] == pytest.approx(d["mgw_kg"], abs=1e-6)
    assert d["flapping"]["aft_deg"] < 10.0  # inside the proposed flapping stops
    rev3_yaw = d["rev3"]["yaw_candidates"]["cases"]["Rev3 rotor, Ø3.38"]
    assert min(min(row) for row in rev3_yaw) > 0.0  # positive yaw margin at every wind
    assert d["mass"]["drive"]["x_hub_10_20"]["total_kg"] == pytest.approx(1020.12, abs=0.01)
    assert d["speeds"]["vlrc_m_s"] > d["speeds"]["vbr_m_s"]
