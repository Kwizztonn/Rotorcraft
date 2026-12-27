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
    CREW_STATION_X_M,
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
from rotorcraft.core.layout import stabiliser_planform_m, tail_down_angle_deg
from rotorcraft.core.packaging import (
    main_wheel_stowed_box_m,
    nose_wheel_stowed_box_m,
    tail_shaft_path_m,
)

__all__ = ["fig_cabin_section", "fig_layout", "gear_side", "outline_side", "rotors_side"]

_WARM, _TANK = "#F3D9BF", "#F6E7C9"
_X = np.array([s[0] for s in FUSELAGE_STATIONS_M])
_HW = np.array([s[1] for s in FUSELAGE_STATIONS_M])
_ZB = np.array([s[2] for s in FUSELAGE_STATIONS_M])
_ZT = np.array([s[3] for s in FUSELAGE_STATIONS_M])


def outline_side(ax: Axes) -> None:
    """Side view of the body, sponson, cowling, fins, stabiliser edge and bumper."""
    xs = np.linspace(_X[0], _X[-1], 200)
    top, bottom = np.interp(xs, _X, _ZT), np.interp(xs, _X, _ZB)
    ax.fill(np.r_[xs, xs[::-1]], np.r_[top, bottom[::-1]], color="#EEF2F6", ec=NAVY, lw=1.3)
    x0, x1, _, _, z0, z1 = SPONSON_BOX_M
    ax.add_patch(
        FancyBboxPatch(
            (x0, z0),
            x1 - x0,
            z1 - z0,
            "round,pad=0,rounding_size=0.3",
            fc="#E3E9EF",
            ec=NAVY,
            lw=1.0,
        )
    )
    cx0, cx1, _, cz0, cz1 = COWLING_BOX_M
    ax.add_patch(
        FancyBboxPatch(
            (cx0, cz0),
            cx1 - cx0,
            cz1 - cz0,
            "round,pad=0,rounding_size=0.25",
            fc="#E3E9EF",
            ec=NAVY,
            lw=1.0,
        )
    )
    for outline in (FIN_OUTLINE_M, VENTRAL_FIN_OUTLINE_M):
        ax.add_patch(Polygon(outline, closed=True, fc="#E3E9EF", ec=NAVY, lw=1.0))
    chord = stabiliser_planform_m()[0]
    ax.add_patch(
        Rectangle((HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M), chord, 0.10, fc=NAVY, ec=NAVY)
    )  # stabiliser (edge)
    hx, hz = TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M
    ax.add_patch(Rectangle((hx - 0.20, hz), 0.30, 0.06, fc=NAVY, ec=NAVY))  # bumper shoe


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
    for xr in SEAT_ROW_X_M:  # seat pan and back
        ax.add_patch(Rectangle((xr - 0.23, floor + 0.40), SEAT_DEPTH_M, 0.08, fc=TEAL, ec="none"))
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
    # cockpit: panel, pilot seat, windshield
    ax.add_patch(Rectangle((INSTRUMENT_PANEL_X_M - 0.10, 1.35), 0.12, 0.62, fc=NAVY, ec="none"))
    ax.add_patch(Rectangle((CREW_STATION_X_M - 0.25, 1.40), 0.46, 0.08, fc=TEAL, ec="none"))
    ax.add_patch(Rectangle((CREW_STATION_X_M + 0.15, 1.40), 0.08, 0.65, fc=TEAL, ec="none"))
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


