"""Review chart (Plotly): pitch stability with the stabiliser of the design and a larger one."""

from pathlib import Path
from typing import Any

import plotly.graph_objects as go

from rotorcraft.app.charts import BLUE, GREY, ORANGE, PURPLE, line, new, note, ref_h, save

__all__ = ["LARGER_M2", "fig_pitch_stability", "stabiliser_case"]

Data = dict[str, Any]
LARGER_M2 = 5.0  # recommended area for the next revision (ADR 0032)
_STYLE = ((BLUE, "solid", "circle"), (ORANGE, "dash", "square"), (PURPLE, "dot", "diamond"))


def stabiliser_case(d: Data, area_m2: float, aspect: float = 4.0) -> Data:
    """Row of the stabiliser study with this area and aspect ratio."""
    return next(
        r for r in d["stabiliser_study"] if (r["area_m2"], r["aspect"]) == (area_m2, aspect)
    )


def fig_pitch_stability(d: Data, path: Path) -> Path:
    """dM/dalpha against speed for three loadings, stabiliser of 3.0 and 5.0 m^2."""
    areas = (3.0, LARGER_M2)
    titles = [f"Stabiliser {a:.1f} m²" for a in areas]
    fig = new(1, 2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=titles)
    names = ("MGW, front CG", "MGW, rear CG", "Light, crew + reserve")
    for col, area in enumerate(areas, start=1):
        pitch = stabiliser_case(d, area)["pitch"]
        loads = list(dict.fromkeys((p[0], p[1]) for p in pitch))
        for load, name, (color, dash, symbol) in zip(loads, names, _STYLE, strict=True):
            rows = [p for p in pitch if (p[0], p[1]) == load]
            trace: go.Scatter = line(
                [p[2] for p in rows],
                [p[3] / 1000.0 for p in rows],
                name,
                color,
                dash=dash,
                mode="lines+markers",
                marker={"symbol": symbol, "size": 9, "color": color},
                showlegend=col == 1,
            )
            fig.add_trace(trace, row=1, col=col)
        note(fig, 62, 86, "unstable", GREY, dx=0, dy=0, col=col)
        note(fig, 62, -52, "stable", GREY, dx=0, dy=0, col=col)
    ref_h(fig, 0.0, "", GREY, dash="solid")
    fig.update_xaxes(title_text="True airspeed (kt)", range=[55, 170], dtick=25)
    fig.update_yaxes(range=[-60, 95])
    fig.update_yaxes(title_text="dM/dα, fixed controls (kN m/rad)", col=1)
    fig.update_layout(legend={"y": 1.09})
    return save(fig, path, 7.2, 4.9)
