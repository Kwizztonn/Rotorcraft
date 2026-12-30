"""Review charts (Plotly): advance ratio, Mach limits and engine alternatives."""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    FONT,
    GREY,
    INK,
    LIGHT,
    NOTE_PX,
    ORANGE,
    PURPLE,
    RED,
    legend_box,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
    star,
)
from rotorcraft.common.constants import KNOT_M_S, MR_RPM, MR_TIP_START
from rotorcraft.common.units import M_PER_FT, m_s_to_kt
from rotorcraft.core.reference_rotors import PROUTY_CARDS

__all__ = [
    "fig_disc_mach",
    "fig_engine_options",
    "fig_mu_sweep",
    "fig_tip_speed_space",
    "stall_limit_kt",
]

Data = dict[str, Any]
_MU_GUIDE = 0.40  # conventional-rotor guideline [Seddon2011, ch. 6]
_CH53E_VNE_KT = 170.0  # red-line airspeed, sea level [NAVAIR1979CH53E, performance summary note E]
_TIP_MACH_LINES = (0.85, 0.88)  # drawn below the 0.92 limit to read the margin
_ENGINE_LABEL = {
    "T901, SFC 0.40 lb/(hp h)": "T901, 0.243 kg/kWh",
    "T901, SFC goal -25 %": "T901, SFC goal −25 %",
}
_DAY_STYLE = {
    "Cruise 1830 m, ISA+15": (BLUE, "solid"),
    "Sea level, ISA+15": (ORANGE, "dash"),
    "Sea level, ISA": (PURPLE, "dot"),
    "Sea level, -40 °C": (LIGHT, "dashdot"),
}


def stall_limit_kt(d: Data) -> float:
    """Airspeed (kt) at which the outer blade panel reaches its static C_l,max at 1,830 m."""
    rb = d["retreating_blade"]
    return m_s_to_kt(float(np.interp(1.0, rb["panels"][-1], rb["speeds_m_s"])))


def _outer_panel_kt(d: Data) -> float:
    """Airspeed (KTAS) above which the outer blade panel has the largest stall ratio."""
    rb = d["retreating_blade"]
    *others, outer = np.asarray(rb["panels"], dtype=np.float64)
    lead = outer - np.max(others, axis=0)
    last = int(np.flatnonzero(lead <= 0.0)[-1])  # an outer panel that always leads is an error
    pair = slice(last, last + 2)
    return m_s_to_kt(float(np.interp(0.0, lead[pair], np.asarray(rb["speeds_m_s"])[pair])))


def _divergence_use(rows: list[dict[str, float]]) -> list[float]:
    """Largest normal Mach number over M_dd of the critical section."""
    return [1.0 + r["margin"] / r["mdd"] for r in rows]


def _mach_against_speed(fig: go.Figure, a: Data) -> None:
    """Advancing-tip Mach number against airspeed on four days; V_max of the sizing day marked."""
    kt = np.linspace(80.0, 220.0, 71)
    for label, day in a["days"].items():
        color, dash = _DAY_STYLE[label]
        mach = (a["tip_speed_m_s"] + kt * KNOT_M_S) / day["sound_m_s"]
        name = label.replace("-40", "−40").replace("1830", "1,830")
        fig.add_trace(line(kt, mach, name, color, dash=dash), row=1, col=1)
        top, cold = day["vmax"], "-40" in label
        fig.add_trace(
            go.Scatter(
                x=[top["speed_kt"]],
                y=[top["tip_mach"]],
                mode="markers",
                name="V<sub>max</sub> (power)",
                showlegend="Cruise" in label,
                legendrank=1001,  # last entry
                marker={"symbol": "x" if cold else "circle", "size": 10, "color": color},
            ),
            row=1,
            col=1,
        )
        if cold:
            text = f"{top['speed_kt']:.0f} kt at −40 °C:<br>beyond available power"
            note(fig, top["speed_kt"], top["tip_mach"], text, INK, dx=-10, dy=-26, anchor="right")
    ref_h(fig, a["mach_limit"], "tip limit 0.92", INK, row=1, col=1)
    ref_h(fig, 1.0, "speed of sound", RED, dash="solid", row=1, col=1)


