"""Review charts (Plotly) of the Rev3 studies: fuel audit, MGW history, tail, mast, fleet."""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    GREY,
    LIGHT,
    NAVY,
    ORANGE,
    RED,
    TEAL,
    line,
    new,
    ref_h,
    ref_v,
    save,
    star,
)
from rotorcraft.common.constants import (
    D_VALUE_LIMIT_M,
    MR_RADIUS_M,
    S92A_AVERAGE_FUEL_FLOW_KG_H,
)

__all__ = [
    "fig_fuel_laws",
    "fig_helicopters",
    "fig_mast",
    "fig_waterfall",
    "fig_yaw_candidates",
]

Data = dict[str, Any]
_LAW_STYLE = {
    "ct7_family": (NAVY, "CT7 MCP flow + NDARC shape (adopted)"),
    "team": (GREY, "team law (Rev3)"),
    "lecture_rtm322": (TEAL, "lecture RTM322 chart"),
    "ndarc_typical": (ORANGE, "NDARC RPTEM typical"),
}
_DASH = {"-": "solid", "--": "dash", ":": "dot"}


def fig_fuel_laws(d: Data, path: Path) -> Path:
    """Two-engine fuel flow of the four laws at 1830 m and the S-92A+ check."""
    fa = d["fuel_audit"]
    p = fa["curve_powers_kw"]
    fig = new()
    for key, (color, label) in _LAW_STYLE.items():
        fig.add_trace(
            line(
                p,
                fa["curves"][key]["1830"],
                label,
                color,
                width=3.0 if key == "ct7_family" else 2.0,
            )
        )
    fig.add_trace(
        line(p, fa["curves"]["ct7_family"]["0"], "adopted, sea level", NAVY, width=1.6, dash="dot")
    )
    chk = fa["s92_check"]
    fig.add_trace(
        go.Scatter(
            x=[r["power_kw"] for r in chk],
            y=[r["flow_kg_h"] for r in chk],
            mode="markers+text",
            name="S-92A+ chart points",
            text=[f"{r['mass_kg'] / 1000:.1f} t" for r in chk],
            textposition=["bottom right", "top left", "bottom right"],
            textfont={"size": 12, "color": RED},
            marker={"size": 9, "color": RED},
        )
    )
    ref_h(fig, S92A_AVERAGE_FUEL_FLOW_KG_H, "S-92A+ average 576 kg/h", RED, pos="top left")
    seg = d["m1"]["segments"]
    for i, label in ((2, "cruise V_LRC"), (12, "final reserve")):
        ref_v(fig, seg[i]["power_kw"], label, GREY, pos="bottom right")
    fig.update_xaxes(title_text="Installed power, both engines (kW)", range=[p[0], p[-1]])
    fig.update_yaxes(title_text="Fuel flow at 1830 m (kg/h)")
    fig.update_layout(
        legend={"orientation": "v", "x": 0.01, "y": 0.99, "yanchor": "top", "font": {"size": 12}}
    )
    return save(fig, path, 6.4, 3.9)


def fig_waterfall(d: Data, path: Path) -> Path:
    """MGW from Rev2 through Rev3, Rev3.1, Rev3.2 and Rev3.3 to the Rev3.8 closure step by step."""
    steps = d["rev3"]["waterfall"]
    labels = [
        "Rev2",
        "fuel law,<br>f = 2.82 m²",
        "tail<br>Ø3.38 m",
        "blade<br>−18°/0.68",
        "cruise<br>V_LRC",
        "CT7 MCP<br>fuel flow",
        "Bousman<br>airfoils",
        "AFDD<br>masses",
        "hub<br>+0.50 m",
        "Rev3.4<br>tip",
        "Rev3.8",
    ]
    values = [d["rev2_mgw_kg"], *(s["mgw_kg"] for s in steps)]
    deltas = [values[0], *np.diff(values), values[-1]]
    fig = new()
    fig.add_trace(
        go.Waterfall(
            x=labels,
            y=deltas,
            measure=["absolute", *["relative"] * (len(values) - 1), "total"],
            text=[f"{values[0]:,.1f}", *(f"{v:+.1f}" for v in deltas[1:-1]), f"{values[-1]:,.1f}"],
            textposition="outside",
            textfont={"size": 12, "color": NAVY},
            cliponaxis=False,
            increasing={"marker": {"color": ORANGE}},
            decreasing={"marker": {"color": TEAL}},
            totals={"marker": {"color": NAVY}},
            connector={"line": {"color": LIGHT, "width": 1, "dash": "dot"}},
            showlegend=False,
        )
    )
    fig.update_yaxes(
        title_text="MGW (kg)", range=[min(values) - 120, max(values) + 70], tickformat=",.0f"
    )
    fig.update_xaxes(tickfont={"size": 11})
    return save(fig, path, 7.2, 3.6)