def _labels_side(ax: Axes, d_value: float, radius: float) -> None:
    arrow = {"arrowstyle": "-", "color": GREY, "lw": 0.7}
    for text, xy, at in (
        ("cockpit: 2 pilots, instrument panel", (1.9, 2.1), (0.2, 4.55)),
        ("cabin: 4 rows x 4 seats, 0.89 m pitch", (5.0, 2.9), (3.6, 4.85)),
        ("2 x CT7-8A6 beside the MGB, under the cowling", (7.6, 3.5), (9.8, 4.35)),
        ("baggage bay 1.47 m³, side door", (8.9, 1.5), (9.7, 2.2)),
        ("2 crash-resistant fuel cells in the sponsons", (6.2, 1.10), (2.6, -0.25)),
        ("all gear legs retract aft (dotted)", (9.0, 1.05), (10.4, 0.35)),
        ("tail drive shaft inside the boom", (12.6, 2.80), (11.2, 3.75)),
        (
            f"tail bumper: first contact at {tail_down_angle_deg():.1f}° nose-up",
            (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M),
            (12.6, 0.85),
        ),
    ):
        ax.annotate(text, xy, at, fontsize=8, color=NAVY, arrowprops=arrow, va="center")
    ax.text(
        sum(CABIN_DOOR_M[:2]) / 2,
        CABIN_FLOOR_Z_M + CABIN_DOOR_M[2] / 2,
        "door",
        ha="center",
        fontsize=7,
        color=ORANGE,
    )
    y = -0.85
    x_front = MR_HUB_STATION_M - radius
    ax.annotate(
        "", (x_front, y), (x_front + d_value, y), arrowprops={"arrowstyle": "<->", "color": GREY}
    )
    ax.text(
        x_front + d_value / 2,
        y - 0.08,
        f"D = {d_value:.2f} m (rotors turning)",
        ha="center",
        va="top",
        fontsize=8,
        color=GREY,
    )


def _plan(ax: Axes, tail_radius: float) -> None:
    xs = np.linspace(_X[0], _X[-1], 200)
    hw = np.interp(xs, _X, _HW)
    ax.fill(np.r_[xs, xs[::-1]], np.r_[hw, -hw[::-1]], color="#EEF2F6", ec=NAVY, lw=1.3)
    x0, x1, y_in, y_out, _, _ = SPONSON_BOX_M
    for s in (1, -1):
        ax.add_patch(
            Rectangle(
                (x0, s * y_in if s > 0 else -y_out),
                x1 - x0,
                y_out - y_in,
                fc="#E3E9EF",
                ec=NAVY,
                lw=0.9,
            )
        )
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
            ax.plot([xr - 0.2, xr + 0.2], [s * 1.36, s * 1.36], color=ORANGE, lw=2)
    for s in (1, -1):
        ax.plot(CABIN_DOOR_M[:2], [s * 1.36, s * 1.36], color=ORANGE, lw=4)
    for yc in (-PILOT_SEAT_Y_M, PILOT_SEAT_Y_M):
        ax.add_patch(
            Rectangle((CREW_STATION_X_M - 0.25, yc - 0.24), 0.50, 0.48, fc=TEAL, ec="white")
        )
    ax.add_patch(Rectangle((INSTRUMENT_PANEL_X_M - 0.10, -1.0), 0.12, 2.0, fc=NAVY, ec="none"))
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
    ax.text(
        sum(CABIN_DOOR_M[:2]) / 2,
        -2.2,
        "sliding doors both sides (thick line)",
        fontsize=8,
        color=ORANGE,
        ha="center",
        va="top",
    )


def fig_layout(data: dict[str, Any], path: Path) -> Path:
    """Inboard profile (top) and plan view (bottom), to scale."""
    radius, tail_radius = MR_RADIUS_M, TAIL_DIAMETER_M / 2.0
    fig, (side, plan) = plt.subplots(
        2, 1, figsize=(12.0, 6.4), gridspec_kw={"height_ratios": [6.65, 5.2]}
    )
    outline_side(side)
    _interior_side(side)
    gear_side(side)
    rotors_side(side, radius, tail_radius)
    _labels_side(side, data["turning_d_value_m"], radius)
    _plan(plan, tail_radius)
    for ax, (lo, hi) in ((side, (-1.5, 5.15)), (plan, (-2.6, 2.6))):
        ax.set_xlim(
            MR_HUB_STATION_M - radius - 0.3, MR_HUB_STATION_M + TAIL_ARM_M + tail_radius + 0.3
        )
        ax.set_ylim(lo, hi)
        ax.set_aspect("equal")
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(colors=GREY, labelsize=8)
    side.set_ylabel("z (m)", fontsize=9)
    plan.set_ylabel("y (m)", fontsize=9)
    plan.set_xlabel(
        "x from the nose (m) · plan: dashed = fuel cells in the sponsons, "
        "dotted = engines above the cabin",
        fontsize=9,
    )
    fig.tight_layout(h_pad=0.4)
    return save(fig, path)


