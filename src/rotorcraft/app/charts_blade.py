"""Review charts (Plotly): blade sweep, planform, airfoil data, azimuth trace and inertia."""

import math
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    LIGHT,
    NOTE_PX,
    ORANGE,
    PURPLE,
    RED,
    legend_box,
    line,
    new,
    ref_h,
    ref_v,
    save,
)
from rotorcraft.common.constants import (
    MR_BLADES,
    MR_EQUIVALENT_CHORD_M,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_TAPER_RATIO,
    MR_TAPER_START,
    MR_TWIST_DEG,
    POLAR_CLMAX,
    POLAR_CLMAX_MACH,
    REV2_TAPER_RATIO,
    REV2_TWIST_DEG,
)
from rotorcraft.core.blade_design import AIRFOILS, UH60A_LAYOUT
from rotorcraft.core.rotor import RotorDesign, planform_geometry

__all__ = [
    "fig_airfoil_data",
    "fig_blade_trace",
    "fig_planform_pitch",
    "fig_prouty_inertia",
    "fig_sweep",
]

Data = dict[str, Any]
_TIP_MACH_SCREEN = 0.85  # advancing-tip limit of the rotor sweep at 145 kt
_PLANFORMS = (  # twist (deg), taper, label
    (REV2_TWIST_DEG, REV2_TAPER_RATIO, "earlier blade, −14° / 0.82"),
    (MR_TWIST_DEG, MR_TAPER_RATIO, "adopted blade, −18° / 0.68"),
)


def _design_point(d: Data, twist: float, taper: float) -> Data:
    """Swept rotor with the baseline blades, radius and speed at one twist and taper."""
    return next(
        p
        for p in d["rev3"]["sweep"]
        if p["blades"] == MR_BLADES
        and p["radius_m"] == MR_RADIUS_M
        and p["rpm"] == d["drivetrain"]["rotor_rpm"]
        and p["twist_deg"] == twist
        and p["taper"] == taper
    )


def fig_sweep(d: Data, path: Path) -> Path:
    """Stall ratio at 145 kt against 135 kt power for every swept rotor."""
    pts = d["rev3"]["sweep"]
    symbols = {5: "triangle-up", 6: "circle", 7: "square"}
    colors = {-10.0: LIGHT, -14.0: PURPLE, -18.0: BLUE}
    fig = new()

    def cloud(rows: list[Data], symbol: str, size: int, color: str) -> None:
        x, y = [p["cruise135_kw"] for p in rows], [p["stall145"] for p in rows]
        mark = {"symbol": symbol, "size": size, "color": color}
        fig.add_trace(go.Scatter(x=x, y=y, mode="markers", marker=mark, showlegend=False))

    def key(name: str, symbol: str, color: str) -> None:
        mark = {"symbol": symbol, "size": 9, "color": color}
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=mark, name=name))

    cloud([p for p in pts if p["mach145"] > _TIP_MACH_SCREEN], "circle", 6, "#C9D3DC")
    for twist, color in colors.items():
        for nb, symbol in symbols.items():
            rotors = [p for p in pts if p["twist_deg"] == twist and p["blades"] == nb]
            cloud([p for p in rotors if p["mach145"] <= _TIP_MACH_SCREEN], symbol, 7, color)
        key(f"twist −{-twist:.0f}°", "circle", color)
    for nb, symbol in symbols.items():
        key(f"{nb} blades", symbol, GREY)
    key(f"tip Mach > {_TIP_MACH_SCREEN}", "circle", "#C9D3DC")
    labels = zip(_PLANFORMS, (ORANGE, RED), ((1535.0, 1.12), (1484.0, 0.72)), strict=True)
    for (twist, taper, label), color, (label_x, label_y) in labels:
        p = _design_point(d, twist, taper)
        x, y = p["cruise135_kw"], p["stall145"]
        ring = {"size": 18, "color": "rgba(0,0,0,0)", "line": {"color": color, "width": 3}}
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", showlegend=False, marker=ring))
        fig.add_annotation(
            x=x,
            y=y,
            ax=label_x,
            ay=label_y,
            axref="x",
            ayref="y",
            text=label,
            arrowcolor=color,
            standoff=10,
            font={"color": color, "size": NOTE_PX},
        )
    ref_h(fig, 1.0, "static stall", RED, pos="top right")
    fig.update_xaxes(title_text="Installed power at 135 kt, 1,830 m (kW)", tickformat=",.0f")
    fig.update_yaxes(title_text="Peak C<sub>l</sub> / C<sub>l,max</sub> at 145 kt")
    return save(fig, path, 7.2, 4.7)


def fig_planform_pitch(d: Data, path: Path) -> Path:
    """Chord and hover pitch along the blade, the earlier blade against the adopted one."""
    x = np.linspace(MR_ROOT_CUT, 1.0, 200)
    fig = new(1, 2, horizontal_spacing=0.15)
    for (twist, taper, label), color in zip(_PLANFORMS, (ORANGE, BLUE), strict=True):
        g = planform_geometry(RotorDesign(twist_deg=twist, taper=taper))
        ends = ([MR_TAPER_START, 1.0], [g.root_chord_m, g.tip_chord_m])
        fig.add_trace(line(x, np.interp(x, *ends), label, color), row=1, col=1)
        theta75 = _design_point(d, twist, taper)["hover_collective_deg"]
        pitch = theta75 + twist * (x - 0.75)
        fig.add_trace(line(x, pitch, label, color, showlegend=False), row=1, col=2)
    text = f"c<sub>e</sub> = {MR_EQUIVALENT_CHORD_M:.2f} m (both)"
    ref_h(fig, MR_EQUIVALENT_CHORD_M, text, GREY, dash="dot", pos="bottom left", row=1, col=1)
    fig.update_xaxes(title_text="r / R")
    fig.update_yaxes(title_text="Chord (m)", row=1, col=1)
    fig.update_yaxes(title_text="Hover blade pitch at MGW (°)", row=1, col=2)
    return save(fig, path, 7.2, 4.0)


