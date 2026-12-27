"""Mass allocation, structural concept and mass-by-zone figures (SI units: kg, m).

Group masses and CG points come from ``review.json`` (AFDD weight model, M1
take-off); zones from ``app.cad_mass``. The structure figure is a concept: frames
sit where a concentrated load enters the shell (``STRUCTURE_FRAMES_M``);
F4A is the door-edge frame of ADR 0025.
"""

import math
import textwrap
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, Rectangle

from rotorcraft.app.cad_mass import UPPER_DECK, zone_masses
from rotorcraft.app.figures_layout import gear_side, outline_side
from rotorcraft.app.plotstyle import GREY, NAVY, save
from rotorcraft.common.constants import (
    CABIN_FLOOR_Z_M,
    CABIN_X_M,
    COWLING_BOX_M,
    CREW_COUNT,
    CREW_MEMBER_MASS_KG,
    DOOR_EDGE_FRAME_X_M,
    ENGINE_DIAMETER_M,
    ENGINE_X_M,
    ENGINE_Z_M,
    FIN_OUTLINE_M,
    FUEL_TANK_BOX_M,
    MASS_ZONES_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    MR_RADIUS_M,
    PAX_MASS_KG,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    STRUCTURE_FRAMES_M,
    TAIL_ARM_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
)
from rotorcraft.core.skin import SMOOTH_STATIONS_M

__all__ = ["CATEGORIES", "fig_mass_allocation", "fig_mass_zones", "fig_structure", "mgw_categories"]

_ST = np.asarray(SMOOTH_STATIONS_M)
_TEXT_PT = 9.5  # 8 pt on paper when a 7.4 in wide figure is printed 160 mm wide
# (label, colour, weight-model group names); useful-load entries carry no group
CATEGORIES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("Airframe structure", "#23395B", ("Fuselage, sponsons, tail boom and empennage",)),
    ("Main rotor", "#1F8A8A", ("Main rotor blades and hub",)),
    ("Drive system", "#5B7DB1", ("MGB, IGB, TGB, rotor shaft, drive shafts and brake",)),
    ("Engines", "#E07A1F", ("Two engines and installation",)),
    ("Tail rotor", "#B8452E", ("Tail rotor and tail hub",)),
    ("Landing gear", "#5A6570", ("Wheeled landing gear",)),
    ("Fuel system", "#C9A227", ("Fuel system and tank hardware",)),
    ("Controls and hydraulics", "#8E5BA8", ("Flight controls and hydraulics",)),
    ("Avionics and electrical", "#3FA34D", ("Avionics, electrical, APU and wiring",)),
    ("Cabin furnishing", "#C97B84", ("Cabin, seats, doors and furnishing",)),
    (
        "OGP kit and allowance",
        "#9AA5B1",
        ("OGP kits and emergency equipment", "Maturity allowance"),
    ),
    ("Crew", "#7FB7BE", ()),
    ("Passengers and bags", "#A7C7E7", ()),
    ("Fuel", "#F4A259", ()),
)


def mgw_categories(data: dict[str, Any]) -> list[tuple[str, str, float]]:
    """(label, colour, kg) of each category at the M1 take-off mass."""
    groups = {g["name"]: g["mass_kg"] for g in data["mass"]["groups"]}
    useful = {
        "Crew": CREW_COUNT * CREW_MEMBER_MASS_KG,
        "Passengers and bags": data["m1"]["pax"] * PAX_MASS_KG,
        "Fuel": data["m1"]["fuel_kg"],
    }
    out = [
        (label, colour, sum(groups.pop(n) for n in names) if names else useful[label])
        for label, colour, names in CATEGORIES
    ]
    if groups:
        raise KeyError(f"weight groups without a category: {sorted(groups)}")
    return out


def _colour(label: str) -> str:
    return next(c for name, c, _ in CATEGORIES if name == label)


