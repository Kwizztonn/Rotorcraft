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
    ORANGE,
    PURPLE,
    RED,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
)
from rotorcraft.common.constants import (
    MR_BLADES,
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


def fig_sweep(d: Data, path: Path) -> Path:
    """Stall ratio at 145 KTAS against 135 KTAS power for every swept rotor."""
    pts = d["rev3"]["sweep"]
    symbols = {5: "triangle-up", 6: "circle", 7: "square"}
    colors = {-10.0: LIGHT, -14.0: PURPLE, -18.0: BLUE}
    fig = new()
    for twist, color in colors.items():
        for nb, sym in symbols.items():
            sel = [
                p
                for p in pts
                if p["twist_deg"] == twist and p["blades"] == nb and p["mach145"] <= 0.85
            ]
            fig.add_trace(
                go.Scatter(
                    x=[p["cruise135_kw"] for p in sel],
                    y=[p["stall145"] for p in sel],
                    mode="markers",
                    name=f"twist {twist:.0f}°" if nb == 6 else f"{nb} blades",
                    legendgroup=f"t{twist}",
                    showlegend=nb == 6,
                    marker={"symbol": sym, "size": 6, "color": color, "opacity": 0.85},
                )
            )
    bad = [p for p in pts if p["mach145"] > 0.85]
    fig.add_trace(
        go.Scatter(
            x=[p["cruise135_kw"] for p in bad],
            y=[p["stall145"] for p in bad],
            mode="markers",
            name="M<sub>adv</sub> > 0.85",
            marker={"size": 5, "color": "#C9D3DC"},
        )
    )

    def pick(twist: float, taper: float) -> dict[str, Any]:
        return next(
            p
            for p in pts
            if p["blades"] == MR_BLADES
            and p["radius_m"] == MR_RADIUS_M
            and p["rpm"] == d["drivetrain"]["rotor_rpm"]
            and p["twist_deg"] == twist
            and p["taper"] == taper
        )

    for p, label, color in (
        (pick(REV2_TWIST_DEG, REV2_TAPER_RATIO), "Rev2", ORANGE),
        (pick(MR_TWIST_DEG, MR_TAPER_RATIO), "Rev3", RED),
    ):
        fig.add_trace(
            go.Scatter(
                x=[p["cruise135_kw"]],
                y=[p["stall145"]],
                mode="markers",
                showlegend=False,
                marker={"size": 18, "color": "rgba(0,0,0,0)", "line": {"color": color, "width": 3}},
            )
        )
        note(
            fig,
            p["cruise135_kw"],
            p["stall145"],
            label,
            color,
            dx=12 if label == "Rev3" else -12,
            dy=12 if label == "Rev3" else -14,
            anchor="left" if label == "Rev3" else "right",
        )
    fig.add_hline(y=1.0, line={"color": RED, "dash": "dash", "width": 1.4})
    fig.update_xaxes(title_text="Installed power at 135 KTAS, 1830 m (kW)")
    fig.update_yaxes(title_text="Static stall ratio f at 145 KTAS")
    fig.update_layout(legend={"font": {"size": 12}})
    return save(fig, path, 6.6, 3.9)


def fig_planform_pitch(d: Data, path: Path) -> Path:
    """Chord and hover pitch along the blade, Rev2 against Rev3."""
    x = np.linspace(MR_ROOT_CUT, 1.0, 200)
    sweep = [
        p
        for p in d["rev3"]["sweep"]
        if p["blades"] == MR_BLADES
        and p["radius_m"] == MR_RADIUS_M
        and p["rpm"] == d["drivetrain"]["rotor_rpm"]
    ]
    fig = new(1, 2, horizontal_spacing=0.13)
    for twist, taper, color, label in (
        (REV2_TWIST_DEG, REV2_TAPER_RATIO, ORANGE, "Rev2 −14° / 0.82"),
        (MR_TWIST_DEG, MR_TAPER_RATIO, BLUE, "Rev3 −18° / 0.68"),
    ):
        g = planform_geometry(RotorDesign(twist_deg=twist, taper=taper))
        chord = np.where(
            x <= MR_TAPER_START,
            g.root_chord_m,
            g.root_chord_m
            + (g.tip_chord_m - g.root_chord_m) * (x - MR_TAPER_START) / (1 - MR_TAPER_START),
        )
        theta75 = next(p for p in sweep if p["twist_deg"] == twist and p["taper"] == taper)[
            "hover_collective_deg"
        ]
        fig.add_trace(line(x, chord, label, color), row=1, col=1)
        fig.add_trace(
            line(x, theta75 + twist * (x - 0.75), label, color, showlegend=False), row=1, col=2
        )
    ref_h(
        fig,
        0.49,
        "c<sub>e</sub> = 0.49 m (both)",
        GREY,
        dash="dot",
        pos="bottom left",
        row=1,
        col=1,
    )
    fig.update_xaxes(title_text="r / R")
    fig.update_yaxes(title_text="Chord (m)", row=1, col=1)
    fig.update_yaxes(title_text="Hover blade pitch at MGW (°)", row=1, col=2)
    return save(fig, path, 7.0, 3.5)


def fig_airfoil_data(d: Data, path: Path) -> Path:
    """C_l,max(M) and M_dd of SC1095 / SC1094 R8 and the adopted radial layout."""
    fig = new(2, 1, row_heights=[0.78, 0.22], vertical_spacing=0.2)
    mach = np.linspace(0.0, 0.85, 120)
    base = np.interp(mach, POLAR_CLMAX_MACH, POLAR_CLMAX)
    for spec, color, pos in (
        (AIRFOILS["SC1095"], BLUE, "top right"),
        (AIRFOILS["SC1094 R8"], PURPLE, "top left"),
    ):
        fig.add_trace(
            line(mach, base + spec.clmax_04 - 1.19, f"{spec.name} C<sub>l,max</sub>", color),
            row=1,
            col=1,
        )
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
                textfont={"color": BLUE if name == "root cut" else "white", "size": 12},
            ),
            row=2,
            col=1,
        )
    fig.update_xaxes(
        title_text="r / R (UH-60A layout, Bousman Table 3)", range=[0.0, 1.0], row=2, col=1
    )
    fig.update_yaxes(showticklabels=False, showgrid=False, row=2, col=1)
    fig.update_layout(
        barmode="overlay", legend={"x": 0.02, "y": 0.42, "yanchor": "bottom", "orientation": "v"}
    )
    return save(fig, path, 6.4, 4.2)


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
            textfont={"size": 12, "color": GREY},
            cliponaxis=False,
        )
    )
    fig.update_xaxes(
        title_text="J / (m<sub>MTO</sub> R²)", range=[0.0, 1.22 * max(values)], showgrid=True
    )
    fig.update_yaxes(showgrid=False, tickfont={"size": 12})
    return save(fig, path, 4.6, 4.2)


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
    return save(fig, path, 6.4, 4.6)
