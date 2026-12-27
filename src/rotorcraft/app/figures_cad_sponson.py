"""Dimensioned sponson drawing for the CAD hand-over document (geometry in m, labels in mm).

Plan and side view of the starboard sponson (skin lines of ``core.skin``) with the fuel cell, the
stowed float pack, the gas bottle and the main wheel extended and stowed (it retracts aft), and a
section through the fuel cell. Values are the ``common.constants`` layout and the ``review.json``
packaging block.
"""

from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import BoxStyle, Circle, FancyBboxPatch, Polygon, Rectangle

from rotorcraft.app.cad_tables_skin import cell_front_m
from rotorcraft.app.figures_cad_sheet import (
    BODY,
    PART,
    dim,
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
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_CELL_CORNER_RADIUS_M,
    FUEL_CELL_NOSE_TAPER,
    FUEL_TANK_BOX_M,
    FUEL_X_M,
    MAIN_GEAR_STRUT_RADIUS_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    SPONSON_BOX_M,
    SPONSON_SKIN_X_M,
    WHEEL_RADIUS_M,
)
from rotorcraft.core.packaging import float_bay_x_m
from rotorcraft.core.skin import body_lines, body_skin, sponson_lines, sponson_skin

__all__ = ["SPONSON_SCALE", "fig_cad_sponson"]

SPONSON_SCALE = 30  # drawing scale 1:n on paper
_CELL, _FLOAT, _BOTTLE = "#FBE3CF", "#F5E6A8", "#D3D9E0"
_BOX_X0, _, _Y0, _Y1, _Z0, _Z1 = SPONSON_BOX_M  # full section
_X0, _XA, _XB, _X1 = SPONSON_SKIN_X_M  # nose tip, full section from and to, tail edge
_SKIN_X = skin_stations(SPONSON_SKIN_X_M, 20, 0.05)
_LEFT, _RIGHT = 4.62, 10.08  # x range of the views, m
_GROUND = (_LEFT, 8.9)  # the section view stands below the aft part
_TX0, _TX1, _TY0, _TY1, _TZ0, _TZ1 = FUEL_TANK_BOX_M
_X_FULL = _BOX_X0 + FUEL_CELL_NOSE_TAPER[0]  # end of the front taper of the cell
_WHEEL_Y = 0.5 * MAIN_GEAR_TRACK_M
_WHEEL_W = 0.20  # tyre width, drawing only (same as the render model)
_STRUT = 2.0 * MAIN_GEAR_STRUT_RADIUS_M


def _contents(ax: Axes, cell: tuple[float, float], plan: bool) -> None:
    """Skin, fuel cell, float pack and gas bottle in the plan or side view."""
    outer, bottom, top = sponson_lines(_SKIN_X)
    low, high = (body_lines(_SKIN_X)[0], outer) if plan else (bottom, top)
    ax.fill(np.r_[_SKIN_X, _SKIN_X[::-1]], np.r_[low, high[::-1]], fc=BODY, ec=NAVY, lw=1.4)
    middle, half = 0.5 * (cell[0] + cell[1]), 0.5 * (cell[1] - cell[0])
    front = 0.5 * cell_front_m()[0 if plan else 1]
    side = [(_TX0, front), (_X_FULL, half), (_TX1, half)]
    outline = [(x, middle + h) for x, h in side] + [(x, middle - h) for x, h in reversed(side)]
    ax.add_patch(Polygon(outline, fc=_CELL, ec=ORANGE, lw=1.2))
    fx0, fx1 = float_bay_x_m()
    ax.add_patch(Rectangle((fx0, cell[0]), fx1 - fx0, cell[1] - cell[0], fc=_FLOAT, ec=GREY))
    b0, b1 = FLOAT_BOTTLE_Y_M if plan else FLOAT_BOTTLE_Z_M
    x0, x1 = FLOAT_BOTTLE_X_M
    ax.add_patch(Rectangle((x0, b0), x1 - x0, b1 - b0, fc=_BOTTLE, ec=GREY))
    note(ax, 0.5 * (_TX0 + _TX1), middle, "fuel cell", ORANGE, bbox=None)
    label_at = FLOAT_BOTTLE_Y_M[0] + 0.12 if plan else middle  # clear of the wheel in plan
    note(ax, 0.5 * (fx0 + fx1), label_at, "float\npack", bbox=None)


