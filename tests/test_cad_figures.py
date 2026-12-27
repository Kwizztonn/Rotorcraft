"""CAD drawings: true scale, readable labels that do not overlap, and the drawn shapes."""

import re
from collections.abc import Callable, Iterator
from itertools import combinations
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from matplotlib.figure import Figure
from matplotlib.text import Text

import rotorcraft.common.constants as con
from rotorcraft.app import (
    figures_cad,
    figures_cad_cabin,
    figures_cad_sponson,
    figures_cad_tail,
    figures_door,
)
from rotorcraft.app import figures_cad_sheet as sheet
from rotorcraft.app.plotstyle import setup
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.skin import body_skin
from rotorcraft.io.results import read_json

REVIEW = Path(__file__).resolve().parents[1] / "output" / "review.json"
FIGURES = {
    "cad_body_plan": (figures_cad, "fig_cad_body_plan"),
    "cad_side": (figures_cad, "fig_cad_side"),
    "cad_plan": (figures_cad, "fig_cad_plan"),
    "cad_cabin": (figures_cad_cabin, "fig_cad_cabin"),
    "door_surround": (figures_door, "fig_door_surround"),
    "cad_sponson": (figures_cad_sponson, "fig_cad_sponson"),
    "cad_blade": (figures_cad_tail, "fig_cad_blade"),
    "cad_tail": (figures_cad_tail, "fig_cad_tail"),
}
SMALLEST_PT = 8.0  # smallest label on paper
_MM_PER_INCH = 25.4

needs_review = pytest.mark.skipif(
    not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first"
)


@pytest.fixture(scope="module")
def drawings() -> Iterator[dict[str, Figure]]:
    """Every drawing as an open figure: ``save`` is replaced, so nothing is written."""
    data = read_json(REVIEW)
    figures: dict[str, Figure] = {}

    def keep(fig: Figure, path: Path) -> Path:
        figures[path.stem] = fig
        return path

    with plt.rc_context(), pytest.MonkeyPatch.context() as patch:
        setup()
        for name, (module, function) in FIGURES.items():
            patch.setattr(module, "save", keep)
            draw: Callable[[dict[str, Any], Path], Path] = getattr(module, function)
            draw(data, Path(f"{name}.png"))
            figures[name].canvas.draw()
        yield figures
    plt.close("all")


def _labels(fig: Figure) -> list[Text]:
    """Every text that the page shows; ``findobj`` would add the ticks of the hidden axes."""
    texts = list(fig.texts)
    for ax in fig.axes:
        texts += [*ax.texts, ax.title, ax._left_title]
        if ax.axison:
            texts += [ax.xaxis.label, ax.yaxis.label]
            for axis, limits in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
                ticks = zip(axis.get_majorticklocs(), axis.get_majorticklabels(), strict=True)
                texts += [t for at, t in ticks if limits[0] <= at <= limits[1]]
    return [t for t in texts if t.get_visible() and t.get_text().strip()]


# ---------------------------------------------------------------- the finished drawings


@needs_review
@pytest.mark.parametrize("name", FIGURES)
def test_labels_are_readable_and_do_not_overlap(drawings: dict[str, Figure], name: str) -> None:
    fig = drawings[name]
    texts = _labels(fig)
    assert len(texts) > 5
    assert min(t.get_fontsize() for t in texts) >= SMALLEST_PT
    renderer = fig.canvas.get_renderer()
    boxes = [(t.get_text(), Text.get_window_extent(t, renderer)) for t in texts]
    for (one, a), (two, b) in combinations(boxes, 2):
        width = min(a.x1, b.x1) - max(a.x0, b.x0)
        height = min(a.y1, b.y1) - max(a.y0, b.y0)
        # 0.3 mm: a text box holds empty room for the descenders of its font
        assert min(width, height) <= 0.3 / _MM_PER_INCH * fig.dpi, (one, two)


@needs_review
@pytest.mark.parametrize("name", FIGURES)
def test_labels_are_whole_mm_without_a_thousands_separator(
    drawings: dict[str, Figure], name: str
) -> None:
    texts = " | ".join(t.get_text() for t in _labels(drawings[name]))
    assert sheet.UNITS_NOTE in texts
    assert not re.search(r"\d,\d{3}\b", texts)
    assert not re.search(r"(?<!\w)-\d", texts)  # a negative number has the real minus
    assert not re.search(r"Rev|[Ss]liding|ADR", texts)


