"""Review charts (Plotly) of the design studies: fuel audit, MGW history, tail, mast, fleet."""

from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    INK,
    NOTE_PX,
    ORANGE,
    PURPLE,
    RED,
    hover_key,
    hover_line,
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
    "fig_hover_validation",
    "fig_mast",
    "fig_waterfall",
    "fig_yaw_candidates",
]

Data = dict[str, Any]
_LAW_STYLE = {
    "ct7_family": (BLUE, "CT7 flow at MCP, NDARC shape (adopted)"),
    "team": (GREY, "linear law of the November sizing"),
    "lecture_rtm322": (PURPLE, "RTM322 chart of the lecture"),
    "ndarc_typical": (ORANGE, "NDARC typical turboshaft"),
}
_STEPS = (  # one label per entry of review["rev3"]["waterfall"], between the two totals
    "November sizing",
    "fuel law, airframe drag",
    "tail rotor Ø3.38 m",
    "blade −18° / 0.68",
    "cruise at V<sub>LRC</sub>",
    "CT7 fuel flow",
    "airfoil data (Bousman)",
    "AFDD mass equations",
    "hub raised 0.50 m",
    "swept tip, 20° anhedral",
    "rotor speed 244 rpm",
    "Rev. 4.0",
)
_LOADING_LABEL = {"H160": "top center", "S-92A": "bottom left"}  # keeps the labels apart
_YAW_CASES = (  # key of review["rev3"]["yaw_candidates"]["cases"], label, colour, dash
    ("Rev2 rotor, Ø3.30", "earlier blade, Ø3.30 m", ORANGE, "dash"),
    ("Rev3 rotor, Ø3.30", "adopted blade, Ø3.30 m", ORANGE, "solid"),
    ("Rev3 rotor, Ø3.38", "adopted, Ø3.38 m, 244 rpm", BLUE, "solid"),
    ("Rev3 248 rpm, Ø3.38", "248 rpm, Ø3.38 m", PURPLE, "dash"),
    ("Rev3 238 rpm, Ø3.38", "238 rpm, Ø3.38 m", PURPLE, "dot"),
)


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
        line(p, fa["curves"]["ct7_family"]["0"], "adopted, sea level", BLUE, width=1.6, dash="dot")
    )
    chk = fa["s92_check"]
    masses = ", ".join(f"{r['mass_kg'] / 1000:.1f}" for r in chk)
    fig.add_trace(
        go.Scatter(
            x=[r["power_kw"] for r in chk],
            y=[r["flow_kg_h"] for r in chk],
            mode="markers",
            name=f"S-92A+ chart, {masses} t",
            marker={"size": 9, "color": RED},
        )
    )
    ref_h(fig, S92A_AVERAGE_FUEL_FLOW_KG_H, "S-92A+ average 576 kg/h", RED, pos="bottom right")
    seg = d["m1"]["segments"]
    for i, label in ((2, "cruise V<sub>LRC</sub>"), (12, "final reserve")):
        ref_v(fig, seg[i]["power_kw"], label, GREY, pos="bottom right")
    title = "Installed power, both engines (kW)"
    fig.update_xaxes(title_text=title, range=[p[0], p[-1]], tickformat=",.0f")
    fig.update_yaxes(title_text="Fuel flow at 1,830 m (kg/h)", tickformat=",.0f")
    return save(fig, path, 7.2, 4.9)


def fig_hover_validation(d: Data, path: Path) -> Path:
    """Figure of merit of the UH-60A rotor: our hover model and two groups of flight tests."""
    rows = d["hover_validation"]
    x = [r["ct_sigma"] for r in rows]
    fig = new()
    for key, label, color, dash in (
        ("fm_without_fairings", "tests, no wing-store fairings", ORANGE, "dash"),
        ("fm_with_fairings", "tests, with fairings", PURPLE, "dot"),
        ("fm_model", "our hover model, UH-60A rotor", BLUE, "solid"),
    ):
        fig.add_trace(line(x, [r[key] for r in rows], label, color, width=2.6, dash=dash))
    ref_v(fig, d["hover"]["ct_sigma"], "our helicopter", GREY, pos="bottom right")
    fig.update_xaxes(title_text="Blade loading C<sub>T</sub>/σ", tickformat=".2f", dtick=0.01)
    fig.update_yaxes(title_text="Figure of merit", range=[0.64, 0.80], tickformat=".2f")
    return save(fig, path, 7.2, 4.4)


