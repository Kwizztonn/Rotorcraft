"""Layout drawings: inboard profile, plan view and cabin section.

All dimensions come from ``common.constants`` (body sections, cabin, seats,
baggage bay, tanks, sponsons, cowling, gear, rotors), so the drawing is to
scale and moves with the design. Units: m.
"""

import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    COWLING_BOX_M,
    COWLING_SKIN_X_M,
    CREW_STATION_X_M,
    ENGINE_DIAMETER_M,
    ENGINE_X_M,
    ENGINE_Y_M,
    ENGINE_Z_M,
    FIN_OUTLINE_M,
    FUEL_CELL_CORNER_RADIUS_M,
    FUEL_TANK_BOX_M,
    HORIZONTAL_TAIL_LE_X_M,
    HORIZONTAL_TAIL_Z_M,
    INSTRUMENT_PANEL_HALF_WIDTH_M,
    INSTRUMENT_PANEL_X_M,
    INSTRUMENT_PANEL_Z_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    MR_RADIUS_M,
    NOSE_GEAR_TRUNNION_Z_M,
    PILOT_SEAT_Y_M,
    SEAT_COLUMN_Y_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
    SPONSON_SKIN_X_M,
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
from rotorcraft.core.layout import stabiliser_planform_m, tail_down_angle_deg
from rotorcraft.core.packaging import (
    main_wheel_stowed_box_m,
    nose_wheel_stowed_box_m,
    tail_shaft_path_m,
)
from rotorcraft.core.skin import (
    SMOOTH_STATIONS_M,
    body_lines,
    body_skin,
    cowling_lines,
    cowling_skin,
    sponson_lines,
    sponson_skin,
)

__all__ = [
    "WHEEL_WIDTH_M",
    "body_plan",
    "body_side",
    "fairings_side",
    "fig_cabin_section",
    "fig_layout",
    "gear_side",
    "outline_side",
    "rotors_side",
    "section_shapes",
    "sections_front",
    "tail_parts_side",
]

WHEEL_WIDTH_M = 0.20  # tyre width, for the drawings only (same as the render model)

_WARM, _TANK = "#F3D9BF", "#F6E7C9"
_TEXT_PT = 9.5  # 8 pt on paper when the 7.4 in wide layout is printed 160 mm wide
_FULL_SECTION_X_M = 7.0  # cabin, sponsons and cowling all have their full section here


def body_side(ax: Axes, **style: str | float) -> None:
    """Side view of the smooth body skin."""
    x, _, belly, roof = np.array(SMOOTH_STATIONS_M).T
    ax.fill(np.r_[x, x[::-1]], np.r_[belly, roof[::-1]], **style)


def fairings_side(ax: Axes, **style: str | float) -> None:
    """Side view of the sponson and the engine cowling."""
    for lines, knots in ((sponson_lines, SPONSON_SKIN_X_M), (cowling_lines, COWLING_SKIN_X_M)):
        x = knots[0] + (knots[3] - knots[0]) * np.linspace(0.0, 1.0, 200) ** 2  # dense at the nose
        _, low, high = lines(x)
        ax.fill(np.r_[x, x[::-1]], np.r_[low, high[::-1]], **style)


def body_plan(ax: Axes, body: dict[str, Any], sponsons: dict[str, Any]) -> None:
    """Plan view of the body over the two sponsons."""
    x = SPONSON_SKIN_X_M[0] + (SPONSON_SKIN_X_M[3] - SPONSON_SKIN_X_M[0]) * (
        np.linspace(0.0, 1.0, 200) ** 2
    )
    inner, outer = body_lines(x)[0], sponson_lines(x)[0]
    outside = outer > inner  # the ends lie inside the body
    for s in (1, -1):
        ax.fill(
            np.r_[x[outside], x[outside][::-1]],
            s * np.r_[inner[outside], outer[outside][::-1]],
            **sponsons,
        )
    x, half, _, _ = np.array(SMOOTH_STATIONS_M).T
    ax.fill(np.r_[x, x[::-1]], np.r_[half, -half[::-1]], **body)