@needs_review
def test_views_have_the_scale_of_the_caption(drawings: dict[str, Figure]) -> None:
    for name, scale in (
        ("cad_side", figures_cad.SIDE_SCALE),
        ("cad_plan", figures_cad.PLAN_SCALE),
        ("cad_sponson", figures_cad_sponson.SPONSON_SCALE),
        ("cad_body_plan", figures_cad.BODY_SCALE),
    ):
        fig = drawings[name]
        ax = fig.axes[0]
        width_mm = ax.get_position().width * fig.get_figwidth() * _MM_PER_INCH
        height_mm = ax.get_position().height * fig.get_figheight() * _MM_PER_INCH
        # round-off
        assert 1000 * np.ptp(ax.get_xlim()) / width_mm == pytest.approx(scale, rel=1e-9)
        assert 1000 * np.ptp(ax.get_ylim()) / height_mm == pytest.approx(scale, rel=1e-9)


@needs_review
def test_door_drawing_counts_the_frames(drawings: dict[str, Figure]) -> None:
    texts = " ".join(t.get_text() for t in _labels(drawings["door_surround"]))
    assert "Ten main frames plus door edge frame F4A" in texts
    assert len(con.STRUCTURE_FRAMES_M) == 10


@needs_review
def test_side_view_shows_the_overall_lengths(
    drawings: dict[str, Figure],
) -> None:
    texts = {t.get_text() for t in _labels(drawings["cad_side"])}
    assert f"fuselage {1000 * con.FUSELAGE_STATIONS_M[-1][0]:.0f}" in texts
    assert f"wheelbase {1000 * con.WHEELBASE_M:.0f}" in texts
    assert f"rotor hub  {1000 * con.MR_HUB_HEIGHT_M:.0f}" in texts


# ---------------------------------------------------------------- sheet helpers


@given(st.floats(-20.0, 20.0))
def test_mm_is_the_nearest_whole_millimetre(length_m: float) -> None:
    assert abs(int(sheet.mm(length_m)) - 1000 * length_m) <= 0.5 + 1e-9  # round-off
    assert "," not in sheet.mm(length_m)


@given(st.lists(st.floats(-10.0, 10.0), min_size=1, max_size=15), st.floats(0.01, 2.0))
def test_spread_keeps_the_gap_the_order_and_the_mean(values: list[float], gap: float) -> None:
    out = sheet.spread(values, gap)
    order = np.argsort(values, kind="stable")
    placed = np.array(out)[order]
    assert np.all(np.diff(placed) >= gap - 1e-9)  # round-off
    # a least-squares fit moves the labels up as much as down
    assert np.mean(out) == pytest.approx(np.mean(values), abs=1e-9)


def test_spread_leaves_free_labels_where_they_are() -> None:
    assert sheet.spread([5.0, 1.0, 3.0], 1.0) == pytest.approx([5.0, 1.0, 3.0])
    assert sheet.spread([1.0, 1.0], 1.0) == pytest.approx([0.5, 1.5])
    assert sheet.spread([], 1.0) == []


@given(st.floats(0.0, con.FUSELAGE_STATIONS_M[-1][0]))
def test_half_section_is_the_starboard_half_of_the_skin(x: float) -> None:
    loop = body_skin(x, 31)[0]
    a, zb, zt = loop[:, 1].max(), loop[:, 2].min(), loop[:, 2].max()
    y, z = sheet.half_section(a, zb, zt)
    assert (y[0], y[-1]) == (0.0, 0.0)
    assert np.all(y >= 0.0)
    assert np.all(np.diff(z) >= -1e-12)  # round-off; from the belly up
    # enclosed area of the closed skin loop (shoelace) = twice the half section; round-off
    area = 0.5 * abs(np.sum(loop[:-1, 1] * loop[1:, 2] - loop[1:, 1] * loop[:-1, 2]))
    assert 2.0 * np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(z)) == pytest.approx(area, rel=1e-9)


@pytest.mark.parametrize("a", [-0.1, float("nan")])
def test_half_section_rejects_a_bad_width(a: float) -> None:
    with pytest.raises(ModelInputError):
        sheet.half_section(a, 0.0, 1.0)


@given(st.integers(1, 30), st.floats(0.05, 3.0))
def test_skin_stations_pass_every_knot_with_short_steps(nose: int, step: float) -> None:
    knots = con.SPONSON_SKIN_X_M
    x = sheet.skin_stations(knots, nose, step)
    assert all(np.min(np.abs(x - k)) < 1e-9 for k in knots)
    aft = x[x >= knots[1]]
    assert np.max(np.diff(aft)) <= step + 1.1e-3  # both ends are rounded to 1 mm
    assert np.all(np.diff(x) >= 0.0)
    first = np.diff(x[: nose + 1])
    assert np.all(np.diff(first) >= -2.1e-3)  # steps grow from the tip; rounded to 1 mm
