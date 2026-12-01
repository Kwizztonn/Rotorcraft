"""Blade revision figures: tip families, airfoil data and layout, azimuth trace, reference inertia.

The tip outlines are unscaled schematics of the families described in the
sources (UH-60A swept tip [Bousman2003, Table 3]; ONERA PF2 [Guillet1984];
BERP-type and double-swept are shapes in the style of those families, not
their real geometry). Airfoil data are the Bousman means used by the solver.
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Polygon, Rectangle

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import POLAR_CLMAX, POLAR_CLMAX_MACH, POLAR_DRAG_DIVERGENCE_MACH
from rotorcraft.core.blade_design import AIRFOILS, UH60A_LAYOUT

__all__ = ["fig_airfoil_data", "fig_blade_trace", "fig_prouty_inertia", "fig_tip_shapes"]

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


def fig_airfoil_data(d: dict[str, Any], path: Path) -> Path:
    """C_l,max(M) and M_dd of SC1095 / SC1094 R8 and the adopted radial layout."""
    fig, (ax, bar) = plt.subplots(2, 1, figsize=(6.4, 4.2), gridspec_kw={"height_ratios": [3.2, 1]})
    mach = np.linspace(0.0, 0.85, 120)
    base = np.interp(mach, POLAR_CLMAX_MACH, POLAR_CLMAX)
    for spec, color, side in ((AIRFOILS["SC1095"], NAVY, 1), (AIRFOILS["SC1094 R8"], TEAL, -1)):
        ax.plot(mach, base + spec.clmax_04 - 1.19, color=color, label=f"{spec.name} C_l,max")
        ax.axvline(spec.mdd, color=color, ls="--", lw=1.1)
        ax.text(
            spec.mdd + side * 0.008,
            1.42,
            f"M_dd {spec.mdd:.3f}",
            rotation=90,
            color=color,
            fontsize=8.5,
            ha="left" if side > 0 else "right",
            va="top",
        )
    ax.axvline(POLAR_DRAG_DIVERGENCE_MACH, color=RED, ls=":", lw=1.1)
    ax.text(
        POLAR_DRAG_DIVERGENCE_MACH + 0.006,
        1.42,
        "Rev3 surrogate 0.85",
        rotation=90,
        color=RED,
        fontsize=8.5,
        va="top",
    )
    ax.set_xlabel("Normal Mach number M_n")
    ax.set_ylabel("Static C_l,max")
    ax.set_xlim(0.0, 0.9)
    ax.legend(loc="lower left", fontsize=9)
    for x0, x1, name in UH60A_LAYOUT.segments:
        color = NAVY if name == "SC1095" else TEAL
        bar.add_patch(Rectangle((x0, 0), x1 - x0, 1, fc=color, ec="white"))
        bar.text((x0 + x1) / 2, 0.5, name, color="white", ha="center", va="center", fontsize=8.5)
    bar.add_patch(Rectangle((0.0, 0), 0.2, 1, fc=LIGHT, ec="white"))
    bar.text(0.1, 0.5, "root cut", ha="center", va="center", fontsize=8.5, color=NAVY)
    bar.set_xlim(0, 1)
    bar.set_ylim(0, 1)
    bar.set_yticks([])
    bar.set_xlabel("r/R (UH-60A layout, Bousman Table 3)")
    bar.grid(False)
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


def fig_prouty_inertia(d: dict[str, Any], path: Path) -> Path:
    """Inertia ratio J / (m R^2) of production rotors (A109, 0.0345, off scale) and Team 3."""
    cards = sorted((c for c in d["prouty_cards"] if c["ratio"] < 0.03), key=lambda c: c["ratio"])
    dy = d["dynamics"]
    r = d["hover"]["tip_speed_m_s"] / (d["drivetrain"]["rotor_rpm"] * math.pi / 30.0)
    tip = 6 * dy["tip_mass_kg"] * (0.96 * r) ** 2
    team = [
        ("Team 3 blades", (dy["polar_inertia_kg_m2"] - tip) / (d["mgw_kg"] * r * r), LIGHT),
        ("Team 3 + tip masses", dy["polar_inertia_kg_m2"] / (d["mgw_kg"] * r * r), ORANGE),
    ]
    names = [c["name"] for c in cards] + [t[0] for t in team]
    values = [c["ratio"] for c in cards] + [t[1] for t in team]
    colors = [NAVY] * len(cards) + [t[2] for t in team]
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.barh(range(len(values)), values, color=colors)
    ax.set_yticks(range(len(values)), names, fontsize=9)
    ax.set_xlabel("J / (m_MTO R²)")
    ax.grid(axis="y", visible=False)
    for i, v in enumerate(values):
        ax.text(v + 0.0004, i, f"{v:.4f}", va="center", fontsize=8, color=GREY)
    ax.set_xlim(0.0, 1.2 * max(values))
    fig.tight_layout()
    return save(fig, path)
