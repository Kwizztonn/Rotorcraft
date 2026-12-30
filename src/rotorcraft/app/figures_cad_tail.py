"""Dimensioned tail and main-rotor blade drawings of the CAD hand-over document.

Geometry in m, labels in mm. Values are the ``common.constants`` layout, the blade stations of
``geometry_export`` and the tail-shaft path of ``core.packaging``.
"""

import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.ticker import MultipleLocator

from rotorcraft.app.figures_cad_sheet import (
    BODY,
    LABEL_PT,
    LEAD,
    PART,
    dim,
    mm,
    mm_axes,
    note,
    scale_bar,
    sheet,
    unit_note,
    view,
    x_ordinates,
)
from rotorcraft.app.geometry_export import blade_stations
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    FIN_OUTLINE_M,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_LE_X_M,
    HORIZONTAL_TAIL_Z_M,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_TAPER_START,
    MR_TIP_ANHEDRAL_DEG,
    MR_TIP_START,
    TAIL_ARM_M,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    VENTRAL_FIN_OUTLINE_M,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.blade_design import UH60A_LAYOUT
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.packaging import tail_shaft_path_m
from rotorcraft.core.skin import body_lines

__all__ = [
    "BLADE_SCALE",
    "SHAFT_SCALE",
    "TAIL_SCALE",
    "TIP_SCALE",
    "blade_scale",
    "fig_cad_blade",
    "fig_cad_tail",
]

_BLADE_ROOM_MM = 170.0 - 5.6  # portrait text width less the edge of the sheet and of the picture


def blade_scale(radius_m: float) -> int:
    """Largest drawing scale 1:n, n in steps of 5, at which the blade fits the text width."""
    if not 0.0 < radius_m < math.inf:
        raise ModelInputError(f"rotor radius must be positive and finite, got {radius_m} m")
    return 5 * math.ceil(1000.0 * radius_m / _BLADE_ROOM_MM / 5.0)


# drawing scales 1:n on paper
SHAFT_SCALE, TAIL_SCALE, BLADE_SCALE, TIP_SCALE = 75, 40, blade_scale(MR_RADIUS_M), 15
_HUB_X = MR_HUB_STATION_M + TAIL_ARM_M
_NODES = ("MGB aft face", "bearing 1", "bearing 2", "bearing 3", "intermediate gearbox",
          "tail gearbox")  # fmt: skip
# Direction from each vertex to its number (paper axes), so that the number is off the lines
_FIN_SIDE = ((-0.8, 2.1), (-1.0, 0.8), (1.2, 0.8), (1.3, 0.2))
_VENTRAL_SIDE = ((-1.0, -1.4), (1.2, -0.9), (1.7, -0.2), (-1.6, 1.3))
_SPLIT = (0.25, 0.75)  # chord fractions ahead of and behind the pitch axis
_Points = Sequence[tuple[float, float]]


def _boom(ax: Axes, x0: float) -> None:
    """Fuselage side outline aft of ``x0``."""
    x = np.linspace(x0, FUSELAGE_STATIONS_M[-1][0], 200)
    _, belly, top = body_lines(x)
    ax.fill(np.r_[x, x[::-1]], np.r_[top, belly[::-1]], fc=BODY, ec=NAVY, lw=1.0)


def _shaft_view(ax: Axes) -> None:
    """Whole tail drive shaft in the boom, each node with x / z."""
    _boom(ax, 7.0)
    path = tail_shaft_path_m()
    ax.plot(*zip(*path, strict=True), color=TEAL, lw=2.0, marker="o", ms=4)
    marks = [(x, z, f"/ {mm(z)}  {n}") for (x, z), n in zip(path, _NODES, strict=True)]
    x_ordinates(ax, marks, base=3.4, up=True)


def _vertices(ax: Axes, outline: _Points, sides: _Points, letter: str) -> list[str]:
    """Surface outline with numbered vertices; returns the lines of the coordinate list."""
    ax.add_patch(Polygon(outline, closed=True, fc=PART, ec=NAVY, lw=1.2))
    lines = []
    for i, ((x, z), (dx, dz)) in enumerate(zip(outline, sides, strict=True), 1):
        ax.plot(x, z, "o", color=ORANGE, ms=4)
        ax.annotate(f"{letter}{i}", (x, z), (9.0 * dx, 9.0 * dz), textcoords="offset points",
                    ha="center", va="center", fontsize=LABEL_PT, color=NAVY,
                    fontweight="bold")  # fmt: skip
        lines.append(f"{letter}{i}  {mm(x)}, {mm(z)}")
    return lines