def fig_cabin_section(data: dict[str, Any], path: Path) -> Path:
    """Cabin cross-section at a seat row (front view): seats, aisle, tanks, sponsons, gear track."""
    fig, ax = plt.subplots(figsize=(5.0, 4.4))
    st = FUSELAGE_STATIONS_M[4]
    hw, zb, zt = st[1], st[2], st[3]
    corner = SECTION_CORNER_RATIO * min(hw, (zt - zb) / 2)
    ax.add_patch(
        FancyBboxPatch(
            (-hw, zb),
            2 * hw,
            zt - zb,
            f"round,pad=0,rounding_size={corner}",
            fc="#EEF2F6",
            ec=NAVY,
            lw=1.3,
        )
    )
    w, floor = CABIN_WIDTH_M, CABIN_FLOOR_Z_M
    ax.add_patch(Rectangle((-w / 2, floor), w, CABIN_HEIGHT_M, fc="white", ec=TEAL))
    for yc in SEAT_COLUMN_Y_M:
        ax.add_patch(
            Rectangle(
                (yc - SEAT_WIDTH_M / 2, floor + 0.40), SEAT_WIDTH_M, 0.62, fc="#D6E8EA", ec=TEAL
            )
        )
        ax.add_patch(Rectangle((yc - 0.09, floor + 1.02), 0.18, 0.24, fc="white", ec=TEAL, lw=0.8))
    arrow = {"arrowstyle": "<->", "color": GREY}
    half = min(abs(y) for y in SEAT_COLUMN_Y_M) - SEAT_WIDTH_M / 2  # aisle half-width
    ax.annotate("", (-half, floor + 0.25), (half, floor + 0.25), arrowprops=arrow)
    label = f"aisle\n{2 * half:.2f} m"
    ax.text(0, floor + 0.32, label, ha="center", va="bottom", fontsize=8, color=GREY)
    _, _, ty0, ty1, tz0, tz1 = FUEL_TANK_BOX_M
    for s in (1, -1):
        _, _, y_in, y_out, z0, z1 = SPONSON_BOX_M
        ax.add_patch(
            Rectangle((y_in if s > 0 else -y_out, z0), y_out - y_in, z1 - z0, fc="#E3E9EF", ec=NAVY)
        )
        ax.add_patch(
            Rectangle(
                (ty0 if s > 0 else -ty1, tz0),
                ty1 - ty0,
                tz1 - tz0,
                fc=_TANK,
                ec=ORANGE,
                hatch="///",
            )
        )
        ax.add_patch(
            Circle(
                (s * MAIN_GEAR_TRACK_M / 2, WHEEL_RADIUS_M), WHEEL_RADIUS_M, fc="#3A4A5A", ec=NAVY
            )
        )
        ax.add_patch(
            Circle((s * ENGINE_Y_M, ENGINE_Z_M), ENGINE_DIAMETER_M / 2, fc="#9DB4C8", ec=NAVY)
        )
    ax.add_patch(
        FancyBboxPatch(
            (-0.95, 3.20), 1.9, 0.65, "round,pad=0,rounding_size=0.25", fill=False, ec=NAVY
        )
    )
    ax.annotate(
        "",
        (-MAIN_GEAR_TRACK_M / 2, -0.15),
        (MAIN_GEAR_TRACK_M / 2, -0.15),
        arrowprops={"arrowstyle": "<->", "color": GREY},
    )
    ax.text(
        0, -0.25, f"track {MAIN_GEAR_TRACK_M:.2f} m", ha="center", va="top", fontsize=8, color=GREY
    )
    ax.text(
        0,
        floor + CABIN_HEIGHT_M - 0.12,
        f"cabin {w:.2f} x {CABIN_HEIGHT_M:.2f} m",
        ha="center",
        va="top",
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
    return save(fig, path)
