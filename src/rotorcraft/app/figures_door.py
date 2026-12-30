"""Aft-door surround: side view of the reinforced opening and frame F4 seen from aft.

Geometry in m, labels in mm. Members and frame stations come from ``common.constants``, the loads
from the ``door_surround`` block of ``review.json``.
"""

from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Rectangle

from rotorcraft.app.figures_cad_sheet import (
    LABEL_PT,
    dim,
    mm,
    note,
    sheet,
    unit_note,
    view,
    x_ordinates,
    z_ordinates,
)
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    DOOR_EDGE_FRAME_X_M,
    DOOR_FRAME_LEG_Y_M,
    DOOR_HEAD_GAP_M,
    DOOR_HEADER_Y_M,
    DOOR_MEMBERS_MM,
    F4_ROOF_BEAM_Z_M,
    FUSELAGE_STATIONS_M,
    MGB_MOUNT_Y_M,
    SECTION_CORNER_RATIO,
    STRUCTURE_FRAMES_M,
)

__all__ = ["DOOR_SCALE", "fig_door_surround"]

DOOR_SCALE = 35  # drawing scale 1:n on paper
_X = {f"F{i}": x for i, (x, _) in enumerate(STRUCTURE_FRAMES_M, 1)}
_SIZE = {name: [v / 1000.0 for v in size] for name, size in DOOR_MEMBERS_MM.items()}  # m
_FLOOR = CABIN_FLOOR_Z_M
_HEAD = _FLOOR + CABIN_DOOR_M[2] + DOOR_HEAD_GAP_M  # underside of the header
_BELOW = 0.42  # drawn length of the lower part of F4 below the floor
_COUNT = {10: "Ten"}[len(STRUCTURE_FRAMES_M)]  # number of main frames in words


def _box(ax: Axes, x: float, z: float, w: float, h: float, color: str) -> None:
    ax.add_patch(Rectangle((x, z), w, h, fc=color, ec=NAVY, lw=1.0, alpha=0.85))


def _side(ax: Axes, loads: dict[str, Any]) -> None:
    """Door opening with edge frames F4A and F5, header, sill, F4 and the loads per side."""
    x0, x1, clear = CABIN_DOOR_M
    xa, xb, leg = DOOR_EDGE_FRAME_X_M, _X["F5"], _SIZE["edge_leg"][0]  # leg depth along x
    depth = _SIZE["header"][0]
    ax.add_patch(Rectangle((x0, _FLOOR), x1 - x0, clear, fc="#EAF1F6", ec=GREY, ls="--"))
    for x in (xa, xb):
        _box(ax, x - leg / 2, _FLOOR - 0.2, leg, _HEAD + depth - _FLOOR + 0.2, TEAL)
    _box(ax, xa, _HEAD, xb - xa, depth, ORANGE)
    _box(ax, xa, _FLOOR - _SIZE["sill"][0], xb - xa, _SIZE["sill"][0], ORANGE)
    f4 = _SIZE["f4_roof"][1]
    _box(ax, _X["F4"] - f4 / 2, F4_ROOF_BEAM_Z_M[0], f4, _SIZE["f4_roof"][0], RED)
    _box(ax, _X["F4"] - f4 / 2, _FLOOR - _BELOW, f4, _BELOW - _SIZE["sill"][0], RED)
    for x, newton, up in (
        (_X["F4"], loads["f4_load_n"] / 2.0, True),
        (xa, loads["forward_reaction_n"], False),
        (xb, loads["aft_reaction_n"], False),
    ):
        ends = ((x, 3.4), (x, 3.2)) if up else ((x, 3.2), (x, 3.4))
        ax.annotate("", *ends, arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 1.2})
        ax.text(x, 3.43, f"{newton / 1000.0:.0f} kN", ha="center", fontsize=LABEL_PT, color=NAVY)
    dim(ax, (x0, 1.75), (x1, 1.75), f"door {mm(x1 - x0)}")
    dim(ax, (x0 + 0.13, _FLOOR), (x0 + 0.13, _FLOOR + clear), mm(clear), at=0.6)
    low = _FLOOR - 0.2
    marks = [(xa, low, "F4A"), (x0, _FLOOR, "door front"), (_X["F4"], _FLOOR - _BELOW, "F4")]
    x_ordinates(ax, [*marks, (x1, _FLOOR, "door aft"), (xb, low, "F5")], base=0.85)
    heights = [(xa, _FLOOR, "floor"), (x0, _FLOOR + clear, "door top"), (xa, _HEAD, "header")]
    z_ordinates(ax, heights, base=6.55, left=True)