def _donut(ax: Axes, cats: list[tuple[str, str, float]]) -> None:
    total = sum(kg for *_, kg in cats)
    wedges, _ = ax.pie(
        [kg for *_, kg in cats],
        colors=[c for _, c, _ in cats],
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.36, "edgecolor": "white", "linewidth": 1.2},
    )
    ax.legend(
        wedges,
        [f"{label}: {kg:,.0f} kg ({100 * kg / total:.1f} %)" for label, _, kg in cats],
        loc="center left",
        bbox_to_anchor=(1.05, 0.5),
        fontsize=10,
        frameon=False,
    )
    ax.text(0, 0.08, f"{total:,.0f} kg", ha="center", fontsize=15, color=NAVY, weight="bold")
    ax.text(0, -0.16, "M1 take-off", ha="center", fontsize=10, color=GREY)
    ax.set_aspect("equal")


def _coloured_side(ax: Axes, data: dict[str, Any]) -> None:
    """Side view with each subsystem in its category colour and group CG markers."""
    outline_side(ax)
    gear_side(ax)
    tilt = math.radians(MR_MAST_TILT_DEG)
    dx, dz = MR_RADIUS_M * math.cos(tilt), MR_RADIUS_M * math.sin(tilt)
    hub = (MR_HUB_STATION_M, MR_HUB_HEIGHT_M)
    ax.plot(
        [hub[0] - dx, hub[0] + dx], [hub[1] - dz, hub[1] + dz], color=_colour("Main rotor"), lw=3
    )
    ax.add_patch(Circle(hub, 0.18, fc=_colour("Main rotor")))
    mx0, mx1, mz0, mz1 = MGB_BOX_M
    drive = _colour("Drive system")
    ax.add_patch(Rectangle((mx0, mz0), mx1 - mx0, mz1 - mz0, fc=drive))
    ax.plot(
        [mx1, COWLING_BOX_M[1] - 0.1, FIN_OUTLINE_M[0][0], MR_HUB_STATION_M + TAIL_ARM_M],
        [3.28, 2.95, 2.82, TAIL_HUB_HEIGHT_M],
        color=drive,
        lw=2.5,
    )
    e0, e1 = ENGINE_X_M
    ax.add_patch(
        Rectangle(
            (e0, ENGINE_Z_M - ENGINE_DIAMETER_M / 2),
            e1 - e0,
            ENGINE_DIAMETER_M,
            fc=_colour("Engines"),
        )
    )
    tail = (MR_HUB_STATION_M + TAIL_ARM_M, TAIL_HUB_HEIGHT_M)
    ax.add_patch(Circle(tail, 0.5 * TAIL_DIAMETER_M, fill=False, ec=_colour("Tail rotor"), lw=2.2))
    tx0, tx1, _, _, tz0, tz1 = FUEL_TANK_BOX_M
    ax.add_patch(Rectangle((tx0, tz0), tx1 - tx0, tz1 - tz0, fc=_colour("Fuel")))
    for xr in SEAT_ROW_X_M:
        ax.add_patch(
            Rectangle(
                (xr - 0.23, CABIN_FLOOR_Z_M + 0.40),
                SEAT_DEPTH_M,
                0.1,
                fc=_colour("Cabin furnishing"),
            )
        )
        ax.add_patch(
            Rectangle((xr + 0.16, CABIN_FLOOR_Z_M + 0.40), 0.1, 0.7, fc=_colour("Cabin furnishing"))
        )
    for g in sorted(data["mass"]["groups"], key=lambda g: g["mass_kg"]):  # heaviest dot on top
        label = next(n for n, _, names in CATEGORIES if g["name"] in names)
        ax.plot(g["x_m"], g["z_m"], "o", ms=7, mfc=_colour(label), mec="white", mew=1.0)
    ax.set_xlim(-1.6, 19.0)
    ax.set_ylim(-0.2, 5.4)
    ax.set_aspect("equal")
    ax.axis("off")