def _tail_view(ax: Axes) -> list[str]:
    """Fin, ventral fin, stabiliser, tail-rotor disc and bumper from the side."""
    _boom(ax, 14.2)
    ax.plot(*zip(*tail_shaft_path_m()[-2:], strict=True), color=TEAL, lw=2.0, marker="o", ms=4)
    lines = _vertices(ax, FIN_OUTLINE_M, _FIN_SIDE, "P")
    lines += _vertices(ax, VENTRAL_FIN_OUTLINE_M, _VENTRAL_SIDE, "V")
    chord = stabiliser_planform_m()[0]
    x0, z0 = HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M
    ax.plot([x0, x0 + chord], [z0, z0], color=NAVY, lw=4, solid_capstyle="butt")
    ax.annotate(f"stabiliser\nleading edge {mm(x0)}, {mm(z0)}\nchord {mm(chord)}",
                (x0 + 0.3, z0 - 0.02), (14.3, 1.72), va="center", fontsize=LABEL_PT, color=NAVY,
                arrowprops={"arrowstyle": "-", "color": GREY, "lw": 0.7})  # fmt: skip
    radius = 0.5 * TAIL_DIAMETER_M
    ax.add_patch(Circle((_HUB_X, TAIL_HUB_HEIGHT_M), radius, fill=False, ec=GREY, ls="--"))
    ax.plot(_HUB_X, TAIL_HUB_HEIGHT_M, "o", color=NAVY)
    ax.annotate(
        f"tail rotor hub\n{mm(_HUB_X)}, {mm(TAIL_HUB_HEIGHT_M)}\ny −{mm(TAIL_LATERAL_OFFSET_M)} "
        f"(port)\ndisc Ø{mm(TAIL_DIAMETER_M)}",
        (_HUB_X, TAIL_HUB_HEIGHT_M), (FIN_OUTLINE_M[2][0] + 0.2, 3.75), va="center",
        fontsize=LABEL_PT, color=NAVY,
        arrowprops={"arrowstyle": "-", "color": GREY, "lw": 0.7},
    )  # fmt: skip
    shoe = (TAIL_BUMPER_X_M - 0.2, TAIL_BUMPER_Z_M)
    ax.add_patch(Rectangle(shoe, 0.3, 0.06, fc=NAVY))
    ax.annotate(f"bumper heel {mm(TAIL_BUMPER_X_M)}, {mm(TAIL_BUMPER_Z_M)}",
                (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M), (0, -10), textcoords="offset points",
                ha="center", va="center", fontsize=LABEL_PT, color=NAVY)  # fmt: skip
    return lines


def fig_cad_tail(data: dict[str, Any], path: Path) -> Path:
    """Tail drive shaft 1:75 and tail surfaces 1:40 with numbered vertices, labels in mm."""
    fig = sheet(168.0, 170.0)
    shaft = view(fig, (4.0, 112.0), SHAFT_SCALE, (7.0, 17.4), (2.35, 3.4))
    _shaft_view(shaft)
    fig.text(0.024, 0.985, "Tail drive shaft, nodes as x / z", fontsize=10, color=GREY,
             fontweight="bold")  # fmt: skip
    tail = view(fig, (36.0, 8.0), TAIL_SCALE, (14.2, 19.2), (1.15, 4.95))
    lines = _tail_view(tail)
    scale_bar(tail, 14.2, 1.25, 1.0)
    fig.text(0.024, 0.61, "Tail surfaces, points as x, z", fontsize=10, color=GREY,
             fontweight="bold")  # fmt: skip
    fig.text(0.024, 0.59, "\n".join(lines), fontsize=LABEL_PT, color=NAVY, va="top",
             linespacing=1.5)  # fmt: skip
    unit_note(fig)
    return save(fig, path)


def _planform(ax: Axes, rows: list[dict[str, Any]], xmin: float) -> None:
    """Blade planform outboard of ``xmin`` with the quarter-chord line, leading edge up."""
    part = [q for q in rows if q["r"] >= xmin]
    r = np.array([q["r"] for q in part])
    c = np.array([q["chord"] for q in part])
    quarter = -np.array([q["sweep_m"] for q in part])  # quarter chord, aft is down
    front, back = _SPLIT
    ax.fill(np.r_[r, r[::-1]], np.r_[quarter + front * c, (quarter - back * c)[::-1]],
            fc=PART, ec=NAVY, lw=1.0)  # fmt: skip
    ax.plot(r, quarter, color=ORANGE, lw=1.2, ls="--")


def _span_view(ax: Axes, rows: list[dict[str, Any]]) -> None:
    """Whole blade: r of the breaks, chords and the airfoil of each part."""
    _planform(ax, rows, 0.0)
    front, back = _SPLIT
    chord = {round(q["r"] / MR_RADIUS_M, 3): q["chord"] for q in rows}
    root = max(chord.values())
    ax.plot([0.0, MR_ROOT_CUT * MR_RADIUS_M], [0.0, 0.0], color=ORANGE, lw=1.2, ls="--")
    ax.plot(0.0, 0.0, "+", color=NAVY, ms=10)
    ends = [(x1, f"{a[:6]} ends") for _, x1, a in UH60A_LAYOUT.segments[:-1]]
    starts = [(x0, f"{a[:6]} starts") for x0, _, a in UH60A_LAYOUT.segments[1:]]
    breaks = [(0.0, "rotor axis"), (MR_ROOT_CUT, "blade starts"), *ends, *starts]
    breaks += [(MR_TAPER_START, "taper starts"), (MR_TIP_START, "sweep starts"), (1.0, "tip")]
    marks = [(x * MR_RADIUS_M, front * root if x else 0.0, name) for x, name in sorted(breaks)]
    x_ordinates(ax, marks, base=0.3, up=True)
    for x0, x1, name in UH60A_LAYOUT.segments:
        middle = 0.5 * (max(x0, MR_ROOT_CUT) + min(x1, MR_TIP_START)) * MR_RADIUS_M
        note(ax, middle, -0.17 if x0 < MR_TAPER_START else -0.14, name, TEAL, bbox=None)
    at = 0.5 * MR_ROOT_CUT * MR_RADIUS_M
    note(ax, at, 0.09, "pitch axis", ORANGE, bbox=None)
    x = 0.25 * MR_RADIUS_M
    dim(ax, (x, -back * root), (x, front * root), f"chord {mm(root)}", (0.0, -8.0), at=0.0)


