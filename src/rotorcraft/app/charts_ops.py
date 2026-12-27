"""Review charts (Plotly): one engine inoperative, deck landing, engines, point performance."""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import BLUE, GREY, ORANGE, PURPLE, RED, line, new, ref_h, ref_v, save
from rotorcraft.common.constants import (
    CAT_A_NR_FLOOR,
    DECK_MASS_LIMIT_KG,
    OEI_SINK_LIMIT_M_S,
)
from rotorcraft.common.units import m_s_to_kt

__all__ = [
    "fig_engines",
    "fig_landing",
    "fig_oei_static",
    "fig_point",
]

Data = dict[str, Any]


def fig_oei_static(d: Data, path: Path) -> Path:
    """Largest mass held by one engine at its 30-s rating, against airspeed."""
    o = d["oei"]
    kt = np.array(o["speeds_kt"])
    mass = np.array([np.nan if m is None else m / 1000.0 for m in o["mass_limit_kg"]])
    capped = np.isnan(mass)
    fig = new()
    fig.add_trace(
        line(kt, mass, "static OEI 30-s mass limit", BLUE, mode="lines+markers", marker={"size": 8})
    )
    fig.add_trace(
        go.Scatter(
            x=kt[capped],
            y=np.full(capped.sum(), 12.0),
            mode="markers",
            name="limit ≥ 12 t (search ceiling)",
            marker={"symbol": "triangle-up", "size": 11, "color": BLUE},
        )
    )
    for key, color in (("m1", ORANGE), ("m2", PURPLE)):
        m = o["landing"][key]["mass_kg"] / 1000.0
        ref_h(fig, m, f"{key.upper()} approach {m * 1000:,.0f} kg", color, pos="bottom right")
    ref_v(
        fig,
        m_s_to_kt(o["ldp_speed_m_s"]),
        f"LDP {m_s_to_kt(o['ldp_speed_m_s']):.2f} kt",
        RED,
        dash="solid",
    )
    fig.add_hline(y=DECK_MASS_LIMIT_KG / 1000.0, line={"color": GREY, "width": 1})
    fig.update_xaxes(title_text="Airspeed at sea level ISA+15 (kt)")
    fig.update_yaxes(title_text="Mass (t)", range=[9.0, 12.3])
    return save(fig, path, 6.4, 3.8)


def fig_landing(d: Data, path: Path) -> Path:
    """CAT A rejected landing after an engine failure at the LDP (M1 approach mass)."""
    ld = d["oei"]["landing"]["m1"]
    t = ld["time_s"]
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.08, specs=[[{}], [{"secondary_y": True}]])
    fig.add_trace(
        line(t, ld["required_kw"], "required P<sub>level</sub> + k m g w + m V dV/dt", BLUE),
        row=1,
        col=1,
    )
    fig.add_trace(
        line(t, [ld["available_kw"]] * len(t), "OEI 30-s net available", ORANGE, dash="dash"),
        row=1,
        col=1,
    )
    fig.add_trace(line(t, 100 * np.array(ld["nr"]), "rotor speed NR", PURPLE), row=2, col=1)
    fig.add_trace(
        line(t, ld["height_m"], "height above deck (right)", GREY, width=1.8, dash="dot"),
        row=2,
        col=1,
        secondary_y=True,
    )
    fig.add_hline(y=100 * CAT_A_NR_FLOOR, line={"color": RED, "width": 1.5}, row=2, col=1)
    fig.update_yaxes(title_text="Shaft power (kW)", range=[500, 2600], row=1, col=1)
    fig.update_yaxes(title_text="NR (%)", range=[85, 101], row=2, col=1, secondary_y=False)
    fig.update_yaxes(
        title_text="Height (m)",
        showgrid=False,
        rangemode="tozero",
        dtick=5,
        row=2,
        col=1,
        secondary_y=True,
    )
    fig.update_xaxes(title_text="Time after engine failure at LDP (s)", row=2, col=1)
    return save(fig, path, 6.4, 4.2)


def fig_point(d: Data, path: Path) -> Path:
    """Climb rate at MCP and autorotative descent rate against airspeed, MGW (ISA+15)."""
    p = d["point"]
    fig = new(1, 2, horizontal_spacing=0.09)
    for key, label, color in (("sea_level", "sea level", BLUE), ("cruise", "1,830 m", ORANGE)):
        c = p[key]
        fig.add_trace(
            line(c["speeds_kt"], c["climb_m_s"], f"{label}, MCP {c['mcp_kw']:,.0f} kW", color),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=[c["best_climb_kt"]],
                y=[c["best_climb_m_s"]],
                mode="markers",
                showlegend=False,
                marker={"size": 10, "color": color},
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            line(c["speeds_kt"], c["autorotation_m_s"], label, color, showlegend=False),
            row=1,
            col=2,
        )
        fig.add_trace(
            go.Scatter(
                x=[c["min_descent_kt"]],
                y=[c["min_descent_m_s"]],
                mode="markers",
                showlegend=False,
                marker={"size": 10, "color": color},
            ),
            row=1,
            col=2,
        )
        if c["vmax_kt"] is not None:
            fig.add_trace(
                go.Scatter(
                    x=[c["vmax_kt"]],
                    y=[0.0],
                    mode="markers",
                    showlegend=False,
                    marker={"symbol": "triangle-down", "size": 12, "color": color},
                ),
                row=1,
                col=1,
            )
    fig.add_hline(y=0.0, line={"color": GREY, "width": 1}, row=1, col=1)
    ref_v(
        fig,
        p["turn_stall_free_kt"],
        "1.15 g stall-free limit, 1,830 m",
        RED,
        pos="bottom left",
        row=1,
        col=1,
    )
    ref_h(
        fig,
        OEI_SINK_LIMIT_M_S,
        "touchdown sink 3 ft/s: flare needed",
        PURPLE,
        dash="dot",
        pos="top left",
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Airspeed (kt)")
    fig.update_yaxes(title_text="Rate of climb (m/s)", row=1, col=1)
    fig.update_yaxes(
        title_text="Autorotative rate of descent (m/s)", rangemode="tozero", row=1, col=2
    )
    return save(fig, path, 11.0, 3.9)


def fig_engines(d: Data, path: Path) -> Path:
    """One-engine power margin at 12 t and 46.65 kt, RFP and TCDS ratings."""
    eng = d["rev3"]["engines"][::-1]
    names = [e["name"] for e in eng]
    fig = new()
    fig.add_trace(
        go.Bar(
            y=names,
            x=[e["heavy_rfp_margin_kw"] for e in eng],
            orientation="h",
            name="RFP: 1.37 MCP",
            marker_color=BLUE,
        )
    )
    fig.add_trace(
        go.Bar(
            y=names,
            x=[e["heavy_tcds_margin_kw"] for e in eng],
            orientation="h",
            name="TCDS 30 s",
            marker_color=PURPLE,
        )
    )
    fig.add_trace(
        go.Scatter(
            y=names,
            x=[e["ldp_rfp_margin_kw"] for e in eng],
            mode="markers",
            name="M1 approach mass, RFP",
            marker={"symbol": "diamond", "size": 10, "color": ORANGE},
        )
    )
    fig.add_vline(x=0.0, line={"color": RED, "width": 1.4})
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_xaxes(
        title_text="One-engine power margin at 46.65 kt (kW), 12 t unless marked", showgrid=True
    )
    fig.update_yaxes(showgrid=False, tickfont={"size": 12})
    return save(fig, path, 6.6, 3.9)