def _roof_line(inset: float) -> tuple[np.ndarray, np.ndarray]:
    """Cabin section from the port to the starboard leg over the roof, ``inset`` inside the skin."""
    _, a, belly, top = next(row for row in FUSELAGE_STATIONS_M if row[0] >= _X["F4"])
    r = SECTION_CORNER_RATIO * min(a, (top - belly) / 2)
    arc = np.linspace(0.0, np.pi / 2, 30)
    y = a - r + (r - inset) * np.cos(arc)
    z = top - r + (r - inset) * np.sin(arc)
    return np.concatenate((-y, y[::-1])), np.concatenate((z, z[::-1]))


def _front(ax: Axes) -> None:
    """Frame F4 from aft: roof beam, headers, lower part; edge frames dashed, skin grey."""
    lo, hi = F4_ROOF_BEAM_Z_M
    skin_y, skin_z = _roof_line(0.0)
    corner = float(skin_z[0])  # where the rounded roof corner starts
    low = _FLOOR - _BELOW
    ax.plot([skin_y[0], *skin_y, skin_y[-1]], [low, *skin_z, low], color=GREY)
    _box(ax, -DOOR_HEADER_Y_M, lo, 2 * DOOR_HEADER_Y_M, hi - lo, RED)
    width, leg = _SIZE["header"][1], _SIZE["edge_leg"][1]
    for sign in (-1.0, 1.0):
        _box(ax, sign * DOOR_HEADER_Y_M - width / 2, _HEAD, width, _SIZE["header"][0], ORANGE)
        y_leg = sign * DOOR_FRAME_LEG_Y_M
        ax.add_patch(
            Rectangle((y_leg - leg / 2, _FLOOR), leg, corner - _FLOOR, fc="none", ec=TEAL, ls="--")
        )
        mount = (sign * MGB_MOUNT_Y_M, hi)
        ax.annotate("", (mount[0], hi + 0.23), mount,
                    arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 1.2})  # fmt: skip
        _box(ax, y_leg - leg / 2, low, leg, _BELOW, RED)
    ax.plot(*_roof_line(_SIZE["edge_roof"][0]), color=TEAL, ls="--", lw=1.0)
    ax.plot([-DOOR_FRAME_LEG_Y_M, DOOR_FRAME_LEG_Y_M], [_FLOOR] * 2, color=NAVY, lw=2)
    note(ax, 0, 3.47, "gearbox mounts", bbox=None)
    note(ax, 0, lo - 0.1, "F4 roof beam", RED, bbox=None)
    note(ax, 0, 2.1, "no F4\nside legs:\nopen door", GREY, bbox=None)
    note(ax, 0, _FLOOR - 0.22, "F4 lower part", RED, bbox=None)
    dim(ax, (0.6, _FLOOR), (0.6, lo), f"headroom {mm(lo - _FLOOR)}")
    parts = ((MGB_MOUNT_Y_M, hi), (DOOR_HEADER_Y_M, _HEAD), (DOOR_FRAME_LEG_Y_M, low))
    x_ordinates(ax, [(s * y, z, "y") for s in (-1, 1) for y, z in parts], base=0.85)


def fig_door_surround(data: dict[str, Any], path: Path) -> Path:
    """Door surround 1:35: side view with the loads per side and the F4 section from aft."""
    fig = sheet(165.0, 118.0)
    heights = (0.85, 3.5)
    side = view(fig, (23.0, 31.0), DOOR_SCALE, (6.55, 7.8), heights, "Side view, either side")
    _side(side, data["door_surround"])
    front = view(fig, (69.0, 31.0), DOOR_SCALE, (-1.5, 1.5), heights, "Frame F4, from aft")
    _front(front)
    fig.text(
        0.0,
        0.04,  # clear of the station labels above, also with a wider fallback font
        f"{_COUNT} main frames plus door edge frame F4A. "
        "Teal: F4A and F5. Orange: header and sill. Red: F4. Grey: skin.",
        fontsize=LABEL_PT,
        color=GREY,
    )
    unit_note(fig)
    return save(fig, path)
