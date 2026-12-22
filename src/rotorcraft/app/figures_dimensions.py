"""Dimensioned three-view (side, front, plan) of the final layout, to scale, m.

Black and white, as a general-arrangement drawing (no colour fills). Every number
on the drawing comes from ``core.layout.principal_dimensions`` and the
body sections in ``common.constants``, so the drawing and the dimension table on the
slide cannot disagree.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

from rotorcraft.app.plotstyle import save
from rotorcraft.common.constants import (
    COWLING_BOX_M,
    FUSELAGE_STATIONS_M,
    MAIN_GEAR_X_M,
    MR_HUB_STATION_M,
    SPONSON_BOX_M,
    TAIL_ARM_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    WHEEL_RADIUS_M,
)
from rotorcraft.core.layout import principal_dimensions

__all__ = ["fig_dimensions"]

_X = np.array([s[0] for s in FUSELAGE_STATIONS_M])
_HW = np.array([s[1] for s in FUSELAGE_STATIONS_M])
_ZB = np.array([s[2] for s in FUSELAGE_STATIONS_M])
_ZT = np.array([s[3] for s in FUSELAGE_STATIONS_M])
_INK, _BODY = "black", "white"


def _dim(
    ax: Axes, p0: tuple[float, float], p1: tuple[float, float], text: str, **kw: object
) -> None:
    """Dimension line with arrows at both ends and a centred label."""
    ax.annotate("", p0, p1, arrowprops={"arrowstyle": "<->", "color": _INK, "lw": 0.9})
    mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    style: dict[str, Any] = {"ha": "center", "va": "bottom", "fontsize": 10, "color": _INK}
    style.update(kw)
    ax.text(*mid, text, **style)


def _side(ax: Axes, dims: dict[str, float], d_value: float) -> None:
    ax.fill(np.r_[_X, _X[::-1]], np.r_[_ZB, _ZT[::-1]], color=_BODY, ec=_INK, lw=1.2)
    x0, x1, _, _, z0, z1 = SPONSON_BOX_M
    cx0, cx1, _, cz0, cz1 = COWLING_BOX_M
    for (bx, bz), w, h, rnd in (
        ((x0, z0), x1 - x0, z1 - z0, 0.25),
        ((cx0, cz0), cx1 - cx0, cz1 - cz0, 0.3),
    ):
        style = f"round,pad=0,rounding_size={rnd}"
        ax.add_patch(FancyBboxPatch((bx, bz), w, h, style, fc=_BODY, ec=_INK, lw=1.0))
    for x in (MAIN_GEAR_X_M - dims["wheelbase_m"], MAIN_GEAR_X_M):
        ax.add_patch(Circle((x, WHEEL_RADIUS_M), WHEEL_RADIUS_M, fc=_BODY, hatch="////", ec=_INK))
    r, hub = 0.5 * dims["main_rotor_diameter_m"], dims["hub_height_m"]
    ax.plot([MR_HUB_STATION_M - r, MR_HUB_STATION_M + r], [hub, hub], color=_INK, lw=2.2)
    ax.plot([MR_HUB_STATION_M] * 2, [_ZT.max(), hub], color=_INK, lw=2)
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
    _dim(ax, (-1.1, 0.0), (-1.1, hub), f"hub {hub:.2f} m", ha="right", va="center", rotation=90)
    top = dims["tail_rotor_top_m"]
    _dim(
        ax,
        (tail_x + rt + 0.4, 0.0),
        (tail_x + rt + 0.4, top),
        f"{top:.2f} m",
        ha="left",
        va="center",
        rotation=90,
    )
    _dim(ax, (MR_HUB_STATION_M, 5.2), (tail_x, 5.2), f"tail arm {dims['tail_arm_m']:.2f} m")
    ax.axhline(0.0, color=_INK, lw=0.8)


def _front(ax: Axes, dims: dict[str, float]) -> None:
    hw, zb, zt = _HW.max(), _ZB.min(), _ZT.max()
    ax.add_patch(
        FancyBboxPatch(
            (-hw, zb), 2 * hw, zt - zb, "round,pad=0,rounding_size=0.45", fc=_BODY, ec=_INK, lw=1.2
        )
    )
    _, _, y_in, y_out, z0, z1 = SPONSON_BOX_M
    for s in (-1, 1):
        ax.add_patch(
            Rectangle(
                (min(s * y_in, s * y_out), z0), y_out - y_in, z1 - z0, fc=_BODY, ec=_INK, lw=0.9
            )
        )
        ax.add_patch(
            Circle(
                (s * 0.5 * dims["track_m"], WHEEL_RADIUS_M),
                WHEEL_RADIUS_M,
                fc=_BODY,
                hatch="////",
                ec=_INK,
            )
        )
    r, hub = 0.5 * dims["main_rotor_diameter_m"], dims["hub_height_m"]
    ax.plot([-r, r], [hub, hub], color=_INK, lw=2.2)
    ax.plot([0, 0], [zt, hub], color=_INK, lw=2)
    _dim(ax, (-r, hub + 0.35), (r, hub + 0.35), f"main rotor Ø {2 * r:.2f} m")
    _dim(
        ax,
        (-0.5 * dims["track_m"], -0.45),
        (0.5 * dims["track_m"], -0.45),
        f"track {dims['track_m']:.2f} m",
        va="top",
    )
    _dim(ax, (-y_out, -1.45), (y_out, -1.45), f"sponsons {dims['sponson_span_m']:.2f} m", va="top")
    ax.axhline(0.0, color=_INK, lw=0.8)


def _plan(ax: Axes, dims: dict[str, float]) -> None:
    x0, x1, y_in, y_out, _, _ = SPONSON_BOX_M
    for s in (-1, 1):
        ax.add_patch(
            Rectangle(
                (x0, min(s * y_in, s * y_out)), x1 - x0, y_out - y_in, fc=_BODY, ec=_INK, lw=0.9
            )
        )
    ax.fill(np.r_[_X, _X[::-1]], np.r_[_HW, -_HW[::-1]], color=_BODY, ec=_INK, lw=1.2)
    r = 0.5 * dims["main_rotor_diameter_m"]
    ax.add_patch(Circle((MR_HUB_STATION_M, 0.0), r, fc="none", ec=_INK, lw=1.0, ls="--"))
    tail_x, rt = MR_HUB_STATION_M + TAIL_ARM_M, 0.5 * dims["tail_rotor_diameter_m"]
    ax.plot([tail_x - rt, tail_x + rt], [-TAIL_LATERAL_OFFSET_M] * 2, color=_INK, lw=2.4)
    ax.text(
        tail_x,
        -TAIL_LATERAL_OFFSET_M - 0.25,
        f"TR Ø {2 * rt:.2f} m",
        ha="center",
        va="top",
        fontsize=10,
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
        fontsize=10,
        color=_INK,
    )


def fig_dimensions(data: dict[str, Any], path: Path) -> Path:
    """Side view (top), plan and front views (bottom) with principal dimensions."""
    dims = principal_dimensions()
    fig = plt.figure(figsize=(8.9, 4.9))
    grid = fig.add_gridspec(2, 2, width_ratios=[1.25, 1.0], height_ratios=[1.45, 1.0])
    side = fig.add_subplot(grid[0, :])
    plan, front = fig.add_subplot(grid[1, 0]), fig.add_subplot(grid[1, 1])
    _side(side, dims, data["turning_d_value_m"])
    _front(front, dims)
    _plan(plan, dims)
    r = 0.5 * dims["main_rotor_diameter_m"]
    span = (MR_HUB_STATION_M - r - 1.6, MR_HUB_STATION_M + TAIL_ARM_M + 2.4)
    for ax, xlim, ylim in (
        (side, span, (-2.1, 5.8)),
        (front, (-r - 0.3, r + 0.3), (-2.4, 5.5)),
        (plan, (_X[0] - 0.5, _X[-1] + 1.8), (-3.0, 3.0)),
    ):
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal")
        ax.axis("off")
    for ax, name in ((side, "Side"), (front, "Front"), (plan, "Plan (rotor disc dashed)")):
        ax.set_title(name, fontsize=10, color=_INK, loc="left")
    fig.tight_layout(w_pad=0.4, h_pad=0.1)
    return save(fig, path)
