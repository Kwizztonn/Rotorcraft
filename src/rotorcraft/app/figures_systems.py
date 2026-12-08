"""Systems figures: hydraulic block schematic and the notional ditching layout."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import (
    FUSELAGE_STATIONS_M,
    NOSE_FLOAT_X_M,
    SPONSON_BOX_M,
    SPONSON_FLOAT_X_M,
)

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
)
_W, _H = 1.9, 0.95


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
    st = np.asarray(FUSELAGE_STATIONS_M)
    xs = np.linspace(st[0, 0], st[-1, 0], 200)
    top, bottom = np.interp(xs, st[:, 0], st[:, 3]), np.interp(xs, st[:, 0], st[:, 2])
    ax.fill(np.r_[xs, xs[::-1]], np.r_[top, bottom[::-1]], color="#EEF2F6", ec=NAVY, lw=1.2)
    x0, x1, *_, z0, z1 = SPONSON_BOX_M
    ax.add_patch(FancyBboxPatch((x0, z0), x1 - x0, z1 - z0, "round,pad=0,rounding_size=0.3",
                                fc="#E3E9EF", ec=NAVY, lw=1.0))  # fmt: skip
    for bay, dia, z_c in (
        (NOSE_FLOAT_X_M, f["nose_diameter_m"], 0.55),
        (SPONSON_FLOAT_X_M, f["sponson_diameter_m"], 0.30),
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
    ax.axhline(0.30 + f["sponson_diameter_m"] / 2, color=TEAL, lw=1.2, ls="--")
    ax.text(12.0, 1.05, "calm-sea waterline (notional)", color=TEAL, fontsize=9)
    ax.plot(f["x_cg_m"], 2.0, "o", color=RED, ms=7)
    ax.text(f["x_cg_m"] + 0.2, 2.15, "CG = centre of buoyancy", color=RED, fontsize=9)
    ax.set_xlim(-0.3, 17.6)
    ax.set_ylim(-0.6, 3.6)
    ax.set_aspect("equal")
    ax.set_xlabel("x from the nose, m")
    ax.set_title("Side view: nose and sponson floats deployed", loc="left", color=NAVY)


def _front(ax: Axes, roll_deg: float, title: str) -> None:
    """Front view rolled by ``roll_deg`` (port side down); lowest float on the waterline."""
    rot = np.radians(roll_deg)
    roof_y = -1.15  # inversion-prevention float on the port roof edge
    lift = 0.0 if roll_deg == 0.0 else 0.7

    def turn(y: float, z: float) -> tuple[float, float]:
        return y * np.cos(rot) - z * np.sin(rot), y * np.sin(rot) + z * np.cos(rot) + lift

    body = [turn(y, z) for y, z in ((-1.4, -1.2), (1.4, -1.2), (1.4, 1.3), (-1.4, 1.3))]
    ax.add_patch(plt.Polygon(body, closed=True, fc="#EEF2F6", ec=NAVY, lw=1.2))
    for y in (-2.1, 2.1):
        ax.add_patch(Circle(turn(y, -1.0), 0.62, fc="#FBE3CC", ec=ORANGE, lw=1.3))
    ax.add_patch(Circle(turn(roof_y, 1.75), 0.45, fc="#D6E8EA", ec=TEAL, lw=1.3))
    exit_y = -1.45 if roll_deg == 0.0 else 1.45  # an exit above the water
    tip, tail = turn(exit_y, 0.4), turn(exit_y * 1.7, 0.9)
    ax.annotate("exit", tip, tail, color=GREY, fontsize=9,
                arrowprops={"arrowstyle": "<-", "color": GREY})  # fmt: skip
    ax.axhline(-0.4, color=TEAL, lw=1.2, ls="--")
    ax.fill_between([-3.2, 3.2], -3.2, -0.4, color=LIGHT, alpha=0.25, lw=0)
    ax.set_xlim(-3.2, 3.2)
    ax.set_ylim(-3.2, 4.0)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(title, color=NAVY, fontsize=10.5)


def fig_ditching(data: dict[str, Any], path: Path) -> Path:
    """Notional ditching layout: float sizing (side) and upright / side-floating attitudes."""
    f = {**data["ditching"], "x_cg_m": data["cg"]["m1"][0]["x_min_m"]}
    fig = plt.figure(figsize=(11.0, 3.6))
    grid = fig.add_gridspec(1, 4, width_ratios=(2.6, 0.05, 1.0, 1.0))
    _side(fig.add_subplot(grid[0]), f)
    _front(fig.add_subplot(grid[2]), 0.0, "Upright (floats)")
    _front(fig.add_subplot(grid[3]), 90.0, "Rolled: roof float\nkeeps it on its side")
    return save(fig, path)
