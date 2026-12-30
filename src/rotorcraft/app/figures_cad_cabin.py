"""Dimensioned cabin interior for the CAD hand-over document (geometry in m, labels in mm).

Plan view and inboard side view of the cockpit, cabin and baggage bay on one x scale, a
cross-section through a seat row and one seat. Values are the ``common.constants`` layout used by
the weight model and the renders.
"""

from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Rectangle

from rotorcraft.app.figures_cad_sheet import (
    BODY,
    LABEL_PT,
    dim,
    half_section,
    mm,
    note,
    scale_bar,
    sheet,
    skin_stations,
    unit_note,
    view,
    x_ordinates,
    z_ordinates,
)
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    CREW_STATION_X_M,
    DOOR_MEMBERS_MM,
    F4_ROOF_BEAM_Z_M,
    INSTRUMENT_PANEL_HALF_WIDTH_M,
    INSTRUMENT_PANEL_X_M,
    INSTRUMENT_PANEL_Z_M,
    PILOT_SEAT_Y_M,
    SEAT_BACK_HEIGHT_M,
    SEAT_COLUMN_Y_M,
    SEAT_CUSHION_HEIGHT_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
    STRUCTURE_FRAMES_M,
)
from rotorcraft.core.skin import body_lines

__all__ = ["CABIN_SCALE", "SEAT_SCALE", "fig_cad_cabin"]

CABIN_SCALE, SEAT_SCALE = 60, 20  # drawing scales 1:n on paper
_SEAT_FILL = "#D6E8EA"
_BACK = 0.10  # backrest thickness in the drawing, m
_BODY_X = skin_stations((0.0, 0.9, 9.3), 20, 0.05)  # drawn part of the body, m
_HALF = 0.5 * CABIN_WIDTH_M
_CEILING, _DOOR_TOP = CABIN_FLOOR_Z_M + CABIN_HEIGHT_M, CABIN_FLOOR_Z_M + CABIN_DOOR_M[2]
_AISLE = min(abs(y) for y in SEAT_COLUMN_Y_M) - 0.5 * SEAT_WIDTH_M  # half-width, m


def _seat_plan(ax: Axes, x: float, y: float) -> None:
    """Seat footprint (centre x, y), occupant facing forward, backrest aft."""
    x0, y0 = x - 0.5 * SEAT_DEPTH_M, y - 0.5 * SEAT_WIDTH_M
    ax.add_patch(Rectangle((x0, y0), SEAT_DEPTH_M, SEAT_WIDTH_M, fc=_SEAT_FILL, ec=TEAL))
    ax.add_patch(Rectangle((x0 + SEAT_DEPTH_M - _BACK, y0), _BACK, SEAT_WIDTH_M, fc=TEAL))


def _seat_side(ax: Axes, x: float) -> None:
    """Seat from the side: cushion block from the floor and the backrest up to the headrest top."""
    x0, z0 = x - 0.5 * SEAT_DEPTH_M, CABIN_FLOOR_Z_M
    ax.add_patch(Rectangle((x0, z0), SEAT_DEPTH_M, SEAT_CUSHION_HEIGHT_M, fc=_SEAT_FILL, ec=TEAL))
    back = (x0 + SEAT_DEPTH_M - _BACK, z0 + SEAT_CUSHION_HEIGHT_M)
    ax.add_patch(Rectangle(back, _BACK, SEAT_BACK_HEIGHT_M - SEAT_CUSHION_HEIGHT_M, fc=TEAL))


