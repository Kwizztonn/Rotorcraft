"""Figures that compare the main design with Design B: power curve, one-engine margins.

The data are the two results files, ``output/review.json`` and ``output/design_b/review.json``.
The outline of both designs is ``figures_alternative.fig_outline``.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, save, setup
from rotorcraft.common.units import m_s_to_kt

__all__ = ["DESIGNS", "certificate_margin_kw", "fig_comparison"]

DESIGNS = (("Main design, Rev. 4.0", ORANGE), ("Design B", NAVY))
_CASES = (("brief", "Brief"), ("certificate", "certificate"))


def certificate_margin_kw(review: dict[str, Any], mission: str) -> float:
    """Hover power margin on one engine with the 30 s rating of the type certificate, kW."""
    oei = review["oei"]
    return float(oei["certificate_oei30_kw"] - oei["landing"][mission]["hover_kw"])


def _power(ax: Axes, reviews: tuple[dict[str, Any], dict[str, Any]]) -> None:
    for review, (name, color) in zip(reviews, DESIGNS, strict=True):
        curve = review["point"]["cruise"]
        speed, power = np.array(curve["speeds_kt"]), np.array(curve["required_kw"])
        shown = speed <= curve["vmax_kt"] + 5.0
        ax.plot(speed[shown], power[shown], color=color, label=name)
        ax.axhline(curve["mcp_kw"], color=color, ls="--", lw=1.2)
        cruise = m_s_to_kt(review["speeds"]["vlrc_m_s"])
        ax.plot(cruise, np.interp(cruise, speed, power), "o", color=color, ms=7)
    ax.annotate("continuous power (dashed)", (22, 2590), fontsize=9, color=GREY)
    ax.annotate("long-range cruise", (163, 1810), (118, 1980), fontsize=9, color=GREY)
    ax.set(
        title="Power required at 1,830 m, ISA+15, gross mass",
        xlabel="true airspeed (kt)",
        ylabel="installed power (kW)",
        xlim=(20, 200),
        ylim=(1000, 2750),
    )
    ax.legend(loc="lower right", bbox_to_anchor=(0.98, 0.02), fontsize=9)


def _margins(ax: Axes, reviews: tuple[dict[str, Any], dict[str, Any]]) -> None:
    labels = []
    for i, mission in enumerate(("m1", "m2")):
        for j, (rule, title) in enumerate(_CASES):
            labels.append(f"Mission {i + 1}\n{title}")
            for k, (review, (_, color)) in enumerate(zip(reviews, DESIGNS, strict=True)):
                brief = review["oei"]["landing"][mission]["hover_margin_kw"]
                kw = brief if rule == "brief" else certificate_margin_kw(review, mission)
                x = 2 * i + j + (k - 0.5) * 0.38
                ax.bar(x, kw, 0.36, color=color)
                ax.annotate(
                    f"{kw:+.0f}".replace("-", "\N{MINUS SIGN}"),
                    (x, kw),
                    (0, 3 if kw > 0 else -3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom" if kw > 0 else "top",
                    fontsize=9.5,
                )
    ax.axhline(0.0, color=GREY, lw=1.0)
    ax.set_xticks(range(len(labels)), labels, fontsize=9.5)
    ax.set(
        title="Hover at the vessel with one engine failed",
        ylabel="30-second power margin (kW)",
        ylim=(-250, 160),
    )
    ax.grid(visible=False, axis="x")


def fig_comparison(main: dict[str, Any], other: dict[str, Any], path: Path) -> Path:
    """Power curve in cruise and one-engine hover margins of both designs."""
    setup()
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.3))
    _power(axes[0], (main, other))
    _margins(axes[1], (main, other))
    fig.tight_layout(w_pad=2.5)
    return save(fig, path)
