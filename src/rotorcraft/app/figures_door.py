"""Aft-door surround (ADR 0025): side view of the reinforced opening and frame F4 from aft."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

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

__all__ = ["fig_door_surround"]

_X = {f"F{i}": x for i, (x, _) in enumerate(STRUCTURE_FRAMES_M, 1)}


def _box(ax: plt.Axes, x: float, z: float, w: float, h: float, color: str) -> None:
    ax.add_patch(Rectangle((x, z), w, h, fc=color, ec=NAVY, lw=1.0, alpha=0.85))


def _dim(ax: plt.Axes, a: tuple[float, float], b: tuple[float, float], text: str) -> None:
    ax.annotate("", a, b, arrowprops={"arrowstyle": "<->", "color": GREY, "lw": 1.1})
    vertical = a[0] == b[0]
    ax.text(
        (a[0] + b[0]) / 2 + (0.02 if vertical else 0.0),
        (a[1] + b[1]) / 2 + (0.0 if vertical else 0.02),
        text,
        ha="left" if vertical else "center",
        va="center" if vertical else "bottom",
        fontsize=10,
        color=GREY,
    )


def _side(ax: plt.Axes, d: dict[str, Any]) -> None:
    x0, x1, clear = CABIN_DOOR_M
    size = {name: [v / 1000.0 for v in mm] for name, mm in DOOR_MEMBERS_MM.items()}
    floor, xa, xb = CABIN_FLOOR_Z_M, DOOR_EDGE_FRAME_X_M, _X["F5"]
    head = floor + clear + DOOR_HEAD_GAP_M
    leg = size["edge_leg"][0]  # depth along x
    ax.add_patch(Rectangle((x0, floor), x1 - x0, clear, fc="#EAF1F6", ec=GREY, ls="--"))
    ax.text((x0 + x1) / 2, floor + 1.3, "door\nopening", ha="center", fontsize=11, color=GREY)
    for x in (xa, xb):
        _box(ax, x - leg / 2, floor - 0.2, leg, head + size["header"][0] - floor + 0.2, TEAL)
    _box(ax, xa, head, xb - xa, size["header"][0], ORANGE)
    _box(ax, xa, floor - size["sill"][0], xb - xa, size["sill"][0], ORANGE)
    f4 = size["f4_roof"][1]
    _box(ax, _X["F4"] - f4 / 2, F4_ROOF_BEAM_Z_M[0], f4, size["f4_roof"][0], RED)
    ax.plot([_X["F4"]] * 2, [floor - 0.2, floor - 0.42], color=RED, lw=4)
    side_kn = d["f4_load_n"] / 2000.0
    for x, value, up in (
        (_X["F4"], side_kn, True),
        (xa, d["forward_reaction_n"] / 1000.0, False),
        (xb, d["aft_reaction_n"] / 1000.0, False),
    ):
        z = head + size["header"][0] + 0.02
        ends = ((x, z + 0.3), (x, z)) if up else ((x, z), (x, z + 0.3))
        ax.annotate("", *ends, arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 2.2})
        ax.text(x, z + 0.33, f"{value:.0f} kN", ha="center", fontsize=11, color=NAVY)
    for x, name in ((xa, "F4A (new)"), (xb, "F5")):
        ax.text(
            x, floor - 0.5, f"{name}\nx {x:.2f}", ha="center", va="top", fontsize=10, color=TEAL
        )
    ax.text(_X["F4"], floor - 0.5, f"F4\nx {_X['F4']:.2f}", ha="center", va="top", color=RED)
    _dim(ax, (x0, floor + 0.35), (x1, floor + 0.35), f"{1000 * (x1 - x0):.0f}")
    _dim(ax, (x0 + 0.1, floor), (x0 + 0.1, floor + clear), f"{1000 * clear:.0f}")
    ax.set_xlim(6.35, 8.05)
    ax.set_ylim(0.45, 3.65)
    ax.set_title("Side view, port and starboard alike (mm; x in m)", fontsize=11, color=NAVY)


def _roof_line(inset: float) -> tuple[np.ndarray, np.ndarray]:
    """Cabin section from the port to the starboard leg over the roof, ``inset`` inside the skin."""
    _, a, belly, top = next(row for row in FUSELAGE_STATIONS_M if row[0] >= _X["F4"])
    r = SECTION_CORNER_RATIO * min(a, (top - belly) / 2)
    arc = np.linspace(0.0, np.pi / 2, 30)
    y = a - r + (r - inset) * np.cos(arc)
    z = top - r + (r - inset) * np.sin(arc)
    return np.concatenate((-y, y[::-1])), np.concatenate((z, z[::-1]))


def _front(ax: plt.Axes) -> None:
    size = {name: [v / 1000.0 for v in mm] for name, mm in DOOR_MEMBERS_MM.items()}
    floor = CABIN_FLOOR_Z_M
    head = floor + CABIN_DOOR_M[2] + DOOR_HEAD_GAP_M
    lo, hi = F4_ROOF_BEAM_Z_M
    skin_y, skin_z = _roof_line(0.0)
    corner = float(skin_z[0])  # where the rounded roof corner starts
    ax.plot([skin_y[0], *skin_y, skin_y[-1]], [floor - 0.42, *skin_z, floor - 0.42], color=GREY)
    _box(ax, -DOOR_HEADER_Y_M, lo, 2 * DOOR_HEADER_Y_M, hi - lo, RED)
    for sign in (-1.0, 1.0):
        y = sign * DOOR_HEADER_Y_M
        width, leg = size["header"][1], size["edge_leg"][1]
        _box(ax, y - width / 2, head, width, size["header"][0], ORANGE)
        y_leg = sign * DOOR_FRAME_LEG_Y_M
        ax.add_patch(
            Rectangle((y_leg - leg / 2, floor), leg, corner - floor, fc="none", ec=TEAL, ls="--")
        )
        mount = (sign * MGB_MOUNT_Y_M, hi)
        ax.annotate(
            "",
            (mount[0], hi + 0.3),
            mount,
            arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 2},
        )
        _box(ax, y_leg - leg / 2, floor - 0.42, leg, 0.42, RED)
    ax.plot(*_roof_line(size["edge_roof"][0]), color=TEAL, ls="--", lw=1.0)
    ax.plot([-DOOR_FRAME_LEG_Y_M, DOOR_FRAME_LEG_Y_M], [floor] * 2, color=NAVY, lw=2)
    ax.text(0, hi + 0.12, "gearbox mounts", ha="center", fontsize=10, color=NAVY)
    ax.text(0, lo - 0.12, "F4 roof beam", ha="center", va="top", fontsize=11, color=RED)
    ax.text(0, floor + 0.55, "F4 has no side legs here:\nthe door is open", ha="center", color=GREY)
    ax.text(0, floor - 0.25, "F4 lower part", ha="center", color=RED)
    _dim(ax, (0.55, floor), (0.55, lo), f"{1000 * (lo - floor):.0f}")
    ax.set_xlim(-1.6, 1.6)
    ax.set_ylim(0.45, 3.65)
    ax.set_title("Frame F4 from aft (dashed: F4A and F5; grey: skin)", fontsize=11, color=NAVY)


def fig_door_surround(data: dict[str, Any], path: Path) -> Path:
    """Side view with the load path and the F4 section, both to scale."""
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 5.4), gridspec_kw={"width_ratios": (1.7, 3.2)})
    _side(axes[0], data["door_surround"])
    _front(axes[1])
    for ax in axes:
        ax.set_aspect("equal")
        ax.axis("off")
    fig.tight_layout()
    return save(fig, path)