def _plan(ax: Axes) -> None:
    """Interior plan: body outline, cabin walls, doors, seats, panel, baggage bay."""
    hw = body_lines(_BODY_X)[0]
    ax.fill(np.r_[_BODY_X, _BODY_X[::-1]], np.r_[hw, -hw[::-1]], fc=BODY, ec=NAVY, lw=1.0)
    cx0, cx1 = CABIN_X_M
    ax.add_patch(Rectangle((cx0, -_HALF), cx1 - cx0, CABIN_WIDTH_M, fc="white", ec=TEAL, lw=1.2))
    for s in (-1, 1):
        ax.plot(CABIN_DOOR_M[:2], [s * _HALF] * 2, color=ORANGE, lw=4, solid_capstyle="butt")
        _seat_plan(ax, CREW_STATION_X_M, s * PILOT_SEAT_Y_M)
    for xr in SEAT_ROW_X_M:
        for yc in SEAT_COLUMN_Y_M:
            _seat_plan(ax, xr, yc)
    half = INSTRUMENT_PANEL_HALF_WIDTH_M
    ax.plot([INSTRUMENT_PANEL_X_M] * 2, [-half, half], color=NAVY, lw=3)
    bx0, bx1, bhw, _, _ = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, -bhw), bx1 - bx0, 2 * bhw, fill=False, ec=ORANGE, ls="--"))
    ax.text(0.5 * (bx0 + bx1), 0.0, "baggage\nbay", ha="center", va="center", color=ORANGE,
            fontsize=LABEL_PT)  # fmt: skip
    ax.plot([-0.2, bx0], [0.0, 0.0], color=GREY, lw=0.7, ls="-.")
    door_x = 0.5 * sum(CABIN_DOOR_M[:2])
    ax.text(door_x, _HALF + 0.17, "door", ha="center", va="bottom", fontsize=LABEL_PT, color=ORANGE)
    dim(ax, (SEAT_ROW_X_M[1], 1.62), (SEAT_ROW_X_M[2], 1.62),
        f"seat pitch {mm(SEAT_ROW_X_M[1] - SEAT_ROW_X_M[0])}", (0.0, 8.0))  # fmt: skip
    gap_x = 0.5 * (SEAT_ROW_X_M[1] + SEAT_ROW_X_M[2])
    dim(ax, (gap_x, -_AISLE), (gap_x, _AISLE), f"aisle {mm(2 * _AISLE)}", (0.0, 0.0))
    x_ordinates(
        ax,
        [
            (0.0, 0.0, "nose tip"),
            (INSTRUMENT_PANEL_X_M, -INSTRUMENT_PANEL_HALF_WIDTH_M, "instrument panel"),
            (CREW_STATION_X_M, -PILOT_SEAT_Y_M, "crew seat centre"),
            (cx0, -_HALF, "cabin front wall"),
            *((x, min(SEAT_COLUMN_Y_M), f"row {i} centre") for i, x in enumerate(SEAT_ROW_X_M, 1)),
            (CABIN_DOOR_M[0], -_HALF, "door front edge"),
            (CABIN_DOOR_M[1], -_HALF, "door aft edge"),
            (cx1, -_HALF, "cabin aft wall"),
            (bx0, -bhw, "bay front"),
            (bx1, -bhw, "bay aft"),
        ],
        base=-1.75,
    )
    crew = CREW_STATION_X_M, PILOT_SEAT_Y_M
    y_marks = [(*crew, "crew seat"), (cx0, _HALF, "cabin wall"), (-0.2, 0.0, "centreline")]
    y_marks += [(SEAT_ROW_X_M[0], y, "seat column") for y in SEAT_COLUMN_Y_M if y > 0.0]
    z_ordinates(ax, y_marks, base=-0.35, left=True)


def _side(ax: Axes) -> None:
    """Inboard side view: floor, ceiling, seats, door opening, baggage bay and panel."""
    _, belly, top = body_lines(_BODY_X)
    ax.fill(np.r_[_BODY_X, _BODY_X[::-1]], np.r_[top, belly[::-1]], fc=BODY, ec=NAVY, lw=1.0)
    cx0, cx1 = CABIN_X_M
    ax.add_patch(
        Rectangle((cx0, CABIN_FLOOR_Z_M), cx1 - cx0, CABIN_HEIGHT_M, fc="white", ec=TEAL, lw=1.2)
    )
    for xr in (CREW_STATION_X_M, *SEAT_ROW_X_M):
        _seat_side(ax, xr)
    dx0, dx1, dh = CABIN_DOOR_M
    ax.add_patch(Rectangle((dx0, CABIN_FLOOR_Z_M), dx1 - dx0, dh, fill=False, ec=ORANGE, lw=1.4))
    bx0, bx1, _, bz0, bz1 = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, fill=False, ec=ORANGE, ls="--"))
    ax.text(0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1), "baggage bay", ha="center", va="center",
            fontsize=LABEL_PT, color=ORANGE)  # fmt: skip
    ax.plot([INSTRUMENT_PANEL_X_M] * 2, INSTRUMENT_PANEL_Z_M, color=NAVY, lw=3)
    dim(ax, (cx0, 2.88), (cx1, 2.88), f"cabin {mm(cx1 - cx0)}", at=0.4)
    dim(ax, (dx0, 1.6), (dx1, 1.6), "")
    ax.text(0.5 * (dx0 + dx1), 1.65, f"door {mm(dx1 - dx0)}", ha="center", va="bottom",
            fontsize=LABEL_PT, color=NAVY)  # fmt: skip
    (lo, hi), width = F4_ROOF_BEAM_Z_M, DOOR_MEMBERS_MM["f4_roof"][1] / 1000.0
    frame_f4 = STRUCTURE_FRAMES_M[3][0]
    ax.add_patch(Rectangle((frame_f4 - width / 2, lo), width, hi - lo, fc=ORANGE, ec=NAVY, lw=0.8))
    z_ordinates(
        ax,
        [
            (cx0, CABIN_FLOOR_Z_M, "floor"),
            (CREW_STATION_X_M, CABIN_FLOOR_Z_M + SEAT_CUSHION_HEIGHT_M, "cushion top"),
            (CREW_STATION_X_M + 0.2, CABIN_FLOOR_Z_M + SEAT_BACK_HEIGHT_M, "headrest top"),
            (dx0, _DOOR_TOP, "door top"),
            (cx0, _CEILING, "ceiling"),
        ],
        base=-0.35,
        left=True,
    )
    z_ordinates(ax, [(bx1, bz0, ""), (bx1, bz1, "")], base=9.45, left=False)


