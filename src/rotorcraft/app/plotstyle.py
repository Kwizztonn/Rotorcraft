"""Matplotlib style shared by every review figure (Team 3 progress-deck palette)."""

from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

__all__ = ["GREY", "LIGHT", "NAVY", "ORANGE", "RED", "TEAL", "save", "setup"]

NAVY = "#102B3D"
TEAL = "#00766E"
ORANGE = "#B5523B"
GREY = "#667D8F"
RED = "#B03A2E"
LIGHT = "#9DB4C8"


def setup() -> None:
    """Apply the deck style (Calibri-metric font, quiet axes, 11-12 pt text)."""
    mpl.rcParams.update(
        {
            "font.family": ["Carlito", "Liberation Sans"],
            "font.size": 11,
            "axes.titlesize": 12,
            "axes.labelsize": 12,
            "axes.edgecolor": GREY,
            "axes.labelcolor": NAVY,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": "#D5DEE6",
            "grid.linewidth": 0.6,
            "xtick.color": GREY,
            "ytick.color": GREY,
            "legend.frameon": False,
            "legend.fontsize": 10,
            "lines.linewidth": 2.0,
            "savefig.dpi": 220,
            "mathtext.fontset": "dejavusans",
        }
    )


def save(fig: plt.Figure, path: Path) -> Path:
    """Save a figure tightly and close it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)
    return path
