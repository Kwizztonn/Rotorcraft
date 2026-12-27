"""Dimensioned drawings for the CAD hand-over document (geometry in m, labels in mm).

Geometry stays in SI metres; every label and axis is written in whole millimetres
with no thousands separator (``mm``), the CAD unit. Ordinate dimensions from the
datum: x aft from the nose, y to starboard, z up from the static ground line.
Values are the ``common.constants`` layout used by the weight model and the renders.
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from matplotlib.ticker import FuncFormatter

from rotorcraft.app.figures_layout import gear_side, outline_side, rotors_side
from rotorcraft.app.geometry_export import blade_stations
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_X_M,
    COWLING_BOX_M,
    ENGINE_DIAMETER_M,
    ENGINE_X_M,
    ENGINE_Y_M,
    ENGINE_Z_M,
    FIN_OUTLINE_M,
    FUEL_TANK_BOX_M,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_LE_X_M,
    HORIZONTAL_TAIL_Z_M,
    INSTRUMENT_PANEL_X_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_TAPER_START,
    MR_TIP_START,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    TAIL_ARM_M,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    VENTRAL_FIN_OUTLINE_M,
    WHEEL_RADIUS_M,
    WHEELBASE_M,
)
from rotorcraft.common.units import m_to_mm
from rotorcraft.core.blade_design import UH60A_LAYOUT
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.packaging import tail_shaft_path_m

__all__ = [
    "UNITS_NOTE",
    "fig_cad_blade",
    "fig_cad_body_plan",
    "fig_cad_plan",
    "fig_cad_side",
    "fig_cad_tail",
    "mm",
    "mm_axes",
    "unit_note",
    "x_ordinates",
    "z_ordinates",
]

UNITS_NOTE = (
    "All dimensions in millimetres (mm) from the datum, no thousands separator: "
    "6850 = 6850 mm = 6.85 m. Angles in degrees."
)

_ST = np.asarray(FUSELAGE_STATIONS_M)
_TR_X = MR_HUB_STATION_M + TAIL_ARM_M
_LEAD = {"color": GREY, "lw": 0.6, "ls": ":"}
_CHORD_LABELS = (MR_ROOT_CUT, 0.60, MR_TAPER_START, MR_TIP_START, 1.0)  # r/R with a chord label
_WHEEL_W = 0.20  # tyre width, drawing only (same as the render model)
# label offset (dx, dz) per fin and ventral vertex, m
_FIN_OFFSETS = ((-0.12, 0.15), (-0.08, 0.12), (0.08, 0.12), (0.14, 0.05))
_VENTRAL_OFFSETS = ((-0.12, -0.08), (0.14, -0.06), (0.14, -0.1), (-0.12, 0.12))


def mm(length_m: float) -> str:
    """Length in m as whole millimetres, no thousands separator (6.85 -> '6850')."""
    return f"{m_to_mm(length_m):.0f}"


def mm_axes(ax: Axes) -> None:
    """Show axis ticks of a metre-scaled plot in millimetres."""
    fmt = FuncFormatter(lambda v, _: mm(v))
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)


def unit_note(fig: Figure) -> None:
    """Units line at the bottom left of a drawing."""
    fig.text(0.01, 0.005, UNITS_NOTE, fontsize=9, color=GREY, ha="left", va="bottom")


def _spread(values: list[float], gap: float) -> list[float]:
    """Label positions at least ``gap`` apart, pushed upward from the sorted values."""
    order = sorted(range(len(values)), key=values.__getitem__)
    out, last = list(values), -math.inf
    for i in order:
        out[i] = max(values[i], last + gap)
        last = out[i]
    return out


def x_ordinates(ax: Axes, marks: list[tuple[float, float, str]], base: float) -> None:
    """Leader from each feature (x, z) down to ``base`` with the x value and a name."""
    spots = _spread([m[0] for m in marks], 0.36)
    for (x, z, name), xt in zip(marks, spots, strict=True):
        ax.plot([xt, x, x], [base - 0.05, base + 0.15, z], **_LEAD)
        ax.text(
            xt,
            base - 0.1,
            f"{mm(x)}  {name}",
            rotation=90,
            ha="center",
            va="top",
            fontsize=8.5,
            color=NAVY,
        )


def z_ordinates(
    ax: Axes, marks: list[tuple[float, float, str]], x_text: float, left: bool, gap: float = 0.24
) -> None:
    """Leader from each feature (x, z) sideways to ``x_text`` with the z value and a name."""
    spots = _spread([m[1] for m in marks], gap)
    step = -0.3 if left else 0.3
    for (x, z, name), zt in zip(marks, spots, strict=True):
        ax.plot([x_text, x_text - step, x], [zt, z, z], **_LEAD)
        label = f"{name}  {mm(z)}" if left else f"{mm(z)}  {name}"
        ax.text(
            x_text + (-0.08 if left else 0.08),
            zt,
            label,
            ha="right" if left else "left",
            va="center",
            fontsize=8.5,
            color=NAVY,
        )


def _boxes_side(ax: Axes) -> None:
    """Cabin, tanks, baggage, MGB and engine outlines in the side view."""
    style = {"fill": False, "lw": 0.9}
    x0, x1 = CABIN_X_M
    ax.add_patch(Rectangle((x0, CABIN_FLOOR_Z_M), x1 - x0, CABIN_HEIGHT_M, ec=TEAL, **style))
    tx0, tx1, _, _, tz0, tz1 = FUEL_TANK_BOX_M
    ax.add_patch(Rectangle((tx0, tz0), tx1 - tx0, tz1 - tz0, ec=ORANGE, ls="--", **style))
    bx0, bx1, _, bz0, bz1 = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, ec=ORANGE, **style))
    mx0, mx1, mz0, mz1 = MGB_BOX_M
    ax.add_patch(Rectangle((mx0, mz0), mx1 - mx0, mz1 - mz0, ec=NAVY, **style))
    e0, e1 = ENGINE_X_M
    ax.add_patch(
        Rectangle(
            (e0, ENGINE_Z_M - ENGINE_DIAMETER_M / 2), e1 - e0, ENGINE_DIAMETER_M, ec=TEAL, **style
        )
    )


def fig_cad_side(data: dict[str, Any], path: Path) -> Path:
    """Side view with x ordinates along the bottom and z ordinates on both sides."""
    fig, ax = plt.subplots(figsize=(13.0, 7.2))
    outline_side(ax)
    gear_side(ax)
    rotors_side(ax, MR_RADIUS_M, 0.5 * TAIL_DIAMETER_M)
    _boxes_side(ax)
    nose = MAIN_GEAR_X_M - WHEELBASE_M
    x_ordinates(
        ax,
        [
            (0.0, 1.5, "nose"),
            (INSTRUMENT_PANEL_X_M, 1.4, "panel"),
            (nose, 0.0, "nose wheel"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M, "cabin fwd"),
            (COWLING_BOX_M[0], 3.2, "cowling fwd"),
            (MGB_BOX_M[0], MGB_BOX_M[2], "MGB fwd"),
            (MR_HUB_STATION_M, 3.85, "rotor hub"),
            (CABIN_X_M[1], CABIN_FLOOR_Z_M, "cabin aft"),
            (MAIN_GEAR_X_M, 0.0, "main wheel"),
            (COWLING_BOX_M[1], 3.2, "cowling aft"),
            (9.70, 1.75, "boom start"),
            (HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M, "stabiliser LE"),
            (FIN_OUTLINE_M[0][0], FIN_OUTLINE_M[0][1], "fin LE root"),
            (_TR_X, TAIL_HUB_HEIGHT_M, "TR hub"),
            (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M, "tail end"),
        ],
        base=-0.35,
    )
    z_ordinates(
        ax,
        [
            (0.0, 0.0, "ground"),
            (2.6, 0.62, "belly"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M, "cabin floor"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M + CABIN_HEIGHT_M, "cabin ceiling"),
            (2.6, 3.20, "roof"),
            (COWLING_BOX_M[0], COWLING_BOX_M[4], "cowling top"),
            (MR_HUB_STATION_M, MR_HUB_HEIGHT_M, "hub"),
        ],
        x_text=-1.6,
        left=True,
    )
    z_ordinates(
        ax,
        [
            (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M, "bumper heel"),
            (HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M, "stabiliser"),
            (_TR_X, TAIL_HUB_HEIGHT_M, "TR hub"),
            (17.5, 4.70, "fin tip"),
            (_TR_X, TAIL_HUB_HEIGHT_M + 0.5 * TAIL_DIAMETER_M, "TR disc top"),
        ],
        x_text=19.3,
        left=False,
    )
    ax.set_xlim(-4.2, 21.6)
    ax.set_ylim(-3.4, 5.6)
    ax.set_aspect("equal")
    ax.axis("off")
    unit_note(fig)
    return save(fig, path)


def fig_cad_plan(data: dict[str, Any], path: Path) -> Path:
    """Plan view (starboard half dimensioned) and front view, y ordinates in m."""
    fig, (top, front) = plt.subplots(1, 2, figsize=(14.0, 6.0), width_ratios=(3.0, 1.0))
    xs = np.linspace(_ST[0, 0], _ST[-1, 0], 200)
    hw = np.interp(xs, _ST[:, 0], _ST[:, 1])
    top.fill(np.r_[xs, xs[::-1]], np.r_[hw, -hw[::-1]], color="#EEF2F6", ec=NAVY, lw=1.2)
    x0, x1, yi, yo, z0, z1 = SPONSON_BOX_M
    for s in (-1, 1):
        top.add_patch(
            Rectangle((x0, s * yi if s > 0 else -yo), x1 - x0, yo - yi, fc="#E3E9EF", ec=NAVY)
        )
        top.add_patch(
            Rectangle(
                (MAIN_GEAR_X_M - WHEEL_RADIUS_M, s * MAIN_GEAR_TRACK_M / 2 - _WHEEL_W / 2),
                2 * WHEEL_RADIUS_M,
                _WHEEL_W,
                fc="#3A4A5A",
            )
        )
        top.add_patch(
            Rectangle(
                (ENGINE_X_M[0], s * ENGINE_Y_M - ENGINE_DIAMETER_M / 2),
                ENGINE_X_M[1] - ENGINE_X_M[0],
                ENGINE_DIAMETER_M,
                fill=False,
                ec=TEAL,
            )
        )
    chord, span = stabiliser_planform_m()
    top.add_patch(
        Rectangle((HORIZONTAL_TAIL_LE_X_M, -span / 2), chord, span, fc="#E3E9EF", ec=NAVY)
    )
    top.plot(
        [_TR_X - 0.5 * TAIL_DIAMETER_M, _TR_X + 0.5 * TAIL_DIAMETER_M],
        [-TAIL_LATERAL_OFFSET_M] * 2,
        color=ORANGE,
        lw=2.5,
    )
    z_ordinates(
        top,
        [
            (3.0, 1.40, "body half-width"),
            (x0, yi, "sponson inner"),
            (x1, yo, "sponson outer"),
            (MAIN_GEAR_X_M, MAIN_GEAR_TRACK_M / 2, "main wheel"),
            (ENGINE_X_M[1], ENGINE_Y_M, "engine axis"),
            (HORIZONTAL_TAIL_LE_X_M + chord, span / 2, "stabiliser tip"),
        ],
        x_text=19.0,
        left=False,
        gap=0.42,
    )
    top.plot([19.0, _TR_X + 0.5 * TAIL_DIAMETER_M], [-TAIL_LATERAL_OFFSET_M] * 2, **_LEAD)
    top.text(
        19.08,
        -TAIL_LATERAL_OFFSET_M,
        f"{mm(-TAIL_LATERAL_OFFSET_M)}  TR plane (port)",
        va="center",
        fontsize=8.5,
        color=NAVY,
    )
    top.set_xlim(-0.5, 23.0)
    top.set_aspect("equal")
    top.axis("off")
    top.set_title("Plan, y ordinates in mm (y to starboard is +)", loc="left", color=GREY)
    a, zb, zt = 1.40, 0.62, 3.20
    rc = SECTION_CORNER_RATIO * min(a, 0.5 * (zt - zb))
    front.add_patch(
        FancyBboxPatch(
            (-a + rc, zb + rc),
            2 * (a - rc),
            zt - zb - 2 * rc,
            f"round,pad={rc}",
            fc="#EEF2F6",
            ec=NAVY,
        )
    )
    for s in (-1, 1):
        front.add_patch(
            Rectangle((s * yi if s > 0 else -yo, z0), yo - yi, z1 - z0, fc="#E3E9EF", ec=NAVY)
        )
        front.add_patch(
            Rectangle(
                (s * MAIN_GEAR_TRACK_M / 2 - _WHEEL_W / 2, 0.0),
                _WHEEL_W,
                2 * WHEEL_RADIUS_M,
                fc="#3A4A5A",
            )
        )
    _, _, chw, cz0, cz1 = COWLING_BOX_M
    t = np.linspace(0, math.pi, 60)
    front.fill(chw * np.cos(t), cz0 + (cz1 - cz0) * np.sin(t), color="#E3E9EF", ec=NAVY)
    front.plot([0, 0], [cz1, MR_HUB_HEIGHT_M], color=NAVY, lw=3)
    front.axhline(0, color=GREY, lw=0.8)
    front.set_xlim(-2.4, 2.4)
    front.set_aspect("equal")
    front.axis("off")
    front.set_title(
        f"Front: body {mm(2 * a)} × {mm(zt - zb)} mm, corner r {mm(rc)} mm",
        loc="left",
        color=GREY,
        fontsize=10,
    )
    unit_note(fig)
    return save(fig, path)


def _half_section(a: float, zb: float, zt: float) -> tuple[np.ndarray, np.ndarray]:
    """Starboard half of a rounded-rectangle section, top centre to bottom centre."""
    rc = SECTION_CORNER_RATIO * min(a, 0.5 * (zt - zb))
    t = np.linspace(0.5 * math.pi, -0.5 * math.pi, 61)
    top, bot = t[t >= 0.0], t[t <= 0.0]
    y = np.r_[0.0, a - rc + rc * np.cos(top), a - rc + rc * np.cos(bot), 0.0]
    z = np.r_[zt, zt - rc + rc * np.sin(top), zb + rc + rc * np.sin(bot), zb]
    return y, z


def fig_cad_body_plan(data: dict[str, Any], path: Path) -> Path:
    """Body plan: every loft section (rounded rectangle) seen from the front, starboard half."""
    fig, ax = plt.subplots(figsize=(8.0, 6.0))
    cmap = plt.get_cmap("viridis")
    for i, (x, a, zb, zt) in enumerate(FUSELAGE_STATIONS_M):
        y, z = _half_section(a, zb, zt)
        ax.plot(
            y, z, color=cmap(i / (len(FUSELAGE_STATIONS_M) - 1)), lw=1.6, label=f"x = {mm(x)} mm"
        )
    ax.axvline(0, color=GREY, lw=0.8)
    ax.axhline(0, color=GREY, lw=0.8)
    ax.set_aspect("equal")
    ax.set_xlabel("y, half-width (mm)")
    ax.set_ylabel("z above ground line (mm)")
    mm_axes(ax)
    unit_note(fig)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=9)
    return save(fig, path)


def fig_cad_tail(data: dict[str, Any], path: Path) -> Path:
    """Tail detail: fin and ventral vertices, stabiliser, tail-rotor disc and bumper."""
    fig, ax = plt.subplots(figsize=(9.0, 6.4))
    xs = np.linspace(9.0, _ST[-1, 0], 80)
    ax.fill(
        np.r_[xs, xs[::-1]],
        np.r_[np.interp(xs, _ST[:, 0], _ST[:, 3]), np.interp(xs[::-1], _ST[:, 0], _ST[:, 2])],
        color="#EEF2F6",
        ec=NAVY,
        lw=1.0,
    )
    ax.plot(*zip(*tail_shaft_path_m(), strict=True), color=TEAL, lw=2.0, marker="o", ms=4)
    ax.annotate(
        "tail drive shaft (nodes in the table)",
        (12.6, 2.80),
        (10.4, 3.55),
        fontsize=8.5,
        color=TEAL,
        arrowprops={"arrowstyle": "-", "color": TEAL, "lw": 0.8},
    )
    for outline, offsets in (
        (FIN_OUTLINE_M, _FIN_OFFSETS),
        (VENTRAL_FIN_OUTLINE_M, _VENTRAL_OFFSETS),
    ):
        ax.add_patch(Polygon(outline, closed=True, fc="#E3E9EF", ec=NAVY, lw=1.2))
        for (x, z), (dx, dz) in zip(outline, offsets, strict=True):
            ax.plot(x, z, "o", color=ORANGE, ms=4)
            ax.text(
                x + dx,
                z + dz,
                f"({mm(x)}, {mm(z)})",
                fontsize=8.5,
                color=NAVY,
                ha="right" if dx < 0 else "left",
                va="center",
            )
    chord = stabiliser_planform_m()[0]
    ax.add_patch(Rectangle((HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M), chord, 0.10, fc=NAVY))
    ax.text(
        HORIZONTAL_TAIL_LE_X_M - 0.1,
        HORIZONTAL_TAIL_Z_M + 0.05,
        f"stabiliser LE ({mm(HORIZONTAL_TAIL_LE_X_M)}, {mm(HORIZONTAL_TAIL_Z_M)}), "
        f"chord {mm(chord)}",
        fontsize=8.5,
        color=NAVY,
        va="center",
        ha="right",
    )
    rad = 0.5 * TAIL_DIAMETER_M
    ax.add_patch(Circle((_TR_X, TAIL_HUB_HEIGHT_M), rad, fill=False, ec=GREY, ls="--"))
    ax.plot(_TR_X, TAIL_HUB_HEIGHT_M, "o", color=NAVY)
    ax.text(
        _TR_X + 0.1,
        TAIL_HUB_HEIGHT_M - 0.25,
        f"TR hub ({mm(_TR_X)}, {mm(TAIL_HUB_HEIGHT_M)})"
        f"\ny {mm(-TAIL_LATERAL_OFFSET_M)}, Ø {mm(TAIL_DIAMETER_M)}",
        fontsize=8.5,
        color=NAVY,
    )
    ax.add_patch(Rectangle((TAIL_BUMPER_X_M - 0.2, TAIL_BUMPER_Z_M), 0.3, 0.06, fc=NAVY))
    ax.text(
        TAIL_BUMPER_X_M - 0.3,
        TAIL_BUMPER_Z_M - 0.2,
        f"bumper heel ({mm(TAIL_BUMPER_X_M)}, {mm(TAIL_BUMPER_Z_M)})",
        fontsize=8.5,
        color=NAVY,
        ha="right",
    )
    ax.set_xlim(9.0, 19.2)
    ax.set_ylim(0.9, 5.2)
    ax.set_aspect("equal")
    ax.set_xlabel("x from the nose (mm)")
    ax.set_ylabel("z above ground line (mm)")
    ax.set_title("Vertex labels: (x, z) in mm", loc="left", color=GREY, fontsize=10)
    mm_axes(ax)
    unit_note(fig)
    return save(fig, path)


def fig_cad_blade(data: dict[str, Any], path: Path) -> Path:
    """Blade planform (pitch axis at quarter chord) and twist / droop along the span."""
    rows = blade_stations(data["hover"]["root_chord_m"], data["hover"]["collective_deg"])
    r = np.array([row["r"] for row in rows])
    c = np.array([row["chord"] for row in rows])
    qc = np.array([row["sweep_m"] for row in rows])  # quarter chord, aft positive
    fig, (pl, tw) = plt.subplots(2, 1, figsize=(12.0, 6.6), height_ratios=(1.4, 1.0), sharex=True)
    pl.fill(
        np.r_[r, r[::-1]], np.r_[-(qc - 0.25 * c), -(qc + 0.75 * c)[::-1]], color="#E3E9EF", ec=NAVY
    )
    pl.plot(r, -qc, color=ORANGE, lw=1.2, ls="--", label="pitch axis, 25 % chord")
    for x, name in (
        (MR_ROOT_CUT, "root cut-out"),
        (MR_TAPER_START, "taper start"),
        (MR_TIP_START, "tip start"),
        (1.0, "tip"),
    ):
        rr = x * MR_RADIUS_M
        pl.axvline(rr, **_LEAD)
        pl.text(
            rr, 0.32, f"{name}\nr = {mm(rr)} mm", ha="center", va="bottom", fontsize=8.5, color=NAVY
        )
    for x0, x1, name in UH60A_LAYOUT.segments:
        x_mid = 0.5 * (max(x0, MR_ROOT_CUT) + min(x1, MR_TIP_START)) * MR_RADIUS_M
        pl.text(x_mid, -0.12, name, ha="center", va="center", fontsize=9, color=TEAL)
    for row in (q for q in rows if q["r"] / MR_RADIUS_M in _CHORD_LABELS):
        pl.text(
            row["r"],
            -row["sweep_m"] - 0.85 * row["chord"],
            f"chord {mm(row['chord'])}",
            ha="center",
            va="top",
            fontsize=8,
            color=GREY,
        )
    pl.set_ylim(-1.25, 0.75)
    pl.set_aspect("equal")
    pl.set_ylabel("chordwise (mm)\nLE up")
    mm_axes(pl)
    pl.legend(loc="lower left", fontsize=9)
    ref = np.interp(0.75 * MR_RADIUS_M, r, [row["pitch_deg"] for row in rows])
    tw.plot(r, [row["pitch_deg"] - ref for row in rows], color=NAVY, label="twist re 0.75R (deg)")
    tw.set_ylabel("twist (deg)")
    tw.axhline(0, color=GREY, lw=0.6)
    droop = tw.twinx()
    droop.plot(r, [-m_to_mm(row["droop_m"]) for row in rows], color=TEAL, label="tip droop")
    droop.set_ylabel("tip droop (mm, down −)", color=TEAL)
    tw.set_xlabel("r from the rotor axis (mm)")
    tw.xaxis.set_major_formatter(FuncFormatter(lambda v, _: mm(v)))
    tw.legend(loc="lower left", fontsize=9)
    droop.legend(loc="lower center", fontsize=9)
    unit_note(fig)
    return save(fig, path)
