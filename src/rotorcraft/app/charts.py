"""Plotly style shared by every review data chart (MATLAB look, static PNG via Kaleido).

White axes in a black box, ticks inside, grid on both axes, MATLAB line colours, bold axis
labels and a boxed legend, as in the team's own MATLAB plots (ADR 0026).

Data charts are drawn with Plotly and exported with Kaleido (headless Chromium); the
schematic drawings stay in Matplotlib (ADR 0013). Sizes are given in inches at
100 px/in and written at 3x scale (300 dpi), so a chart keeps the aspect ratio of the
Matplotlib figure it replaced and the deck layout does not move.
"""

from pathlib import Path
from typing import Any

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
    "ORANGE",
    "PURPLE",
    "RED",
    "TINT",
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
_BASE_PX = 15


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
    return go.Scatter(x=x, y=y, name=name, mode=kw.pop("mode", "lines"), line=style, **kw)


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
            "font": {"size": _BASE_PX - 1, "color": INK},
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
    """Write the chart as a 300 dpi PNG of ``w_in`` x ``h_in`` inches."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_image(
        path, width=round(w_in * _PX_PER_IN), height=round(h_in * _PX_PER_IN), scale=_SCALE
    )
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
        annotation={"text": text, "font": {"color": color, "size": _BASE_PX - 1}},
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
        annotation={"text": text, "font": {"color": color, "size": _BASE_PX - 1}},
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
        bgcolor="rgba(255,255,255,0.75)",
        font={"color": color, "size": _BASE_PX - 2},
        row=row,
        col=col,
    )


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