def _limit_use(fig: go.Figure, a: Data, stall_kt: float, bend_mu: float) -> None:
    """Draw the used part of the stall, tip Mach and drag-divergence limits."""
    rows = a["sweep"]
    vmax_kt = a["days"]["Cruise 1830 m, ISA+15"]["vmax"]["speed_kt"]
    mu, stall = [r["mu"] for r in rows], [r["stall_ratio"] for r in rows]
    for name, used, color, symbol in (
        ("retreating-blade stall", stall, ORANGE, "circle"),
        ("tip Mach / 0.92", [r["tip_mach"] / a["mach_limit"] for r in rows], BLUE, "square"),
        ("section Mach / M<sub>dd</sub>", _divergence_use(rows), PURPLE, "triangle-up"),
    ):
        marks = {"symbol": symbol, "size": 7}
        trace = line(mu, used, name, color, mode="lines+markers", marker=marks, legend="legend2")
        fig.add_trace(trace, row=2, col=1)
    ref_h(fig, 1.0, "limit reached", INK, pos="bottom left", row=2, col=1)
    text = "μ = 0.40, guide for V<sub>max</sub> (Seddon)"
    ref_v(fig, _MU_GUIDE, text, GREY, dash="dot", pos="top left", row=2, col=1)
    # The stall ratio is the largest of three airfoil panels, so it bends where another one governs.
    text = f"bend at μ = {bend_mu:.2f}: the outer<br>blade panel governs above it"
    note(fig, bend_mu, 0.75, text, ORANGE, dx=0, dy=28, anchor="center", row=2)
    text = f"V<sub>max</sub>: stall {stall_kt:.0f} kt,<br>power {vmax_kt:.0f} kt"
    note(fig, 0.45, 0.75, text, ORANGE, dx=0, dy=0, anchor="center", row=2)


def fig_mu_sweep(d: Data, path: Path) -> Path:
    """Advancing-tip Mach against airspeed on four days, and the use of each limit against mu."""
    a = d["advance_ratio"]
    fig = new(2, 1, vertical_spacing=0.17)
    _mach_against_speed(fig, a)
    bend_mu = _outer_panel_kt(d) * KNOT_M_S / a["tip_speed_m_s"]
    _limit_use(fig, a, stall_limit_kt(d), bend_mu)
    fig.update_xaxes(title_text="True airspeed (kt)", range=[80, 220], row=1, col=1)
    fig.update_yaxes(title_text="Tip Mach number", range=[0.72, 1.16], row=1, col=1)
    fig.update_xaxes(
        title_text="Advance ratio μ = V / ΩR at 1,830 m, ISA+15", range=[0.0, 0.5], row=2, col=1
    )
    fig.update_yaxes(title_text="Used part of limit", range=[0.4, 1.5], row=2, col=1)
    fig.update_layout(legend2=legend_box(0.01, 0.405))
    return save(fig, path, 7.2, 5.5)