def fig_mass_allocation(data: dict[str, Any], path: Path) -> Path:
    """Donut of the M1 take-off mass by subsystem and the side view coloured to match."""
    fig = plt.figure(figsize=(7.4, 5.4))
    pie, side = fig.add_axes((0.02, 0.44, 0.40, 0.55)), fig.add_axes((0.0, 0.0, 1.0, 0.38))
    _donut(pie, mgw_categories(data))
    _coloured_side(side, data)
    side.set_title(
        "Same colours on the side view; dots: centres of gravity of the weight groups",
        color=GREY,
        fontsize=10,
    )
    return save(fig, path)


# Frames whose label goes under the belly, because the next frame is too close
_LABEL_BELOW = (5, 9)


def fig_structure(data: dict[str, Any], path: Path) -> Path:
    """Concept primary structure: load frames, floor, keel, engine deck, boom longerons, spars."""
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    outline_side(ax)
    xs = np.linspace(_ST[0, 0], _ST[-1, 0], 300)
    zb, zt = np.interp(xs, _ST[:, 0], _ST[:, 2]), np.interp(xs, _ST[:, 0], _ST[:, 3])
    frame = "#B8452E"
    label: dict[str, Any] = {
        "ha": "center",
        "fontsize": _TEXT_PT,
        "color": frame,
        "weight": "bold",
    }
    for i, (x, _) in enumerate(STRUCTURE_FRAMES_M, start=1):
        lo, hi = (
            float(np.interp(x, _ST[:, 0], _ST[:, 2])),
            float(np.interp(x, _ST[:, 0], _ST[:, 3])),
        )
        if x > _ST[-1, 0] - 0.5:  # aft frames sit in the fin root
            lo, hi = 2.55, 3.3
        ax.plot([x, x], [lo, hi], color=frame, lw=2.0)
        z = lo - 0.55 if i in _LABEL_BELOW else hi + 0.12
        ax.text(x, z, f"F{i}", bbox={"fc": "white", "ec": "none", "pad": 0.6}, **label)
    x, bottom = DOOR_EDGE_FRAME_X_M, float(np.interp(DOOR_EDGE_FRAME_X_M, xs, zb))
    ax.plot([x, x], [bottom, np.interp(x, xs, zt)], color=frame, lw=1.8, ls="--")
    ax.text(x, bottom - 0.55, "F4A", **label)
    keel = (xs >= 1.0) & (xs <= 9.3)
    ax.plot(xs[keel], zb[keel] + 0.1, color=NAVY, lw=2.0, label="keel beams (under the floor)")
    ax.plot(
        [0.9, CABIN_X_M[1]],
        [CABIN_FLOOR_Z_M] * 2,
        color="#1F8A8A",
        lw=2.2,
        label="floor beams and floor panels",
    )
    ax.plot(
        [COWLING_BOX_M[0], COWLING_BOX_M[1]],
        [COWLING_BOX_M[3]] * 2,
        color="#E07A1F",
        lw=2.6,
        label="engine / MGB deck (roof beams)",
    )
    boom = xs >= 9.7
    for z, lab in ((zt[boom] - 0.05, "tail-boom longerons"), (zb[boom] + 0.05, None)):
        ax.plot(xs[boom], z, color="#5B7DB1", lw=1.8, label=lab)
    (fx0, fz0), (fx1, fz1) = FIN_OUTLINE_M[0], FIN_OUTLINE_M[1]
    ax.plot([fx0 + 0.25, fx1 + 0.25], [fz0, fz1], color="#8E5BA8", lw=2, label="fin spars")
    ax.plot(
        [FIN_OUTLINE_M[2][0] - 0.12] * 2,
        [FIN_OUTLINE_M[3][1], FIN_OUTLINE_M[2][1]],
        color="#8E5BA8",
        lw=2,
    )
    ax.plot([], [], color=frame, lw=2.0, label="frames F1 to F10")
    ax.plot([], [], color=frame, lw=1.8, ls="--", label="door-edge frame F4A")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.98), ncol=2, fontsize=_TEXT_PT)
    ax.set_xlim(-0.2, 17.8)
    ax.set_ylim(-0.1, 4.8)
    ax.set_aspect("equal")
    ax.axis("off")
    return save(fig, path)


