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
    ORANGE,
    PURPLE,
    RED,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
    star,
)
from rotorcraft.common.constants import KNOT_M_S, MR_RPM, MR_TIP_START
from rotorcraft.common.units import M_PER_FT
from rotorcraft.core.reference_rotors import PROUTY_CARDS

__all__ = ["fig_disc_mach", "fig_engine_options", "fig_mu_sweep", "fig_tip_speed_space"]

Data = dict[str, Any]
_MU_GUIDE = 0.40  # conventional-rotor guideline [Seddon2011, ch. 6]
_CH53E_VNE_KT = 170.0  # maximum permitted airspeed, CH-53E Standard Aircraft Characteristics
_DAY_STYLE = {
    "Cruise 1830 m, ISA+15": (BLUE, "solid"),
    "Sea level, ISA+15": (ORANGE, "dash"),
    "Sea level, ISA": (PURPLE, "dot"),
    "Sea level, -40 °C": (LIGHT, "dashdot"),
}


def _divergence_use(rows: list[dict[str, float]]) -> list[float]:
    """Largest normal Mach number over M_dd of the critical section."""
    return [1.0 + r["margin"] / r["mdd"] for r in rows]


def fig_mu_sweep(d: Data, path: Path) -> Path:
    """Advancing-tip Mach against airspeed on four days, and the use of each limit against mu."""
    a = d["advance_ratio"]
    fig = new(1, 2, horizontal_spacing=0.11)
    kt = np.linspace(80.0, 200.0, 61)
    for label, day in a["days"].items():
        color, dash = _DAY_STYLE[label]
        mach = (a["tip_speed_m_s"] + kt * KNOT_M_S) / day["sound_m_s"]
        fig.add_trace(line(kt, mach, label.replace("-40", "−40"), color, dash=dash), row=1, col=1)
    ref_h(fig, a["mach_limit"], "tip limit 0.92", INK, row=1, col=1)
    ref_h(fig, 1.0, "speed of sound", RED, dash="solid", row=1, col=1)
    ref_v(fig, a["v_lrc_kt"], "V<sub>LRC</sub>", GREY, dash="dot", pos="bottom left", row=1, col=1)
    rows = a["sweep"]
    mu = [r["mu"] for r in rows]
    limits = (
        ("retreating-blade stall", [r["stall_ratio"] for r in rows], ORANGE, "circle"),
        ("tip Mach / 0.92", [r["tip_mach"] / a["mach_limit"] for r in rows], BLUE, "square"),
        ("section Mach / M<sub>dd</sub>", _divergence_use(rows), PURPLE, "triangle-up"),
    )
    for name, used, color, symbol in limits:
        marks = {"symbol": symbol, "size": 8}
        trace = line(mu, used, name, color, mode="lines+markers", marker=marks, legend="legend2")
        fig.add_trace(trace, row=1, col=2)
    ref_h(fig, 1.0, "limit reached", INK, row=1, col=2)
    ref_v(fig, _MU_GUIDE, "μ = 0.40 guideline", GREY, dash="dot", pos="bottom left", row=1, col=2)
    fig.update_xaxes(title_text="True airspeed (kt)", row=1, col=1)
    fig.update_yaxes(title_text="Advancing-tip Mach number", row=1, col=1)
    fig.update_xaxes(title_text="Advance ratio μ = V / ΩR", row=1, col=2)
    fig.update_yaxes(title_text="Used part of the limit", range=[0.5, 1.3], row=1, col=2)
    inside = {"orientation": "v", "yanchor": "top", "y": 0.98, "font": {"size": 12}}
    fig.update_layout(
        legend=inside | {"x": 0.01},
        legend2={**fig.layout.legend.to_plotly_json(), **inside, "x": 0.57},
    )
    fig.update_yaxes(range=[0.70, 1.22], row=1, col=1)
    return save(fig, path, 11.6, 4.6)


def fig_disc_mach(d: Data, path: Path) -> Path:
    """Map of M - M_dd over the disc at V_LRC with the reverse-flow circle."""
    a = d["advance_ratio"]
    x, psi = np.array(a["map"]["x"]), np.array(a["map"]["psi_deg"])
    excess = np.array(a["map"]["excess_mach"])
    grid = np.linspace(-1.0, 1.0, 241)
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
    fig.add_trace(line(np.cos(t), np.sin(t), "disc", INK, width=1.5))
    # The sweep lowers the normal Mach number at once here, so contour lines step along this circle.
    tip = MR_TIP_START
    fig.add_trace(line(tip * np.cos(t), tip * np.sin(t), "swept tip", GREY, dash="dot", width=1.5))
    fig.update_layout(showlegend=False)
    note(fig, -mu / 2, 0.0, "reverse<br>flow", ORANGE, dx=0, dy=0, anchor="center")
    note(fig, 0.90, 0.0, "M > M<sub>dd</sub>", RED, dx=-8, dy=0, anchor="right")
    note(fig, 0.0, 0.8, "flight direction ↑", INK, dx=0, dy=0, anchor="center")
    note(fig, 0.0, -0.8, "dotted: swept tip starts", INK, dx=0, dy=0, anchor="center")
    fig.update_xaxes(title_text="Advancing side → (r/R)", range=[-1.05, 1.05], showgrid=False)
    fig.update_yaxes(title_text="Forward (r/R)", range=[-1.05, 1.05], scaleanchor="x")
    return save(fig, path, 5.6, 4.7)


