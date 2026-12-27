"""Review charts (Plotly): rotor sizing, hover, forward flight, yaw, OEI and point performance."""

from pathlib import Path
from typing import Any, Literal

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    GRID,
    INK,
    LIGHT,
    ORANGE,
    PURPLE,
    RED,
    line,
    new,
    note,
    ref_h,
    save,
    star,
)
from rotorcraft.common.constants import (
    TAIL_DIAMETER_M,
    TAIL_WIND_EFFECTIVENESS,
)
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.closed_form import hover_cp

__all__ = [
    "fig_hover",
    "fig_power_curve",
    "fig_radius",
    "fig_rbs",
    "fig_stall",
    "fig_yaw_polar",
    "fig_yaw_wind",
]

Data = dict[str, Any]


def fig_radius(d: Data, path: Path) -> Path:
    """Radius sweep at fixed equivalent solidity: D-value and hover power."""
    rows = d["trades"]["radius"]
    dia = [2 * r["radius_m"] for r in rows]
    fig = new(1, 2, horizontal_spacing=0.14)
    fig.add_trace(
        go.Scatter(
            x=dia,
            y=[r["d_value_m"] for r in rows],
            mode="lines+markers+text",
            line={"color": BLUE, "width": 2.6},
            marker={"size": 9},
            text=[f"{r['margin_m'] + 0.0:.2f}".replace("-0.00", "0.00") for r in rows],
            textposition="bottom right",
            textfont={"size": 12, "color": GREY},
            showlegend=False,
        ),
        row=1,
        col=1,
    )
    ref_h(fig, 20.88, "limit 20.88 m", RED, dash="solid", pos="bottom left", row=1, col=1)
    fig.add_trace(
        line(
            dia,
            [r["hover_kw"] for r in rows],
            "",
            PURPLE,
            mode="lines+markers",
            marker={"size": 9},
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    star(fig, 16.4, rows[2]["hover_kw"], legend=False, row=1, col=2)
    fig.update_xaxes(title_text="Main rotor diameter (m)", range=[15.4, 17.6])
    fig.update_yaxes(title_text="D-value (m)", row=1, col=1)
    fig.update_yaxes(title_text="Installed OGE hover power (kW)", row=1, col=2)
    return save(fig, path, 7.0, 3.6)


def fig_hover(d: Data, path: Path) -> Path:
    """BEMT points on the lecture modified-momentum curve."""
    ct = np.linspace(0.006, 0.0125, 60)
    cp = hover_cp(ct, d["hover"]["sigma_e"])
    pts = d["trades"]["rpm"]
    pct, pcp = np.array([p["ct"] for p in pts]), np.array([p["cp"] for p in pts])
    fig = new(1, 2, horizontal_spacing=0.14)
    curves = (
        (cp * 1e3, pcp * 1e3, d["hover"]["cp"] * 1e3),
        (ct**1.5 / np.sqrt(2.0) / cp, pct**1.5 / np.sqrt(2.0) / pcp, d["hover"]["fm"]),
    )
    for col, (curve, points, design) in enumerate(curves, start=1):
        fig.add_trace(
            line(
                ct * 1e3,
                curve,
                "notes: κ = 1.15, C<sub>d0</sub> = 0.01",
                GREY,
                width=1.8,
                dash="dash",
                showlegend=col == 1,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=pct * 1e3,
                y=points,
                mode="markers",
                name="BEMT, 230-262 rpm",
                marker={"size": 10, "color": BLUE},
                showlegend=col == 1,
            ),
            row=1,
            col=col,
        )
        star(fig, d["hover"]["ct"] * 1e3, design, "design 248 rpm", legend=col == 1, row=1, col=col)
    fig.update_xaxes(title_text="C<sub>T</sub> × 10<sup>3</sup>")
    fig.update_yaxes(title_text="C<sub>P</sub> × 10<sup>3</sup>", row=1, col=1)
    fig.update_yaxes(title_text="Figure of merit FM", range=[0.6, 0.8], row=1, col=2)
    return save(fig, path, 7.0, 3.6)


def fig_power_curve(d: Data, path: Path) -> Path:
    """Sea-level power components: trimmed BET (solid) and lecture equation (dashed)."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] == 0.0]
    kt = [r["kt"] for r in rows]
    notes = d["power_curve"]["notes"]
    fig = new()
    for key, color in (("induced", BLUE), ("profile", PURPLE), ("parasite", ORANGE)):
        fig.add_trace(line(kt, [r[key] for r in rows], key, color))
        fig.add_trace(line(kt, notes[key], "", color, width=1.6, dash="dash", showlegend=False))
    total_notes = (
        np.array(notes["induced"])
        + np.array(notes["profile"])
        + np.array(notes["parasite"])
        + np.array([r["tail"] for r in rows])
    ) / 0.97 + 45.0
    fig.add_trace(
        line(kt, [r["installed"] for r in rows], "installed (tail, η 0.97, 45 kW)", GREY, width=3.4)
    )
    fig.add_trace(line(kt, total_notes, "lecture equation (dashed)", GREY, width=1.8, dash="dash"))
    fig.update_xaxes(title_text="True airspeed, sea level ISA+15, MGW (kt)")
    fig.update_yaxes(title_text="Power (kW)", range=[0, 2800])
    return save(fig, path, 6.8, 4.0)


def _disc_map(fig: go.Figure, sm: Data, col: int) -> None:
    """C_l / C_l,max over the disc, seen from above, nose up, in polar subplot (1, col)."""
    psi, x, load = np.array(sm["psi_deg"]), np.array(sm["x"]), np.array(sm["load"])
    dpsi = float(np.diff(psi).mean())
    # The stations are not evenly spaced: each ring reaches halfway to its neighbours.
    edges = np.concatenate(([x[0]], 0.5 * (x[1:] + x[:-1]), [x[-1]]))
    indexing: Literal["ij", "xy"] = "ij" if load.shape == (psi.size, x.size) else "xy"
    pp, base = np.meshgrid(psi, edges[:-1], indexing=indexing)
    height = np.meshgrid(psi, np.diff(edges), indexing=indexing)[1]
    fig.add_trace(
        go.Barpolar(
            theta=pp.ravel(),
            r=height.ravel(),
            base=base.ravel(),
            width=np.full(pp.size, dpsi),
            marker={
                "color": load.ravel(),
                "colorscale": "Viridis",
                "cmin": 0.2,
                "cmax": 1.1,
                # Edges in the fill colour close the anti-aliasing seams between cells.
                "line": {
                    "width": 1,
                    "color": load.ravel(),
                    "colorscale": "Viridis",
                    "cmin": 0.2,
                    "cmax": 1.1,
                },
                "colorbar": {"len": 0.8, "thickness": 12, "x": 1.02, "tickfont": {"size": 12}},
            },
            showlegend=False,
        ),
        row=1,
        col=col,
    )
    fig.update_polars(
        angularaxis={
            "rotation": 270,
            "direction": "counterclockwise",
            "tickvals": [0, 90, 180, 270],
            "ticktext": ["0°", "90°", "180°", "270°"],
            "tickfont": {"size": 12},
        },
        radialaxis={
            "showticklabels": False,
            "showline": False,
            "ticks": "",
            "showgrid": False,
            "range": [0, float(x[-1])],
        },
        bargap=0,
        bgcolor="white",
    )
    fig.update_polars(angularaxis_showgrid=False, angularaxis_showline=False)


def fig_stall(d: Data, path: Path) -> Path:
    """Blade count / solidity stall screen and the 6-blade disc map at 135 KTAS."""
    rows = d["trades"]["count"]
    fig = new(
        1,
        2,
        specs=[[{"type": "xy"}, {"type": "polar"}]],
        column_widths=[0.55, 0.45],
        horizontal_spacing=0.1,
    )
    vals = [min(r["stall"], 1.6) for r in rows]
    colors = [
        RED if r["stall"] > 1.0 or not r["trim"] else (ORANGE if r["blades"] == 6 else LIGHT)
        for r in rows
    ]
    fig.add_trace(
        go.Bar(
            x=[f"{r['blades']}×{r['chord_m']:.2f}" for r in rows],
            y=vals,
            marker_color=colors,
            text=["no trim" if not r["trim"] else f"{r['stall']:.2f}" for r in rows],
            textposition="outside",
            textfont={"size": 12, "color": BLUE},
            cliponaxis=False,
            showlegend=False,
        ),
        row=1,
        col=1,
    )
    fig.add_hline(y=1.0, line={"color": RED, "width": 1.5}, row=1, col=1)
    _disc_map(fig, d["trades"]["stall_map"], col=2)
    fig.update_layout(margin={"t": 36})
    fig.update_xaxes(title_text="N<sub>b</sub> × c (m)", tickangle=-30, row=1, col=1)
    fig.update_yaxes(
        title_text="peak C<sub>l</sub>/C<sub>l,max</sub>, 135 KTAS", range=[0, 1.75], row=1, col=1
    )
    fig.add_annotation(
        text="6 blades, C<sub>l</sub>/C<sub>l,max</sub> (advancing side right)",
        xref="paper",
        yref="paper",
        x=0.82,
        y=1.1,
        showarrow=False,
        font={"size": 13},
    )
    return save(fig, path, 7.2, 3.6)


def fig_rbs(d: Data, path: Path) -> Path:
    """Retreating-blade stall screen: disc map at V_LRC and the peak ratio per airfoil panel."""
    rb = d["retreating_blade"]
    kt = [m_s_to_kt(v) for v in rb["speeds_m_s"]]
    v_lrc = m_s_to_kt(rb["v_lrc_m_s"])
    fig = new(1, 2, specs=[[{"type": "polar"}, {"type": "xy"}]], column_widths=[0.42, 0.58])
    _disc_map(fig, rb["map"], col=1)
    inner, middle, outer = rb["panels"]
    for y, name, color, width, dash in (
        (outer, "outer blade, SC1095 (0.84R to tip)", BLUE, 3.0, "solid"),
        (middle, "mid-span, SC1094 R8", PURPLE, 1.8, "dash"),
        (inner, "inner blade, SC1095 (0.45-0.48R)", ORANGE, 1.8, "dot"),
    ):
        fig.add_trace(line(kt, y, name, color, width=width, dash=dash), row=1, col=2)
    ref_h(fig, 1.0, "static stall", RED, dash="solid", row=1, col=2)
    star(fig, v_lrc, rb["f_lrc"], legend=False, row=1, col=2)
    note(
        fig, v_lrc, rb["f_lrc"], f"V<sub>LRC</sub> {v_lrc:.0f} kt, {rb['f_lrc']:.2f}",
        BLUE, dx=-10, dy=-12, anchor="right", row=1, col=2,
    )  # fmt: skip
    fig.update_xaxes(title_text="True airspeed at 1830 m, ISA+15 (kt)", row=1, col=2)
    fig.update_yaxes(
        title_text="peak C<sub>l</sub>/C<sub>l,max</sub>", range=[0.4, 1.1], row=1, col=2
    )
    fig.update_layout(margin={"t": 40}, legend={"x": 0.45, "orientation": "v"})
    return save(fig, path, 9.6, 4.6)


def fig_yaw_wind(d: Data, path: Path) -> Path:
    """Worst-heading tail thrust demand against wind speed at MGW and low weight."""
    y = d["yaw"]
    kt = [m_s_to_kt(w) for w in y["winds_m_s"]]
    fig = new()
    fig.add_trace(
        line(
            kt,
            np.array(y["mgw"]["worst_n"]) / 1000.0,
            f"MGW {d['mgw_kg']:,.0f} kg",
            BLUE,
            mode="lines+markers",
            marker={"size": 6},
        )
    )
    fig.add_trace(
        line(
            kt,
            np.array(y["low"]["worst_n"]) / 1000.0,
            f"low weight {y['low_mass_kg']:,.0f} kg",
            PURPLE,
            mode="lines+markers",
            marker={"size": 6, "symbol": "square"},
        )
    )
    for tail, color in zip(y["tails"][1:3], (RED, ORANGE), strict=True):
        ref_h(
            fig,
            TAIL_WIND_EFFECTIVENESS * tail["capacity_n"] / 1000.0,
            f"0.75 T<sub>max</sub>, Ø{tail['diameter_m']:.2f} m",
            color,
            pos="top right",
        )
    fig.update_xaxes(title_text="Wind speed, worst heading (kt)")
    fig.update_yaxes(title_text="Required tail thrust (kN)")
    return save(fig, path, 6.6, 3.9)


def fig_yaw_polar(d: Data, path: Path) -> Path:
    """Tail thrust demand against wind bearing at 35 kt."""
    y = d["yaw"]
    fig = new(specs=[[{"type": "polar"}]])
    for key, color, name in (("mgw", BLUE, "MGW"), ("low", PURPLE, "low weight")):
        b, t = np.array(y[key]["polar35"]).T
        fig.add_trace(
            go.Scatterpolar(
                theta=np.append(b, b[0]),
                r=np.append(t, t[0]) / 1000.0,
                mode="lines",
                name=name,
                line={"color": color, "width": 2.6},
            )
        )
    tail = next(t for t in y["tails"] if t["diameter_m"] == TAIL_DIAMETER_M)
    cap = TAIL_WIND_EFFECTIVENESS * tail["capacity_n"] / 1000.0
    th = np.linspace(0, 360, 121)
    fig.add_trace(
        go.Scatterpolar(
            theta=th,
            r=np.full_like(th, cap),
            mode="lines",
            name=f"0.75 T<sub>max</sub> Ø{TAIL_DIAMETER_M}",
            line={"color": RED, "dash": "dash", "width": 1.6},
        )
    )
    fig.update_polars(
        bgcolor="white",
        angularaxis={
            "rotation": 90,
            "direction": "clockwise",
            "tickfont": {"size": 12},
            "gridcolor": GRID,
            "linecolor": INK,
        },
        radialaxis={
            "range": [0, 9],
            "tickfont": {"size": 11, "color": GREY},
            "gridcolor": GRID,
            "angle": 22.5,
            "tickangle": 22.5,
        },
    )
    fig.update_layout(
        legend={"orientation": "h", "y": -0.08, "yanchor": "top", "font": {"size": 12}},
        margin={"t": 52},
    )
    fig.add_annotation(
        text="35 kt wind from bearing (kN)",
        xref="paper",
        yref="paper",
        x=0.5,
        y=1.16,
        showarrow=False,
        font={"size": 13},
    )
    return save(fig, path, 4.0, 4.0)
