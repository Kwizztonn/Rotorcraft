"""End-to-end review data set (slow: about one minute)."""

import pytest

from rotorcraft.common.constants import KNOT_M_S
from rotorcraft.core.review import run_review

pytestmark = pytest.mark.slow


def test_review_rev3_numbers():
    d = run_review()
    # Team-budget Rev3 closure: 10 371.30 kg as presented, +48.07 kg with the Rev3.2 model fixes
    # (AFDD mean chord, H-force work; ADR 0007), -1.75 kg with the lecture lapse (ADR 0008);
    # 10 417.62 -> 10 349.04 kg with the Prouty drag build-up (ADR 0020);
    # 10 349.26 kg with 5 % hover download and the drawn mass heights (ADR 0034).
    # 1e-6 kg: Brent xtol 1e-7 kg.
    assert d["rev3"]["waterfall"][3]["mgw_kg"] == pytest.approx(10349.264541299306, abs=1e-6)
    assert d["team_scenario"]["m2"]["pax"] == 10
    # V_LRC 157 -> 165 kt with the drag build-up shortens the sortie cycle: 10 -> 9 aircraft.
    assert d["fleet"]["calm"]["aircraft"] == 9
    assert d["fleet"]["cross35"]["aircraft"] == 9
    # Base M2 margin minus the 8 kg kit: Rev3.4 18.13 kg, sponson fuel and fairing 17.47 kg
    # (ADR 0019), Prouty drag build-up 56.13 kg (ADR 0020), 5 % hover download 56.10 kg
    # (ADR 0034); 0.01 kg rounding.
    assert d["fuel_study"]["kit_plus_8kg"]["margin_kg"] == pytest.approx(56.10, abs=0.01)
    assert d["rev3"]["waterfall"][-1]["mgw_kg"] == pytest.approx(d["mgw_kg"], abs=1e-6)
    flap = d["flapping"]
    assert flap["aft_deg"] < 10.0  # inside the proposed flapping stops
    # Swashplate cyclic in 35 kt wind; the forward CG case is hand-checked with the vector sum of
    # cyclic and flapping (8.07 deg at 135 deg wind); 0.05 deg covers the bound against the sum.
    assert flap["hover_cyclic_max_deg"] == pytest.approx(8.1, abs=0.05)
    assert flap["hover_cyclic_max_deg"] > flap["aft_deg"]
    assert flap["hover_collective_max_deg"] == pytest.approx(9.34, abs=0.01)  # calm hover, MGW
    # Blade number at V_LRC: five 0.49 m blades stall, six are inside; 0.005 is the rounding.
    lrc = {(r["blades"], r["chord_m"]): r["stall_lrc"] for r in d["trades"]["count"]}
    assert lrc[5, 0.49] == pytest.approx(1.223, abs=0.005)
    assert lrc[6, 0.49] == pytest.approx(0.902, abs=0.005)
    # Hub moment and tail-rotor height cut the force-only hover roll [Bramwell2001, Eqs. 4.16-4.17];
    # Seddon Ch. 8 quotes 2-3 deg for typical helicopters.
    roll = d["flapping"]["hover_roll_min_deg"], d["flapping"]["hover_roll_max_deg"]
    assert abs(d["hover"]["roll_deg"]) > max(abs(r) for r in roll) > min(abs(r) for r in roll) > 2.0
    assert d["hover"]["ops"]["tail_drive_design_torque_nm"] == pytest.approx(
        2.0 * d["hover"]["ops"]["tail_hover_torque_nm"],
        rel=1e-12,  # Prouty p. 116 factor, exact
    )
    assert d["clearance"]["design"]["gap_stop_m"] > 0.2  # blade on the stop clears the roof
    rev3_yaw = d["rev3"]["yaw_candidates"]["cases"]["Rev3 rotor, Ø3.38"]
    assert min(min(row) for row in rev3_yaw) > 0.0  # positive yaw margin at every wind
    assert d["mass"]["drive"]["x_hub_10_20"]["total_kg"] == pytest.approx(996.03, abs=0.01)
    assert d["speeds"]["vlrc_m_s"] > d["speeds"]["vbr_m_s"]
    # The reserve leg is flown at the 145 kt cap, below its theoretical optimum of 147.5 kt.
    flown, best = d["speeds"]["reserve_flown_m_s"], d["speeds"]["reserve_vbr_m_s"]
    assert (flown / KNOT_M_S, best / KNOT_M_S) == pytest.approx((145.0, 147.5), rel=1e-12)
