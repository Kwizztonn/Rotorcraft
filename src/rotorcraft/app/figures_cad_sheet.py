"""Drawing-sheet helpers of the CAD hand-over figures (geometry in m, labels in mm).

A sheet is a figure with a paper size in mm; a view is an axes at a fixed scale (1:100, 1:50 ...)
on that sheet. The document prints each sheet at its own size, so a label keeps its point size on
paper and the scale in the caption is true. Every label is a whole number of millimetres with no
thousands separator (``mm``), the CAD unit.
"""

import math
from collections.abc import Sequence
from itertools import pairwise

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from rotorcraft.app.plotstyle import GREY, NAVY
from rotorcraft.common.units import m_to_mm
from rotorcraft.core.skin import rounded_section

__all__ = [
    "BODY",
    "LABEL_PT",
    "LEAD",
    "PART",
    "UNITS_NOTE",
    "dim",
    "half_section",
    "mm",
    "mm_axes",
    "note",
    "scale_bar",
    "sheet",
    "skin_stations",
    "spread",
    "unit_note",
    "view",
    "x_ordinates",
    "z_ordinates",
]

UNITS_NOTE = "All lengths in millimetres (mm): 6850 = 6.85 m. Angles in degrees."
LABEL_PT = 9.0  # label size on paper, pt
BODY, PART = "#EEF2F6", "#E3E9EF"  # fills of the body and of the bodies added to it
LEAD = {"color": GREY, "lw": 0.6, "ls": ":"}

_MM_PER_INCH = 25.4
_ARC_POINTS = 31  # per corner of a drawn section
_LINE_MM = 1.35 * LABEL_PT * _MM_PER_INCH / 72.0  # distance of two label lines on paper
_WHITE = {"fc": "white", "ec": "none", "pad": 0.8, "alpha": 0.9}
_ARROW = {"arrowstyle": "<->", "color": GREY, "lw": 0.8, "shrinkA": 0, "shrinkB": 0}


def mm(length_m: float) -> str:
    """Length in m as whole millimetres, no thousands separator (6.85 -> '6850')."""
    return f"{m_to_mm(length_m):.0f}"


def _signed(length_m: float) -> str:
    """Whole millimetres with a typographic minus, for labels."""
    return mm(length_m).replace("-", "−")


def mm_axes(ax: Axes) -> None:
    """Show axis ticks of a metre-scaled plot in millimetres."""
    fmt = FuncFormatter(lambda v, _: mm(v))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)
    ax.tick_params(labelsize=LABEL_PT)


def skin_stations(knots: Sequence[float], nose: int, step: float) -> np.ndarray:
    """Stations along a skin through all ``knots``, m, whole millimetres.

    The first interval has ``nose`` steps that grow from the blunt tip, the others steps of at
    most ``step``.
    """
    first = knots[0] + (knots[1] - knots[0]) * np.linspace(0.0, 1.0, nose + 1) ** 2
    rest = [
        np.linspace(a, b, math.ceil((b - a) / step - 1e-9) + 1)[1:] for a, b in pairwise(knots[1:])
    ]
    return np.round(np.concatenate([first, *rest]), 3)


def sheet(width_mm: float, height_mm: float) -> Figure:
    """Empty drawing sheet with its size on paper in mm."""
    return plt.figure(figsize=(width_mm / _MM_PER_INCH, height_mm / _MM_PER_INCH))


def view(
    fig: Figure,
    corner_mm: tuple[float, float],
    scale: float,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    title: str = "",
) -> Axes:
    """Axes without frame at scale 1:``scale``, lower left corner at ``corner_mm`` on the sheet."""
    width, height = (_MM_PER_INCH * v for v in fig.get_size_inches())
    k = 1000.0 / scale  # paper mm per metre of the aircraft
    ax = fig.add_axes(
        (
            corner_mm[0] / width,
            corner_mm[1] / height,
            k * (xlim[1] - xlim[0]) / width,
            k * (ylim[1] - ylim[0]) / height,
        )
    )
    ax.set(xlim=xlim, ylim=ylim)
    ax.set_axis_off()
    ax.set_title(title, loc="left", fontsize=10, color=GREY, fontweight="bold", pad=9.0)
    return ax


def _paper(ax: Axes, length_mm: float) -> float:
    """Length on paper (mm) in the data units (m) of a view."""
    width = _MM_PER_INCH * ax.figure.get_figwidth() * ax.get_position().width
    x0, x1 = ax.get_xlim()
    return length_mm * (x1 - x0) / width


def unit_note(fig: Figure) -> None:
    """Units line at the bottom left of a sheet."""
    fig.text(0.0, 0.0, UNITS_NOTE, fontsize=LABEL_PT, color=GREY, ha="left", va="bottom")


