"""Dimensioned three-view (side, front, plan) of the final layout, to scale, m.

Black and white, as a general-arrangement drawing (no colour fills). Every number
on the drawing comes from ``core.layout.principal_dimensions`` and the
body sections in ``common.constants``, so the drawing and the dimension table on the
slide cannot disagree.
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, Polygon, Rectangle

from rotorcraft.app.figures_layout import (
    WHEEL_WIDTH_M,
    body_plan,
    body_side,
    fairings_side,
    sections_front,
    tail_parts_side,
)
from rotorcraft.app.plotstyle import save
from rotorcraft.common.constants import (
    COWLING_BOX_M,
    FIN_OUTLINE_M,
    HORIZONTAL_TAIL_LE_X_M,
    MAIN_GEAR_X_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    TAIL_ARM_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    VENTRAL_FIN_OUTLINE_M,
    WHEEL_RADIUS_M,
)
from rotorcraft.core.layout import principal_dimensions, stabiliser_planform_m
from rotorcraft.core.skin import SMOOTH_STATIONS_M

__all__ = ["fig_dimensions"]

_X, _HW, _, _ = np.array(SMOOTH_STATIONS_M).T
_INK, _BODY = "black", "white"
_TEXT_PT = 9.5  # 8 pt on paper when the 7.4 in wide drawing is printed 160 mm wide


def _dim(
    ax: Axes, p0: tuple[float, float], p1: tuple[float, float], text: str, **kw: object
) -> None:
    """Dimension line with arrows at both ends and a label 3 to 4 pt off its middle."""
    arrow = {"arrowstyle": "<->", "color": _INK, "lw": 0.9, "shrinkA": 0, "shrinkB": 0}
    ax.annotate("", p0, p1, arrowprops=arrow)
    mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    style: dict[str, Any] = {"ha": "center", "va": "bottom", "fontsize": _TEXT_PT, "color": _INK}
    style.update(kw)
    side = {"left": (4, 0), "right": (-4, 0)}.get(style["ha"], (0, 3))
    offset = (0, -4) if style["va"] == "top" else side
    ax.annotate(text, mid, offset, textcoords="offset points", **style)


def _side(ax: Axes, dims: dict[str, float], d_value: float) -> None:
    body_side(ax, color=_BODY, ec=_INK, lw=1.2)
    fairings_side(ax, fc=_BODY, ec=_INK, lw=1.0)
    for x in (MAIN_GEAR_X_M - dims["wheelbase_m"], MAIN_GEAR_X_M):
        ax.add_patch(Circle((x, WHEEL_RADIUS_M), WHEEL_RADIUS_M, fc=_BODY, hatch="////", ec=_INK))
    r, hub = 0.5 * dims["main_rotor_diameter_m"], dims["hub_height_m"]
    tilt = math.radians(MR_MAST_TILT_DEG)
    dx, dz = r * math.cos(tilt), r * math.sin(tilt)
    disc = [MR_HUB_STATION_M - dx, MR_HUB_STATION_M + dx], [hub - dz, hub + dz]
    ax.plot(*disc, color=_INK, lw=2.2)
    foot = MR_HUB_STATION_M + (hub - COWLING_BOX_M[4]) * math.tan(tilt)
    ax.plot([foot, MR_HUB_STATION_M], [COWLING_BOX_M[4], hub], color=_INK, lw=2)
    tail_parts_side(ax, _INK)
    for outline in (FIN_OUTLINE_M, VENTRAL_FIN_OUTLINE_M):
        ax.add_patch(Polygon(outline, closed=True, fc=_BODY, ec=_INK, lw=1.0))
    tail_x, rt = MR_HUB_STATION_M + TAIL_ARM_M, 0.5 * dims["tail_rotor_diameter_m"]
    ax.add_patch(Circle((tail_x, TAIL_HUB_HEIGHT_M), rt, fc="none", ec=_INK, lw=1.2, ls="--"))
    fore = MR_HUB_STATION_M - r
    _dim(
        ax,
        (fore, -1.25),
        (fore + dims["length_rotors_turning_m"], -1.25),
        f"{dims['length_rotors_turning_m']:.2f} m along x (D-value {d_value:.2f} m), "
        "rotors turning",
        va="top",
    )
    _dim(ax, (_X[0], -0.3), (_X[-1], -0.3), f"fuselage {dims['fuselage_length_m']:.2f} m", va="top")
    gx = MAIN_GEAR_X_M
    _dim(ax, (gx - dims["wheelbase_m"], 1.85), (gx, 1.85), f"wheelbase {dims['wheelbase_m']:.2f} m")
    _dim(ax, (-2.3, 0.0), (-2.3, hub), f"hub {hub:.2f} m", ha="right", va="center", rotation=90)
    top = dims["tail_rotor_top_m"]
    _dim(
        ax,
        (tail_x + rt + 0.4, 0.0),
        (tail_x + rt + 0.4, top),
        f"tail rotor top {top:.2f} m",
        ha="left",
        va="center",
        rotation=90,
    )
    _dim(ax, (MR_HUB_STATION_M, 5.6), (tail_x, 5.6), f"tail arm {dims['tail_arm_m']:.2f} m")
    ax.axhline(0.0, color=_INK, lw=0.8)


def _front(ax: Axes, dims: dict[str, float]) -> None:
    sections_front(ax, {"fc": _BODY, "ec": _INK, "lw": 1.2}, {"fc": _BODY, "ec": _INK, "lw": 0.9})
    for s in (-1, 1):
        corner = (0.5 * (s * dims["track_m"] - WHEEL_WIDTH_M), 0.0)
        ax.add_patch(
            Rectangle(
                corner, WHEEL_WIDTH_M, 2 * WHEEL_RADIUS_M, fc=_BODY, hatch="////", ec=_INK, lw=0.9
            )
        )
    r, hub = 0.5 * dims["main_rotor_diameter_m"], dims["hub_height_m"]
    ax.plot([-r, r], [hub, hub], color=_INK, lw=2.2)
    ax.plot([0, 0], [COWLING_BOX_M[4], hub], color=_INK, lw=2)
    _dim(ax, (-r, hub + 0.35), (r, hub + 0.35), f"main rotor Ø {2 * r:.2f} m")
    _dim(
        ax,
        (-0.5 * dims["track_m"], -0.45),
        (0.5 * dims["track_m"], -0.45),
        f"track {dims['track_m']:.2f} m",
        va="top",
    )
    half = 0.5 * dims["sponson_span_m"]
    _dim(ax, (-half, -2.35), (half, -2.35), f"sponsons {dims['sponson_span_m']:.2f} m", va="top")
    ax.axhline(0.0, color=_INK, lw=0.8)


def _plan(ax: Axes, dims: dict[str, float]) -> None:
    body_plan(ax, {"color": _BODY, "ec": _INK, "lw": 1.2}, {"fc": _BODY, "ec": _INK, "lw": 0.9})
    chord, span = stabiliser_planform_m()
    ax.add_patch(
        Rectangle((HORIZONTAL_TAIL_LE_X_M, -span / 2), chord, span, fc=_BODY, ec=_INK, lw=0.9)
    )
    r = 0.5 * dims["main_rotor_diameter_m"]
    ax.add_patch(Circle((MR_HUB_STATION_M, 0.0), r, fc="none", ec=_INK, lw=1.0, ls="--"))
    tail_x, rt = MR_HUB_STATION_M + TAIL_ARM_M, 0.5 * dims["tail_rotor_diameter_m"]
    ax.plot([tail_x - rt, tail_x + rt], [-TAIL_LATERAL_OFFSET_M] * 2, color=_INK, lw=2.4)
    ax.text(
        HORIZONTAL_TAIL_LE_X_M + chord + 0.25,
        -TAIL_LATERAL_OFFSET_M - 0.3,
        f"TR Ø {2 * rt:.2f} m",
        ha="left",
        va="top",
        fontsize=_TEXT_PT,
        color=_INK,
    )
    _dim(
        ax,
        (_X[0] + 2.6, -_HW.max()),
        (_X[0] + 2.6, _HW.max()),
        f"{dims['fuselage_width_m']:.2f} m",
        ha="right",
        va="center",
        rotation=90,
    )
    cab = dims
    ax.text(
        5.5,
        -2.75,
        f"cabin {cab['cabin_length_m']:.2f} × {cab['cabin_width_m']:.2f} × "
        f"{cab['cabin_height_m']:.2f} m",
        ha="center",
        va="center",
        fontsize=_TEXT_PT,
        color=_INK,
    )


def fig_dimensions(data: dict[str, Any], path: Path) -> Path:
    """Side view (top), plan and front views (bottom) with principal dimensions."""
    dims = principal_dimensions()
    fig = plt.figure(figsize=(7.4, 4.9))
    grid = fig.add_gridspec(2, 2, width_ratios=[1.25, 1.0], height_ratios=[1.45, 1.0])
    side = fig.add_subplot(grid[0, :])
    plan, front = fig.add_subplot(grid[1, 0]), fig.add_subplot(grid[1, 1])
    _side(side, dims, data["turning_d_value_m"])
    _front(front, dims)
    _plan(plan, dims)
    r = 0.5 * dims["main_rotor_diameter_m"]
    span = (MR_HUB_STATION_M - r - 1.6, MR_HUB_STATION_M + TAIL_ARM_M + 2.4)
    for ax, xlim, ylim in (
        (side, span, (-2.1, 6.3)),
        (front, (-r - 0.3, r + 0.3), (-3.9, 5.8)),
        (plan, (_X[0] - 2.0, _X[-1] + 2.4), (-3.1, 2.9)),
    ):
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal")
        ax.axis("off")
    for ax, name in ((side, "Side"), (front, "Front"), (plan, "Plan (rotor disc dashed)")):
        ax.set_title(name, fontsize=_TEXT_PT, color=_INK, loc="left")
    fig.tight_layout(w_pad=0.4, h_pad=0.1)
    return save(fig, path)
