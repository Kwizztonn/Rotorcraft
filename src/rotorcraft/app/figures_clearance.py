"""Blade-fuselage clearance figure for the raised main-rotor hub (ADR 0007).

Top: section under the critical blade (azimuth of the stop-case minimum gap), airframe top
surface and the blade at the earlier 4.05 m and the adopted 4.55 m hub. Bottom: minimum gap
over hub height at 0 deg, the trim flapping and the stop.
"""

import math
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    ORANGE,
    PURPLE,
    RED,
    TINT,
    line,
    new,
    note,
    ref_h,
    save,
)
from rotorcraft.common.constants import MR_HUB_STATION_M, MR_MAST_TILT_DEG
from rotorcraft.core.layout import blade_points, upper_surface_z_m

__all__ = ["fig_clearance"]


def _section(fig: go.Figure, c: dict[str, Any]) -> None:
    row = c["design"]
    aft = (row["x_stop_m"] - MR_HUB_STATION_M) / math.cos(math.radians(MR_MAST_TILT_DEG))
    psi = np.array([[math.atan2(row["y_stop_m"], aft)]])
    x, y, _ = blade_points(c["hub_height_m"], 0.0, psi)
    top = upper_surface_z_m(x, y)[0]
    on = np.isfinite(top)
    body = line(x[0][on], top[on], "airframe top under the blade", GREY, width=1.5)
    fig.add_trace(body.update(fill="tozeroy", fillcolor=TINT), row=1, col=1)
    lines = (
        (
            c["rev31"]["hub_m"],
            c["flap_stop_deg"],
            RED,
            "dash",
            f"earlier hub {c['rev31']['hub_m']:.2f} m, stop {c['flap_stop_deg']:.0f}°",
        ),
        (
            c["hub_height_m"],
            0.0,
            BLUE,
            "solid",
            f"adopted hub {c['hub_height_m']:.2f} m, no flapping",
        ),
        (
            c["hub_height_m"],
            c["flap_demand_deg"],
            PURPLE,
            "solid",
            f"adopted hub, trim flapping {c['flap_demand_deg']:.1f}°",
        ),
        (
            c["hub_height_m"],
            c["flap_stop_deg"],
            ORANGE,
            "solid",
            f"adopted hub, stop {c['flap_stop_deg']:.0f}°",
        ),
    )
    for hub, beta, color, dash, label in lines:
        bx, _, bz = blade_points(hub, beta, psi)
        fig.add_trace(line(bx[0], bz[0], label, color, dash=dash), row=1, col=1)
    title = "x from the nose along the critical blade (m)"
    fig.update_xaxes(title_text=title, range=[0.0, MR_HUB_STATION_M + 0.3], row=1, col=1)
    fig.update_yaxes(title_text="z above ground (m)", range=[2.0, 5.2], row=1, col=1)


def _scan(fig: go.Figure, c: dict[str, Any]) -> None:
    hubs = [r["hub_m"] for r in c["scan"]]
    marks = {"mode": "lines+markers", "marker": {"size": 6}, "showlegend": False}
    for key, color, label, dy in (
        ("gap0_m", BLUE, "no flapping", -20),
        ("gap_demand_m", PURPLE, f"trim flapping {c['flap_demand_deg']:.1f}°", 18),
        ("gap_stop_m", ORANGE, f"flapping stop {c['flap_stop_deg']:.0f}°", 20),
    ):
        gaps = [r[key] for r in c["scan"]]
        fig.add_trace(line(hubs, gaps, label, color, **marks), row=2, col=1)
        mid = len(hubs) // 2
        note(fig, hubs[mid], gaps[mid], label, color, dx=-20, dy=dy, anchor="center", row=2)
    ref_h(fig, 0.0, "contact", RED, dash="solid", pos="bottom right", row=2, col=1)
    for row, hub, dx in ((c["rev31"], "earlier hub", 4), (c["design"], "adopted hub", -20)):
        gap = row["gap_stop_m"]
        text = f"{hub}, {gap:+.2f} m".replace("-", "\u2212")
        note(fig, row["hub_m"], gap, text, ORANGE, dx=dx, dy=18, anchor="left", row=2)
    fig.update_xaxes(title_text="Hub height above ground (m)", range=[4.03, 4.67], row=2, col=1)
    fig.update_yaxes(title_text="Smallest gap (m)", range=[-0.5, 0.85], row=2, col=1)


def fig_clearance(data: dict[str, Any], path: Path) -> Path:
    """Blade-fuselage clearance: critical section and gap over hub height."""
    fig = new(2, 1, vertical_spacing=0.17, row_heights=[0.52, 0.48])
    _section(fig, data["clearance"])
    _scan(fig, data["clearance"])
    return save(fig, path, 7.4, 5.7)
