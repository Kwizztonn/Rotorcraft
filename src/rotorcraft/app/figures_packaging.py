"""Aft-body upsweep figure: belly slope per segment against the attached-flow limit (SI: m, deg).

The outline and slopes come from ``common.constants.FUSELAGE_STATIONS_M``; the limit is
phi - alpha < 20 deg [Seddon2011, §6.6] with alpha the trimmed 145 kt attitude from
``output/review.json`` (``flapping.cruise145_pitch_deg``).
"""

import math
from itertools import pairwise
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_X_M,
    FUSELAGE_STATIONS_M,
    UPSWEEP_ATTACHED_LIMIT_DEG,
)

__all__ = ["fig_upsweep"]

# Rev3.4 belly line (x, z), m, before the round-18 fairing: drawn for comparison only
_REV34_BELLY_M = ((7.70, 0.62), (8.70, 0.75), (9.70, 1.75), (15.90, 2.35))


def fig_upsweep(data: dict[str, Any], path: Path) -> Path:
    """Side outline from the cabin aft with each belly segment's slope and the limit."""
    alpha = data["flapping"]["cruise145_pitch_deg"]
    limit = UPSWEEP_ATTACHED_LIMIT_DEG + alpha  # belly slope allowed at the cruise attitude
    st = np.asarray(FUSELAGE_STATIONS_M)
    fig, ax = plt.subplots(figsize=(8.6, 3.3))
    ax.fill(
        np.r_[st[:, 0], st[::-1, 0]], np.r_[st[:, 2], st[::-1, 3]], color="white", ec=NAVY, lw=1.3
    )
    bx0, bx1, _, bz0, bz1 = BAGGAGE_BAY_M
    ax.add_patch(plt.Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, fill=False, ec=GREY, ls="--"))
    ax.text(0.5 * (bx0 + bx1), bz1 + 0.08, "baggage bay", ha="center", fontsize=9, color=GREY)
    for a, b in pairwise(st):
        if a[0] < CABIN_X_M[1] - 1e-9 or b[2] <= a[2]:
            continue
        phi = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
        ax.text(
            0.5 * (a[0] + b[0]),
            0.5 * (a[2] + b[2]) - 0.32,
            f"{phi:.1f}°",
            ha="center",
            fontsize=10,
            color=ORANGE if phi > limit else NAVY,
        )
    x0 = CABIN_X_M[1]
    run = np.array([x0, x0 + 3.0])
    ax.plot(run, st[5, 2] + np.tan(np.radians(limit)) * (run - x0), color=ORANGE, ls=":", lw=1.4)
    ax.text(
        10.3,
        2.45,
        f"dotted: limit {limit:.1f}° = 20° − |α|, α = {alpha:.1f}° at 145 kt\n"
        "dashed: Rev3.4 belly, 45° ramp at x = 8.7-9.7 m",
        fontsize=9,
        color=ORANGE,
        va="center",
    )
    ax.plot(*zip(*_REV34_BELLY_M, strict=True), color=GREY, ls="--", lw=1.0)
    ax.axhline(0.0, color=GREY, lw=0.8)
    ax.set_xlim(x0 - 1.5, st[-1, 0] + 0.4)
    ax.set_ylim(-0.2, 3.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x from the nose (m)", fontsize=9)
    ax.set_ylabel("z (m)", fontsize=9)
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    return save(fig, path)
