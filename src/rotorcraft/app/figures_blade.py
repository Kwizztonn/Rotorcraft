"""Blade revision schematics: tip families and the azimuth trace of the blade.

The tip outlines are unscaled schematics of the families described in the
sources (UH-60A swept tip [Bousman2003, Table 3]; ONERA PF2 [Guillet1984];
BERP-type and double-swept are shapes in the style of those families, not
their real geometry).
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Polygon

from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.core.blade_design import AIRFOILS

__all__ = ["fig_blade_trace", "fig_tip_shapes"]

_C = 1.0  # chord of the drawing (inboard of the tip)
_TIPS: tuple[tuple[str, list[tuple[float, float]]], ...] = (
    ("Straight (adopted)", [(0, 0), (3, 0), (3, -1), (0, -1)]),
    ("Tapered tip", [(0, 0), (2.2, 0), (3, -0.25), (3, -0.75), (2.2, -1), (0, -1)]),
    ("Swept 20° (UH-60A)", [(0, 0), (2.0, 0), (3, -0.36), (3, -1.36), (2.0, -1), (0, -1)]),
    (
        "Parabolic PF2 (ONERA)",
        [(0, 0), (1.9, 0), (2.4, -0.29), (2.75, -0.55), (3, -0.95), (3, -1.05), (2.3, -1), (0, -1)],
    ),
    (
        "BERP-type (schematic)",
        [(0, 0), (1.7, 0), (1.75, 0.18), (2.5, 0.12), (3, -0.45), (3, -1.05), (2.3, -1), (0, -1)],
    ),
    (
        "Double swept (schematic)",
        [(0, 0), (1.6, 0), (2.3, 0.25), (3, -0.3), (3, -1.15), (2.4, -0.75), (1.6, -1), (0, -1)],
    ),
)


def _strip(ax: Axes) -> None:
    ax.set_aspect("equal")
    ax.axis("off")


def fig_tip_shapes(d: dict[str, Any], path: Path) -> Path:
    """Unscaled top views of the tip families and a side view of anhedral."""
    fig, axes = plt.subplots(2, 4, figsize=(10.0, 3.6))
    for ax, (name, pts) in zip(axes.flat, _TIPS, strict=False):
        ax.add_patch(Polygon(pts, closed=True, fc="#DCE6EE", ec=NAVY, lw=1.3))
        ax.plot([-0.2, 3.3], [-0.25, -0.25], color=GREY, lw=0.7, ls="--")  # quarter-chord line
        ax.set_xlim(-0.3, 3.4)
        ax.set_ylim(-1.6, 0.5)
        ax.set_title(name, fontsize=10, color=NAVY)
        _strip(ax)
    side = axes.flat[6]
    x0 = 2.0
    side.plot([0, x0], [0, 0], color=NAVY, lw=3)
    side.plot(
        [x0, x0 + 1.0 * math.cos(math.radians(20))],
        [0, -math.sin(math.radians(20))],
        color=NAVY,
        lw=3,
    )
    side.plot([x0, 3.2], [0, 0], color=GREY, lw=0.8, ls="--")
    side.text(2.45, -0.55, "20°", color=ORANGE, fontsize=10)
    side.set_title("Anhedral (side view)", fontsize=10, color=NAVY)
    side.set_xlim(-0.3, 3.4)
    side.set_ylim(-1.0, 0.5)
    _strip(side)
    note = axes.flat[7]
    note.text(
        0.0,
        0.5,
        "Top views, leading edge up,\ninboard to the left; not to scale.\n"
        "Dashed: quarter-chord line.",
        fontsize=9,
        color=GREY,
        va="center",
    )
    note.axis("off")
    fig.tight_layout()
    return save(fig, path)


def fig_blade_trace(d: dict[str, Any], path: Path) -> Path:
    """Local Mach, angle of attack and stall ratio around the azimuth at 0.9R, V_LRC."""
    tr = d["blade_study"]["trace"]
    psi = np.array(tr["psi_deg"])
    fig, axes = plt.subplots(3, 1, figsize=(6.4, 4.6), sharex=True)
    for ax, key, label, color in (
        (axes[0], "mach", "M", NAVY),
        (axes[1], "alpha_deg", "α (deg)", TEAL),
        (axes[2], "stall_ratio", "f = C_l / C_l,max", ORANGE),
    ):
        ax.plot(psi, tr[key], color=color, label=f"r/R = {tr['station']:.2f}")
        ax.set_ylabel(label, fontsize=10)
    axes[0].plot(psi, tr["mach_tip"], color=NAVY, ls="--", lw=1.3, label="tip")
    axes[0].legend(loc="lower left", fontsize=8.5, ncol=2)
    axes[0].axhline(AIRFOILS["SC1095"].mdd, color=RED, ls="--", lw=1)
    axes[0].text(5, AIRFOILS["SC1095"].mdd + 0.01, "SC1095 M_dd", color=RED, fontsize=8.5)
    axes[2].axhline(1.0, color=RED, ls="--", lw=1)
    axes[2].set_xlabel(f"Azimuth ψ (deg), r/R = {tr['station']:.2f}, V_LRC, M1 cruise mass")
    axes[2].set_xticks(range(0, 361, 45))
    fig.tight_layout(h_pad=0.3)
    return save(fig, path)
