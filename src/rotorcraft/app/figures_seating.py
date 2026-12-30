"""Seat plan of Mission 2 (metres): which ten of the sixteen seats are occupied."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    SEAT_COLUMN_Y_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
)

__all__ = ["M2_SEATS", "fig_seating_m2", "seat_position_m"]

# Row number and column letter, A = port window seat; the mean station is that of the full cabin.
M2_SEATS = ("1A", "1D", "2A", "2B", "2D", "3A", "3C", "3D", "4A", "4D")
_COLUMNS = "ABCD"
_POSITIONS_M = {
    f"{row}{letter}": (x, y)
    for row, x in enumerate(SEAT_ROW_X_M, start=1)
    for letter, y in zip(_COLUMNS, SEAT_COLUMN_Y_M, strict=True)
}
_BACK_M = 0.10  # backrest thickness in the drawing
_WINDOW_M = 0.27  # half length of a push-out window, as in viz/team3


def seat_position_m(seat: str) -> tuple[float, float]:
    """Seat centre (x aft of the nose, y to starboard) of a seat name such as ``"2B"``."""
    return _POSITIONS_M[seat]


def fig_seating_m2(_data: dict[str, Any], path: Path) -> Path:
    """Cabin plan with the ten occupied seats of Mission 2, windows, doors and aisle."""
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    half, (x0, x1) = 0.5 * CABIN_WIDTH_M, CABIN_X_M
    aisle = min(abs(y) for y in SEAT_COLUMN_Y_M) - 0.5 * SEAT_WIDTH_M
    ax.add_patch(Rectangle((x0, -half), x1 - x0, CABIN_WIDTH_M, fc="white", ec=NAVY, lw=1.6))
    ax.add_patch(Rectangle((x0, -aisle), x1 - x0, 2.0 * aisle, fc="#E6EEF3", ec="none"))
    ax.text(6.02, 0.0, f"aisle {2.0 * aisle:.2f} m", ha="center", va="center", color=NAVY)
    ax.annotate("", (3.45, 0.0), (4.05, 0.0), arrowprops={"arrowstyle": "-|>", "color": GREY})
    ax.text(4.10, 0.0, "nose", va="center", color=GREY)
    for seat, (x, y) in _POSITIONS_M.items():
        used = seat in M2_SEATS
        corner = (x - 0.5 * SEAT_DEPTH_M, y - 0.5 * SEAT_WIDTH_M)
        ax.add_patch(Rectangle(corner, SEAT_DEPTH_M, SEAT_WIDTH_M,
                               fc=TEAL if used else "white", ec=TEAL, lw=1.2))  # fmt: skip
        ax.add_patch(Rectangle((corner[0] + SEAT_DEPTH_M - _BACK_M, corner[1]), _BACK_M,
                               SEAT_WIDTH_M, fc=NAVY if used else "#D6E8EA", ec=TEAL))  # fmt: skip
        ax.text(x - 0.5 * _BACK_M, y, seat, ha="center", va="center",
                color="white" if used else TEAL, weight="bold")  # fmt: skip
    for side in (-half, half):
        for x in SEAT_ROW_X_M:
            ax.plot([x - _WINDOW_M, x + _WINDOW_M], [side] * 2, color=TEAL, lw=5,
                    solid_capstyle="butt")  # fmt: skip
        ax.plot(CABIN_DOOR_M[:2], [side] * 2, color=ORANGE, lw=7, solid_capstyle="butt")
    door_x = sum(CABIN_DOOR_M[:2]) / 2.0
    ax.text(door_x, half - 0.14, "door", ha="center", va="top", color=ORANGE)
    ax.text(door_x, 0.14 - half, "door", ha="center", va="bottom", color=ORANGE)
    mean = float(np.mean([seat_position_m(s)[0] for s in M2_SEATS]))
    ax.plot([mean] * 2, [-half - 0.15, half + 0.10], color=GREY, lw=1.2, ls="--")
    ax.text(mean, half + 0.16, f"mean seat station {mean:.3f} m", ha="center", color=GREY)
    ax.set_xticks([*SEAT_ROW_X_M, *CABIN_DOOR_M[:2]])
    ax.tick_params(axis="x", labelrotation=60)
    ax.set_yticks([-half, *SEAT_COLUMN_Y_M, half])
    ax.xaxis.set_major_formatter("{x:.2f}")
    ax.yaxis.set_major_formatter("{x:.2f}")
    ax.set_xlim(x0 - 0.12, x1 + 0.12)
    ax.set_ylim(-half - 0.15, half + 0.42)
    ax.set_aspect("equal")
    ax.grid(visible=False)
    ax.set_xlabel("x from the nose (m)")
    ax.set_ylabel("y to starboard (m)")
    return save(fig, path)