def _section(ax: Axes) -> None:
    """Cross-section through seat row 3 seen from aft: skin, walls, floor, seats and aisle."""
    row = SEAT_ROW_X_M[2]
    y, z = half_section(*(float(v[0]) for v in body_lines(row)))
    ax.fill(np.r_[y, -y[::-1]], np.r_[z, z[::-1]], fc=BODY, ec=NAVY, lw=1.0, clip_on=False)
    corner = (-_HALF, CABIN_FLOOR_Z_M)
    ax.add_patch(Rectangle(corner, CABIN_WIDTH_M, CABIN_HEIGHT_M, fill=False, ec=TEAL, lw=1.2))
    for yc in SEAT_COLUMN_Y_M:
        y0 = yc - 0.5 * SEAT_WIDTH_M
        cushion = (y0, CABIN_FLOOR_Z_M)
        ax.add_patch(
            Rectangle(cushion, SEAT_WIDTH_M, SEAT_CUSHION_HEIGHT_M, fc=_SEAT_FILL, ec=TEAL)
        )
        ax.add_patch(Rectangle(cushion, SEAT_WIDTH_M, SEAT_BACK_HEIGHT_M, fill=False, ec=TEAL))
    dim(ax, (-_HALF, 2.85), (_HALF, 2.85), f"cabin {mm(CABIN_WIDTH_M)}")
    dim(ax, (-_AISLE, 2.05), (_AISLE, 2.05), mm(2 * _AISLE))
    x_ordinates(ax, [(yc, CABIN_FLOOR_Z_M, "y") for yc in SEAT_COLUMN_Y_M], base=0.45)


def _seat(ax: Axes) -> None:
    """One passenger seat from the side with its four dimensions."""
    _seat_side(ax, 0.0)
    half, floor = 0.5 * SEAT_DEPTH_M, CABIN_FLOOR_Z_M
    ax.plot([-0.42, 0.5], [floor, floor], color=NAVY, lw=2)
    dim(ax, (-half, floor - 0.12), (half, floor - 0.12), f"depth {mm(SEAT_DEPTH_M)}", (0.0, -10.0))
    dim(ax, (-half - 0.1, floor), (-half - 0.1, floor + SEAT_CUSHION_HEIGHT_M),
        mm(SEAT_CUSHION_HEIGHT_M))  # fmt: skip
    dim(ax, (half + 0.15, floor), (half + 0.15, floor + SEAT_BACK_HEIGHT_M),
        f"headrest top {mm(SEAT_BACK_HEIGHT_M)}")  # fmt: skip
    note(ax, -0.1, floor + 0.55, f"width {mm(SEAT_WIDTH_M)}")
    ax.annotate("front", (-0.38, floor + 0.9), (-0.08, floor + 0.9), va="center", color=GREY,
                fontsize=LABEL_PT, arrowprops={"arrowstyle": "->", "color": GREY})  # fmt: skip


def fig_cad_cabin(data: dict[str, Any], path: Path) -> Path:
    """Cabin interior: plan, side view and section 1:60, seat 1:20, labels in mm."""
    fig = sheet(257.0, 160.0)
    span = (-0.35, 9.45)
    plan = view(fig, (28.0, 97.0), CABIN_SCALE, span, (-1.75, 1.6), "Plan view")
    _plan(plan)
    side = view(fig, (28.0, 12.0), CABIN_SCALE, span, (0.45, 3.35), "Side view, inside")
    _side(side)
    scale_bar(side, 0.0, 0.42, 1.0)
    section = view(fig, (205.0, 12.0), CABIN_SCALE, (-1.4, 1.4), (0.45, 3.35), "Seat row, from aft")
    _section(section)
    seat = view(fig, (205.0, 74.0), SEAT_SCALE, (-0.42, 0.5), (1.1, 2.7), "Seat, from the side")
    _seat(seat)
    unit_note(fig)
    return save(fig, path)