def fig_waterfall(d: Data, path: Path) -> Path:
    """MGW from the November sizing to the Rev. 4.0 closure, one design step per bar."""
    values = [d["rev2_mgw_kg"], *(s["mgw_kg"] for s in d["rev3"]["waterfall"])]
    deltas = [values[0], *np.diff(values), values[-1]]
    fig = new()
    fig.add_trace(
        go.Waterfall(
            y=_STEPS,
            x=deltas,
            orientation="h",
            measure=["absolute", *["relative"] * (len(values) - 1), "total"],
            text=[f"{values[0]:,.0f}", *(f"{v:+,.1f}" for v in deltas[1:-1]), f"{values[-1]:,.0f}"],
            textposition="outside",
            textfont={"size": NOTE_PX, "color": INK},
            cliponaxis=False,
            increasing={"marker": {"color": ORANGE}},
            decreasing={"marker": {"color": PURPLE}},
            totals={"marker": {"color": BLUE}},
            connector={"line": {"color": GREY, "width": 1, "dash": "dot"}},
            showlegend=False,
        )
    )
    fig.update_xaxes(
        title_text="MGW (kg), axis from 9,400 kg", range=[9400, 10520], tickformat=",.0f"
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return save(fig, path, 7.2, 4.9)


def fig_yaw_candidates(d: Data, path: Path) -> Path:
    """Worst-heading tail thrust margin over wind for the tail / rpm candidates."""
    yc = d["rev3"]["yaw_candidates"]
    fig = new()
    for key, label, color, dash in _YAW_CASES:
        margin = np.array(yc["cases"][key][0]) / 1000.0
        marks = {"size": 6}
        hover_line(
            fig, yc["winds_kt"], margin, label, color, dash=dash, mode="lines+markers", marker=marks
        )
    hover_key(fig)
    ref_h(fig, 0.0, "no margin", RED, dash="solid", pos="bottom right")
    fig.update_xaxes(title_text="Wind speed, worst heading (kt)")
    fig.update_yaxes(title_text="0.75 T<sub>max</sub> − T<sub>TR</sub> at MGW (kN)")
    return save(fig, path, 7.2, 4.6)


def fig_mast(d: Data, path: Path) -> Path:
    """Flapping and fuselage attitude against mast tilt."""
    st = d["flapping"]["study"]
    tau = [r["mast_tilt_deg"] for r in st]
    fig = new()
    fig.add_trace(
        line(
            tau,
            [r["aft_deg"] for r in st],
            "hover in 35 kt wind, aft flapping",
            BLUE,
            mode="lines+markers",
            marker={"size": 6},
        )
    )
    fig.add_trace(
        line(
            tau,
            [r["cruise145_flap_aft_deg"] for r in st],
            "145 kt, aft flapping",
            PURPLE,
            mode="lines+markers",
            marker={"size": 6, "symbol": "square"},
        )
    )
    fig.add_trace(
        line(
            tau,
            [r["hover_pitch_max_deg"] for r in st],
            "hover, nose-up attitude (max)",
            ORANGE,
            dash="dash",
        )
    )
    fig.add_trace(
        line(tau, [r["cruise135_pitch_deg"] for r in st], "135 kt, attitude", ORANGE, dash="dot")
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
    return save(fig, path, 7.2, 4.6)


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
        "textfont": {"size": NOTE_PX, "color": GREY},
        "marker": {"size": 9, "color": PURPLE},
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
                "textposition": [_LOADING_LABEL.get(n, "bottom right") for n in names],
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
    fig.update_yaxes(title_text="Disk loading (kg/m²)", range=[41.2, 55], row=1, col=2)
    return save(fig, path, 7.4, 4.6)
