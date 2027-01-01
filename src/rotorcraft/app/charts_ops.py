"""Review charts (Plotly): one engine inoperative, deck landing, engines, point performance."""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    LIGHT,
    ORANGE,
    PURPLE,
    RED,
    hover_key,
    hover_line,
    legend_box,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
)
from rotorcraft.common.constants import (
    CAT_A_CLEARANCE_M,
    CAT_A_NR_FLOOR,
    D_VALUE_LIMIT_M,
    DECK_MASS_LIMIT_KG,
    DEVELOPMENT_COST_RANGE_USD_2025,
    DEVELOPMENT_COST_USD_2025,
    HELIDECK_HEIGHT_M,
    OEI_RECOGNITION_S,
    OEI_SINK_LIMIT_M_S,
    PROFIT_MARKUPS,
)
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.cost import break_even_aircraft, profit_per_aircraft_usd

__all__ = [
    "break_even_chart",
    "fig_break_even",
    "fig_engines",
    "fig_landing",
    "fig_oei_static",
    "fig_point",
    "fig_takeoff",
]

Data = dict[str, Any]


def fig_oei_static(d: Data, path: Path) -> Path:
    """Largest mass held by one engine at its 30-s rating, against airspeed."""
    o = d["oei"]
    kt = np.array(o["speeds_kt"])
    mass = np.array([np.nan if m is None else m / 1000.0 for m in o["mass_limit_kg"]])
    capped = np.isnan(mass)
    fig = new()
    marks = {"size": 8}
    hover_line(fig, kt, mass, "one-engine mass limit", BLUE, mode="lines+markers", marker=marks)
    hover_key(fig)
    fig.add_trace(
        go.Scatter(
            x=kt[capped],
            y=np.full(capped.sum(), 12.0),
            mode="markers",
            name="12 t or more (end of search)",
            marker={"symbol": "triangle-up", "size": 11, "color": BLUE},
        )
    )
    for key, color, pos in (("m1", ORANGE, "top right"), ("m2", PURPLE, "bottom right")):
        m = o["landing"][key]["mass_kg"] / 1000.0
        ref_h(fig, m, f"{key.upper()} approach {m * 1000:,.0f} kg", color, pos=pos)
    ref_v(
        fig,
        m_s_to_kt(o["ldp_speed_m_s"]),
        f"LDP {m_s_to_kt(o['ldp_speed_m_s']):.2f} kt",
        RED,
        dash="solid",
    )
    text = f"helideck limit {DECK_MASS_LIMIT_KG:,.0f} kg"
    ref_h(fig, DECK_MASS_LIMIT_KG / 1000.0, text, GREY, dash="solid", pos="bottom left")
    fig.update_xaxes(title_text="Airspeed at sea level ISA+15 (kt)", range=[-3, 83])
    title = "Mass held by one engine, 1.37 MCP (t)"
    lowest = o["landing"]["m2"]["mass_kg"] / 1000.0 - 0.35  # room for the label below the line
    fig.update_yaxes(title_text=title, range=[lowest, 12.3])
    return save(fig, path, 7.2, 4.4)


