"""Blade-fuselage clearance figure (Rev3.2 hub raise, ADR 0007).

Left: section under the critical blade (azimuth of the stop-case minimum gap),
airframe top surface and the blade at the Rev3.1 and Rev3.2 hubs. Right:
minimum gap over hub height at 0 deg, the trim flapping and the stop.
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import MR_HUB_STATION_M, MR_MAST_TILT_DEG
from rotorcraft.core.layout import blade_points, upper_surface_z_m

__all__ = ["fig_clearance"]


def _section(ax: plt.Axes, c: dict[str, Any]) -> None:
    row = c["design"]
    aft = (row["x_stop_m"] - MR_HUB_STATION_M) / math.cos(math.radians(MR_MAST_TILT_DEG))
    psi = np.array([[math.atan2(row["y_stop_m"], aft)]])
    lines = (
        (c["rev31"]["hub_m"], c["flap_stop_deg"], RED, "--", "Rev3.1 hub, stop"),
        (c["hub_height_m"], 0.0, NAVY, "-", "Rev3.2 hub, 0°"),
        (c["hub_height_m"], c["flap_demand_deg"], TEAL, "-", "Rev3.2 hub, trim flapping"),
        (c["hub_height_m"], c["flap_stop_deg"], ORANGE, "-", "Rev3.2 hub, stop"),
    )
    x, y, _ = blade_points(c["hub_height_m"], 0.0, psi)
    top = upper_surface_z_m(x, y)[0]
    on = np.isfinite(top)
    ax.fill_between(x[0][on], 0.0, top[on], color=LIGHT, alpha=0.6, lw=0)
    ax.plot(x[0][on], top[on], color=GREY, lw=1.2, label="airframe top under the blade")
    for hub, beta, color, ls, label in lines:
        bx, _, bz = blade_points(hub, beta, psi)
        ax.plot(bx[0], bz[0], color=color, ls=ls, lw=1.8, label=f"{label} ({beta:.1f}°)")
    ax.set_xlim(0.0, MR_HUB_STATION_M + 0.6)
    ax.set_ylim(2.0, 5.0)
    ax.set_xlabel("x from the nose along the critical blade (m)")
    ax.set_ylabel("z above ground (m)")
    ax.legend(loc="lower right", fontsize=8)


def _scan(ax: plt.Axes, c: dict[str, Any]) -> None:
    hubs = [r["hub_m"] for r in c["scan"]]
    for key, color, label in (
        ("gap0_m", NAVY, "0°"),
        ("gap_demand_m", TEAL, f"trim flapping {c['flap_demand_deg']:.1f}°"),
        ("gap_stop_m", ORANGE, f"stop {c['flap_stop_deg']:.0f}°"),
    ):
        ax.plot(hubs, [r[key] for r in c["scan"]], color=color, marker="o", ms=3, label=label)
    ax.axhline(0.0, color=RED, lw=1.0)
    ax.set_ylim(bottom=c["rev31"]["gap_stop_m"] - 0.15)  # room for the Rev3.1 label
    for row, text in ((c["rev31"], "Rev3.1"), (c["design"], "Rev3.2")):
        ax.axvline(row["hub_m"], color=GREY, ls=":", lw=1.0)
        ax.annotate(
            f"{text}\n{row['gap_stop_m']:+.2f} m",
            (row["hub_m"], row["gap_stop_m"]),
            xytext=(6, -22),
            textcoords="offset points",
            fontsize=8,
            color=ORANGE,
        )
    ax.set_xlabel("hub height above ground (m)")
    ax.set_ylabel("minimum blade-airframe gap (m)")
    ax.legend(loc="upper left", fontsize=8)


def fig_clearance(data: dict[str, Any], path: Path) -> Path:
    """Blade-fuselage clearance: critical section and gap over hub height."""
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(11.0, 4.2), gridspec_kw={"width_ratios": [1.5, 1.0]}
    )
    _section(left, data["clearance"])
    _scan(right, data["clearance"])
    fig.tight_layout()
    return save(fig, path)