def fig_disc_mach(d: Data, path: Path) -> Path:
    """Map of M - M_dd over the disc at V_LRC with the reverse-flow circle."""
    a = d["advance_ratio"]
    x, psi = np.array(a["map"]["x"]), np.array(a["map"]["psi_deg"])
    excess = np.array(a["map"]["excess_mach"])
    grid = np.linspace(-1.0, 1.0, 481)
    gx, gy = np.meshgrid(grid, grid)  # gx: starboard (advancing), gy: forward
    r = np.hypot(gx, gy)
    azimuth = np.degrees(np.arctan2(gx, -gy)) % 360.0  # psi = 0 aft, 90 deg starboard
    ring = np.vstack([np.interp(r.ravel(), x, column) for column in excess.T])
    count = len(psi)
    at = (azimuth.ravel() - psi[0]) * count / 360.0  # psi is an even grid, so the index wraps
    low = np.floor(at).astype(int) % count
    part, cells = at - np.floor(at), np.arange(at.size)
    z = (1.0 - part) * ring[low, cells] + part * ring[(low + 1) % count, cells]
    z = np.where((r <= 1.0) & (r >= x[0]), z.reshape(r.shape), np.nan)
    fig = new()
    fig.add_trace(
        go.Contour(
            x=grid,
            y=grid,
            z=z,
            contours={"start": -0.6, "end": 0.0, "size": 0.05},
            colorscale=[[0.0, "#F2F7FB"], [1.0, BLUE]],
            line={"width": 0.6, "color": "white"},
            colorbar={"title": {"text": "M − M<sub>dd</sub>"}, "thickness": 14, "outlinewidth": 1},
        )
    )
    edge = {"start": 0.0, "end": 0.0, "coloring": "lines"}
    over = [[0.0, RED], [1.0, RED]]
    fig.add_trace(
        go.Contour(
            x=grid, y=grid, z=z, contours=edge, colorscale=over, showscale=False, line_width=3
        )
    )
    mu = a["days"]["Cruise 1830 m, ISA+15"]["lrc"]["mu"]
    t = np.linspace(0.0, 2.0 * np.pi, 181)
    fig.add_trace(
        line(-mu / 2 + mu / 2 * np.cos(t), mu / 2 * np.sin(t), "reverse flow", ORANGE, dash="dash")
    )
    for radius in (x[0], 1.0):  # root cut and disc edge
        fig.add_trace(line(radius * np.cos(t), radius * np.sin(t), "disc", INK, width=1.5))
    # The sweep lowers the normal Mach number at once here, so contour lines step along this circle.
    tip = MR_TIP_START
    fig.add_trace(line(tip * np.cos(t), tip * np.sin(t), "swept tip", GREY, dash="dot", width=1.5))
    fig.update_traces(line_simplify=False, selector={"type": "scatter"})  # true circles
    fig.update_layout(showlegend=False)
    note(fig, -mu / 2, 0.0, "reverse<br>flow", ORANGE, dx=0, dy=0, anchor="center")
    note(fig, 0.90, 0.0, "M > M<sub>dd</sub>", RED, dx=-8, dy=0, anchor="right")
    note(fig, 0.0, 0.78, "flight direction ↑", INK, dx=0, dy=0, anchor="center")
    text = "dotted: swept tip starts<br>bends at 0.49R, 0.84R: airfoil joints"
    note(fig, 0.0, -0.7, text, INK, dx=0, dy=0, anchor="center")
    fig.update_xaxes(title_text="Advancing side → (r/R)", range=[-1.05, 1.05], showgrid=False)
    fig.update_yaxes(title_text="Forward (r/R)", range=[-1.05, 1.05], scaleanchor="x")
    return save(fig, path, 5.7, 4.38)


def _speed_borders(fig: go.Figure, a: Data) -> None:
    """Tip speed against airspeed at 1,830 m: mu and tip Mach borders with labels on the lines."""
    v = np.linspace(100.0, 220.0, 61)
    day = a["days"]["Cruise 1830 m, ISA+15"]
    borders = [
        (f"μ = {mu:.1f}", BLUE, dash, at, lambda kt, mu=mu: kt * KNOT_M_S / mu)
        for mu, dash, at in ((0.3, "dot", 122.0), (_MU_GUIDE, "solid", 138.0), (0.5, "dash", 162.0))
    ] + [
        (
            f"tip Mach {mach:.2f}",
            RED,
            dash,
            118.0,
            lambda kt, mach=mach: mach * day["sound_m_s"] - kt * KNOT_M_S,
        )
        for mach, dash in zip(
            (*_TIP_MACH_LINES, a["mach_limit"]), ("dot", "dash", "solid"), strict=True
        )
    ]
    for name, color, dash, at, border in borders:
        fig.add_trace(line(v, border(v), name, color, dash=dash, showlegend=False), row=1, col=1)
        note(fig, at, border(at), name, color, dx=0, dy=0, anchor="center")
    text = "μ = 0.40: guide for<br>V<sub>max</sub> (Seddon)"
    note(fig, 218, 160, text, BLUE, dx=0, dy=0, anchor="right")
    ch53 = next(c for c in PROUTY_CARDS if c.name == "CH-53E")
    star(fig, a["v_lrc_kt"], a["tip_speed_m_s"], "this design at V<sub>LRC</sub>")
    for x, y, name, symbol, color in (
        (
            day["vmax"]["speed_kt"],
            a["tip_speed_m_s"],
            "this design at V<sub>max</sub>",
            "star",
            GREY,
        ),
        (_CH53E_VNE_KT, ch53.tip_speed * M_PER_FT, "CH-53E, 170 kt limit", "diamond", PURPLE),
    ):
        marks = {"symbol": symbol, "size": 14, "color": color}
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", name=name, marker=marks), 1, 1)


