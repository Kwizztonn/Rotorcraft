"""Dimensioned cabin interior for the CAD hand-over document (geometry in m, labels in mm).

Plan view of the cockpit, cabin and baggage bay with every seat, door and wall
position, and a cross-section looking aft through a seat row. Values are the
``common.constants`` layout used by the weight model and the renders.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Rectangle

from rotorcraft.app.figures_cad import mm, unit_note, x_ordinates, z_ordinates
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    CREW_STATION_X_M,
    FUSELAGE_STATIONS_M,
    INSTRUMENT_PANEL_X_M,
    PILOT_SEAT_Y_M,
    SEAT_BACK_HEIGHT_M,
    SEAT_COLUMN_Y_M,
    SEAT_CUSHION_HEIGHT_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
)

__all__ = ["fig_cad_cabin"]

_ST = np.asarray(FUSELAGE_STATIONS_M)
_SEAT_FILL = "#D6E8EA"
_BACK = 0.10  # backrest thickness in the drawing, m
_ARROW = {"arrowstyle": "<->", "color": GREY, "lw": 0.8, "shrinkA": 0, "shrinkB": 0}


def _dim(
    ax: Axes, p0: tuple[float, float], p1: tuple[float, float], text: str, left: bool = False
) -> None:
    """Dimension line between two points; text above it, or beside it if vertical."""
    ax.annotate("", p1, p0, arrowprops=_ARROW)
    vertical = abs(p1[0] - p0[0]) < abs(p1[1] - p0[1])
    side = -0.05 if left else 0.05
    ax.text(
        0.5 * (p0[0] + p1[0]) + (side if vertical else 0.0),
        0.5 * (p0[1] + p1[1]) + (0.0 if vertical else 0.04),
        text,
        ha=("right" if left else "left") if vertical else "center",
        va="center" if vertical else "bottom",
        fontsize=8.5,
        color=NAVY,
    )


def _seat_plan(ax: Axes, x: float, y: float) -> None:
    """Seat footprint (centre x, y), occupant facing forward, backrest aft."""
    x0, y0 = x - 0.5 * SEAT_DEPTH_M, y - 0.5 * SEAT_WIDTH_M
    ax.add_patch(Rectangle((x0, y0), SEAT_DEPTH_M, SEAT_WIDTH_M, fc=_SEAT_FILL, ec=TEAL))
    ax.add_patch(Rectangle((x0 + SEAT_DEPTH_M - _BACK, y0), _BACK, SEAT_WIDTH_M, fc=TEAL))


def _plan(ax: Axes) -> None:
    """Interior plan: body outline, cabin walls, doors, seats, panel, baggage bay."""
    xs = np.linspace(0.0, 9.7, 200)
    hw = np.interp(xs, _ST[:, 0], _ST[:, 1])
    ax.fill(np.r_[xs, xs[::-1]], np.r_[hw, -hw[::-1]], color="#EEF2F6", ec=NAVY, lw=1.0)
    cx0, cx1 = CABIN_X_M
    half = 0.5 * CABIN_WIDTH_M
    ax.add_patch(Rectangle((cx0, -half), cx1 - cx0, CABIN_WIDTH_M, fc="white", ec=TEAL, lw=1.2))
    for s in (-1, 1):
        ax.plot([CABIN_DOOR_M[0], CABIN_DOOR_M[1]], [s * half] * 2, color=ORANGE, lw=4)
        ax.text(
            0.5 * sum(CABIN_DOOR_M[:2]),
            s * (half + 0.12),
            "door",
            ha="center",
            va="bottom" if s > 0 else "top",
            fontsize=8.5,
            color=ORANGE,
        )
        _seat_plan(ax, CREW_STATION_X_M, s * PILOT_SEAT_Y_M)
    for xr in SEAT_ROW_X_M:
        for yc in SEAT_COLUMN_Y_M:
            _seat_plan(ax, xr, yc)
    ax.plot([INSTRUMENT_PANEL_X_M] * 2, [-0.8, 0.8], color=NAVY, lw=3)
    bx0, bx1, bhw, _, _ = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, -bhw), bx1 - bx0, 2 * bhw, fill=False, ec=ORANGE, ls="--"))
    ax.text(
        0.5 * (bx0 + bx1), 0, "baggage\nbay", ha="center", va="center", fontsize=8.5, color=ORANGE
    )
    inner = min(abs(y) for y in SEAT_COLUMN_Y_M) - 0.5 * SEAT_WIDTH_M
    gap_x = 0.5 * (SEAT_ROW_X_M[1] + SEAT_ROW_X_M[2])  # between rows 2 and 3, inside the aisle
    _dim(ax, (gap_x, -inner), (gap_x, inner), f"aisle {mm(2 * inner)}")
    _dim(ax, (cx0, -half - 0.55), (cx1, -half - 0.55), f"cabin {mm(cx1 - cx0)}")
    _dim(
        ax,
        (SEAT_ROW_X_M[2], half + 0.25),
        (SEAT_ROW_X_M[3], half + 0.25),
        f"seat pitch {mm(SEAT_ROW_X_M[3] - SEAT_ROW_X_M[2])}",
    )
    _dim(ax, (cx0 - 0.25, -half), (cx0 - 0.25, half), f"width\n{mm(CABIN_WIDTH_M)}", left=True)
    x_ordinates(
        ax,
        [
            (INSTRUMENT_PANEL_X_M, -0.8, "panel"),
            (CREW_STATION_X_M, -PILOT_SEAT_Y_M, "crew seat"),
            (cx0, -half, "cabin fwd wall"),
            (CABIN_DOOR_M[0], -half, "door fwd"),
            *((x, -1.16, f"row {i} seat centre") for i, x in enumerate(SEAT_ROW_X_M, 1)),
            (CABIN_DOOR_M[1], -half, "door aft"),
            (cx1, -half, "cabin aft wall"),
            (bx0, -bhw, "bay fwd"),
            (bx1, -bhw, "bay aft"),
        ],
        base=-2.2,
    )
    z_ordinates(
        ax,
        [
            (CREW_STATION_X_M, PILOT_SEAT_Y_M, "crew seat"),
            *((SEAT_ROW_X_M[-1], y, "seat column") for y in SEAT_COLUMN_Y_M if y > 0),
            (cx1, half, "cabin wall"),
        ],
        x_text=10.0,
        left=False,
        gap=0.3,
    )
    ax.set_xlim(0.0, 11.6)
    ax.set_ylim(-4.6, 2.4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(
        f"Plan, x and y in mm (y to starboard +); every seat {mm(SEAT_WIDTH_M)} wide × "
        f"{mm(SEAT_DEPTH_M)} deep, backrest aft",
        loc="left",
        color=GREY,
    )


def _section(ax: Axes) -> None:
    """Cross-section looking aft through a seat row: walls, doors, seats, aisle."""
    half, floor = 0.5 * CABIN_WIDTH_M, CABIN_FLOOR_Z_M
    top = floor + CABIN_HEIGHT_M
    door_top = floor + CABIN_DOOR_M[2]
    ax.plot([-half, half], [floor, floor], color=NAVY, lw=2)
    ax.plot([-half, half], [top, top], color=NAVY, lw=1.2)
    for s in (-1, 1):
        ax.plot([s * half] * 2, [door_top, top], color=NAVY, lw=1.2)
        ax.plot([s * half] * 2, [floor, door_top], color=ORANGE, lw=4)
    for yc in SEAT_COLUMN_Y_M:
        y0 = yc - 0.5 * SEAT_WIDTH_M
        ax.add_patch(
            Rectangle((y0, floor), SEAT_WIDTH_M, SEAT_CUSHION_HEIGHT_M, fc=_SEAT_FILL, ec=TEAL)
        )
        ax.add_patch(
            Rectangle(
                (y0, floor + SEAT_CUSHION_HEIGHT_M),
                SEAT_WIDTH_M,
                SEAT_BACK_HEIGHT_M - SEAT_CUSHION_HEIGHT_M,
                fill=False,
                ec=TEAL,
                ls=":",
            )
        )
    inner = min(abs(y) for y in SEAT_COLUMN_Y_M) - 0.5 * SEAT_WIDTH_M
    y_out = max(SEAT_COLUMN_Y_M) + 0.5 * SEAT_WIDTH_M
    _dim(ax, (-inner, floor + 1.45), (inner, floor + 1.45), f"aisle {mm(2 * inner)}")
    _dim(ax, (-half, top + 0.15), (half, top + 0.15), f"cabin width {mm(CABIN_WIDTH_M)}")
    _dim(
        ax, (y_out - SEAT_WIDTH_M, floor - 0.38), (y_out, floor - 0.38), f"seat {mm(SEAT_WIDTH_M)}"
    )
    _dim(
        ax,
        (-half - 0.15, floor),
        (-half - 0.15, door_top),
        f"door\n{mm(CABIN_DOOR_M[2])}",
        left=True,
    )
    z_ordinates(
        ax,
        [
            (half, floor, "floor"),
            (
                half,
                floor + SEAT_CUSHION_HEIGHT_M,
                f"cushion top (floor + {mm(SEAT_CUSHION_HEIGHT_M)})",
            ),
            (half, floor + SEAT_BACK_HEIGHT_M, f"headrest top (floor + {mm(SEAT_BACK_HEIGHT_M)})"),
            (half, door_top, f"door top (floor + {mm(CABIN_DOOR_M[2])})"),
            (half, top, f"ceiling (floor + {mm(CABIN_HEIGHT_M)})"),
        ],
        x_text=half + 0.45,
        left=False,
    )
    for y in SEAT_COLUMN_Y_M:
        ax.text(y, floor - 0.75, mm(y), ha="center", fontsize=8.5, color=NAVY)
    ax.text(0, floor - 1.0, "seat column centres y", ha="center", fontsize=8.5, color=GREY)
    ax.set_xlim(-2.3, 4.6)
    ax.set_ylim(floor - 1.15, top + 0.4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Section looking aft at a seat row", loc="left", color=GREY)


def fig_cad_cabin(data: dict[str, Any], path: Path) -> Path:
    """Cabin interior: dimensioned plan view and cross-section, labels in mm."""
    fig, (plan, sec) = plt.subplots(1, 2, figsize=(16.0, 6.4), width_ratios=(1.7, 1.0))
    _plan(plan)
    _section(sec)
    unit_note(fig)
    return save(fig, path)
