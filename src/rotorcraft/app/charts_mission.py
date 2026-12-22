"""Review charts (Plotly): benchmarks, mass closure, mission, fuel and CG."""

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
    note,
    ref_h,
    ref_v,
    save,
)
from rotorcraft.common.constants import MR_HUB_STATION_M
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.engine import Powerplant, power_lapse

__all__ = [
    "fig_cg",
    "fig_closure",
    "fig_fuel_scenarios",
    "fig_group_weights",
    "fig_mission",
    "fig_propulsion",
    "fig_psfc",
    "fig_specific_range",
]

Data = dict[str, Any]

# Actual group weights (lb) and, last, design gross weight of the Mi-8 and UH-60A: Stepniewski and
# Shinn (1983), NASA CR-3580, Table 2.11 p. 93; Table 2.4 for W_gr. Where the Mi-8 has two printed
# values (blades, tail rotor, propulsion subsystem) the lighter set is used.
_CR3580_LB = {
    "Mi-8 (actual)": (2611.9, 3230.3, 1987.3, 1068.6, 685.3, 361.3, 150.0, 297.7, 24255.0),
    "UH-60A (actual)": (1447.0, 2284.0, 1465.5, 834.5, 457.6, 429.1, 122.9, 143.0, 16835.0),
}


def fig_closure(d: Data, path: Path) -> Path:
    """Fixed-point view of the MGW closure."""
    hist = np.array(d["closure_history"])
    k = np.arange(len(hist))
    fig = new()
    fig.add_trace(
        line(
            k,
            hist[:, 0] / 1000.0,
            "gross-mass iterate",
            NAVY,
            mode="lines+markers",
            marker={"size": 9},
        )
    )
    ref_h(
        fig,
        d["mgw_kg"] / 1000.0,
        f"converged MGW {d['mgw_kg']:,.1f} kg",
        ORANGE,
        pos="bottom right",
    )
    zero_fuel = (d["empty_kg"] + d["payload_m1_kg"]) / 1000.0
    ref_h(
        fig,
        zero_fuel,
        f"zero-fuel mass {zero_fuel * 1000:,.0f} kg",
        RED,
        dash="solid",
        pos="top right",
    )
    for i in range(3):
        note(
            fig,
            k[i],
            hist[i, 0] / 1000.0,
            f"shortfall {-hist[i, 1]:,.0f} kg",
            dy=14 if i < 2 else -14,
        )
    fig.update_xaxes(title_text="Iteration k", dtick=1)
    fig.update_yaxes(title_text="Gross mass (t)")
    fig.update_layout(showlegend=False)
    return save(fig, path, 6.6, 3.8)


def _profile(segments: list[Data]) -> tuple[list[float], list[float], list[float]]:
    t, h, m = [0.0], [0.0], [segments[0]["mass_start_kg"]]
    for s in segments[:11]:
        t.append(t[-1] + s["time_s"] / 60.0)
        m.append(s["mass_end_kg"])
        h.append({"CL": 1830.0, "LRC": 1830.0}.get(s["kind"], 0.0))
    return t, h, m


def fig_mission(d: Data, path: Path) -> Path:
    """Altitude and mass against time for both missions."""
    fig = new(2, 1, shared_xaxes=True, row_heights=[0.33, 0.67], vertical_spacing=0.06)
    for key, color, label in (
        ("m1", NAVY, "M1: 16 pax, 193 km"),
        ("m2", ORANGE, "M2: 10 pax, 362 km"),
    ):
        t, h, m = _profile(d[key]["segments"])
        fig.add_trace(line(t, h, label, color, showlegend=False, line_shape="linear"), row=1, col=1)
        fig.add_trace(line(t, np.array(m) / 1000.0, label, color), row=2, col=1)
        deck = d[key]["deck_kg"] / 1000.0
        fig.add_trace(
            go.Scatter(
                x=[t[5]],
                y=[deck],
                mode="markers",
                showlegend=False,
                marker={"symbol": "triangle-down", "size": 13, "color": color},
            ),
            row=2,
            col=1,
        )
        note(fig, t[5], deck, f"FPSO {deck * 1000:,.0f} kg", color, dy=-12, row=2)
    fig.update_yaxes(title_text="Altitude (m)", tickvals=[0, 915, 1830], row=1, col=1)
    fig.update_yaxes(title_text="Mass (t)", row=2, col=1)
    fig.update_xaxes(title_text="Time from take-off (min)", row=2, col=1)
    fig.add_annotation(
        text="deck limit 12 t (off scale)",
        xref="x2 domain",
        yref="y2 domain",
        x=0.01,
        y=0.04,
        showarrow=False,
        xanchor="left",
        font={"color": RED, "size": 13},
    )
    return save(fig, path, 6.8, 4.2)


