"""Plotly style shared by every review data chart (MATLAB look, static PNG via Kaleido).

White axes in a black box, ticks inside, grid on both axes, MATLAB line colours, bold axis
labels and a boxed legend, as in the team's own MATLAB plots (ADR 0026).

Data charts are drawn with Plotly and exported with Kaleido (headless Chromium); the
schematic drawings stay in Matplotlib (ADR 0013). Sizes are given in inches at
100 px/in and written at 3x scale (300 dpi). The reports print a chart 160 mm wide, so a
chart is at most 7.4 in wide and its smallest text is ``NOTE_PX`` (14 px at 720 px = 8.8 pt).
"""

from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import plotly.graph_objects as go
from plotly.subplots import make_subplots

__all__ = [
    "BLUE",
    "FONT",
    "GREY",
    "GRID",
    "INK",
    "LIGHT",
    "NOTE_PX",
    "ORANGE",
    "PURPLE",
    "RED",
    "TINT",
    "hover_key",
    "hover_line",
    "legend_box",
    "line",
    "new",
    "note",
    "ref_h",
    "ref_v",
    "save",
    "star",
]

BLUE = "#0072BD"  # MATLAB default line colours
ORANGE = "#D95319"
PURPLE = "#7E2F8E"
RED = "#A2142F"
LIGHT = "#4DBEEE"
GREY = "#4D4D4D"
TINT = "#DCEBF6"  # light fill under a blue line
INK = "#262626"  # MATLAB axes colour
GRID = "#DFDFDF"  # MATLAB grid: axes colour at 15 % opacity
FONT = "Helvetica, Arial, Liberation Sans, sans-serif"
_PX_PER_IN = 100
_SCALE = 3
_BASE_PX = 16
NOTE_PX = _BASE_PX - 2  # smallest text: data labels, notes and bar values


def _axis(title: str = "") -> dict[str, Any]:
    return {
        "title": {
            "text": title,
            "font": {"color": INK, "size": _BASE_PX, "weight": "bold"},
            "standoff": 8,
        },
        "showline": True,
        "mirror": "ticks",
        "linecolor": INK,
        "linewidth": 1,
        "ticks": "inside",
        "tickcolor": INK,
        "ticklen": 5,
        "tickfont": {"color": INK, "size": _BASE_PX - 1},
        "gridcolor": GRID,
        "zeroline": False,
        "automargin": True,
    }


def line(x: npt.ArrayLike, y: npt.ArrayLike, name: str, color: str, **kw: object) -> go.Scatter:
    """Line trace in one chart colour; ``width``, ``dash`` and ``mode`` override the defaults."""
    style = {"color": color, "width": kw.pop("width", 2.6), "dash": kw.pop("dash", "solid")}
    style["simplify"] = False  # plotly drops points otherwise, and smooth curves show corners
    return go.Scatter(x=x, y=y, name=name, mode=kw.pop("mode", "lines"), line=style, **kw)


def legend_box(x: float, y: float, xanchor: str = "left", yanchor: str = "top") -> dict[str, Any]:
    """Vertical boxed legend inside the axes, at paper coordinates (x, y)."""
    font = {"size": NOTE_PX, "color": INK}
    box = {"bgcolor": "white", "bordercolor": INK, "borderwidth": 1, "font": font}
    return {"orientation": "v", "x": x, "y": y, "xanchor": xanchor, "yanchor": yanchor, **box}


def new(rows: int = 1, cols: int = 1, **subplots: object) -> go.Figure:
    """Empty figure (optionally a subplot grid) in the MATLAB style."""
    fig = make_subplots(rows=rows, cols=cols, **subplots)
    fig.update_layout(
        font={"family": FONT, "size": _BASE_PX, "color": INK},
        paper_bgcolor="white",
        plot_bgcolor="white",
        colorway=[BLUE, ORANGE, PURPLE, GREY, RED, LIGHT],
        margin={"l": 10, "r": 14, "t": 14, "b": 10},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0.0,
            "font": {"size": NOTE_PX, "color": INK},
            "bgcolor": "white",
            "bordercolor": INK,
            "borderwidth": 1,
        },
        hoverlabel={"font": {"family": FONT}},
    )
    fig.update_xaxes(**_axis())
    fig.update_yaxes(**_axis())
    for ann in fig.layout.annotations:  # subplot titles
        ann.font = {"family": FONT, "size": _BASE_PX, "color": INK, "weight": "bold"}
    return fig


