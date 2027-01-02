"""Performance-envelope and rotor-aero charts (Plotly, MATLAB look; ADR 0013, ADR 0026).

Data come from ``review["envelope"]`` and ``review["power_curve"]`` (core.envelope).
"""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    GRID,
    INK,
    ORANGE,
    PURPLE,
    RED,
    TINT,
    hover_key,
    hover_line,
    legend_box,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
    star,
)
from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    KNOT_M_S,
    M1_RADIUS_M,
    M2_RADIUS_M,
    MR_TAPER_START,
    MR_TIP_START,
    PAX_MASS_KG,
    TAIL_WIND_EFFECTIVENESS,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.blade_design import UH60A_LAYOUT

__all__ = [
    "fig_lift_drag",
    "fig_power_speeds",
    "fig_radius_payload",
    "fig_span_loading",
    "fig_speed_altitude",
    "fig_wat",
    "stall_speed_kt",
]

Data = dict[str, Any]


def fig_radius_payload(d: Data, path: Path) -> Path:
    """Passengers against mission radius at MGW, with the M1 and M2 design points."""
    rows = d["envelope"]["radius_payload"]
    fig = new()
    fig.add_trace(
        go.Scatter(
            x=[r["radius_km"] for r in rows],
            y=[r["pax"] for r in rows],
            mode="lines+markers",
            line={"color": BLUE, "width": 3},
            marker={"size": 8},
            fill="tozerox",
            fillcolor=TINT,
            showlegend=False,
        )
    )
    knee = next(r for r in rows if r["pax"] == 10)
    note(
        fig,
        knee["radius_km"],
        5.0,
        "tank full below 10 pax,<br>fuel traded for seats above",
        GREY,
        dx=-60,
        anchor="right",
    )
    star(fig, M1_RADIUS_M / 1e3, 16, "M1: 16 pax, 193 km (sizing)")
    fig.add_trace(
        go.Scatter(
            x=[M2_RADIUS_M / 1e3],
            y=[10],
            mode="markers",
            name="M2: 10 pax, 362 km",
            marker={"symbol": "diamond", "size": 15, "color": PURPLE},
        )
    )
    title = "Mission radius with the reserves of the Brief (km)"
    fig.update_xaxes(title_text=title, range=[0, 420])
    fig.update_yaxes(title_text=f"Passengers ({PAX_MASS_KG:.1f} kg each)", range=[0, 17.5], dtick=2)
    return save(fig, path, 7.0, 4.4)


def fig_wat(d: Data, path: Path) -> Path:
    """OGE hover ceiling against mass: TOP, MCP and tail-rotor thrust (ISA+15), MGW marked."""
    rows = sorted(d["envelope"]["wat"], key=lambda r: r["mass_kg"])
    mass = [r["mass_kg"] for r in rows]
    fig = new()
    fig.add_trace(
        line(mass, [r["top_m"] for r in rows], "take-off power (both engines, 5 min)", BLUE)
    )
    fig.add_trace(
        line(
            mass,
            [r["mcp_m"] for r in rows],
            "maximum continuous power (both engines)",
            PURPLE,
            dash="dash",
        )
    )
    held = [r for r in rows if r["tail_m"] is not None]
    fig.add_trace(
        line(
            [r["mass_kg"] for r in held],
            [r["tail_m"] for r in held],
            f"tail-rotor thrust, calm air (factor {TAIL_WIND_EFFECTIVENESS} assumed)",
            RED,
            dash="dashdot",
        )
    )
    ref_v(fig, d["mgw_kg"], f"MGW {d['mgw_kg']:,.0f} kg", ORANGE, pos="top right")
    ref_h(fig, CRUISE_ALTITUDE_M, "1,830 m cruise", GREY, dash="dot", pos="bottom left")
    fig.update_xaxes(title_text="Gross mass (kg)", tickformat=",.0f")
    fig.update_yaxes(title_text="OGE hover ceiling, ISA+15 (m)", range=[0, 5600], tickformat=",.0f")
    return save(fig, path, 7.0, 4.4)


