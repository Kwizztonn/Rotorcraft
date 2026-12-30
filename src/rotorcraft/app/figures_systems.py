"""Systems figures: hydraulic block schematic and the notional ditching layout."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch
from numpy.typing import ArrayLike

from rotorcraft.app.figures_layout import body_side, fairings_side, section_shapes
from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import (
    COWLING_BOX_M,
    NOSE_FLOAT_X_M,
    NOSE_FLOAT_Z_M,
    SPONSON_FLOAT_X_M,
    SPONSON_FLOAT_Y_M,
    SPONSON_FLOAT_Z_M,
)
from rotorcraft.core.skin import SMOOTH_STATIONS_M

__all__ = ["fig_ditching", "fig_hydraulics"]

_BOXES = {  # name: (x, y, colour)
    "MGB accessory\ndrive": (0.0, 2.0, NAVY),
    "Pump 1": (2.4, 3.0, TEAL),
    "Pump 2": (2.4, 1.0, ORANGE),
    "MR servos ×3\n(dual tandem)": (5.2, 2.0, NAVY),
    "TR servo\n(dual)": (5.2, 3.6, NAVY),
    "Priority valve\n→ gear, brakes,\nrotor brake": (5.2, 0.2, GREY),
    "AFCS actuators\n(pilot-servo path)": (8.0, 2.0, GREY),
}
_LINKS = (
    ("MGB accessory\ndrive", "Pump 1", NAVY),
    ("MGB accessory\ndrive", "Pump 2", NAVY),
    ("Pump 1", "MR servos ×3\n(dual tandem)", TEAL),
    ("Pump 2", "MR servos ×3\n(dual tandem)", ORANGE),
    ("Pump 1", "TR servo\n(dual)", TEAL),
    ("Pump 2", "TR servo\n(dual)", ORANGE),
    ("Pump 2", "Priority valve\n→ gear, brakes,\nrotor brake", ORANGE),
    ("AFCS actuators\n(pilot-servo path)", "MR servos ×3\n(dual tandem)", GREY),
    ("AFCS actuators\n(pilot-servo path)", "TR servo\n(dual)", GREY),
)
_W, _H = 1.9, 0.95
# Notional roof floats, for the drawing only: they keep the aircraft on its side after a roll.
ROOF_FLOAT_Y_M, ROOF_FLOAT_DIAMETER_M = 1.15, 0.90


def fig_hydraulics(data: dict[str, Any], path: Path) -> Path:
    """Two independent MGB-driven systems, each driving one stage of every flight servo."""
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    for name, (x, y, color) in _BOXES.items():
        ax.add_patch(
            FancyBboxPatch(
                (x, y), _W, _H, "round,pad=0.02,rounding_size=0.12", fc="white", ec=color, lw=1.6
            )
        )
        ax.text(x + _W / 2, y + _H / 2, name, ha="center", va="center", fontsize=9.5, color=color)
    for a, b, color in _LINKS:
        (xa, ya, _), (xb, yb, _) = _BOXES[a], _BOXES[b]
        start = (xa + _W, ya + _H / 2) if xb > xa else (xa, ya + _H / 2)
        end = (xb, yb + _H / 2) if xb > xa else (xb + _W, yb + _H / 2)
        ax.annotate("", end, start, arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.4})
    ax.text(2.4, 4.25, "System 1", color=TEAL, fontsize=10, weight="bold")
    ax.text(2.4, 0.55, "System 2 (+ utility)", color=ORANGE, fontsize=10, weight="bold")
    ax.set_xlim(-0.2, 10.1)
    ax.set_ylim(0.0, 4.7)
    ax.set_axis_off()
    return save(fig, path)


def _side(ax: Axes, f: dict[str, Any]) -> None:
    body_side(ax, color="#EEF2F6", ec=NAVY, lw=1.2)
    fairings_side(ax, fc="#E3E9EF", ec=NAVY, lw=1.0)
    for bay, dia, z_c in (
        (NOSE_FLOAT_X_M, f["nose_diameter_m"], NOSE_FLOAT_Z_M),
        (SPONSON_FLOAT_X_M, f["sponson_diameter_m"], SPONSON_FLOAT_Z_M),
    ):
        ax.add_patch(
            FancyBboxPatch(
                (bay[0], z_c - dia / 2),
                bay[1] - bay[0],
                dia,
                f"round,pad=0,rounding_size={dia / 2 - 0.01:.2f}",
                fc="#FBE3CC",
                ec=ORANGE,
                lw=1.4,
            )
        )
    ax.axhline(SPONSON_FLOAT_Z_M + f["sponson_diameter_m"] / 2, color=TEAL, lw=1.2, ls="--")
    ax.text(17.4, 0.75, "calm-sea waterline (notional)", color=TEAL, ha="right", va="top")
    ax.plot(f["x_cg_m"], f["z_cg_m"], "o", color=RED, ms=7)
    ax.text(
        f["x_cg_m"] + 0.25, f["z_cg_m"] + 0.1, "CG (centre of buoyancy below it, same x)", color=RED
    )
    ax.set_xlim(-0.3, SMOOTH_STATIONS_M[-1][0] + 0.3)
    ax.set_ylim(-0.6, COWLING_BOX_M[4] + 0.25)
    ax.set_aspect("equal")
    ax.set_axisbelow(True)
    ax.set_xlabel("x from the nose (m)", fontsize=11)
    ax.set_ylabel("z (m)", fontsize=11)
    ax.set_title("Side view: nose and sponson floats deployed", fontsize=11, color=NAVY)


def _front(ax: Axes, diameter: float, roll_deg: float, title: str) -> None:
    """Front view rolled by ``roll_deg`` (port side down) with sponson floats of ``diameter`` (m).

    Upright the aircraft stands at its height of the side view; rolled, the lower roof float is on
    the waterline.
    """
    water = SPONSON_FLOAT_Z_M + diameter / 2
    shapes = section_shapes()
    shell_z = shapes["body"][1]
    roof = float(shell_z.max())
    upright = roll_deg == 0.0
    pivot = 0.0 if upright else 0.5 * (float(shell_z.min()) + roof)
    lift = 0.0 if upright else water + ROOF_FLOAT_Y_M
    rot = np.radians(roll_deg)

    def turn(y: ArrayLike, z: ArrayLike) -> tuple[Any, Any]:
        side, up = np.asarray(y), np.asarray(z) - pivot
        return side * np.cos(rot) - up * np.sin(rot), side * np.sin(rot) + up * np.cos(rot) + lift

    for name, (y, z) in shapes.items():
        ax.fill(*turn(y, z), fc="#EEF2F6" if name == "body" else "#E3E9EF", ec=NAVY, lw=1.1)
    for s in (-1, 1):
        sponson = turn(s * SPONSON_FLOAT_Y_M, SPONSON_FLOAT_Z_M)
        ax.add_patch(Circle(sponson, diameter / 2, fc="#FBE3CC", ec=ORANGE, lw=1.3))
        top = turn(s * ROOF_FLOAT_Y_M, roof + ROOF_FLOAT_DIAMETER_M / 2)
        ax.add_patch(Circle(top, ROOF_FLOAT_DIAMETER_M / 2, fc="#D6E8EA", ec=TEAL, lw=1.3))
    exit_y = -1.45 if upright else 1.45  # an exit above the water
    tip, tail = turn(exit_y, 2.2), turn(exit_y * 1.8, 2.7)
    ax.annotate("exit", tip, tail, color=GREY, ha="center", va="center",
                arrowprops={"arrowstyle": "<-", "color": GREY})  # fmt: skip
    ax.axhline(water, color=TEAL, lw=1.2, ls="--")
    ax.fill_between([-3.2, 3.2], -1.8, water, color=LIGHT, alpha=0.25, lw=0)
    ax.set_xlim(-3.2, 3.2)
    ax.set_ylim(-1.1, 5.2)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(title, color=NAVY, fontsize=11)


def fig_ditching(data: dict[str, Any], path: Path) -> Path:
    """Notional ditching layout: float sizing (side) and upright / side-floating attitudes."""
    takeoff = data["cg"]["m1"][0]
    f = {**data["ditching"], "x_cg_m": takeoff["x_min_m"], "z_cg_m": takeoff["z_m"]}
    fig = plt.figure(figsize=(7.4, 5.2), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=(1.0, 1.25))
    _side(fig.add_subplot(grid[0, :]), f)
    _front(
        fig.add_subplot(grid[1, 0]),
        f["sponson_diameter_m"],
        0.0,
        "Front view, upright on the floats",
    )
    _front(
        fig.add_subplot(grid[1, 1]),
        f["sponson_diameter_m"],
        90.0,
        "Rolled: roof float keeps it on its side",
    )
    return save(fig, path)