def fig_landing(d: Data, path: Path) -> Path:
    """CAT A rejected landing after an engine failure at the LDP (M1 approach mass)."""
    ld = d["oei"]["landing"]["m1"]
    t = ld["time_s"]
    floor = 100 * CAT_A_NR_FLOOR
    fig = new(3, 1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.46, 0.27, 0.27])
    power = "required: P(V, w) + load factor + m V dV/dt + m w dw/dt"
    fig.add_trace(line(t, ld["required_kw"], power, BLUE), row=1, col=1)
    available = [ld["available_kw"]] * len(t)
    fig.add_trace(
        line(t, available, "one engine, 1.37 MCP, net", ORANGE, dash="dash"), row=1, col=1
    )
    text = f"{OEI_RECOGNITION_S:.0f} s recognition,<br>then deceleration"
    note(fig, OEI_RECOGNITION_S, ld["required_kw"][0], text, GREY, dx=0, dy=-26)
    fig.add_trace(line(t, 100 * np.array(ld["nr"]), "", PURPLE, showlegend=False), row=2, col=1)
    ref_h(fig, floor, f"team limit {floor:.0f} %", RED, dash="solid", row=2, col=1)
    fig.add_trace(line(t, ld["height_m"], "", GREY, showlegend=False), row=3, col=1)
    fig.update_yaxes(title_text="Power (kW)", range=[400, 2400], tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(title_text="N<sub>R</sub> (%)", range=[87, 103], dtick=5, row=2, col=1)
    fig.update_yaxes(title_text="Height (m)", range=[-1, 18], dtick=5, row=3, col=1)
    fig.update_xaxes(title_text="Time after engine failure at the LDP (s)", row=3, col=1)
    return save(fig, path, 7.2, 5.4)


def _takeoff_panel(fig: go.Figure, cases: Data, row: int, title: str) -> None:
    """Continued and rejected paths of one take-off, Brief rating solid, certificate dashed."""
    show = row == 1
    for key, dash, label in (("brief", "solid", "Brief"), ("certificate", "dash", "certificate")):
        case = cases[key]
        x0 = case["normal"]["distance_m"][-1] if "normal" in case else 0.0
        for part, color in (("continued", BLUE), ("rejected", ORANGE)):
            x = x0 + np.array(case[part]["distance_m"])
            name = f"{part}, {label}"
            trace = line(x, case[part]["height_m"], name, color, dash=dash, showlegend=show)
            fig.add_trace(trace, row=row, col=1)
        up = case.get("normal", {"distance_m": [0, 0], "height_m": [0, case["tdp_height_m"]]})
        name = "both engines"
        trace = line(up["distance_m"], up["height_m"], name, GREY, dash=dash)
        fig.add_trace(trace.update(showlegend=show and key == "brief"), row=row, col=1)
        mark = {"size": 9, "color": RED, "symbol": "circle"}
        trace = go.Scatter(x=[x0], y=[case["tdp_height_m"]], mode="markers", marker=mark)
        trace.update(name="decision point (TDP)", showlegend=show and key == "brief")
        fig.add_trace(trace, row=row, col=1)
    fig.update_yaxes(title_text=title, row=row, col=1)


def fig_takeoff(d: Data, path: Path) -> Path:
    """Category A take-off paths after an engine failure at the TDP: runway and helideck (M1)."""
    c = d["cat_a"]
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.07, row_heights=[0.45, 0.55])
    _takeoff_panel(fig, c["runway"], 1, "Height above<br>the runway (m)")
    _takeoff_panel(fig, c["deck"]["m1"], 2, "Height above<br>the helideck (m)")
    ref_h(fig, CAT_A_CLEARANCE_M, "15 ft", PURPLE, dash="dot", pos="bottom right", row=1, col=1)
    ref_h(fig, -HELIDECK_HEIGHT_M, "sea", LIGHT, dash="solid", pos="top right", row=2, col=1)
    half = D_VALUE_LIMIT_M / 2.0
    deck = {"type": "rect", "x0": -half, "x1": half, "y0": -2.0, "y1": 0.0}
    fig.add_shape(deck | {"fillcolor": GREY, "line": {"width": 0}}, row=2, col=1)
    fig.update_yaxes(range=[0, 40], dtick=10, row=1, col=1)
    fig.update_yaxes(range=[-38, 40], dtick=10, row=2, col=1)
    title = "Distance from the start of the take-off (m)"
    fig.update_xaxes(range=[-15, 400])
    fig.update_xaxes(title_text=title, row=2, col=1)
    return save(fig, path, 7.2, 5.5)


def _point_mark(fig: go.Figure, x: float, y: float, color: str, row: int, symbol: str) -> None:
    mark = {"size": 11, "color": color, "symbol": symbol}
    trace = go.Scatter(x=[x], y=[y], mode="markers", showlegend=False, marker=mark)
    fig.add_trace(trace, row=row, col=1)