def fig_airfoil_data(d: Data, path: Path) -> Path:
    """C_l,max(M) and M_dd of SC1095 / SC1094 R8 and the adopted radial layout."""
    fig = new(2, 1, row_heights=[0.78, 0.22], vertical_spacing=0.2)
    mach, base = np.array(POLAR_CLMAX_MACH[:-1]), np.array(POLAR_CLMAX[:-1])  # up to Mach 0.85
    marks = {"mode": "lines+markers", "marker": {"size": 7}}
    for spec, color, pos in (
        (AIRFOILS["SC1095"], BLUE, "top right"),
        (AIRFOILS["SC1094 R8"], PURPLE, "top left"),
    ):
        name, clmax = f"{spec.name}, table points", base + spec.clmax_04 - 1.19
        fig.add_trace(line(mach, clmax, name, color, **marks), row=1, col=1)
        ref_v(fig, spec.mdd, f"M<sub>dd</sub> {spec.mdd:.3f}", color, pos=pos, row=1, col=1)
    fig.update_xaxes(title_text="Normal Mach number M<sub>n</sub>", range=[0.0, 1.0], row=1, col=1)
    fig.update_yaxes(title_text="Static C<sub>l,max</sub>", range=[0.45, 1.65], row=1, col=1)
    segments = [(0.0, 0.2, "root cut"), *UH60A_LAYOUT.segments]
    for x0, x1, name in segments:
        color = LIGHT if name == "root cut" else BLUE if name == "SC1095" else PURPLE
        fig.add_trace(
            go.Bar(
                x=[x1 - x0],
                base=[x0],
                y=[""],
                orientation="h",
                marker={"color": color, "line": {"color": "white", "width": 2}},
                text=[name],
                textposition="inside",
                insidetextanchor="middle",
                showlegend=False,
                textfont={"color": BLUE if name == "root cut" else "white", "size": NOTE_PX},
            ),
            row=2,
            col=1,
        )
    fig.update_xaxes(
        title_text="r / R, UH-60A layout; gaps: linear blend", range=[0.0, 1.0], row=2, col=1
    )
    fig.update_yaxes(showticklabels=False, showgrid=False, row=2, col=1)
    fig.update_layout(barmode="overlay", legend=legend_box(0.02, 0.44, yanchor="bottom"))
    return save(fig, path, 7.0, 4.8)


def fig_prouty_inertia(d: Data, path: Path) -> Path:
    """Inertia ratio J / (m R^2) of production rotors (A109, 0.0345, off scale) and Team 3."""
    cards = sorted((c for c in d["prouty_cards"] if c["ratio"] < 0.03), key=lambda c: c["ratio"])
    radius = d["hover"]["tip_speed_m_s"] / (d["drivetrain"]["rotor_rpm"] * math.pi / 30.0)
    team = d["dynamics"]["polar_inertia_kg_m2"] / (d["mgw_kg"] * radius * radius)
    names = [c["name"] for c in cards] + ["Team 3"]
    values = [c["ratio"] for c in cards] + [team]
    fig = new()
    fig.add_trace(
        go.Bar(
            y=names,
            x=values,
            orientation="h",
            marker_color=[BLUE] * len(cards) + [ORANGE],
            showlegend=False,
            text=[f"{v:.4f}" for v in values],
            textposition="outside",
            textfont={"size": NOTE_PX, "color": GREY},
            cliponaxis=False,
        )
    )
    fig.update_xaxes(title_text="J / (m<sub>MTO</sub> R²)", range=[0.0, 1.25 * max(values)])
    fig.update_yaxes(showgrid=False)
    return save(fig, path, 5.6, 4.3)


def fig_blade_trace(d: Data, path: Path) -> Path:
    """Local Mach, angle of attack and stall ratio around the azimuth at 0.9R, V_LRC."""
    trace = d["blade_study"]["trace"]
    psi, station = trace["psi_deg"], f"r/R = {trace['station']:.2f}"
    fig = new(3, 1, shared_xaxes=True, vertical_spacing=0.05)
    fig.add_trace(line(psi, trace["mach"], station, BLUE), row=1, col=1)
    fig.add_trace(line(psi, trace["mach_tip"], "tip", BLUE, dash="dash"), row=1, col=1)
    mdd = AIRFOILS["SC1095"].mdd
    ref_h(fig, mdd, "SC1095 M<sub>dd</sub>", RED, pos="top right", row=1, col=1)
    for row, key, color in ((2, "alpha_deg", PURPLE), (3, "stall_ratio", ORANGE)):
        fig.add_trace(line(psi, trace[key], "", color, showlegend=False), row=row, col=1)
    ref_h(fig, 1.0, "static stall", RED, pos="bottom left", row=3, col=1)
    fig.update_xaxes(range=[0, 360], dtick=45)
    fig.update_xaxes(title_text=f"Azimuth ψ (°), {station}, V<sub>LRC</sub>, M1 mass", row=3, col=1)
    for row, title in ((1, "Mach"), (2, "α (°)"), (3, "C<sub>l</sub>/C<sub>l,max</sub>")):
        fig.update_yaxes(title_text=title, row=row, col=1)
    fig.update_yaxes(range=[0, 1.2], row=3, col=1)
    return save(fig, path, 7.0, 5.0)