def fig_tip_speed_space(d: Data, path: Path) -> Path:
    """Tip speed against airspeed with the mu and Mach borders, and the rotor-speed trade."""
    a = d["advance_ratio"]
    fig = new(1, 2, horizontal_spacing=0.11)
    v = np.linspace(100.0, 220.0, 61)
    for mu, dash in ((0.3, "dot"), (_MU_GUIDE, "solid"), (0.5, "dash")):
        fig.add_trace(line(v, v * KNOT_M_S / mu, f"μ = {mu:.1f}", BLUE, dash=dash), row=1, col=1)
    sound = a["days"]["Sea level, ISA+15"]["sound_m_s"]
    for mach, dash in ((0.85, "dot"), (a["mach_limit"], "solid")):
        name = f"tip Mach {mach:.2f}"
        tip = mach * sound - v * KNOT_M_S
        fig.add_trace(line(v, tip, name, RED, dash=dash), row=1, col=1)
    ch53 = next(c for c in PROUTY_CARDS if c.name == "CH-53E")
    fig.add_trace(
        go.Scatter(
            x=[_CH53E_VNE_KT],
            y=[ch53.tip_speed * M_PER_FT],
            mode="markers",
            name="CH-53E, 170 kt limit",
            marker={"symbol": "diamond", "size": 12, "color": PURPLE},
        ),
        row=1,
        col=1,
    )
    star(fig, a["v_lrc_kt"], a["tip_speed_m_s"], "Team 3 at V<sub>LRC</sub>")
    trade = a["tip_speed_trade"]
    rpm = [r["rpm"] for r in trade]
    for used, name, color, symbol in (
        ([r["stall_ratio"] for r in trade], "retreating-blade stall", ORANGE, "circle"),
        (_divergence_use(trade), "section Mach / M<sub>dd</sub>", PURPLE, "triangle-up"),
    ):
        marks = {"symbol": symbol, "size": 8}
        trace = line(rpm, used, name, color, mode="lines+markers", marker=marks, legend="legend2")
        fig.add_trace(trace, row=1, col=2)
    ref_h(fig, 1.0, "limit", INK, row=1, col=2)
    ref_v(fig, MR_RPM, "design 248 rpm", GREY, dash="dot", pos="bottom right", row=1, col=2)
    fig.update_xaxes(title_text="True airspeed (kt)", range=[100, 220], row=1, col=1)
    fig.update_yaxes(title_text="Tip speed ΩR (m/s)", range=[150, 270], row=1, col=1)
    fig.update_xaxes(title_text="Main-rotor speed (rpm)", row=1, col=2)
    fig.update_yaxes(title_text="Used part of the limit at V<sub>LRC</sub>", row=1, col=2)
    inside = {"orientation": "v", "yanchor": "top", "y": 0.98, "font": {"size": 12}}
    fig.update_layout(
        legend=inside | {"x": 0.01, "yanchor": "bottom", "y": 0.02},
        legend2={**fig.layout.legend.to_plotly_json(), **inside, "x": 0.78},
    )
    return save(fig, path, 11.6, 4.6)


def fig_engine_options(d: Data, path: Path) -> Path:
    """Gross mass and one-engine hover margin after re-sizing with each engine."""
    rows = [r for r in d["engine_options"] if r["closes"]][::-1]
    names = [f"{r['count']} × {r['name']}" for r in rows]
    fig = new(1, 2, horizontal_spacing=0.06, shared_yaxes=True)
    own = [BLUE if "CT7-8A6" in n else LIGHT for n in names]
    margin = [r["oei_brief_margin_kw"] for r in rows]
    for col, values, colors, text in (
        (1, [r["mgw_kg"] for r in rows], own, "%{x:,.0f}"),
        (
            2,
            margin,
            [RED if m < 0.0 else c for m, c in zip(margin, own, strict=True)],
            "%{x:+,.0f}",
        ),
    ):
        bar = go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker={"color": colors, "line": {"color": INK, "width": 1}},
            texttemplate=text,
            textposition="outside",
            textfont={"family": FONT, "size": 12, "color": INK},
            cliponaxis=False,
            showlegend=False,
        )
        fig.add_trace(bar, row=1, col=col)
    fig.update_xaxes(title_text="Gross mass after re-sizing (kg)", range=[0, 13000], row=1, col=1)
    fig.update_xaxes(title_text="One-engine hover margin (kW)", range=[-450, 1250], row=1, col=2)
    fig.update_yaxes(showgrid=False, tickfont={"size": 13})
    fig.add_vline(x=0.0, line={"color": INK, "width": 1.5}, row=1, col=2)
    return save(fig, path, 11.6, 4.4)
