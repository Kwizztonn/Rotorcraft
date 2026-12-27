"""Blade revision schematics: tip families.

The tip outlines are unscaled schematics of the families described in the
sources (UH-60A swept tip [Bousman2003, Table 3]; ONERA PF2 [Guillet1984];
BERP-type and double-swept are shapes in the style of those families, not
their real geometry).
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Polygon

from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, save

__all__ = ["fig_tip_shapes"]

_C = 1.0  # chord of the drawing (inboard of the tip)
_TIPS: tuple[tuple[str, list[tuple[float, float]]], ...] = (
    ("Straight", [(0, 0), (3, 0), (3, -1), (0, -1)]),
    ("Tapered tip", [(0, 0), (2.2, 0), (3, -0.25), (3, -0.75), (2.2, -1), (0, -1)]),
    ("Swept 20° (adopted)", [(0, 0), (2.0, 0), (3, -0.36), (3, -1.36), (2.0, -1), (0, -1)]),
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
    fig, axes = plt.subplots(3, 3, figsize=(7.4, 3.6))
    for ax, (name, pts) in zip(axes.flat, _TIPS, strict=False):
        ax.add_patch(Polygon(pts, closed=True, fc="#DCE6EE", ec=NAVY, lw=1.3))
        ax.plot([-0.2, 3.3], [-0.25, -0.25], color=GREY, lw=0.8, ls="--")  # quarter-chord line
        ax.set_xlim(-0.3, 3.4)
        ax.set_ylim(-1.5, 0.35)
        ax.set_title(name, fontsize=11, color=NAVY)
        _strip(ax)
    side = axes[2, 0]
    x0, droop = 2.0, math.radians(20)
    side.plot([0, x0, x0 + math.cos(droop)], [0, 0, -math.sin(droop)], color=NAVY, lw=3)
    side.plot([x0, 3.2], [0, 0], color=GREY, lw=0.8, ls="--")
    side.text(3.1, -0.24, "20°", color=ORANGE, fontsize=11, va="center")
    side.set_title("Anhedral (side view)", fontsize=11, color=NAVY)
    side.set_xlim(-0.3, 3.4)
    side.set_ylim(-1.0, 0.85)
    _strip(side)
    axes[2, 1].text(
        -0.1,
        0.5,
        "Top views: leading edge up, inboard end left,\n"
        "not to scale. Dashed: quarter-chord line of\nthe inboard blade.",
        fontsize=10.5,
        color=GREY,
        va="center",
    )
    for ax in axes[2, 1:]:
        ax.axis("off")
    fig.tight_layout()
    return save(fig, path)