def fig_tip_speed_space(d: Data, path: Path) -> Path:
    """Tip speed against airspeed with the mu and Mach borders, and the rotor-speed trade."""
    a = d["advance_ratio"]
    fig = new(1, 2, horizontal_spacing=0.13, column_widths=[0.6, 0.4])
    _speed_borders(fig, a)
    trade = a["tip_speed_trade"]
    rpm = [r["rpm"] for r in trade]
    for used, name, color, symbol in (
        ([r["stall_ratio"] for r in trade], "retreating-blade stall", ORANGE, "circle"),
        (_divergence_use(trade), "section Mach / M<sub>dd</sub>", PURPLE, "triangle-up"),
    ):
        marks = {"symbol": symbol, "size": 8}
        style = {"mode": "lines+markers", "line_shape": "spline", "marker": marks}
        trace = line(rpm, used, name, color, legend="legend2", **style)
        fig.add_trace(trace, row=1, col=2)
    ref_h(fig, 1.0, "limit", INK, pos="top right", row=1, col=2)
    ref_v(fig, MR_RPM, f"{MR_RPM:.0f} rpm", GREY, dash="dot", pos="bottom right", row=1, col=2)
    fig.update_xaxes(title_text="True airspeed at 1,830 m (kt)", range=[100, 220], row=1, col=1)
    fig.update_yaxes(title_text="Tip speed ΩR (m/s)", range=[150, 270], row=1, col=1)
    fig.update_xaxes(title_text="Rotor speed (rpm)", row=1, col=2)
    fig.update_yaxes(title_text="Used part of limit at V<sub>LRC</sub>", row=1, col=2)
    fig.update_layout(legend2=legend_box(1.0, 1.02, xanchor="right", yanchor="bottom"))
    return save(fig, path, 7.4, 4.6)


def fig_engine_options(d: Data, path: Path) -> Path:
    """Gross mass and one-engine hover margin after re-sizing with each engine.

    The first row of the results is the engine of the design; it has the dark colour.
    """
    rows = d["engine_options"][::-1]
    names = [
        f"{r['count']} × {_ENGINE_LABEL.get(r['name'], r['name'])}"
        + ("*" if "UNVERIFIED" in r["basis"] else "")
        for r in rows
    ]
    mass = [r["mgw_kg"] if r["closes"] else None for r in rows]
    margin = [r["oei_brief_margin_kw"] if r["closes"] else None for r in rows]
    own = [LIGHT] * (len(rows) - 1) + [BLUE]
    fig = new(1, 2, horizontal_spacing=0.05, shared_yaxes=True)
    for col, values, colors, text in (
        (1, mass, own, ["" if m is None else f"{m:,.0f}" for m in mass]),
        (2, margin, [RED if (m or 0.0) < 0.0 else c for m, c in zip(margin, own, strict=True)],
         ["" if m is None else f"{m:+,.0f}".replace("-", "−") for m in margin]),
    ):  # fmt: skip
        bar = go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker={"color": colors, "line": {"color": INK, "width": 1}},
            text=text,
            textposition="outside",
            textfont={"family": FONT, "size": NOTE_PX, "color": INK},
            cliponaxis=False,
            showlegend=False,
        )
        fig.add_trace(bar, row=1, col=col)
    for name in (n for n, r in zip(names, rows, strict=True) if not r["closes"]):
        for col in (1, 2):
            note(fig, 40.0, name, "no solution", INK, dx=4, dy=0, col=col)
    fig.update_xaxes(
        title_text="Gross mass after<br>re-sizing (kg)", range=[0, 15500], tickformat=",.0f",
        tickvals=[0, 5000, 10000], row=1, col=1,
    )  # fmt: skip
    fig.update_xaxes(
        title_text="One-engine hover margin,<br>30 s rating = 1.37 MCP (kW)",
        range=[-800, 1450], dtick=500, tickformat=",.0f", row=1, col=2,
    )  # fmt: skip
    fig.update_yaxes(showgrid=False, tickfont={"size": NOTE_PX})
    fig.add_annotation(
        text="* engine data not confirmed<br>by a published document",
        xref="paper", yref="paper", x=-0.03, y=-0.05, xanchor="right", yanchor="top",
        align="left", showarrow=False, font={"size": NOTE_PX, "color": INK},
    )  # fmt: skip
    fig.add_vline(x=0.0, line={"color": INK, "width": 1.5}, row=1, col=2)
    return save(fig, path, 7.4, 4.9)