def fig_mass_zones(data: dict[str, Any], path: Path) -> Path:
    """Body cut into zones like a puzzle, each with its empty and useful mass at M1 take-off."""
    zones, cg_zone, cg_model = zone_masses(data)
    fig, ax = plt.subplots(figsize=(7.4, 3.3), layout="constrained")
    palette = ("#7FB7BE", "#A7C7E7", "#F4D35E", "#9AA5B1", "#C97B84")
    for (name, x0, x1), colour, z in zip(MASS_ZONES_M, palette, zones, strict=False):
        xs = np.linspace(x0, min(x1, _ST[-1, 0]), 80)
        lo, hi = np.interp(xs, _ST[:, 0], _ST[:, 2]), np.interp(xs, _ST[:, 0], _ST[:, 3])
        ax.fill(np.r_[xs, xs[::-1]], np.r_[lo, hi[::-1]], color=colour, ec="white", lw=2)
        xm = 0.5 * (x0 + min(x1, _ST[-1, 0]))
        zm = 0.5 * (
            float(np.interp(xm, _ST[:, 0], _ST[:, 2])) + float(np.interp(xm, _ST[:, 0], _ST[:, 3]))
        )
        ax.text(
            xm,
            zm - (1.75 if x0 >= FIN_OUTLINE_M[0][0] else 0.05),
            f"{textwrap.fill(name, 14)}\nempty {z.empty_kg:,.0f} kg"
            + (f"\nload {z.useful_kg:,.0f} kg" if z.useful_kg else ""),
            ha="center",
            va="center",
            fontsize=_TEXT_PT,
            color=NAVY,
        )
    for outline in (FIN_OUTLINE_M,):
        ax.fill(*zip(*outline, strict=True), color=palette[-1], ec="white", lw=2)
    deck = next(z for z in zones if z.name == UPPER_DECK)
    cx0, cx1, _, cz0, _ = COWLING_BOX_M
    ax.add_patch(
        Rectangle(
            (cx0, cz0), cx1 - cx0, MR_HUB_HEIGHT_M + 0.2 - cz0, fc="#F4A259", ec="white", lw=2
        )
    )
    ax.text(
        0.5 * (cx0 + cx1),
        0.5 * (cz0 + MR_HUB_HEIGHT_M + 0.2),
        f"{textwrap.fill(deck.name, 18)}\n{deck.empty_kg:,.0f} kg",
        ha="center",
        va="center",
        fontsize=_TEXT_PT,
        color=NAVY,
    )
    total = sum(z.empty_kg + z.useful_kg for z in zones)
    for x, colour, lab, side in (
        (cg_model, NAVY, "CG of the weight model", "right" if cg_model < cg_zone else "left"),
        (cg_zone, "#B8452E", "CG of the zones", "left" if cg_model < cg_zone else "right"),
    ):
        ax.plot([x, x], [0.15, 0.55], color=colour, lw=2)
        ax.plot(x, 0.1, "^", color=colour, ms=6)
        ax.text(
            x + (0.35 if side == "left" else -0.35),
            -0.8,
            f"{lab}\nx = {x:.3f} m",
            ha=side,
            fontsize=_TEXT_PT,
            color=colour,
        )
    ax.set_title(f"Mass by zone at M1 take-off, {total:,.0f} kg", fontsize=10, color=NAVY)
    ax.set_xlim(-0.2, 17.8)
    ax.set_ylim(-1.25, 5.75)
    ax.set_aspect("equal")
    ax.axis("off")
    return save(fig, path)