def section_shapes() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Return y and z of the full sections in drawing order: cowling, both sponsons, body."""
    cowling, sponson, shell = (
        skin(_FULL_SECTION_X_M)[0][:, 1:].T for skin in (cowling_skin, sponson_skin, body_skin)
    )
    return {
        "cowling": (cowling[0], cowling[1]),
        "starboard sponson": (sponson[0], sponson[1]),
        "port sponson": (-sponson[0], sponson[1]),
        "body": (shell[0], shell[1]),
    }


def sections_front(ax: Axes, body: dict[str, Any], fairings: dict[str, Any]) -> None:
    """Front view: full sections of the cowling, the sponsons and the body over them."""
    for name, (y, z) in section_shapes().items():
        ax.fill(y, z, **(body if name == "body" else fairings))


def tail_parts_side(ax: Axes, color: str) -> None:
    """Side view of the stabiliser edge and of the shoe of the tail bumper."""
    corner, chord = (HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M), stabiliser_planform_m()[0]
    ax.add_patch(Rectangle(corner, chord, 0.10, fc=color, ec=color))
    shoe = (TAIL_BUMPER_X_M - 0.20, TAIL_BUMPER_Z_M)
    ax.add_patch(Rectangle(shoe, 0.30, 0.06, fc=color, ec=color))


def outline_side(ax: Axes) -> None:
    """Side view of the body, sponson, cowling, fins, stabiliser edge and bumper."""
    body_side(ax, color="#EEF2F6", ec=NAVY, lw=1.3)
    fairings_side(ax, fc="#E3E9EF", ec=NAVY, lw=1.0)
    for outline in (FIN_OUTLINE_M, VENTRAL_FIN_OUTLINE_M):
        ax.add_patch(Polygon(outline, closed=True, fc="#E3E9EF", ec=NAVY, lw=1.0))
    tail_parts_side(ax, NAVY)


def rotors_side(ax: Axes, radius: float, tail_radius: float) -> None:
    """Side view of the mast, tilted main-rotor disc edge, tail-rotor disc and tail shaft."""
    ax.plot(*zip(*tail_shaft_path_m(), strict=True), color=NAVY, lw=1.6)
    tilt = math.radians(MR_MAST_TILT_DEG)
    hub = (MR_HUB_STATION_M, MR_HUB_HEIGHT_M)
    base = (hub[0] + 0.55 * math.sin(tilt), COWLING_BOX_M[4] - 0.05)
    ax.plot([base[0], hub[0]], [base[1], hub[1]], color=NAVY, lw=3)
    dx, dz = radius * math.cos(tilt), radius * math.sin(tilt)
    ax.plot([hub[0] - dx, hub[0] + dx], [hub[1] - dz, hub[1] + dz], color=GREY, lw=1.6)
    ax.add_patch(Circle(hub, 0.14, fc=NAVY))
    tail = (MR_HUB_STATION_M + TAIL_ARM_M, TAIL_HUB_HEIGHT_M)
    ax.add_patch(Circle(tail, tail_radius, fill=False, ec=GREY, lw=1.2, ls="--"))
    ax.add_patch(Circle(tail, 0.10, fc=NAVY))


def _interior_side(ax: Axes) -> None:
    x0, x1 = CABIN_X_M
    floor, ceil = CABIN_FLOOR_Z_M, CABIN_FLOOR_Z_M + CABIN_HEIGHT_M
    ax.add_patch(Rectangle((x0, floor), x1 - x0, ceil - floor, fc="white", ec=TEAL, lw=1.0))
    for xr in (CREW_STATION_X_M, *SEAT_ROW_X_M):  # seat pan (top 0.40 m above the floor) and back
        ax.add_patch(Rectangle((xr - 0.23, floor + 0.32), SEAT_DEPTH_M, 0.08, fc=TEAL, ec="none"))
        ax.add_patch(Rectangle((xr + 0.16, floor + 0.40), 0.08, 0.62, fc=TEAL, ec="none"))
        ax.add_patch(Rectangle((xr + 0.12, floor + 1.02), 0.16, 0.24, fc="white", ec=TEAL, lw=0.8))
    ax.add_patch(
        Rectangle(
            (CABIN_DOOR_M[0], floor + 0.02),
            CABIN_DOOR_M[1] - CABIN_DOOR_M[0],
            CABIN_DOOR_M[2],
            fill=False,
            ec=ORANGE,
            lw=1.0,
            ls="--",
        )
    )
    # cockpit: panel, windshield
    z0, z1 = INSTRUMENT_PANEL_Z_M
    ax.add_patch(Rectangle((INSTRUMENT_PANEL_X_M - 0.06, z0), 0.12, z1 - z0, fc=NAVY, ec="none"))
    ax.plot([0.55, 1.75], [2.00, 2.95], color=LIGHT, lw=2.2)
    bx0, bx1, _, bz0, bz1 = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, fc=_WARM, ec=ORANGE, lw=1.0))
    tx0, tx1, _, _, tz0, tz1 = FUEL_TANK_BOX_M
    ax.add_patch(
        Rectangle((tx0, tz0), tx1 - tx0, tz1 - tz0, fc=_TANK, ec=ORANGE, lw=1.0, hatch="///")
    )
    ax.add_patch(
        Rectangle(
            (MGB_BOX_M[0], MGB_BOX_M[2]),
            MGB_BOX_M[1] - MGB_BOX_M[0],
            MGB_BOX_M[3] - MGB_BOX_M[2],
            fc="#C9D6E2",
            ec=NAVY,
            lw=0.8,
        )
    )
    ex0, ex1 = ENGINE_X_M
    ax.add_patch(
        FancyBboxPatch(
            (ex0, ENGINE_Z_M - ENGINE_DIAMETER_M / 2),
            ex1 - ex0,
            ENGINE_DIAMETER_M,
            "round,pad=0,rounding_size=0.15",
            fc="#9DB4C8",
            ec=NAVY,
            lw=0.8,
        )
    )


def gear_side(ax: Axes) -> None:
    """Side view of the nose and main wheels: struts, stowed positions (dotted) and swing."""
    for x, trunnion, (sx0, sx1, sz0, sz1) in (
        (MAIN_GEAR_X_M - WHEELBASE_M, NOSE_GEAR_TRUNNION_Z_M, nose_wheel_stowed_box_m()),
        (MAIN_GEAR_X_M, MAIN_GEAR_TRUNNION_Z_M, main_wheel_stowed_box_m()),
    ):
        ax.plot([x, x], [WHEEL_RADIUS_M, trunnion], color=NAVY, lw=2)
        ax.add_patch(Circle((x, WHEEL_RADIUS_M), WHEEL_RADIUS_M, fc="#3A4A5A", ec=NAVY))
        stowed = (0.5 * (sx0 + sx1), 0.5 * (sz0 + sz1))
        ax.add_patch(Circle(stowed, WHEEL_RADIUS_M, fill=False, ec=NAVY, lw=1.0, ls=":"))
        ax.annotate(
            "",
            stowed,
            (x, WHEEL_RADIUS_M),
            arrowprops={
                "arrowstyle": "->",
                "color": NAVY,
                "lw": 1.0,
                "connectionstyle": "arc3,rad=0.35",
            },
        )


def _labels_side(ax: Axes, d_value: float, radius: float, engine: str) -> None:
    line = {"arrowstyle": "-", "color": GREY, "lw": 0.7}
    style: dict[str, Any] = {"fontsize": _TEXT_PT, "color": NAVY, "ha": "center"}
    x0, x1, half, z0, z1 = BAGGAGE_BAY_M
    bay = 2 * half * (x1 - x0) * (z1 - z0)
    pitch = SEAT_ROW_X_M[1] - SEAT_ROW_X_M[0]
    seats = f"cabin: {len(SEAT_ROW_X_M)} rows × {len(SEAT_COLUMN_Y_M)} seats,\n{pitch:.2f} m pitch"
    engines = f"2 × {engine},\none on each side, overlapping\nthe aft half of the MGB"
    bumper = f"tail bumper: first contact\nat {tail_down_angle_deg():.1f}° nose-up"
    for text, xy, at in (
        ("cockpit:\n2 pilots", (1.9, 2.1), (0.9, 6.2)),
        (seats, (5.0, 2.9), (4.4, 6.2)),
        (engines, (7.6, 3.5), (10.4, 6.2)),
        ("tail drive shaft\ninside the boom", (12.6, 2.80), (16.0, 6.2)),
        (f"baggage bay {bay:.2f} m³, side door", (9.0, 1.5), (13.0, 0.75)),
        ("2 crash-resistant fuel\ncells in the sponsons", (6.2, 1.10), (4.4, -1.1)),
        ("all gear legs retract aft\n(dotted: stowed)", (9.0, 1.05), (9.6, -1.1)),
        (bumper, (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M), (15.0, -0.6)),
    ):
        ax.annotate(text, xy, at, arrowprops=line, va="center", **style)
    door = (sum(CABIN_DOOR_M[:2]) / 2, CABIN_FLOOR_Z_M + CABIN_DOOR_M[2] / 2)
    ax.annotate("door", door, rotation=90, va="center", **{**style, "color": ORANGE})
    y, x_front = -2.0, MR_HUB_STATION_M - radius
    span = {"arrowstyle": "<->", "color": GREY}
    ax.annotate("", (x_front, y), (x_front + d_value, y), arrowprops=span)
    label = f"D = {d_value:.2f} m (rotors turning)"
    middle = (x_front + d_value / 2, y - 0.1)
    ax.annotate(label, middle, va="top", **{**style, "color": GREY})


def _plan(ax: Axes, tail_radius: float) -> None:
    body_plan(
        ax,
        {"color": "#EEF2F6", "ec": NAVY, "lw": 1.3},
        {"fc": "#E3E9EF", "ec": NAVY, "lw": 0.9},
    )
    for s in (1, -1):
        ax.add_patch(Circle((MAIN_GEAR_X_M, s * MAIN_GEAR_TRACK_M / 2), 0.16, fc="#3A4A5A"))
    ax.add_patch(Circle((MAIN_GEAR_X_M - WHEELBASE_M, 0.0), 0.14, fc="#3A4A5A"))
    cx0, cx1 = CABIN_X_M
    ax.add_patch(
        Rectangle((cx0, -CABIN_WIDTH_M / 2), cx1 - cx0, CABIN_WIDTH_M, fc="white", ec=TEAL)
    )
    for xr in SEAT_ROW_X_M:
        for yc in SEAT_COLUMN_Y_M:
            ax.add_patch(
                Rectangle(
                    (xr - SEAT_DEPTH_M / 2, yc - SEAT_WIDTH_M / 2),
                    SEAT_DEPTH_M,
                    SEAT_WIDTH_M,
                    fc=TEAL,
                    ec="white",
                    lw=0.6,
                )
            )
        for s in (1, -1):  # push-out window per row
            ax.plot([xr - 0.2, xr + 0.2], [s * 1.36] * 2, color=TEAL, lw=2, solid_capstyle="butt")
    for s in (1, -1):
        ax.plot(CABIN_DOOR_M[:2], [s * 1.36] * 2, color=ORANGE, lw=4, solid_capstyle="butt")
    for yc in (-PILOT_SEAT_Y_M, PILOT_SEAT_Y_M):
        ax.add_patch(
            Rectangle((CREW_STATION_X_M - 0.25, yc - 0.24), 0.50, 0.48, fc=TEAL, ec="white")
        )
    half = INSTRUMENT_PANEL_HALF_WIDTH_M
    panel = Rectangle((INSTRUMENT_PANEL_X_M - 0.06, -half), 0.12, 2 * half, fc=NAVY, ec="none")
    ax.add_patch(panel)
    bx0, bx1, bhw, _, _ = BAGGAGE_BAY_M
    ax.add_patch(Rectangle((bx0, -bhw), bx1 - bx0, 2 * bhw, fc=_WARM, ec=ORANGE))
    tx0, tx1, ty0, ty1, _, _ = FUEL_TANK_BOX_M
    for s in (1, -1):
        ax.add_patch(
            Rectangle(
                (tx0, ty0 if s > 0 else -ty1),
                tx1 - tx0,
                ty1 - ty0,
                fill=False,
                ec=ORANGE,
                lw=1.0,
                ls="--",
            )
        )
        ax.add_patch(
            Rectangle(
                (ENGINE_X_M[0], s * ENGINE_Y_M - ENGINE_DIAMETER_M / 2),
                ENGINE_X_M[1] - ENGINE_X_M[0],
                ENGINE_DIAMETER_M,
                fill=False,
                ec=NAVY,
                lw=0.9,
                ls=":",
            )
        )
    tail_x = MR_HUB_STATION_M + TAIL_ARM_M
    ax.plot(
        [tail_x - tail_radius, tail_x + tail_radius], [-TAIL_LATERAL_OFFSET_M] * 2, color=GREY, lw=2
    )
    chord, span = stabiliser_planform_m()
    ax.add_patch(
        Rectangle((HORIZONTAL_TAIL_LE_X_M, -span / 2), chord, span, fc="#E3E9EF", ec=NAVY, lw=0.8)
    )  # stabiliser
    for y, entries in (
        (2.6, {"fuel cell": (ORANGE, 1.0, "--"), "engine (on roof)": (NAVY, 1.0, ":")}),
        (-0.85, {"door (each side)": (ORANGE, 4, "-"), "push-out window": (TEAL, 2, "-")}),
    ):
        keys = [
            Line2D([], [], color=c, lw=lw, ls=ls, label=name)
            for name, (c, lw, ls) in entries.items()
        ]
        anchor = {"loc": "upper left", "bbox_to_anchor": (9.9, y)}
        if ax.get_legend() is not None:
            ax.add_artist(ax.get_legend())  # the next legend would replace the first one
        ax.legend(
            handles=keys,
            bbox_transform=ax.transData,
            fontsize=_TEXT_PT,
            handlelength=1.1,
            frameon=False,
            **anchor,
        )


def fig_layout(data: dict[str, Any], path: Path) -> Path:
    """Inboard profile (top) and plan view (bottom), to scale."""
    radius, tail_radius = MR_RADIUS_M, TAIL_DIAMETER_M / 2.0
    z_side, y_plan = (-2.6, 6.85), (-2.45, 2.45)
    heights = [hi - lo for lo, hi in (z_side, y_plan)]
    fig, (side, plan) = plt.subplots(
        2, 1, figsize=(7.4, 5.7), sharex=True, gridspec_kw={"height_ratios": heights}
    )
    outline_side(side)
    _interior_side(side)
    gear_side(side)
    rotors_side(side, radius, tail_radius)
    engine = data["engine_options"][0]["name"]  # the first row is the engine of the design
    _labels_side(side, data["turning_d_value_m"], radius, engine)
    _plan(plan, tail_radius)
    for ax, limits in ((side, z_side), (plan, y_plan)):
        ax.set_xlim(
            MR_HUB_STATION_M - radius - 0.3, MR_HUB_STATION_M + TAIL_ARM_M + tail_radius + 0.3
        )
        ax.set_ylim(*limits)
        ax.set_aspect("equal")
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(colors=GREY, labelsize=_TEXT_PT)
    side.set_yticks(range(6))
    side.tick_params(bottom=False)
    plan.set_xticks(range(0, 19, 2))
    side.set_ylabel("z (m)", fontsize=10)
    plan.set_ylabel("y (m)", fontsize=10)
    plan.set_xlabel("x from the nose (m)", fontsize=10)
    fig.tight_layout(h_pad=0.2)
    return save(fig, path)


def fig_cabin_section(data: dict[str, Any], path: Path) -> Path:
    """Cabin cross-section at a seat row (front view): seats, aisle, tanks, sponsons, gear track."""
    fig, ax = plt.subplots(figsize=(5.0, 4.4))
    sections_front(
        ax,
        {"fc": "#EEF2F6", "ec": NAVY, "lw": 1.3},
        {"fc": "#E3E9EF", "ec": NAVY, "lw": 1.0},
    )
    w, floor = CABIN_WIDTH_M, CABIN_FLOOR_Z_M
    # Largest width and height; the trim follows the rounded shell, so the corners are rounded.
    rounded = "round,pad=0,rounding_size=0.25"
    ax.add_patch(FancyBboxPatch((-w / 2, floor), w, CABIN_HEIGHT_M, rounded, fc="white", ec=TEAL))
    for yc in SEAT_COLUMN_Y_M:
        ax.add_patch(
            Rectangle(
                (yc - SEAT_WIDTH_M / 2, floor + 0.40), SEAT_WIDTH_M, 0.62, fc="#D6E8EA", ec=TEAL
            )
        )
        ax.add_patch(Rectangle((yc - 0.09, floor + 1.02), 0.18, 0.24, fc="white", ec=TEAL, lw=0.8))
    arrow = {"arrowstyle": "<->", "color": GREY, "shrinkA": 0, "shrinkB": 0}  # ends on the edges
    half = min(abs(y) for y in SEAT_COLUMN_Y_M) - SEAT_WIDTH_M / 2  # aisle half-width
    ax.annotate("", (-half, floor + 0.25), (half, floor + 0.25), arrowprops=arrow)
    label = f"aisle\n{2 * half:.2f} m"
    ax.text(0, floor + 0.32, label, ha="center", va="bottom", fontsize=8, color=GREY)
    _, _, ty0, ty1, tz0, tz1 = FUEL_TANK_BOX_M
    for s in (1, -1):
        ax.add_patch(
            FancyBboxPatch(
                (ty0 if s > 0 else -ty1, tz0),
                ty1 - ty0,
                tz1 - tz0,
                f"round,pad=0,rounding_size={FUEL_CELL_CORNER_RADIUS_M}",
                fc=_TANK,
                ec=ORANGE,
                hatch="///",
            )
        )
        corner = (0.5 * (s * MAIN_GEAR_TRACK_M - WHEEL_WIDTH_M), 0.0)
        ax.add_patch(Rectangle(corner, WHEEL_WIDTH_M, 2 * WHEEL_RADIUS_M, fc="#3A4A5A", ec=NAVY))
        ax.add_patch(
            Circle((s * ENGINE_Y_M, ENGINE_Z_M), ENGINE_DIAMETER_M / 2, fc="#9DB4C8", ec=NAVY)
        )
    ax.annotate(
        "",
        (-MAIN_GEAR_TRACK_M / 2, -0.15),
        (MAIN_GEAR_TRACK_M / 2, -0.15),
        arrowprops=arrow,
    )
    ax.text(
        0, -0.25, f"track {MAIN_GEAR_TRACK_M:.2f} m", ha="center", va="top", fontsize=8, color=GREY
    )
    ax.text(
        0,
        floor + CABIN_HEIGHT_M - 0.12,
        f"cabin {w:.2f} × {CABIN_HEIGHT_M:.2f} m",
        ha="center",
        va="top",
        fontsize=8,
        color=TEAL,
    )
    gap_cm = 100 * (SEAT_COLUMN_Y_M[1] - SEAT_COLUMN_Y_M[0] - SEAT_WIDTH_M)
    ax.text(
        0,
        0.5 * (float(body_lines(_FULL_SECTION_X_M)[1][0]) + floor),
        f"seats {SEAT_WIDTH_M:.2f} m wide,\n{gap_cm:.0f} cm gap in each pair",
        ha="center",
        va="center",
        fontsize=8,
        color=TEAL,
    )
    ax.set_xlim(-2.3, 2.3)
    ax.set_ylim(-0.6, 4.1)
    ax.set_aspect("equal")
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(colors=GREY, labelsize=8)
    ax.set_xlabel("y (m)", fontsize=9)
    ax.set_ylabel("z (m)", fontsize=9)
    return save(fig, path)
