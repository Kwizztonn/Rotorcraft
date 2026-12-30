"""Figures of the engine-alternative report: engine screen, old and new outline, engine bay.

The data come from ``scripts/engine_alternative.py`` and ``scripts/engine_alternative_drawings.py``.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, Rectangle
from matplotlib.path import Path as Path2D

from rotorcraft.app.figures_layout import body_plan, outline_side, rotors_side
from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, TEAL, save, setup
from rotorcraft.common import constants as const
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.skin import body_skin, cowling_skin

__all__ = ["Bay", "Outline", "design_outline", "fig_engine_bay", "fig_outline", "fig_screen"]

_Lines = list[npt.NDArray[np.float64]]


class Bay(NamedTuple):
    """Engine bay in the section through the middle of the engines, m."""

    cowling: npt.NDArray[np.float64]
    body: npt.NDArray[np.float64]
    engine_y: float
    engine_z: float
    drawn_diameter: float


class Outline(NamedTuple):
    """Lines of one design in side view (x, z) and plan view (x, y), and its engine bay, m."""

    side: _Lines
    plan: _Lines
    bay: Bay


def _lines(ax: Axes) -> _Lines:
    """Vertices of every closed patch and line drawn on the axes."""
    found = []
    for patch in ax.patches:
        # curves become chords of about one unit of the path, so flatten them in millimetres
        path = patch.get_patch_transform().transform_path(patch.get_path())
        millimetres = Path2D(np.asarray(path.vertices, dtype=np.float64) * 1e3, path.codes)
        found.append(np.concatenate(millimetres.to_polygons()) / 1e3)
    return found + [np.asarray(line.get_xydata(), dtype=np.float64) for line in ax.lines]


def design_outline() -> Outline:
    """Outline of the design whose constants are loaded in this process."""
    fig, (side, plan) = plt.subplots(2, 1)
    outline_side(side)
    rotors_side(side, const.MR_RADIUS_M, const.TAIL_DIAMETER_M / 2.0)
    body_plan(plan, {}, {})
    x0, x1 = const.ENGINE_X_M
    for s in (1, -1):
        low = s * const.ENGINE_Y_M - const.ENGINE_DIAMETER_M / 2.0
        plan.add_patch(Rectangle((x0, low), x1 - x0, const.ENGINE_DIAMETER_M))
    grid = cowling_skin(np.linspace(const.COWLING_SKIN_X_M[0], const.COWLING_SKIN_X_M[3], 80))
    for s in (1, -1):
        plan.plot(grid[:, 0, 0], s * np.abs(grid[:, 0, 1]))
    chord, span = stabiliser_planform_m()
    plan.add_patch(Rectangle((const.HORIZONTAL_TAIL_LE_X_M, -span / 2.0), chord, span))
    plan.add_patch(Circle((const.MR_HUB_STATION_M, 0.0), const.MR_RADIUS_M))
    tail, half = const.MR_HUB_STATION_M + const.TAIL_ARM_M, const.TAIL_DIAMETER_M / 2.0
    plan.plot([tail - half, tail + half], [-const.TAIL_LATERAL_OFFSET_M] * 2)
    outline = _lines(side), _lines(plan)
    plt.close(fig)
    middle = 0.5 * (x0 + x1)
    bay = Bay(
        cowling_skin(middle)[0][:, 1:],
        body_skin(middle)[0][:, 1:],
        const.ENGINE_Y_M,
        const.ENGINE_Z_M,
        const.ENGINE_DIAMETER_M,
    )
    return Outline(*outline, bay)


def fig_outline(old: Outline, new: Outline, names: tuple[str, str], path: Path) -> Path:
    """Side and plan view of the first design (orange) under the second one (navy)."""
    setup()
    fig, axes = plt.subplots(2, 1, figsize=(5.2, 6.05), gridspec_kw={"height_ratios": [6.2, 18.0]})
    for ax, view in zip(axes, ("side", "plan"), strict=True):
        for lines, color, width in (
            (getattr(old, view), ORANGE, 1.1),
            (getattr(new, view), NAVY, 1.1),
        ):
            for xy in lines:
                ax.plot(*xy.T, color=color, lw=width)
        ax.set_aspect("equal")
        ax.set_xlim(-2.2, 19.6)
    axes[0].set_ylim(-0.1, 5.4)
    axes[0].set_ylabel("z (m)")
    axes[1].set_ylabel("y (m), starboard up")
    axes[1].set_xlabel("x from the nose (m)")
    keys = [
        Line2D([], [], color=ORANGE, label=names[0]),
        Line2D([], [], color=NAVY, label=names[1]),
    ]
    axes[1].legend(handles=keys, loc="upper right")
    fig.tight_layout()
    return save(fig, path)


def _bay(ax: Axes, bay: Bay, envelope: tuple[float, float], title: str) -> None:
    ax.fill(*bay.body.T, color="#EEF2F6", ec=GREY, lw=1.0)
    ax.fill(*bay.cowling.T, fc="none", ec=NAVY, lw=1.6)
    y0, y1, z0, z1 = -0.45, 0.45, const.MGB_BOX_M[2], const.MGB_BOX_M[3]
    ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, fc="#C9D6E2", ec=NAVY, lw=0.8))
    ax.annotate("MGB and\nmounts", (0.0, 0.5 * (z0 + z1)), ha="center", va="center", fontsize=9)
    width, height = envelope
    for s in (1, -1):
        y = s * bay.engine_y
        ax.add_patch(Circle((y, bay.engine_z), bay.drawn_diameter / 2, fc=LIGHT, ec=NAVY, lw=0.8))
        ax.add_patch(
            Rectangle(
                (y - width / 2, bay.engine_z - height / 2),
                width,
                height,
                fill=False,
                ec=ORANGE,
                lw=1.6,
                ls="--",
            )
        )
    ax.set(title=title, xlabel="y (m)", xlim=(-1.55, 1.55), ylim=(2.6, 4.2), aspect="equal")


def fig_engine_bay(
    old: Outline,
    new: Outline,
    envelopes_m: Sequence[tuple[float, float]],
    path: Path,
) -> Path:
    """Section through the engines with the certificate envelope (width, height) of each design."""
    setup()
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0), sharey=True)
    _bay(axes[0], old.bay, envelopes_m[0], "Rev. 3.9 with CT7-8A6")
    _bay(axes[1], new.bay, envelopes_m[1], "Design B with RTM322-01/9A")
    axes[0].set_ylabel("z (m)")
    keys = [
        Line2D([], [], color=NAVY, label="cowling skin"),
        Patch(fc=LIGHT, ec=NAVY, label="engine as drawn"),
        Line2D([], [], color=ORANGE, ls="--", label="engine envelope of the certificate"),
    ]
    fig.legend(handles=keys, loc="lower center", ncol=3, fontsize=9)
    fig.tight_layout(rect=(0.0, 0.08, 1.0, 1.0))
    return save(fig, path)


def fig_screen(rows: Sequence[dict[str, Any]], reference_kg: float, path: Path) -> Path:
    """Gross mass and one-engine hover margin with the certificate rating of every engine."""
    setup()
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    ax.axhspan(0.0, 1.0e4, color="#E8F3F4", zorder=0)
    ax.axhline(0.0, color=GREY, lw=1.0)
    for row in rows:
        if not row["closes"]:
            continue
        color, marker = (NAVY, "o") if row["count"] == 2 else (TEAL, "^")
        xy = (row["mgw_kg"] - reference_kg, row["oei_published_margin_kw"])
        ax.plot(*xy, marker, color=color, ms=8)
        left = row["name"] in {"RTM322-01/9A", "CT7-8F5"} or xy[0] > 1000.0  # no room right
        ax.annotate(
            row["name"],
            xy,
            (-7, -3) if left else (7, -3),
            textcoords="offset points",
            fontsize=8.5,
            ha="right" if left else "left",
        )
    ax.set(
        xlabel="change of gross mass against Rev. 3.9 (kg)",
        ylabel="hover margin after one failure,\ncertificate rating (kW)",
        xlim=(-500, 1300),
        ylim=(-550, 1500),
    )
    keys = [
        Line2D([], [], color=NAVY, marker="o", ls="", label="two engines"),
        Line2D([], [], color=TEAL, marker="^", ls="", label="three engines"),
        Patch(facecolor="#E8F3F4", edgecolor=GREY, label="requirement met"),
    ]
    ax.legend(handles=keys, loc="upper left")
    fig.tight_layout()
    return save(fig, path)
