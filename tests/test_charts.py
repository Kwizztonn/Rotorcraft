"""Data charts: text size on paper, clean labels and the few numbers the charts derive.

The figure tests need ``output/review.json`` (``rotorcraft.app.cli review`` writes it).
"""

import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import pytest

from rotorcraft.app import charts, charts_mach, charts_perf, charts_rev3
from rotorcraft.app.figures import FIGURES
from rotorcraft.app.figures_packaging import cruise_pitch_deg
from rotorcraft.core import sizing
from rotorcraft.io.results import read_json

REVIEW = Path(__file__).resolve().parents[1] / "output" / "review.json"
needs_review = pytest.mark.skipif(not REVIEW.exists(), reason="output/review.json not built")

PT_PER_MM = 72 / 25.4
MIN_PRINT_PT = 7.5
FULL_WIDTH_MM = 160.0
SMALL_WIDTH_MM = 110.0
SMALL = {"disc_mach", "yaw_polar", "prouty_inertia"}  # square charts, printed 110 mm wide
OLD_REVISION = re.compile(r"\bRev\.? ?(?:[012]|3(?!\.9))")

PLOTLY = sorted(
    name
    for name, fn in FIGURES.items()
    if getattr(sys.modules[fn.__module__], "save", None) is charts.save
)


@pytest.fixture(scope="module")
def review() -> dict[str, Any]:
    data: dict[str, Any] = read_json(REVIEW)
    data["stabiliser_study"] = read_json(REVIEW.parents[1] / "assets" / "stabiliser_study.json")
    return data


def _strings(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list | tuple):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def _font_sizes(node: object) -> Iterator[float]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "template":  # Plotly defaults, overridden by charts.new
                continue
            if key.endswith("font") and isinstance(value, dict) and "size" in value:
                yield value["size"]
            yield from _font_sizes(value)
    elif isinstance(node, list | tuple):
        for value in node:
            yield from _font_sizes(value)


@needs_review
@pytest.mark.parametrize("name", PLOTLY)
def test_chart_prints_readable_and_clean(
    name: str, review: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    drawn: list[tuple[go.Figure, float, float]] = []

    def capture(fig: go.Figure, path: Path, w_in: float, h_in: float) -> Path:
        drawn.append((fig, w_in, h_in))
        return path

    monkeypatch.setattr(sys.modules[FIGURES[name].__module__], "save", capture)
    FIGURES[name](review, tmp_path / f"{name}.png")
    [(fig, w_in, h_in)] = drawn
    content = fig.to_dict()

    width_px = 100 * w_in  # charts.save draws 100 px per inch
    paper_mm = SMALL_WIDTH_MM if name in SMALL else FULL_WIDTH_MM
    assert min(_font_sizes(content)) / width_px * paper_mm * PT_PER_MM >= MIN_PRINT_PT
    assert 1.295 <= w_in / h_in <= 2.4  # 1.3:1 to 2.4:1, lower bound rounded to 2 decimals
    assert [text for text in _strings(content) if OLD_REVISION.search(text)] == []


def test_plotly_charts_are_found() -> None:
    assert set(PLOTLY) >= SMALL
    assert set(PLOTLY) >= {"rbs", "landing", "mu_sweep", "upsweep", "clearance"}


@pytest.mark.parametrize(
    ("label", "old"),
    [("Rev2", True), ("Rev 3.4", True), ("Rev3", True), ("Rev. 3.9", False), ("Rev3.9", False)],
)
def test_old_revision_pattern(label: str, old: bool) -> None:
    assert bool(OLD_REVISION.search(label)) is old


def test_hover_line_keeps_hover_apart_from_forward_flight() -> None:
    fig = go.Figure()
    charts.hover_line(fig, [0, 10, 20], [5.0, 3.0, 2.0], "power", charts.BLUE)
    curve, marker = fig.data
    assert (list(curve.x), list(curve.y)) == ([10, 20], [3.0, 2.0])
    assert (list(marker.x), list(marker.y), marker.mode) == ([0], [5.0], "markers")


def test_mass_search_limit_is_the_one_of_the_sizing() -> None:
    assert charts_mach.MASS_SEARCH_LIMIT_KG == sizing._MGW_UPPER_KG


@needs_review
def test_waterfall_has_one_label_per_bar(review: dict[str, Any]) -> None:
    totals = 2  # first and last bar
    assert len(charts_rev3._STEPS) == len(review["rev3"]["waterfall"]) + totals


@needs_review
def test_drawn_cruise_pitch_matches_the_review(review: dict[str, Any]) -> None:
    expected = review["flapping"]["cruise145_pitch_deg"]
    # same solver and inputs, so only rounding of the stored inputs is left
    assert cruise_pitch_deg(review, 145.0) == pytest.approx(expected, abs=1e-3)


def test_speed_chart_ends_the_power_line_at_the_last_solved_altitude(monkeypatch) -> None:
    drawn: list[go.Figure] = []
    monkeypatch.setattr(charts_perf, "save", lambda fig, path, *size: drawn.append(fig) or path)
    rows = [
        {"altitude_m": h, "vmax_power_kt": p, "tip_mach_kt": 200.0, "stall_kt": s}
        for h, p, s in ((0.0, 190.0, 210.0), (1000.0, 185.0, 180.0), (2000.0, None, 150.0))
    ]
    data = {"envelope": {"speed_altitude": rows}, "speeds": {"vlrc_m_s": 85.0}}
    charts_perf.fig_speed_altitude(data, Path("unused.png"))
    power, beyond = drawn[0].data[:2]
    assert max([*power.y, *beyond.y]) == pytest.approx(1000.0, abs=2000.0 / 199)  # one grid step