def _plan(ax: Axes, stowed: list[float]) -> None:
    """Plan view of the starboard sponson: y ordinates of the skin, cell, bottle and wheel."""
    _contents(ax, (_TY0, _TY1), plan=True)
    half = 0.5 * _WHEEL_W
    for x0, x1, ls in (
        (MAIN_GEAR_X_M - WHEEL_RADIUS_M, MAIN_GEAR_X_M + WHEEL_RADIUS_M, "-"),
        (stowed[0], stowed[1], "--"),
    ):
        box = Rectangle((x0, _WHEEL_Y - half), x1 - x0, _WHEEL_W, fill=False, ec=TEAL, ls=ls)
        ax.add_patch(box)
    note(ax, 0.5 * sum(FLOAT_BOTTLE_X_M), FLOAT_BOTTLE_Y_M[0] + 0.12, "gas\nbottle", bbox=None)
    z_ordinates(
        ax,
        [
            (_X_FULL, _Y0, "sponson inner side"),
            (_X_FULL, _TY0, "cell inner side"),
            (_X_FULL, _TY1, "cell outer side"),
            (_X_FULL, _Y1, "sponson outer side"),
        ],
        base=_LEFT,
        left=True,
    )
    z_ordinates(
        ax,
        [
            (FLOAT_BOTTLE_X_M[1], FLOAT_BOTTLE_Y_M[0], "bottle inner end"),
            (stowed[1], _WHEEL_Y, "wheel centre"),
            (FLOAT_BOTTLE_X_M[1], FLOAT_BOTTLE_Y_M[1], "bottle outer end"),
        ],
        base=_RIGHT,
        left=False,
    )


def _side(ax: Axes, stowed: list[float]) -> None:
    """Side view: x and z of every part, main wheel down and stowed."""
    _contents(ax, (_TZ0, _TZ1), plan=False)
    x0, x1, z0, z1 = stowed
    centre = (0.5 * (x0 + x1), 0.5 * (z0 + z1))
    top, down = (MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M), (MAIN_GEAR_X_M, WHEEL_RADIUS_M)
    ax.add_patch(Circle(down, WHEEL_RADIUS_M, fc="white", ec=TEAL, lw=1.6))
    ax.add_patch(Circle(centre, WHEEL_RADIUS_M, fill=False, ec=TEAL, lw=1.6, ls="--"))
    ax.add_patch(Rectangle((MAIN_GEAR_X_M - _STRUT / 2, WHEEL_RADIUS_M), _STRUT,
                           top[1] - WHEEL_RADIUS_M, fc="white", ec=TEAL))  # fmt: skip
    ax.plot(*zip(top, centre, strict=True), color=TEAL, ls="--", lw=1.2)
    ax.plot(*top, "o", color=TEAL, ms=6)
    ax.annotate("", (centre[0] - 0.05, centre[1] - 0.12), (down[0] + 0.12, down[1]),
                arrowprops={"arrowstyle": "->", "color": TEAL, "lw": 1.3,
                            "connectionstyle": "arc3,rad=0.35"})  # fmt: skip
    note(ax, centre[0], centre[1] + 0.17, "stowed", TEAL, bbox=None)
    note(ax, down[0] - 0.18, down[1], "down", TEAL, bbox=None)
    ax.plot(_GROUND, [0.0, 0.0], color=GREY, lw=0.8)
    x_ordinates(
        ax,
        [
            (_X0, 0.5 * (_Z0 + _Z1), "sponson front"),
            (_TX0, _TZ0 + 0.1, "cell front"),
            (_X_FULL, _TZ0, "cell taper end"),
            (_XA, _Z0, "full section from"),
            (_TX1, _TZ0, "cell aft, floats front"),
            (float_bay_x_m()[1], _TZ0, "floats aft"),
            (MAIN_GEAR_X_M, 0.0, "main wheel, trunnion"),
            (x0, centre[1], "stowed wheel front"),
            (_XB, _Z0, "full section to"),
            (x1, centre[1], "stowed wheel aft"),
        ],
        base=-0.08,
    )
    above = [(x, FLOAT_BOTTLE_Z_M[1], "bottle") for x in FLOAT_BOTTLE_X_M]
    x_ordinates(ax, [*above, (_X1, 0.5 * (_Z0 + _Z1), "sponson aft")], 1.6, up=True)
    z_ordinates(
        ax,
        [
            (_LEFT, 0.0, "ground line"),
            (_X_FULL, _Z0, "sponson bottom"),
            (_X_FULL, _TZ0, "cell bottom"),
            (_X_FULL, _TZ1, "cell top"),
            (_X_FULL, _Z1, "sponson top"),
        ],
        base=_LEFT,
        left=True,
    )
    z_ordinates(
        ax,
        [
            (MAIN_GEAR_X_M, WHEEL_RADIUS_M, "axle, wheel down"),
            (centre[0], z0, "stowed bottom"),
            (MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M, "trunnion"),
            (FLOAT_BOTTLE_X_M[1], FLOAT_BOTTLE_Z_M[0], "bottle bottom"),
            (centre[0], z1, "stowed top"),
            (FLOAT_BOTTLE_X_M[1], FLOAT_BOTTLE_Z_M[1], "bottle top"),
        ],
        base=_RIGHT,
        left=False,
    )


