"""Half-width charts of ``deliverables/performance_section`` from the stored review of Design B.

Run after ``scripts/design_b.py``: ``python scripts/performance_section.py``. The section is a
three-page text for a LaTeX report of the team, so two charts share one line. The report charts
are drawn for a full line; at half of it their text would be only 4 pt high.
"""

import logging
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go

from rotorcraft.app.charts import (
    BLUE,
    GREY,
    ORANGE,
    PURPLE,
    RED,
    TINT,
    line,
    new,
    note,
    ref_h,
    ref_v,
    save,
)
from rotorcraft.app.charts_ops import break_even_chart
from rotorcraft.common.constants import (
    CAT_A_CLEARANCE_M,
    CRUISE_ALTITUDE_M,
    HELIDECK_HEIGHT_M,
    M1_RADIUS_M,
    M2_RADIUS_M,
)
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "deliverables" / "performance_section" / "figures"
SIZE_IN = (4.5, 2.75)  # printed 77 mm wide: the 14 px notes are 6.8 pt high
MISSIONS = (("m1", "Mission 1", BLUE), ("m2", "Mission 2", ORANGE))
Data = dict[str, Any]


def _dots(x: list[float], y: list[float], color: str, symbol: str = "circle") -> go.Scatter:
    mark = {"size": 10, "color": color, "symbol": symbol}
    return go.Scatter(x=x, y=y, mode="markers", marker=mark, showlegend=False)


def climb(d: Data) -> go.Figure:
    """Rate of climb of both engines at continuous power."""
    fig = new()
    cruise = f"{CRUISE_ALTITUDE_M:,.0f} m"
    for key, label, color in (("sea_level", "sea level", BLUE), ("cruise", cruise, ORANGE)):
        p = d["point"][key]
        fig.add_trace(line(p["speeds_kt"], p["climb_m_s"], label, color))
        best, rate, top = p["best_climb_kt"], p["best_climb_m_s"], p["vmax_kt"]
        fig.add_trace(_dots([best, top], [rate, 0.0], color))
        note(fig, best, rate, f"{rate:.1f} m/s, {best:.0f} kt", color, dx=0, dy=22, anchor="center")
        side, anchor = (6, "left") if key == "sea_level" else (-6, "right")
        note(fig, top, 0.0, f"{top:.0f} kt", color, dx=side, dy=-12, anchor=anchor)
    fig.add_hline(y=0.0, line={"color": GREY, "width": 1})
    fig.update_xaxes(title_text="True airspeed (kt)", range=[15, 218])
    fig.update_yaxes(title_text="Rate of climb (m/s)", range=[-4, 19])
    return fig