def fig_yaw_candidates(d: Data, path: Path) -> Path:
    """Worst-heading tail thrust margin over wind for the tail / rpm candidates."""
    yc = d["rev3"]["yaw_candidates"]
    styles = {
        "Rev2 rotor, Ø3.30": (ORANGE, "--"),
        "Rev3 rotor, Ø3.30": (ORANGE, "-"),
        "Rev3 rotor, Ø3.38": (NAVY, "-"),
        "Rev3 244 rpm, Ø3.38": (TEAL, "--"),
        "Rev3 238 rpm, Ø3.38": (TEAL, ":"),
    }
    fig = new()
    for name, (color, ls) in styles.items():
        fig.add_trace(
            line(
                yc["winds_kt"],
                np.array(yc["cases"][name][0]) / 1000.0,
                name,
                color,
                dash=_DASH[ls],
                mode="lines+markers",
                marker={"size": 5},
            )
        )
    fig.add_hline(y=0.0, line={"color": RED, "width": 1.4})
    fig.update_xaxes(title_text="Wind speed, worst heading (kt)")
    fig.update_yaxes(title_text="0.75 T<sub>max</sub> − T<sub>TR</sub> at MGW (kN)")
    fig.update_layout(legend={"font": {"size": 12}})
    return save(fig, path, 6.0, 3.8)


def fig_mast(d: Data, path: Path) -> Path:
    """Flapping and fuselage attitude against mast tilt."""
    st = d["flapping"]["study"]
    tau = [r["mast_tilt_deg"] for r in st]
    fig = new()
    fig.add_trace(
        line(
            tau,
            [r["aft_deg"] for r in st],
            "hover/35 kt aft flapping",
            NAVY,
            mode="lines+markers",
            marker={"size": 6},
        )
    )
    fig.add_trace(
        line(
            tau,
            [r["cruise145_flap_aft_deg"] for r in st],
            "145 KTAS aft flapping",
            TEAL,
            mode="lines+markers",
            marker={"size": 6, "symbol": "square"},
        )
    )
    fig.add_trace(
        line(
            tau,
            [r["hover_pitch_max_deg"] for r in st],
            "hover nose-up attitude (max)",
            ORANGE,
            dash="dash",
        )
    )
    fig.add_trace(
        line(tau, [r["cruise135_pitch_deg"] for r in st], "135 KTAS attitude", ORANGE, dash="dot")
    )
    ref_v(
        fig,
        d["flapping"]["mast_tilt_deg"],
        f"design τ = {d['flapping']['mast_tilt_deg']:g}°",
        RED,
        dash="solid",
    )
    fig.add_hline(y=0.0, line={"color": GREY, "width": 1})
    fig.update_xaxes(title_text="Forward mast tilt τ (°)")
    fig.update_yaxes(title_text="Angle (°)")
    fig.update_layout(legend={"font": {"size": 12}})
    return save(fig, path, 6.4, 3.8)


def fig_helicopters(d: Data, path: Path) -> Path:
    """Plot the reference helicopters: D-value against diameter, disk loading against MTOW."""
    hs = [h for h in d["rev3"]["helicopters"] if h["d_value_m"] is not None]
    fig = new(1, 2, horizontal_spacing=0.12)
    k_d = float(np.mean([h["d_ratio"] for h in hs]))
    dia = np.linspace(13.0, 17.5, 10)
    fig.add_trace(
        line(dia, k_d * dia, f"D = {k_d:.3f} Ø (mean)", GREY, width=1.5, dash="dash"), row=1, col=1
    )
    ref_h(fig, D_VALUE_LIMIT_M, "RFP 20.88 m", RED, dash="solid", pos="top left", row=1, col=1)
    text = {
        "textposition": "bottom right",
        "textfont": {"size": 11, "color": GREY},
        "marker": {"size": 9, "color": TEAL},
        "showlegend": False,
    }
    names = [h["name"] for h in hs]
    fig.add_trace(
        go.Scatter(
            x=[h["rotor_diameter_m"] for h in hs],
            y=[h["d_value_m"] for h in hs],
            mode="markers+text",
            text=names,
            **text,
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=[h["mtow_kg"] / 1000.0 for h in hs],
            y=[h["disk_loading_kg_m2"] for h in hs],
            mode="markers+text",
            text=names,
            **{
                **text,
                "textposition": ["top right" if n == "AW139" else "bottom right" for n in names],
            },
        ),
        row=1,
        col=2,
    )
    star(fig, 2 * MR_RADIUS_M, d["turning_d_value_m"], row=1, col=1)
    star(fig, d["mgw_kg"] / 1000.0, d["hover"]["disk_loading_kg_m2"], legend=False, row=1, col=2)
    fig.update_xaxes(title_text="Main rotor diameter (m)", range=[13.0, 18.0], row=1, col=1)
    fig.update_xaxes(title_text="MTOW (t)", range=[5.5, 13.0], row=1, col=2)
    fig.update_yaxes(title_text="D-value (m)", row=1, col=1)
    fig.update_yaxes(title_text="Disk loading (kg/m²)", row=1, col=2)
    return save(fig, path, 7.2, 3.5)
