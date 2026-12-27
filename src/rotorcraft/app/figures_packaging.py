"""Aft-body upsweep figure: belly slope per segment against the attached-flow limit (SI: m, deg).

The outline is the smooth skin (``core.skin``); the slopes are those of the straight lines
between ``common.constants.FUSELAGE_STATIONS_M``, which the blend never exceeds. The flow stays
attached while the belly slope minus the fuselage pitch is below 20 deg [Seddon2011, §6.6];
the pitch is trimmed at V_LRC and at V_max with the M1 approach mass.
"""

import math
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    INK,
    ORANGE,
    RED,
    TINT,
    line,
    new,
    note,
    save,
)
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_X_M,
    CRUISE_ALTITUDE_M,
    FUSELAGE_STATIONS_M,
    KNOT_M_S,
    MR_MAST_TILT_DEG,
    UPSWEEP_ATTACHED_LIMIT_DEG,
)
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.dynamics import flapping_trim
from rotorcraft.core.skin import SMOOTH_STATIONS_M

__all__ = ["cruise_pitch_deg", "fig_upsweep"]

# Belly line (x, z), m, of the December review configuration: drawn for comparison only
_EARLIER_BELLY_M = ((7.70, 0.62), (8.70, 0.75), (9.70, 1.75), (15.90, 2.35))


def cruise_pitch_deg(data: dict[str, Any], speed_kt: float) -> float:
    """Trimmed fuselage pitch at 1,830 m and the M1 approach mass, deg, nose up positive."""
    flap = data["flapping"]
    case = flap["cases"][0]
    x_cg, z_cg = float(np.mean(case["x_cg_m"])), case["z_cg_m"]
    model = AircraftModel()
    mass = data["oei"]["landing"]["m1"]["mass_kg"]
    state = level_flight(model, mass, CRUISE_ALTITUDE_M, speed_kt * KNOT_M_S, 0.0, 0.0, x_cg, z_cg)
    stiffness = math.degrees(flap["hub_stiffness_nm_deg"])  # N m/deg to N m/rad
    return flapping_trim(state, MR_MAST_TILT_DEG, stiffness, model.hub_height_m - z_cg).pitch_deg


def _outline(fig: go.Figure, st: np.ndarray, limit: float) -> None:
    x, _, belly, roof = np.array(SMOOTH_STATIONS_M).T
    body = line(np.r_[x, x[::-1]], np.r_[belly, roof[::-1]], "", INK, width=1.8)
    fig.add_trace(body.update(fill="toself", fillcolor=TINT, showlegend=False))
    x0, x1, _, z0, z1 = BAGGAGE_BAY_M
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=z0, y1=z1, line={"color": GREY, "dash": "dash"})
    fig.add_annotation(
        x=0.5 * (x0 + x1), y=0.5 * (z0 + z1), text="baggage", showarrow=False, font={"color": GREY}
    )
    for a, b in pairwise(st):
        if a[0] < CABIN_X_M[1] - 1e-9 or b[2] <= a[2]:
            continue
        phi = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
        color = RED if phi > limit else BLUE
        x, z = 0.5 * (a[0] + b[0]), 0.5 * (a[2] + b[2])
        note(fig, x, z, f"{phi:.1f}°", color, dx=0, dy=20, anchor="center")


def fig_upsweep(data: dict[str, Any], path: Path) -> Path:
    """Side outline from the cabin aft with each belly segment's slope and the limit."""
    speeds = data["advance_ratio"]
    v_lrc = speeds["v_lrc_kt"]
    v_max = speeds["days"]["Cruise 1830 m, ISA+15"]["vmax"]["speed_kt"]
    cruise, fast = (cruise_pitch_deg(data, v) for v in (v_lrc, v_max))
    limit = UPSWEEP_ATTACHED_LIMIT_DEG + cruise
    st = np.asarray(FUSELAGE_STATIONS_M)
    fig = new()
    _outline(fig, st, limit)
    x0 = CABIN_X_M[1]
    run = np.array([x0, x0 + 4.0])
    belly = np.interp(x0, st[:, 0], st[:, 2])
    slope = belly + math.tan(math.radians(limit)) * (run - x0)
    name = f"limit {limit:.1f}° at V<sub>LRC</sub> (20° − {-cruise:.1f}° nose-down pitch)"
    fig.add_trace(line(run, slope, name, ORANGE, dash="dot"))
    fig.add_trace(
        line(
            *zip(*_EARLIER_BELLY_M, strict=True),
            "earlier belly, 45° ramp",
            GREY,
            width=1.6,
            dash="dash",
        )
    )
    upsweep = data["packaging"]["belly_upsweep_deg"]
    text = (
        f"{v_lrc:.0f} kt: {upsweep:.1f}° + {-cruise:.1f}° = {upsweep - cruise:.1f}°, "
        f"{limit - upsweep:.1f}° below the 20° rule<br>"
        f"{v_max:.1f} kt: {upsweep:.1f}° + {-fast:.1f}° = {upsweep - fast:.1f}°, above the rule"
    )
    note(fig, 16.4, 0.45, text, INK, dx=0, dy=0, anchor="right")
    fig.update_xaxes(title_text="x from the nose (m)", range=[x0 - 1.4, 16.6], dtick=1)
    fig.update_yaxes(title_text="z above ground (m)", range=[-0.2, 3.4], dtick=1, scaleanchor="x")
    return save(fig, path, 7.4, 3.9)
