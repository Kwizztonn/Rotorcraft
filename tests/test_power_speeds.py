"""Chart of power required and available: stall speed, marked speeds and report text."""

from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import pytest

from rotorcraft.app import charts_perf
from rotorcraft.app.charts_perf import fig_power_speeds, stall_speed_kt
from rotorcraft.common.constants import KNOT_M_S
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ("design_b/03-aerodynamics.tex", "design_b_performance/04-point.tex")


def _blade(speeds_kt: list[float], *panels: list[float]) -> dict[str, Any]:
    speeds = [v * KNOT_M_S for v in speeds_kt]
    return {"retreating_blade": {"speeds_m_s": speeds, "panels": list(panels)}}


def test_stall_speed_by_hand() -> None:
    # the second panel is the first to reach 1: halfway between 0.9 and 1.1
    d = _blade([100.0, 120.0, 140.0], [0.5, 0.6, 0.7], [0.8, 0.9, 1.1])
    assert stall_speed_kt(d) == pytest.approx(130.0, rel=1e-12)  # rounding only


def test_stall_speed_at_a_grid_point_and_at_the_first_of_two_crossings() -> None:
    assert stall_speed_kt(_blade([100.0, 120.0], [0.9, 1.0])) == pytest.approx(120.0, rel=1e-12)
    d = _blade([100.0, 120.0, 140.0, 160.0], [0.9, 1.1, 0.9, 1.1])
    assert stall_speed_kt(d) == pytest.approx(110.0, rel=1e-12)  # rounding only


@pytest.mark.parametrize("panel", [[0.5, 0.9], [1.0, 1.2]])
def test_stall_speed_outside_the_grid_is_an_error(panel: list[float]) -> None:
    with pytest.raises(ModelInputError, match="no stall between 100 and 120 kt"):
        stall_speed_kt(_blade([100.0, 120.0], panel))


def test_chart_marks_lie_on_the_curve(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    drawn: list[go.Figure] = []

    def keep(fig: go.Figure, path: Path, w_in: float, h_in: float) -> Path:
        drawn.append(fig)
        return path

    monkeypatch.setattr(charts_perf, "save", keep)
    speeds = {"vbe_m_s": 80 * KNOT_M_S, "vbr_m_s": 130 * KNOT_M_S, "vlrc_m_s": 150 * KNOT_M_S}
    cruise = {
        "speeds_kt": [20.0, 80.0, 180.0],
        "required_kw": [2000.0, 1000.0, 2000.0],
        "mcp_kw": 1900.0,
        "vmax_kt": 170.0,
    }
    d = _blade([100.0, 180.0], [0.8, 1.2]) | {"speeds": speeds, "point": {"cruise": cruise}}
    fig_power_speeds(d, tmp_path / "x.png")
    marks = [(t.x[0], t.y[0]) for t in drawn[0].data if t.mode == "markers"]
    expected = [(80.0, 1000.0), (130.0, 1500.0), (150.0, 1700.0), (170.0, 1900.0)]
    assert [pytest.approx(m, rel=1e-12) for m in expected] == marks  # rounding only
    texts = " ".join(a.text for a in drawn[0].layout.annotations if a.text)
    for label in ("1,900 kW", "endurance 80 kt", "range 130 kt", "cruise 150 kt", "from 140 kt"):
        assert label in texts


@pytest.mark.parametrize("name", REPORTS)
def test_report_states_the_power_in_reserve(name: str) -> None:
    review = read_json(ROOT / "assets" / "design_b.json")["review"]
    text = (ROOT / "docs" / "reports" / name).read_text(encoding="utf-8")
    need = review["advance_ratio"]["days"]["Cruise 1830 m, ISA+15"]["lrc"]["installed_kw"]
    left = review["point"]["cruise"]["mcp_kw"] - need
    assert f"about {round(left, -1):.0f}~kW" in text
    assert "{b_power_speeds}" in text