def fig_propulsion(d: Data, path: Path) -> Path:
    """Propulsion-group mass fractions against the lecture's ~25 %."""
    fr = d["mass"]["fractions"]
    keys = [
        "team_drive",
        "ndarc_drive",
        "lecture_transmission",
        "team_propulsion",
        "ndarc_propulsion",
    ]
    labels = [
        f"Team drive<br>{fr['team_drive']['kg']:.0f} kg",
        "NDARC drive<br>(AFDD82/83)",
        "Lecture<br>regression",
        "Team drive<br>+ engines",
        "NDARC drive<br>+ engines",
    ]
    fig = new()
    for field, name, color in (
        ("pct_mgw", "% of MGW", NAVY),
        ("pct_empty", "% of empty mass", LIGHT),
    ):
        vals = [fr[k][field] for k in keys]
        fig.add_trace(
            go.Bar(
                x=labels,
                y=vals,
                name=name,
                marker_color=color,
                text=[f"{v:.1f}" for v in vals],
                textposition="outside",
                textfont={"size": 12, "color": GREY},
                cliponaxis=False,
            )
        )
    ref_h(fig, 25.0, "lecture average ~25 % (engines + transmission)", RED, pos="top left")
    fig.update_layout(barmode="group", bargap=0.28)
    fig.update_yaxes(title_text="Mass fraction (%)", range=[0, 32])
    return save(fig, path, 6.8, 3.9)


def fig_group_weights(d: Data, path: Path) -> Path:
    """Group-weight shares of gross weight: Mi-8, UH-60A, Rev3 team budget and AFDD."""
    names = {
        "Main rotor": "Main rotor blades",
        "Fuselage + empennage": "Fuselage",
        "Drive system": "MGB",
        "Flight controls": "Flight controls",
        "Landing gear": "Wheeled",
        "Fuel system": "Fuel system",
        "Tail rotor": "Tail rotor",
        "Engine installation": "Two engines",
    }
    groups = [
        next(g for g in d["mass"]["groups"] if g["name"].startswith(n)) for n in names.values()
    ]
    dry = [0.0] * 7 + [d["mass"]["items"]["engines"]]  # CR-3580 lists the engines separately
    shares = {name: [100.0 * w / row[-1] for w in row[:-1]] for name, row in _CR3580_LB.items()} | {
        name: [100.0 * (g[key] - e) / d["mgw_kg"] for g, e in zip(groups, dry, strict=True)]
        for name, key in (("Team 3 budget (Rev3)", "team_kg"), ("Team 3 AFDD (adopted)", "mass_kg"))
    }
    fig = new()
    for (name, vals), color in zip(shares.items(), (LIGHT, NAVY, ORANGE, TEAL), strict=True):
        fig.add_trace(
            go.Bar(
                x=vals,
                y=list(names),
                orientation="h",
                name=name,
                marker_color=color,
                text=[f"{v:.1f}" for v in vals],
                textposition="outside",
                textfont={"size": 10, "color": GREY},
                constraintext="none",
                cliponaxis=False,
            )
        )
    fig.update_layout(barmode="group", bargap=0.14)
    fig.update_xaxes(title_text="Group weight (% of design gross weight)", range=[0, 25])
    fig.update_yaxes(autorange="reversed")
    return save(fig, path, 7.0, 5.2)


def fig_psfc(d: Data, path: Path) -> Path:
    """Implied per-engine SFC of the linear fuel model and mission points."""
    pp = Powerplant()
    install = (1.0 - pp.installation_loss) * power_lapse(0.0)
    p_inst = np.linspace(300.0, 3600.0, 200)
    per_engine = p_inst / (pp.count * install)
    sfc = np.array([pp.fuel_flow_kg_h(p, 0.0) for p in p_inst]) / pp.count / per_engine
    fig = new()
    fig.add_hrect(y0=0.24, y1=0.36, fillcolor=LIGHT, opacity=0.25, line_width=0)
    note(fig, 250, 0.24, "lecture turboshaft SFC band 0.24-0.36", dx=0, dy=12)
    fig.add_trace(line(per_engine, sfc, "fuel flow per engine / catalogue-equivalent power", NAVY))
    seg = d["m1"]["segments"]
    points = {
        "FPSO idle 10 % MCP": seg[5]["power_kw"],
        "descent": seg[3]["power_kw"],
        "cruise V_LRC": seg[2]["power_kw"],
        "AEO MCP": d["ratings"]["mcp_aeo_kw"],
        "AEO TOP": d["ratings"]["top_aeo_kw"],
    }
    for label, p in points.items():
        x = p / (pp.count * install)
        y = pp.fuel_flow_kg_h(p, 0.0) / pp.count / x
        fig.add_trace(
            go.Scatter(
                x=[x], y=[y], mode="markers", showlegend=False, marker={"size": 10, "color": ORANGE}
            )
        )
        note(
            fig,
            x,
            y,
            label,
            dx=-8 if label == "AEO TOP" else 8,
            dy=16 if label == "AEO TOP" else -10,
            anchor="right" if label == "AEO TOP" else "left",
        )
    fig.update_xaxes(title_text="Power per engine, catalogue equivalent (kW)")
    fig.update_yaxes(title_text="SFC (kg/kWh)", range=[0.2, 0.65])
    return save(fig, path, 6.4, 3.8)


