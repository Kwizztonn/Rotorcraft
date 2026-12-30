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
from matplotlib.axes import Axes

from rotorcraft.app import (
    charts,
    charts_mach,
    charts_perf,
    charts_rev3,
    charts_rotor,
    figures_layout,
)
from rotorcraft.app.figures import FIGURES
from rotorcraft.app.figures_packaging import cruise_pitch_deg
from rotorcraft.common.constants import DECK_MASS_LIMIT_KG, KNOT_M_S
from rotorcraft.common.units import m_s_to_kt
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


def _engine_row(name: str, *, closes: bool) -> dict[str, Any]:
    return {"name": name, "count": 2, "basis": "", "mgw_kg": 9500.0, "closes": closes,
            "oei_brief_margin_kw": 10.0}  # fmt: skip


def test_engine_chart_marks_the_first_row_and_every_engine_that_does_not_close(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    drawn: list[go.Figure] = []
    monkeypatch.setattr(charts_mach, "save", lambda fig, path, *_: drawn.append(fig) or path)
    rows = [
        _engine_row("Selected", closes=True),
        _engine_row("CT7-8A6", closes=True),
        _engine_row("Heavy", closes=False),
        _engine_row("Heavier", closes=False),
    ]
    charts_mach.fig_engine_options({"engine_options": rows}, tmp_path / "x.png")
    bar, margin = drawn[0].data
    color = dict(zip(bar.y, bar.marker.color, strict=True))
    assert color["2 × Selected"] == charts.BLUE
    assert color["2 × CT7-8A6"] == charts_mach.LIGHT
    # an engine without a solution has no bar in either column, only the note
    for column in (bar, margin):
        length = dict(zip(column.y, column.x, strict=True))
        assert length["2 × Heavy"] is None and length["2 × Heavier"] is None
        assert length["2 × Selected"] is not None and length["2 × CT7-8A6"] is not None
    texts = [a.y for a in drawn[0].layout.annotations if a.text == "no solution"]
    assert sorted(texts) == ["2 × Heavier"] * 2 + ["2 × Heavy"] * 2


@needs_review
@pytest.mark.parametrize("engine", ["CT7-8A6", "RTM322-01/9A C3098"])
def test_layout_drawing_names_the_engine_of_the_results(
    review: dict[str, Any], engine: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    labels: list[str] = []
    real = figures_layout._labels_side

    def spy(ax: Axes, d_value: float, radius: float, name: str) -> None:
        real(ax, d_value, radius, name)
        labels.extend(t.get_text() for t in ax.texts)

    monkeypatch.setattr(figures_layout, "_labels_side", spy)
    first = {**review["engine_options"][0], "name": engine}
    figures_layout.fig_layout({**review, "engine_options": [first]}, tmp_path / "layout.png")
    assert sum(f"2 × {engine}," in text for text in labels) == 1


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


def test_bend_of_the_stall_curve_is_the_speed_where_the_outer_panel_takes_over() -> None:
    speeds = [40.0, 60.0, 80.0, 100.0]
    inner, middle = [0.50, 0.60, 0.70, 0.80], [0.40, 0.50, 0.60, 0.70]
    outer = [0.40, 0.55, 0.75, 0.95]  # equal to the inner panel halfway between 60 and 80 m/s
    data = {"retreating_blade": {"speeds_m_s": speeds, "panels": [middle, inner, outer]}}
    assert charts_mach._outer_panel_kt(data) == pytest.approx(m_s_to_kt(70.0))
    data["retreating_blade"]["panels"] = [middle, inner, [v + 1.0 for v in outer]]
    with pytest.raises(IndexError):  # no change of panel, so there is no bend to draw
        charts_mach._outer_panel_kt(data)


@needs_review
@pytest.mark.parametrize("shift", [0.0, -14.0])
def test_hover_chart_names_the_calculated_rotor_speeds(
    review: dict[str, Any], shift: float, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # The legend printed the 230-262 rpm of the first design in the report of the other design.
    points = [{**p, "rpm": p["rpm"] + shift} for p in review["trades"]["rpm"]]
    drawn: list[go.Figure] = []
    monkeypatch.setattr(charts_rotor, "save", lambda fig, path, *_: drawn.append(fig) or path)
    data = {**review, "trades": {**review["trades"], "rpm": points}}
    charts_rotor.fig_hover(data, tmp_path / "hover.png")
    names = [trace.name for trace in drawn[0].data]
    low, high = points[0]["rpm"], points[-1]["rpm"]
    assert f"BEMT, {low:.0f}-{high:.0f} rpm" in names


@needs_review
def test_limit_chart_prints_its_own_bend_and_not_a_fixed_advance_ratio(
    review: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    drawn: list[go.Figure] = []
    monkeypatch.setattr(charts_mach, "save", lambda fig, path, *_: drawn.append(fig) or path)
    charts_mach.fig_mu_sweep(review, tmp_path / "mu.png")
    tip = review["advance_ratio"]["tip_speed_m_s"]
    bend = charts_mach._outer_panel_kt(review) * KNOT_M_S / tip
    [text] = [a.text for a in drawn[0].layout.annotations if "blade panel governs" in a.text]
    assert f"μ = {bend:.2f}" in text


@needs_review
def test_one_engine_mass_chart_names_the_helideck_limit(
    review: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    drawn: list[go.Figure] = []
    figure = FIGURES["oei_static"]
    monkeypatch.setattr(
        sys.modules[figure.__module__], "save", lambda fig, path, *_: drawn.append(fig) or path
    )
    figure(review, tmp_path / "x.png")
    labels = [a.text for a in drawn[0].layout.annotations]
    assert f"helideck limit {DECK_MASS_LIMIT_KG:,.0f} kg" in labels
    heights = [shape.y0 for shape in drawn[0].layout.shapes]
    assert DECK_MASS_LIMIT_KG / 1000.0 in heights  # t: the line is at the limit of the label