def save(fig: go.Figure, path: Path, w_in: float, h_in: float) -> Path:
    """Write the chart as a 300 dpi PNG of ``w_in`` x ``h_in`` inches and as a vector PDF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    size = {"width": round(w_in * _PX_PER_IN), "height": round(h_in * _PX_PER_IN)}
    fig.write_image(path, scale=_SCALE, **size)
    fig.write_image(path.with_suffix(".pdf"), **size)
    return path


def ref_h(
    fig: go.Figure,
    y: float,
    text: str,
    color: str = RED,
    *,
    dash: str = "dash",
    pos: str = "top left",
    row: int | str = "all",
    col: int | str = "all",
) -> None:
    """Horizontal reference line with an inline label."""
    fig.add_hline(
        y=y,
        line={"color": color, "width": 1.5, "dash": dash},
        annotation={"text": text, "font": {"color": color, "size": NOTE_PX}},
        annotation_position=pos,
        row=row,
        col=col,
    )


def ref_v(
    fig: go.Figure,
    x: float,
    text: str,
    color: str = RED,
    *,
    dash: str = "dash",
    pos: str = "top right",
    row: int | str = "all",
    col: int | str = "all",
) -> None:
    """Vertical reference line with an inline label."""
    fig.add_vline(
        x=x,
        line={"color": color, "width": 1.5, "dash": dash},
        annotation={
            "text": text,
            "font": {"color": color, "size": NOTE_PX},
            "xshift": 4 if "right" in pos else -4,
        },
        annotation_position=pos,
        row=row,
        col=col,
    )


def note(
    fig: go.Figure,
    x: float,
    y: float,
    text: str,
    color: str = GREY,
    *,
    dx: int = 8,
    dy: int = -10,
    anchor: str = "left",
    row: int = 1,
    col: int = 1,
) -> None:
    """Small data label offset by (dx, dy) pixels from the point (no arrow)."""
    fig.add_annotation(
        x=x,
        y=y,
        text=text,
        showarrow=False,
        xshift=dx,
        yshift=-dy,
        xanchor=anchor,
        bgcolor="rgba(255,255,255,0.9)",
        font={"color": color, "size": NOTE_PX},
        row=row,
        col=col,
    )


def hover_line(
    fig: go.Figure, x: npt.ArrayLike, y: npt.ArrayLike, name: str, color: str, **kw: object
) -> None:
    """Forward-flight curve plus a separate open marker for its first point, the hover point.

    Hover (blade-element momentum, own induced-power factor) and forward flight (Glauert inflow)
    are two models with different results at 0 kt, so a joined line would show a false peak.
    """
    at, value = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    fig.add_trace(line(at[1:], value[1:], name, color, **kw))
    fig.add_trace(_hover_marker(at[:1], value[:1], color, showlegend=False))


def hover_key(fig: go.Figure) -> None:
    """Legend entry of the open markers drawn by ``hover_line``."""
    fig.add_trace(_hover_marker([None], [None], GREY, name="hover, own inflow model"))


def _hover_marker(x: npt.ArrayLike, y: npt.ArrayLike, color: str, **kw: object) -> go.Scatter:
    mark = {"symbol": "circle-open", "size": 10, "color": color, "line": {"width": 2.5}}
    return go.Scatter(x=x, y=y, mode="markers", marker=mark, cliponaxis=False, **kw)


def star(
    fig: go.Figure,
    x: float,
    y: float,
    name: str = "Team 3",
    *,
    legend: bool = True,
    row: int = 1,
    col: int = 1,
) -> None:
    """Team 3 design point as an orange star."""
    fig.add_trace(
        go.Scatter(
            x=[x],
            y=[y],
            mode="markers",
            name=name,
            showlegend=legend,
            marker={
                "symbol": "star",
                "size": 20,
                "color": ORANGE,
                "line": {"color": "white", "width": 1},
            },
        ),
        row=row,
        col=col,
    )