def fig_speed_altitude(d: Data, path: Path) -> Path:
    """Altitude against the three speed limits at MGW: power, tip Mach and retreating stall."""
    rows = d["envelope"]["speed_altitude"]
    h, power, tip, stall = (
        np.array([r[key] for r in rows], dtype=np.float64)  # None becomes NaN
        for key in ("altitude_m", "vmax_power_kt", "tip_mach_kt", "stall_kt")
    )
    # The search stores the last stall-free speed on a 2 kt grid: the limit lies 1 kt higher on
    # average, and a parabola through the points removes the steps (residual below 1.2 kt).
    fine = np.linspace(h[0], h[-1], 200)
    stall_fit = np.polyval(np.polyfit(h, stall + 1.0, 2), fine)
    # The power line ends where the rotor thrust, not the power, ends the level flight.
    known = np.isfinite(power)
    power_fine = np.interp(fine, h[known], power[known], right=np.nan)
    usable, stalled = power_fine <= stall_fit, power_fine > stall_fit
    fig = new()
    fig.add_trace(line(power_fine[usable], fine[usable], "power: required = MCP", BLUE))
    beyond = "power, blade already stalled"
    fig.add_trace(line(power_fine[stalled], fine[stalled], beyond, BLUE, width=1.6, dash="dash"))
    fig.add_trace(line(stall_fit, fine, "retreating-blade stall, 1 g", ORANGE))
    fig.add_trace(line(tip, h, "advancing tip Mach 0.92", RED, dash="dashdot"))
    ref_h(fig, CRUISE_ALTITUDE_M, "cruise 1,830 m", GREY, dash="dot", pos="bottom left")
    vlrc = d["speeds"]["vlrc_m_s"] / KNOT_M_S
    ref_v(fig, vlrc, f"V<sub>LRC</sub> {vlrc:.0f} kt", GREY, dash="dot", pos="bottom left")
    fig.update_xaxes(title_text="True airspeed, MGW, ISA+15 (kt)", range=[100, 220])
    fig.update_yaxes(title_text="Pressure altitude (m)", range=[0, 4600], tickformat=",.0f")
    fig.update_layout(legend=legend_box(0.33, 0.98))
    return save(fig, path, 7.0, 4.4)


