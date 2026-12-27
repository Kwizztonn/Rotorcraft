"""Performance-envelope and rotor-aero charts (Plotly, deck palette; ADR 0013).

Data come from ``review["envelope"]`` and ``review["power_curve"]`` (core.envelope).
"""

from pathlib import Path
from typing import Any

import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    LIGHT,
    ORANGE,
    PURPLE,
    RED,
    TINT,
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
    PAX_MASS_KG,
)

__all__ = [
    "fig_lift_drag",
    "fig_radius_payload",
    "fig_span_loading",
    "fig_speed_altitude",
    "fig_wat",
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
    fig.update_xaxes(title_text="Mission radius with RFP reserves (km)", range=[0, 420])
    fig.update_yaxes(title_text=f"Passengers ({PAX_MASS_KG:.1f} kg each)", range=[0, 17.5], dtick=2)
    return save(fig, path, 6.6, 4.2)


def fig_wat(d: Data, path: Path) -> Path:
    """OGE hover ceiling against mass for TOP and MCP (ISA+15), MGW marked."""
    rows = sorted(d["envelope"]["wat"], key=lambda r: r["mass_kg"])
    mass = [r["mass_kg"] for r in rows]
    fig = new()
    fig.add_trace(line(mass, [r["top_m"] for r in rows], "TOP (2 engines, 5 min)", BLUE))
    fig.add_trace(line(mass, [r["mcp_m"] for r in rows], "MCP (2 engines)", PURPLE, dash="dash"))
    ref_v(fig, d["mgw_kg"], f"MGW {d['mgw_kg']:,.0f} kg", ORANGE, pos="top right")
    ref_h(fig, CRUISE_ALTITUDE_M, "1,830 m cruise", GREY, dash="dot", pos="bottom left")
    fig.update_xaxes(title_text="Gross mass (kg)")
    fig.update_yaxes(title_text="OGE hover ceiling, ISA+15 (m)", range=[0, 5600])
    return save(fig, path, 6.6, 4.2)


def fig_speed_altitude(d: Data, path: Path) -> Path:
    """Altitude against the three speed limits at MGW: power, tip Mach and retreating stall."""
    rows = d["envelope"]["speed_altitude"]
    h = [r["altitude_m"] for r in rows]
    fig = new()
    for key, name, color, dash in (
        ("vmax_power_kt", "power: MCP = required", BLUE, "solid"),
        ("tip_mach_kt", "advancing tip M 0.92", RED, "dash"),
        ("stall_kt", "retreating-blade stall, 1 g", ORANGE, "dot"),
    ):
        fig.add_trace(line([r[key] for r in rows], h, name, color, dash=dash))
    ref_h(fig, CRUISE_ALTITUDE_M, "cruise 1,830 m", GREY, dash="dot", pos="bottom left")
    vlrc = d["speeds"]["vlrc_m_s"] / KNOT_M_S
    ref_v(fig, vlrc, f"V<sub>LRC</sub> {vlrc:.0f} kt", LIGHT, dash="dot", pos="bottom right")
    fig.update_xaxes(title_text="True airspeed, MGW, ISA+15 (kt)", range=[80, 220])
    fig.update_yaxes(title_text="Pressure altitude (m)", range=[0, 4600])
    return save(fig, path, 6.6, 4.2)


def fig_lift_drag(d: Data, path: Path) -> Path:
    """Stacked main-rotor power and the effective lift-to-drag ratio at 1,830 m."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] == CRUISE_ALTITUDE_M]
    kt = [r["kt"] for r in rows]
    fig = new(1, 2, horizontal_spacing=0.12, column_widths=[0.55, 0.45])
    for key, color in (
        ("induced", BLUE),
        ("profile", PURPLE),
        ("parasite", ORANGE),
        ("tail", GREY),
    ):
        fig.add_trace(
            go.Scatter(
                x=kt,
                y=[r[key] for r in rows],
                name=key,
                stackgroup="p",
                line={"color": color, "width": 0.8},
            ),
            row=1,
            col=1,
        )
    ld = [r["lift_drag_e"] for r in rows]
    best = max(range(len(ld)), key=ld.__getitem__)
    fig.add_trace(line(kt, ld, "", BLUE, showlegend=False), row=1, col=2)
    note(
        fig,
        kt[best],
        ld[best],
        f"max {ld[best]:.1f} at {kt[best]} kt",
        BLUE,
        dx=0,
        dy=-14,
        row=1,
        anchor="right",
        col=2,
    )
    fig.update_xaxes(title_text="True airspeed, 1,830 m, MGW (kt)", range=[kt[0], kt[-1]])
    fig.update_yaxes(title_text="Shaft power (kW)", row=1, col=1)
    title = "L/D<sub>e</sub> = m g V / P<sub>MR</sub>"
    fig.update_yaxes(title_text=title, range=[0.0, 1.15 * ld[best]], row=1, col=2)
    return save(fig, path, 7.4, 4.0)


def fig_span_loading(d: Data, path: Path) -> Path:
    """Hover thrust per span and C_l/C_l,max against r/R at MGW, sea level."""
    s = d["envelope"]["span_loading"]
    fig = new(1, 2, horizontal_spacing=0.12)
    fig.add_trace(
        line(s["x"], [t / 1e3 for t in s["thrust_n_per_m"]], "", BLUE, showlegend=False),
        row=1,
        col=1,
    )
    fig.add_trace(line(s["x"], s["load"], "", PURPLE, showlegend=False), row=1, col=2)
    ref_h(fig, 1.0, "stall", RED, dash="solid", pos="top left", row=1, col=2)
    for col in (1, 2):
        ref_v(fig, 0.75, "taper", GREY, dash="dot", pos="bottom left", row=1, col=col)
        ref_v(fig, 0.929, "tip", GREY, dash="dot", pos="bottom left", row=1, col=col)
    fig.update_xaxes(title_text="r/R", range=[0.15, 1.0])
    fig.update_yaxes(title_text="dT/dr, all blades (kN/m)", row=1, col=1)
    fig.update_yaxes(title_text="C<sub>l</sub> / C<sub>l,max</sub>", range=[0, 1.1], row=1, col=2)
    return save(fig, path, 7.4, 3.8)