def note(ax: Axes, x: float, y: float, text: str, color: str = NAVY, **kw: object) -> None:
    """Label with a white background, so that a line behind it does not cross the text."""
    style = {"ha": "center", "va": "center", "fontsize": LABEL_PT, "bbox": _WHITE, **kw}
    ax.text(x, y, text, color=color, **style)


def spread(values: Sequence[float], gap: float) -> list[float]:
    """Return positions at least ``gap`` apart, ordered like ``values`` and close to them.

    Least-squares fit under the spacing constraint (pool adjacent violators on v_i - i gap).
    """
    order = sorted(range(len(values)), key=values.__getitem__)
    blocks: list[list[float]] = []  # [sum, count]
    for rank, i in enumerate(order):
        blocks.append([values[i] - rank * gap, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            total, count = blocks.pop()
            blocks[-1][0] += total
            blocks[-1][1] += count
    level = [total / count for total, count in blocks for _ in range(int(count))]
    out = [0.0] * len(values)
    for rank, i in enumerate(order):
        out[i] = level[rank] + rank * gap
    return out


def x_ordinates(
    ax: Axes, marks: Sequence[tuple[float, float, str]], base: float, up: bool = False
) -> None:
    """Leader from each feature (x, z) to ``base`` below (or above) with the x value and a name."""
    step = _paper(ax, 2.5) * (1.0 if up else -1.0)
    spots = spread([m[0] for m in marks], _paper(ax, _LINE_MM))
    for (x, z, name), xt in zip(marks, spots, strict=True):
        ax.plot([x, x, xt], [z, base - step, base], clip_on=False, **LEAD)
        ax.text(
            xt,
            base + 0.3 * step,
            f"{_signed(x)}  {name}" if up else f"{name}  {_signed(x)}",
            rotation=90,
            ha="center",
            va="bottom" if up else "top",
            fontsize=LABEL_PT,
            color=NAVY,
        )


def z_ordinates(
    ax: Axes, marks: Sequence[tuple[float, float, str]], base: float, left: bool
) -> None:
    """Leader from each feature (x, z) sideways to ``base`` with the z value and a name."""
    step = _paper(ax, 2.5) * (-1.0 if left else 1.0)
    spots = spread([m[1] for m in marks], _paper(ax, _LINE_MM))
    for (x, z, name), zt in zip(marks, spots, strict=True):
        ax.plot([x, base - step, base], [z, z, zt], clip_on=False, **LEAD)
        ax.text(
            base + 0.3 * step,
            zt,
            f"{name}  {_signed(z)}" if left else f"{_signed(z)}  {name}",
            ha="right" if left else "left",
            va="center",
            fontsize=LABEL_PT,
            color=NAVY,
        )


def dim(
    ax: Axes,
    p0: tuple[float, float],
    p1: tuple[float, float],
    text: str,
    shift: tuple[float, float] = (0.0, 0.0),
    at: float = 0.5,
) -> None:
    """Draw a dimension line; its text sits at the fraction ``at``, moved by ``shift`` points."""
    ax.annotate("", p1, p0, arrowprops=_ARROW, annotation_clip=False)
    vertical = abs(p1[0] - p0[0]) < abs(p1[1] - p0[1])
    ax.annotate(
        text,
        (p0[0] + at * (p1[0] - p0[0]), p0[1] + at * (p1[1] - p0[1])),
        shift,
        textcoords="offset points",
        rotation=90 if vertical and shift == (0.0, 0.0) else 0,
        ha="center",
        va="center",
        fontsize=LABEL_PT,
        color=NAVY,
        bbox=_WHITE,
        annotation_clip=False,
    )


def scale_bar(ax: Axes, x: float, z: float, length_m: float) -> None:
    """Bar of ``length_m`` from (x, z), for a print that is not at the sheet size."""
    half = 0.5 * length_m
    ax.plot([x, x + length_m], [z, z], color=GREY, lw=3.0, solid_capstyle="butt", clip_on=False)
    ax.plot([x + half, x + length_m - 0.02 * half], [z, z], color="white", lw=1.8, clip_on=False)
    for at, text in ((x, "0"), (x + length_m, f"{mm(length_m)} mm")):
        ax.annotate(text, (at, z), (0, 4), textcoords="offset points", ha="center",
                    fontsize=LABEL_PT, color=GREY, annotation_clip=False)  # fmt: skip


def half_section(a: float, zb: float, zt: float) -> tuple[np.ndarray, np.ndarray]:
    """Starboard half (y, z) of a rounded-rectangle body section, bottom to top centre, m."""
    half = 0.5 * (zt - zb)
    loop = rounded_section(a, half, _ARC_POINTS)[:-1]  # starts on the starboard side, going up
    y, z = np.vstack([loop[-_ARC_POINTS:], loop[:_ARC_POINTS]]).T
    return np.r_[0.0, y, 0.0], 0.5 * (zb + zt) + np.r_[-half, z, half]