def _section(ax: Axes) -> None:
    """Full section with the fuel cell and the body skin beside it: y from the centreline."""
    ax.fill(*sponson_skin(FUEL_X_M, 31)[0, :, 1:].T, fc=BODY, ec=NAVY, lw=1.4)
    ax.fill(*body_skin(FUEL_X_M, 31)[0, :, 1:].T, fc=PART, ec=NAVY, lw=1.4)
    note(ax, 1.2, 1.2, "body", bbox=None)
    corners = BoxStyle("round", pad=0.0, rounding_size=FUEL_CELL_CORNER_RADIUS_M)
    ax.add_patch(FancyBboxPatch((_TY0, _TZ0), _TY1 - _TY0, _TZ1 - _TZ0, corners,
                                fc=_CELL, ec=ORANGE, lw=1.2))  # fmt: skip
    dim(ax, (_Y0, _Z1 + 0.05), (_Y1, _Z1 + 0.05), mm(_Y1 - _Y0), (0.0, 7.0))
    dim(ax, (_TY0, 1.2), (_TY1, 1.2), f"cell {mm(_TY1 - _TY0)}")
    dim(ax, (1.55, _TZ0), (1.55, _TZ1), mm(_TZ1 - _TZ0), at=0.3)
    x_ordinates(ax, [(y, _Z0, "y") for y in (_Y0, _TY0, _TY1, _Y1)], base=0.52)


def fig_cad_sponson(data: dict[str, Any], path: Path) -> Path:
    """Starboard sponson 1:30: plan and side view on one x scale, section through the cell."""
    stowed = data["packaging"]["main_wheel_stowed_box_m"]
    fig = sheet(257.0, 168.0)
    span = (_LEFT, _RIGHT)
    plan = view(fig, (36.0, 131.0), SPONSON_SCALE, span, (1.2, 2.17),
                "Plan view, starboard (port mirrored)")  # fmt: skip
    _plan(plan, stowed)
    side = view(
        fig, (36.0, 48.0), SPONSON_SCALE, span, (-0.08, 1.55), "Side view, wheel retracts aft"
    )
    _side(side, stowed)
    scale_bar(side, 6.0, 0.2, 0.5)
    section = view(
        fig, (205.0, 14.0), SPONSON_SCALE, (1.05, 2.2), (0.52, 1.62), f"Section x {mm(FUEL_X_M)}"
    )
    _section(section)
    unit_note(fig)
    return save(fig, path)
