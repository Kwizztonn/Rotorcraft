"""Dimensioned sponson drawing for the CAD hand-over document (geometry in m, labels in mm).

Side view of one sponson with the fuel cell, the stowed float pack, the gas bottles, the main
wheel extended and stowed (retracting aft, ADR 0019, 0022, 0024), and a front section through the
fuel-cell centre.
Values are the ``common.constants`` layout and the ``review.json`` packaging block.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, Polygon, Rectangle

from rotorcraft.app.figures_cad import mm, unit_note, x_ordinates, z_ordinates
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_TANK_BOX_M,
    FUEL_X_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    SPONSON_BOX_M,
    SPONSON_NOSE_TAPER,
    SPONSON_TAIL_TAPER,
    WHEEL_RADIUS_M,
)
from rotorcraft.core.packaging import float_bay_x_m

__all__ = ["fig_cad_sponson"]

_LINE = {"fill": False, "lw": 1.1}


def _side(ax: Axes, stowed: list[float]) -> None:
    sx0, sx1, _, _, sz0, sz1 = SPONSON_BOX_M
    tx0, tx1, _, _, tz0, tz1 = FUEL_TANK_BOX_M
    wx0, wx1, wz0, wz1 = stowed
    fx0, fx1 = float_bay_x_m()
    z_mid, x_full = 0.5 * (sz0 + sz1), sx0 + SPONSON_NOSE_TAPER[0]

    def half_height(x: float) -> float:
        nose = (x_full, SPONSON_NOSE_TAPER[2]), (sx1 - SPONSON_TAIL_TAPER[0], SPONSON_TAIL_TAPER[2])
        ratio = np.interp(x, [sx0, nose[0][0], nose[1][0], sx1], [nose[0][1], 1.0, 1.0, nose[1][1]])
        return float(0.5 * (sz1 - sz0) * ratio)

    def profile(xs: tuple[float, ...], gap: float) -> list[tuple[float, float]]:
        up = [(x, z_mid + half_height(x) - gap) for x in xs]
        return up + [(x, 2 * z_mid - z) for x, z in reversed(up)]

    skin = (sx0, x_full, sx1 - SPONSON_TAIL_TAPER[0], sx1)
    ax.add_patch(Polygon(profile(skin, 0.0), closed=True, ec=NAVY, **_LINE))
    cell = profile((tx0, x_full, tx1), tz0 - sz0)
    ax.add_patch(Polygon(cell, closed=True, ec=ORANGE, fc="#FBE3CF", lw=1.0))
    ax.add_patch(Rectangle((fx0, tz0), fx1 - fx0, tz1 - tz0, ec=GREY, fc="#F5E6A8", lw=1.0))
    ax.text(0.5 * (tx0 + tx1), z_mid, "fuel cell", ha="center", va="center", color=ORANGE)
    ax.text(
        0.5 * (fx0 + fx1), z_mid, "float pack", rotation=90, ha="center", va="center", fontsize=8
    )
    bx0, bx1 = FLOAT_BOTTLE_X_M
    bz0, bz1 = FLOAT_BOTTLE_Z_M
    ax.add_patch(Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, ec=GREY, fc="#E3E6EA", lw=1.0))
    ax.annotate(
        "gas bottles",
        (0.5 * (bx0 + bx1), bz1),
        (0.5 * (bx0 + bx1), sz1 + 0.12),
        ha="center",
        fontsize=8,
        arrowprops={"arrowstyle": "-", "color": GREY, "lw": 0.8},
    )
    ax.add_patch(Circle((MAIN_GEAR_X_M, WHEEL_RADIUS_M), WHEEL_RADIUS_M, ec=TEAL, **_LINE))
    ax.add_patch(Rectangle((wx0, wz0), wx1 - wx0, wz1 - wz0, ec=TEAL, ls="--", **_LINE))
    ax.add_patch(Circle((0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1)), WHEEL_RADIUS_M, ec=TEAL, **_LINE))
    ax.annotate(
        "",
        (0.5 * (wx0 + wx1), wz0),
        (MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M),
        arrowprops={
            "arrowstyle": "->",
            "color": TEAL,
            "lw": 1.0,
            "connectionstyle": "arc3,rad=-0.3",
        },
    )
    ax.plot([MAIN_GEAR_X_M, MAIN_GEAR_X_M], [WHEEL_RADIUS_M, MAIN_GEAR_TRUNNION_Z_M], color=TEAL)
    ax.plot([5.0, 9.8], [0.0, 0.0], color=GREY, lw=0.8)
    x_ordinates(
        ax,
        [
            (sx0, sz0, "sponson fwd"),
            (tx0, tz0, "cell fwd"),
            (tx1, tz0, "cell aft / floats fwd"),
            (fx1, tz0, "floats aft"),
            (MAIN_GEAR_X_M, 0.0, "wheel down"),
            (wx0, wz0, "stowed fwd"),
            (wx1, wz0, "stowed aft"),
            (sx1, sz0, "sponson aft"),
        ],
        base=-0.3,
    )
    z_ordinates(
        ax,
        [
            (sx0, sz0, "sponson bottom"),
            (tx0, tz0, "cell bottom"),
            (tx0, tz1, "cell top"),
            (sx0, sz1, "sponson top"),
        ],
        x_text=4.6,
        left=True,
        gap=0.17,
    )
    z_ordinates(
        ax,
        [
            (MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M, "trunnion"),
            (wx1, wz0, "stowed bottom"),
            (wx1, wz1, "stowed top"),
        ],
        x_text=9.8,
        left=False,
        gap=0.17,
    )
    ax.set_title("Side view, starboard sponson (port mirrored); wheel retracts aft", fontsize=10)


def _section(ax: Axes) -> None:
    _, _, syi, syo, sz0, sz1 = SPONSON_BOX_M
    _, _, tyi, tyo, tz0, tz1 = FUEL_TANK_BOX_M
    ax.add_patch(Rectangle((syi, sz0), syo - syi, sz1 - sz0, ec=NAVY, **_LINE))
    ax.add_patch(Rectangle((tyi, tz0), tyo - tyi, tz1 - tz0, ec=ORANGE, fc="#FBE3CF", lw=1.0))
    wy = 0.5 * MAIN_GEAR_TRACK_M
    ax.add_patch(Rectangle((wy - 0.1, 0.0), 0.2, 2 * WHEEL_RADIUS_M, ec=TEAL, ls="--", **_LINE))
    ax.plot([1.2, 2.4], [0.0, 0.0], color=GREY, lw=0.8)
    for y, shift, z, name, va in (
        (syi, 0.0, sz1 + 0.04, "sponson in", "bottom"),
        (syo, 0.0, sz1 + 0.04, "sponson out", "bottom"),
        (tyi, 0.02, tz1 - 0.06, "cell in", "top"),
        (tyo, -0.02, tz1 - 0.06, "cell out", "top"),
        (wy, 0.0, -0.06, f"wheel (x {mm(MAIN_GEAR_X_M)})", "top"),
    ):
        ha = "left" if shift > 0 else "right" if shift < 0 else "center"
        ax.text(y + shift, z, f"{mm(y)}\n{name}", ha=ha, va=va, fontsize=8, color=NAVY)
    ax.set_title(f"Front section at x {mm(FUEL_X_M)}, y from the centreline", fontsize=10)


def fig_cad_sponson(data: dict[str, Any], path: Path) -> Path:
    """Sponson side view and front section with fuel cell and main-wheel positions."""
    fig, (side, front) = plt.subplots(
        1, 2, figsize=(13.0, 5.2), gridspec_kw={"width_ratios": [2.4, 1.0]}
    )
    _side(side, data["packaging"]["main_wheel_stowed_box_m"])
    side.set_xlim(2.6, 11.6)
    side.set_ylim(-2.0, 2.0)
    _section(front)
    front.set_xlim(1.2, 2.4)
    front.set_ylim(-0.5, 1.9)
    for ax in (side, front):
        ax.set_aspect("equal")
        ax.axis("off")
    unit_note(fig)
    return save(fig, path)