def fig_fuel_scenarios(d: Data, path: Path) -> Path:
    """Mission 2 reserve margin for fixed MGW and tank under perturbations."""
    fs = d["fuel_study"]
    rows = [
        ("Reference", fs["reference"]),
        ("+8 kg kit", fs["kit_plus_8kg"]),
        ("135 KTAS cap", fs["cruise_cap_135"]),
        ("Flow +1 %", fs["flow_plus_1pct"]),
        ("35 kt cross, 9 pax", fs["cross35_9pax"]),
        ("35 kt cross", fs["cross35_10pax"]),
        ("Flow +5 %", fs["flow_plus_5pct"]),
    ][::-1]
    vals = [r[1]["margin_kg"] for r in rows]
    fig = new()
    fig.add_trace(
        go.Bar(
            y=[r[0] for r in rows],
            x=vals,
            orientation="h",
            marker_color=[TEAL if v >= 0 else RED for v in vals],
            text=[f"{v:+.1f} kg" for v in vals],
            textposition="outside",
            cliponaxis=False,
            textfont={"size": 13, "color": NAVY},
        )
    )
    fig.add_vline(x=0.0, line={"color": GREY, "width": 1})
    fig.update_xaxes(
        title_text="M2 reserve margin after 50 km + 30 min (kg)", range=[-60, 100], showgrid=True
    )
    fig.update_yaxes(showgrid=False)
    fig.update_layout(showlegend=False, bargap=0.35)
    return save(fig, path, 5.6, 3.8)


def fig_specific_range(d: Data, path: Path) -> Path:
    """Specific range and retreating-blade stall ratio at 1830 m."""
    sp = d["speeds"]
    kt = np.array([m_s_to_kt(v) for v in sp["speeds_m_s"]])
    sr = np.array(sp["sr_m_kg"]) / 1000.0
    fig = new(specs=[[{"secondary_y": True}]])
    fig.add_trace(line(kt, sr, "specific range SR = V / fuel flow", NAVY), secondary_y=False)
    fig.add_trace(
        line(kt, sp["stall"], "peak C_l / C_l,max (right axis)", ORANGE, width=2.0),
        secondary_y=True,
    )
    fig.add_hline(
        y=0.99 * sr.max(), line={"color": GREY, "dash": "dot", "width": 1.3}, secondary_y=False
    )
    note(fig, 62, 0.99 * sr.max(), "0.99 SR<sub>max</sub>", dx=0, dy=-10)
    for label, v_kt, c in (
        ("V<sub>BR</sub>", m_s_to_kt(sp["vbr_m_s"]), TEAL),
        ("V<sub>LRC</sub>", m_s_to_kt(sp["vlrc_m_s"]), RED),
        ("Rev2 cap 135 KTAS", 135.0, ORANGE),
    ):
        ref_v(fig, v_kt, label, c, pos="bottom left")
    fig.add_hline(y=1.0, line={"color": RED, "width": 1}, secondary_y=True)
    fig.update_xaxes(title_text="True airspeed at 1830 m, ISA+15 (kt)")
    fig.update_yaxes(
        title_text="Specific range (km/kg)", range=[0.2, 1.05 * sr.max()], secondary_y=False
    )
    fig.update_yaxes(
        title_text="Retreating-blade C_l / C_l,max",
        range=[0.6, 1.1],
        dtick=0.1,
        showgrid=False,
        secondary_y=True,
        title_font_color=ORANGE,
    )
    return save(fig, path, 6.8, 4.0)


def fig_cg(d: Data, path: Path) -> Path:
    """Longitudinal CG band over all seatings along each mission."""
    fig = new()
    for key, color, fill, label in (
        ("m1", NAVY, "rgba(7,41,78,0.22)", "M1, 16 pax (one seating)"),
        ("m2", ORANGE, "rgba(217,130,43,0.25)", "M2, 10 pax, band over all seatings"),
    ):
        pts = d["cg"][key][:12]
        m = [p["mass_kg"] / 1000.0 for p in pts]
        lo, hi = [p["x_min_m"] for p in pts], [p["x_max_m"] for p in pts]
        fig.add_trace(
            go.Scatter(
                x=lo + hi[::-1],
                y=m + m[::-1],
                fill="toself",
                fillcolor=fill,
                line={"color": color, "width": 2},
                mode="lines+markers",
                marker={"size": 6},
                name=label,
            )
        )
    ref_v(
        fig,
        MR_HUB_STATION_M,
        f"mast x = {MR_HUB_STATION_M:.2f} m",
        RED,
        dash="solid",
        pos="top left",
    )
    fig.update_xaxes(
        title_text="Longitudinal CG x from the nose (m)", range=[6.50, 6.90], showgrid=True
    )
    fig.update_yaxes(title_text="Aircraft mass (t)")
    return save(fig, path, 6.4, 3.9)