def mission(d: Data) -> go.Figure:
    """Altitude and mass of both missions against time."""
    fig = new(2, 1, shared_xaxes=True, row_heights=[0.35, 0.65], vertical_spacing=0.07)
    for key, label, color in MISSIONS:
        segments = d[key]["segments"][:11]
        time = np.cumsum([0.0, *(s["time_s"] / 60.0 for s in segments)])
        mass = [segments[0]["mass_start_kg"], *(s["mass_end_kg"] for s in segments)]
        # a climb or a cruise ends at the cruise altitude, every other segment at sea level
        high = [0.0, *(CRUISE_ALTITUDE_M * (s["kind"] in ("CL", "LRC")) for s in segments)]
        path = line(time, high, label, color, line_shape="linear", showlegend=False)
        fig.add_trace(path, row=1, col=1)
        fig.add_trace(line(time, mass, label, color, line_shape="linear"), row=2, col=1)
        fig.add_trace(_dots([time[5]], [mass[5]], color, "triangle-down"), row=2, col=1)
    ticks = [0, CRUISE_ALTITUDE_M]
    fig.update_yaxes(title_text="Alt. (m)", tickvals=ticks, tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(title_text="Mass (kg)", tickformat=",.0f", row=2, col=1)
    fig.update_xaxes(title_text="Time from take-off (min)", row=2, col=1)
    return fig


def radius(d: Data) -> go.Figure:
    """Passengers against radius with the full reserve."""
    rows = d["envelope"]["radius_payload"]
    x, y = [r["radius_km"] for r in rows], [r["pax"] for r in rows]
    fig = new()
    fig.add_trace(line(x, y, "", GREY, showlegend=False, fill="tozerox", fillcolor=TINT))
    fig.add_trace(_dots(x, y, GREY))
    for (key, label, color), km in zip(MISSIONS, (M1_RADIUS_M, M2_RADIUS_M), strict=True):
        pax = d[key]["pax"]
        fig.add_trace(_dots([km / 1e3], [pax], color, "diamond"))
        text = f"{label}: {pax}, {km / 1e3:.0f} km"
        note(fig, km / 1e3, pax, text, color, dx=-8, dy=14, anchor="right")
    note(fig, max(x), 4.0, "full tanks", GREY, dx=-22, dy=0, anchor="right")
    fig.update_xaxes(title_text="Mission radius (km)", range=[0, 430])
    fig.update_yaxes(title_text="Passengers", range=[0, 18], dtick=4)
    return fig


def one_engine(d: Data) -> go.Figure:
    """Largest mass for level flight on one engine; the first point is the hover."""
    o = d["oei"]
    pairs = [(k, m) for k, m in zip(o["speeds_kt"], o["mass_limit_kg"], strict=True) if m]
    fig = new()
    speeds, limits = zip(*pairs[1:], strict=True)
    fig.add_trace(line(speeds, limits, "", GREY, showlegend=False))
    fig.add_trace(_dots([pairs[0][0]], [pairs[0][1]], GREY))
    note(fig, *pairs[0], f"hover {pairs[0][1]:,.0f}", GREY, dx=-4, dy=-13)
    speed = m_s_to_kt(o["ldp_speed_m_s"])
    masses = [(f"{label} arrival", o["landing"][k]["mass_kg"], c) for k, label, c in MISSIONS]
    for label, m, color in (*masses, ("gross mass", d["mgw_kg"], PURPLE)):
        ref_h(fig, m, "", color)
        note(fig, speed, m, f"{label} {m:,.0f}", color, dx=-8, dy=-11, anchor="right")
    ref_v(fig, speed, f"LDP {speed:.0f} kt", RED, pos="top left")
    fig.update_xaxes(title_text="Airspeed (kt)", range=[-3, 52])
    title = "Mass on one engine (kg)"
    fig.update_yaxes(title_text=title, tickformat=",.0f", range=[8400, 11800])
    return fig


def takeoff(d: Data) -> go.Figure:
    """Runway and Mission 1 helideck take-off after an engine failure at the TDP, Brief rating."""
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.07)
    cases = (("runway", d["cat_a"]["runway"]), ("helideck, M1", d["cat_a"]["deck"]["m1"]))
    for row, (place, ratings) in enumerate(cases, start=1):
        c = ratings["brief"]
        height = c["tdp_height_m"]
        up = c.get("normal", {"distance_m": [0.0, 0.0], "height_m": [0.0, height]})
        x0 = up["distance_m"][-1]
        show = row == 1
        fig.add_trace(
            line(up["distance_m"], up["height_m"], "both engines", GREY, showlegend=show),
            row=row,
            col=1,
        )
        for part, color in (("continued", BLUE), ("rejected", ORANGE)):
            x = x0 + np.array(c[part]["distance_m"])
            trace = line(x, c[part]["height_m"], part, color, showlegend=show)
            fig.add_trace(trace, row=row, col=1)
        fig.add_trace(_dots([x0], [height], RED), row=row, col=1)
        note(fig, x0, height, "TDP", RED, dx=8, dy=-12, row=row)
        note(
            fig, 385.0, 5.0 if row == 2 else 20.0, place, GREY, dx=0, dy=0, anchor="right", row=row
        )
        fig.update_yaxes(title_text="Height (m)", dtick=20, row=row, col=1)
    ref_h(fig, CAT_A_CLEARANCE_M, "15 ft", PURPLE, dash="dot", pos="top right", row=1, col=1)
    ref_h(fig, -HELIDECK_HEIGHT_M, "sea", GREY, dash="solid", pos="top right", row=2, col=1)
    fig.update_yaxes(range=[0, 38], row=1, col=1)
    fig.update_yaxes(range=[-38, 38], row=2, col=1)
    fig.update_xaxes(range=[-15, 400])
    fig.update_xaxes(title_text="Distance from the start (m)", row=2, col=1)
    return fig


def landing(d: Data) -> go.Figure:
    """Power of the continued landing, and heights of the continued and the balked landing."""
    ld, balked = d["oei"]["landing"]["m1"], d["cat_a"]["balked"]["m1"]["brief"]
    t = ld["time_s"]
    fig = new(2, 1, shared_xaxes=True, vertical_spacing=0.07, row_heights=[0.5, 0.5])
    fig.add_trace(line(t, ld["required_kw"], "", BLUE, showlegend=False), row=1, col=1)
    text = f"one engine {ld['available_kw']:,.0f} kW"
    ref_h(fig, ld["available_kw"], "", RED, row=1, col=1)
    note(fig, t[0], ld["available_kw"], text, RED, dx=6, dy=-11)
    note(fig, t[0], ld["required_kw"][0], "required", BLUE, dx=6, dy=-12)
    fig.add_trace(line(t, ld["height_m"], "continued landing", BLUE), row=2, col=1)
    trace = line(balked["time_s"], balked["height_m"], "balked landing", ORANGE)
    fig.add_trace(trace, row=2, col=1)
    fig.update_yaxes(title_text="Power (kW)", range=[400, 2400], dtick=1000, row=1, col=1)
    fig.update_yaxes(tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(title_text="Height (m)", range=[-1, 32], dtick=10, row=2, col=1)
    fig.update_xaxes(range=[0, 10])
    fig.update_xaxes(title_text="Time after the failure at the LDP (s)", row=2, col=1)
    return fig


def break_even(d: Data) -> go.Figure:
    """Break-even of the manufacturer, as in the group report."""
    return break_even_chart(d)


CHARTS = (climb, mission, radius, one_engine, takeoff, landing, break_even)


def main() -> None:
    """Draw the charts of the section."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("choreographer").setLevel(logging.WARNING)
    # the short form in assets/ has no curves, so this reads the full review of scripts/design_b.py
    data = read_json(ROOT / "output" / "design_b" / "model_review.json")
    for chart in CHARTS:
        path = save(chart(data), FOLDER / f"perf_{chart.__name__}.png", *SIZE_IN)
        logging.info("%s", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