def fig_point(d: Data, path: Path) -> Path:
    """Climb rate at MCP and autorotative descent rate against airspeed, MGW (ISA+15)."""
    p = d["point"]
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.06)
    for key, label, color, dy in (
        ("sea_level", "sea level", BLUE, 14),
        ("cruise", "1,830 m", ORANGE, -14),
    ):
        c = p[key]
        kt = c["speeds_kt"]
        name = f"{label}, both engines at MCP, {c['mcp_kw']:,.0f} kW"
        fig.add_trace(line(kt, c["climb_m_s"], name, color), row=1, col=1)
        fig.add_trace(line(kt, c["autorotation_m_s"], "", color, showlegend=False), row=2, col=1)
        best, descent = c["best_climb_kt"], c["min_descent_kt"]
        _point_mark(fig, best, c["best_climb_m_s"], color, 1, "circle")
        _point_mark(fig, descent, c["min_descent_m_s"], color, 2, "circle")
        _point_mark(fig, c["vmax_kt"], 0.0, color, 1, "triangle-down")
        text = f"{c['best_climb_m_s']:.1f} m/s at {best:.0f} kt"
        note(fig, best, c["best_climb_m_s"], text, color, dx=0, dy=16, anchor="center")
        text = f"{c['min_descent_m_s']:.1f} m/s at {descent:.0f} kt"
        note(fig, descent, c["min_descent_m_s"], text, color, dx=0, dy=dy, anchor="center", row=2)
        side, anchor = (8, "left") if key == "sea_level" else (-8, "right")
        text = f"V<sub>max</sub> {c['vmax_kt']:.0f} kt"
        note(fig, c["vmax_kt"], 0.0, text, color, dx=side, dy=14 - 28 * (side > 0), anchor=anchor)
    fig.add_hline(y=0.0, line={"color": GREY, "width": 1}, row=1, col=1)
    limit = p["turn_stall_free_kt"]
    text = f"1.15 g stall limit at 1,830 m, {limit:.0f} kt"
    ref_v(fig, limit, text, RED, pos="top left", row=1, col=1)
    ref_h(
        fig,
        OEI_SINK_LIMIT_M_S,
        "touchdown sink 3 ft/s: flare needed",
        PURPLE,
        dash="dot",
        row=2,
        col=1,
    )
    fig.update_xaxes(title_text="True airspeed (kt)", row=2, col=1)
    fig.update_yaxes(title_text="Rate of climb (m/s)", range=[-7, 21], row=1, col=1)
    fig.update_yaxes(title_text="Rate of descent (m/s)", range=[0, 40], row=2, col=1)
    return save(fig, path, 7.2, 5.5)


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
            name="30 s rating = 1.37 MCP (RFP)",
            marker_color=BLUE,
        )
    )
    fig.add_trace(
        go.Bar(
            y=names,
            x=[e["heavy_tcds_margin_kw"] for e in eng],
            orientation="h",
            name="certificate 30 s rating",
            marker_color=PURPLE,
        )
    )
    fig.add_trace(
        go.Scatter(
            y=names,
            x=[e["ldp_rfp_margin_kw"] for e in eng],
            mode="markers",
            name="M1 approach mass, 1.37 MCP",
            marker={"symbol": "diamond", "size": 10, "color": ORANGE},
        )
    )
    fig.add_vline(x=0.0, line={"color": RED, "width": 1.4})
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_xaxes(
        title_text="One-engine power margin at 46.65 kt (kW); bars: 12 t", tickformat=",.0f"
    )
    fig.update_yaxes(showgrid=False)
    return save(fig, path, 7.4, 4.6)


def break_even_chart(d: Data) -> go.Figure:
    """Draw the result of the manufacturer against the number of aircraft sold, US$ of 2025."""
    price = d["cost"]["price_2025"]
    low, high = DEVELOPMENT_COST_RANGE_USD_2025
    costs = (low, DEVELOPMENT_COST_USD_2025, high)
    most = break_even_aircraft(DEVELOPMENT_COST_USD_2025, price, min(PROFIT_MARKUPS))
    sold = np.array([0.0, 1.5 * most])
    fig = new()
    labels = ((BLUE, 8, 14, "left"), (ORANGE, -8, -14, "right"))  # below right, above left
    for markup, (color, dx, dy, anchor) in zip(PROFIT_MARKUPS, labels, strict=True):
        profit = profit_per_aircraft_usd(price, markup)
        result = (sold * profit - DEVELOPMENT_COST_USD_2025) / 1e9
        fig.add_trace(line(sold, result, f"profit {markup:.0%} of the cost", color))
        first, base, last = (break_even_aircraft(c, price, markup) for c in costs)
        mark = {"size": 10, "color": color}
        fig.add_trace(go.Scatter(x=[base], y=[0.0], mode="markers", marker=mark, showlegend=False))
        text = f"{base} ({first} to {last})"
        note(fig, base, 0.0, text, color, dx=dx, dy=dy, anchor=anchor)
    ref_h(fig, 0.0, "", GREY, dash="solid")
    cost = f"development {DEVELOPMENT_COST_USD_2025 / 1e9:.1f} billion (assumed)"
    note(fig, 0.6 * sold[1], -1.0, cost, GREY, dx=0, dy=0, anchor="center")
    fig.update_xaxes(title_text="Aircraft sold", range=[0, sold[1]])
    fig.update_yaxes(title_text="Result (billion US$)", range=[-1.25, 1.75], dtick=0.5)
    fig.update_layout(legend=legend_box(0.02, 0.98))
    return fig


def fig_break_even(d: Data, path: Path) -> Path:
    """Break-even of the manufacturer for both profit shares."""
    return save(break_even_chart(d), path, 7.2, 3.4)