def _tip_view(ax: Axes, rows: list[dict[str, Any]]) -> None:
    """Swept tip: chords and aft sweep of the quarter-chord line."""
    _planform(ax, rows, MR_TIP_START * MR_RADIUS_M - 1e-6)
    front, back = _SPLIT
    start, tip = (next(q for q in rows if abs(q["r"] / MR_RADIUS_M - x) < 1e-6)
                  for x in (MR_TIP_START, 1.0))  # fmt: skip
    ax.plot([start["r"], tip["r"] + 0.06], [0.0, 0.0], **LEAD)
    for q, x in ((start, start["r"] - 0.05), (tip, tip["r"] + 0.15)):
        middle, c = -q["sweep_m"], q["chord"]
        dim(ax, (x, middle - back * c), (x, middle + front * c), f"chord {mm(c)}")
    x = tip["r"] + 0.05
    dim(ax, (x, -tip["sweep_m"]), (x, 0.0), mm(tip["sweep_m"]))
    note(ax, 0.5 * (start["r"] + tip["r"]) - 0.02, -0.22, "quarter-\nchord line", ORANGE, bbox=None)


def _droop_view(ax: Axes) -> None:
    """Tip quarter-chord line seen from behind: straight blade, then the drooped tip."""
    start, tip = MR_TIP_START * MR_RADIUS_M, MR_RADIUS_M
    drop = (tip - start) * float(np.tan(np.radians(MR_TIP_ANHEDRAL_DEG)))
    ax.plot([start - 0.1, start, tip], [0.0, 0.0, -drop], color=NAVY, lw=2.5)
    ax.plot([start, tip + 0.06], [0.0, 0.0], **LEAD)
    dim(ax, (tip + 0.05, -drop), (tip + 0.05, 0.0), mm(drop))
    note(ax, start + 0.16, -0.17, f"{MR_TIP_ANHEDRAL_DEG:.0f}° down", bbox=None)


def fig_cad_blade(data: dict[str, Any], path: Path) -> Path:
    """Blade planform 1:50 or smaller, swept and drooped tip 1:15, twist along the span."""
    rows = blade_stations(data["hover"]["root_chord_m"], data["hover"]["collective_deg"])
    span_mm = 1000.0 * MR_RADIUS_M / BLADE_SCALE
    fig = sheet(span_mm + 4.0, 157.0)
    span = view(fig, (2.0, 105.0), BLADE_SCALE, (0.0, MR_RADIUS_M), (-0.65, 0.3))
    _span_view(span, rows)
    scale_bar(span, 0.0, -0.6, 1.0)
    fig.text(0.012, 0.99, "Planform, leading edge up", fontsize=10, color=GREY,
             fontweight="bold")  # fmt: skip
    width, left_mm = (MR_RADIUS_M - 0.7, MR_RADIUS_M + 0.2), span_mm - 58.0
    _tip_view(view(fig, (left_mm, 42.0), TIP_SCALE, width, (-0.55, 0.16), "Swept tip, from above"),
              rows)  # fmt: skip
    _droop_view(
        view(fig, (left_mm, 13.0), TIP_SCALE, width, (-0.24, 0.02), "Drooped tip, from behind")
    )
    r = [q["r"] for q in rows]
    pitch = [q["pitch_deg"] for q in rows]
    twist = fig.add_axes((0.08, 0.155, 0.46, 0.38))
    twist.plot(r, np.array(pitch) - np.interp(0.75 * MR_RADIUS_M, r, pitch), color=NAVY)
    twist.axhline(0, color=GREY, lw=0.6)
    twist.set_ylabel("twist from 0.75 R (deg)", fontsize=LABEL_PT)
    twist.set_xlabel("r from the rotor axis (mm)", fontsize=LABEL_PT)
    twist.set_title("Twist", loc="left", fontsize=10, color=GREY, fontweight="bold")
    mm_axes(twist)
    twist.yaxis.set_major_locator(MultipleLocator(5.0))
    twist.yaxis.set_major_formatter("{x:.0f}")
    unit_note(fig)
    return save(fig, path)