def fig_lift_drag(d: Data, path: Path) -> Path:
    """Stacked main-rotor power and the effective lift-to-drag ratio at 1,830 m."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] == CRUISE_ALTITUDE_M]
    kt = [r["kt"] for r in rows]
    fig = new(1, 2, horizontal_spacing=0.14, column_widths=[0.55, 0.45])
    parts = (("induced", BLUE), ("profile", PURPLE), ("parasite", ORANGE), ("tail", GREY))
    for key, color in parts:
        area = go.Scatter(
            x=kt[1:],
            y=[r[key] for r in rows[1:]],
            name=key,
            stackgroup="p",
            line={"color": color, "width": 0.8},
        )
        fig.add_trace(area, row=1, col=1)
    hover_line(fig, kt[:1], [sum(rows[0][key] for key, _ in parts)], "", INK, showlegend=False)
    hover_key(fig)
    ld = [r["lift_drag_e"] for r in rows]
    best = max(range(len(ld)), key=ld.__getitem__)
    fig.add_trace(line(kt, ld, "", BLUE, showlegend=False), row=1, col=2)
    text = f"max {ld[best]:.1f} at {kt[best]} kt"
    note(fig, kt[best], ld[best], text, BLUE, dx=0, dy=-14, anchor="right", col=2)
    fig.update_xaxes(title_text="True airspeed at 1,830 m (kt)", range=[-6, kt[-1]])
    fig.update_yaxes(title_text="Shaft power (kW)", tickformat=",.0f", row=1, col=1)
    title = "L/D<sub>e</sub> = m g V / P<sub>MR</sub>"
    fig.update_yaxes(title_text=title, range=[0.0, 1.15 * ld[best]], row=1, col=2)
    return save(fig, path, 7.4, 4.2)


def fig_span_loading(d: Data, path: Path) -> Path:
    """Hover thrust per span and C_l/C_l,max against r/R at MGW, sea level."""
    s = d["envelope"]["span_loading"]
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.06)
    thrust = [t / 1e3 for t in s["thrust_n_per_m"]]
    fig.add_trace(line(s["x"], thrust, "", BLUE, showlegend=False), row=1, col=1)
    fig.add_trace(line(s["x"], s["load"], "", PURPLE, showlegend=False), row=2, col=1)
    ref_h(fig, 1.0, "static stall", RED, dash="solid", pos="top left", row=2, col=1)
    # The steps of the load ratio are changes of C_l,max between the airfoil segments.
    segments = UH60A_LAYOUT.segments
    for (inner, end, name), (start, *_) in zip(segments, (*segments[1:], (1.0,)), strict=True):
        middle = 0.5 * (max(inner, s["x"][0]) + end)
        note(fig, middle, 0.12, name, INK, dx=0, dy=0, anchor="center", row=2)
        fig.add_vrect(x0=end, x1=start, fillcolor=GRID, line_width=0, layer="below", row=2, col=1)
    ref_v(fig, MR_TAPER_START, "taper starts", GREY, dash="dash", pos="bottom left", row=1, col=1)
    ref_v(fig, MR_TIP_START, "swept tip", GREY, dash="dash", pos="bottom left", row=1, col=1)
    fig.update_xaxes(range=[0.15, 1.0])
    fig.update_xaxes(title_text="Radial station r/R", row=2, col=1)
    fig.update_yaxes(title_text="dT/dr, 6 blades (kN/m)", range=[0, 25], row=1, col=1)
    fig.update_yaxes(title_text="C<sub>l</sub> / C<sub>l,max</sub>", range=[0, 1.15], row=2, col=1)
    return save(fig, path, 7.0, 5.0)


def stall_speed_kt(d: Data) -> float:
    """Slowest airspeed (kt) at which one blade panel reaches its static C_l,max at 1,830 m."""
    rb = d["retreating_blade"]
    kt = np.array(rb["speeds_m_s"]) / KNOT_M_S
    peak = np.max(np.array(rb["panels"]), axis=0)
    if peak[0] >= 1.0 or peak[-1] < 1.0:
        raise ModelInputError(f"no stall between {kt[0]:.0f} and {kt[-1]:.0f} kt")
    k = int(np.argmax(peak >= 1.0))
    return float(np.interp(1.0, peak[k - 1 : k + 1], kt[k - 1 : k + 1]))


def fig_power_speeds(d: Data, path: Path) -> Path:
    """Power required and available at cruise altitude with the speeds of the aircraft."""
    p, s = d["point"]["cruise"], d["speeds"]
    kt, need, have = np.array(p["speeds_kt"]), np.array(p["required_kw"]), p["mcp_kw"]
    stall, v_lrc = stall_speed_kt(d), s["vlrc_m_s"] / KNOT_M_S
    fig = new()
    fig.add_vrect(x0=stall, x1=210.0, fillcolor=RED, opacity=0.08, line_width=0, layer="below")
    ref_h(fig, have, "", ORANGE, dash="solid")
    text = f"power available, both engines, continuous: {have:,.0f} kW"
    note(fig, 20.0, have, text, ORANGE, dx=4, dy=-14)
    fig.add_trace(line(kt, need, "", BLUE, width=3.4, showlegend=False))
    note(fig, 30.0, float(np.interp(30.0, kt, need)), "power required", BLUE, dx=12, dy=-8)
    marks = (
        (s["vbe_m_s"] / KNOT_M_S, "best endurance", GREY, (0, 22, "center")),
        (s["vbr_m_s"] / KNOT_M_S, "best range", GREY, (-12, -14, "right")),
        (v_lrc, "cruise", PURPLE, (-12, -14, "right")),
        (p["vmax_kt"], "power limit<br>", ORANGE, (10, 26, "left")),
    )
    for x, name, color, (dx, dy, anchor) in marks:
        y = float(np.interp(x, kt, need))
        mark = {"size": 11, "color": color}
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=mark, showlegend=False))
        note(fig, x, y, f"{name} {x:.0f} kt", color, dx=dx, dy=dy, anchor=anchor)
    ref_v(fig, stall, "", RED)
    note(fig, stall, 250.0, f"blade stall<br>from {stall:.0f} kt", RED, dx=8, dy=0)
    fig.update_xaxes(title_text="True airspeed (kt)", range=[20, 210])
    fig.update_yaxes(title_text="Power (kW)", range=[0, 2900], tickformat=",.0f")
    return save(fig, path, 7.0, 3.9)
