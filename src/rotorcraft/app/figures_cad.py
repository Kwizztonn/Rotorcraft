"""Three views and body plan of the CAD hand-over document (geometry in m, labels in mm).

Ordinate dimensions from the datum: x aft from the nose, y to starboard, z up from the static
ground line. Values are the ``common.constants`` layout used by the weight model and the renders.
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.patches import Circle, Polygon, Rectangle

from rotorcraft.app.figures_cad_sheet import (
    BODY,
    LABEL_PT,
    PART,
    dim,
    half_section,
    mm,
    mm_axes,
    note,
    scale_bar,
    sheet,
    skin_stations,
    unit_note,
    view,
    x_ordinates,
    z_ordinates,
)
from rotorcraft.app.figures_layout import gear_side, rotors_side
from rotorcraft.app.plotstyle import GREY, NAVY, ORANGE, TEAL, save
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    COWLING_BOX_M,
    COWLING_SKIN_X_M,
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
    INSTRUMENT_PANEL_Z_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    SPONSON_BOX_M,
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
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.skin import (
    body_lines,
    cowling_lines,
    cowling_skin,
    sponson_lines,
    sponson_skin,
)

__all__ = [
    "BODY_SCALE",
    "PLAN_SCALE",
    "SECTION_SCALE",
    "SIDE_SCALE",
    "fig_cad_body_plan",
    "fig_cad_plan",
    "fig_cad_side",
]

SIDE_SCALE, PLAN_SCALE, SECTION_SCALE = 100, 100, 50  # drawing scales 1:n on paper
BODY_SCALE = 30
_ST = np.asarray(FUSELAGE_STATIONS_M)
_TR_X, _TR_R = MR_HUB_STATION_M + TAIL_ARM_M, 0.5 * TAIL_DIAMETER_M
_BELLY, _ROOF, _HALF = float(_ST[:, 2].min()), float(_ST[:, 3].max()), float(_ST[:, 1].max())
_BODY_X, _SPONSON_X, _COWLING_X = (
    skin_stations(knots, 20, 0.05)
    for knots in (_ST[:, 0].tolist(), SPONSON_SKIN_X_M, COWLING_SKIN_X_M)
)
_SPONSON_MID_Z = 0.5 * sum(SPONSON_BOX_M[4:])
_NOSE_X = MAIN_GEAR_X_M - WHEELBASE_M
_WHEEL_W = 0.20  # tyre width, drawing only (same as the render model)
_TYRE = "#3A4A5A"


def _fill(ax: Axes, x: np.ndarray, low: np.ndarray, high: np.ndarray, color: str) -> None:
    """Fill the outline between two skin lines."""
    ax.fill(np.r_[x, x[::-1]], np.r_[low, high[::-1]], fc=color, ec=NAVY)


def _outline_side(ax: Axes) -> None:
    """Body, sponson, cowling, fins, stabiliser edge, bumper heel and the inside envelopes."""
    _fill(ax, _BODY_X, *body_lines(_BODY_X)[1:], BODY)
    _fill(ax, _SPONSON_X, *sponson_lines(_SPONSON_X)[1:], PART)
    _fill(ax, _COWLING_X, *cowling_lines(_COWLING_X)[1:], PART)
    for outline in (FIN_OUTLINE_M, VENTRAL_FIN_OUTLINE_M):
        ax.add_patch(Polygon(outline, fc=PART, ec=NAVY))
    chord = stabiliser_planform_m()[0]
    ax.plot([HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_LE_X_M + chord], [HORIZONTAL_TAIL_Z_M] * 2,
            color=NAVY, lw=3.0, solid_capstyle="butt")  # fmt: skip
    ax.plot(TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M, "v", color=NAVY, ms=5)
    ax.plot([INSTRUMENT_PANEL_X_M] * 2, INSTRUMENT_PANEL_Z_M, color=NAVY, lw=2.0)
    tx0, tx1, _, _, tz0, tz1 = FUEL_TANK_BOX_M
    bx0, bx1, _, bz0, bz1 = BAGGAGE_BAY_M
    mx0, mx1, mz0, mz1 = MGB_BOX_M
    er = 0.5 * ENGINE_DIAMETER_M
    ceiling = CABIN_FLOOR_Z_M + CABIN_HEIGHT_M
    for x0, x1, z0, z1, color, ls in (
        (*CABIN_X_M, CABIN_FLOOR_Z_M, ceiling, TEAL, "-"),
        (*CABIN_DOOR_M[:2], CABIN_FLOOR_Z_M, CABIN_FLOOR_Z_M + CABIN_DOOR_M[2], ORANGE, "-"),
        (tx0, tx1, tz0, tz1, ORANGE, "--"),
        (bx0, bx1, bz0, bz1, ORANGE, "--"),
        (mx0, mx1, mz0, mz1, NAVY, "-"),
        (*ENGINE_X_M, ENGINE_Z_M - er, ENGINE_Z_M + er, TEAL, "-"),
    ):
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, ec=color, ls=ls, lw=1.0))
    for x, z, name, color in (
        (4.9, 2.25, "cabin", TEAL),
        (0.5 * sum(CABIN_DOOR_M[:2]), 2.25, "door", ORANGE),
        (0.5 * (bx0 + bx1), bz1 - 0.2, "bags", ORANGE),
        (0.5 * (tx0 + CABIN_DOOR_M[0]), 0.5 * (tz0 + tz1), "fuel cell", ORANGE),
        (0.5 * (mx1 + ENGINE_X_M[1]), ENGINE_Z_M, "eng.", TEAL),
    ):
        ax.text(x, z, name, ha="center", va="center", fontsize=LABEL_PT, color=color)


def _datum(ax: Axes) -> None:
    """Datum symbol: origin on the ground line below the nose tip, x aft and z up."""
    for end, name, offset, ha in (((0.8, 0.0), "x", 3, "left"), ((0.0, 0.8), "z", -4, "right")):
        arrow = {"arrowstyle": "-|>", "color": ORANGE, "lw": 1.6, "shrinkA": 0, "shrinkB": 0}
        ax.annotate("", end, (0.0, 0.0), arrowprops=arrow)
        ax.annotate(name, end, (offset, 0), textcoords="offset points", ha=ha, va="center",
                    color=ORANGE)  # fmt: skip


def fig_cad_side(data: dict[str, Any], path: Path) -> Path:
    """Side view 1:100 with x ordinates below and above and z ordinates on both sides."""
    size = data["dimensions"]
    fig = sheet(257.0, 134.0)
    ax = view(fig, (0.0, 38.0), SIDE_SCALE, (-4.1, 21.6), (-1.9, 6.0))
    _outline_side(ax)
    gear_side(ax)
    rotors_side(ax, MR_RADIUS_M, _TR_R)
    ax.plot([-1.5, 18.9], [0.0, 0.0], color=GREY, lw=0.8)
    _datum(ax)
    tip = MR_HUB_STATION_M - MR_RADIUS_M
    dim(ax, (_NOSE_X, -0.45), (MAIN_GEAR_X_M, -0.45), f"wheelbase {mm(WHEELBASE_M)}")
    dim(ax, (0.0, -0.95), (_ST[-1, 0], -0.95), f"fuselage {mm(size['fuselage_length_m'])}",
        at=0.72)  # fmt: skip
    turning = size["length_rotors_turning_m"]
    dim(ax, (tip, -1.45), (tip + turning, -1.45), f"rotors turning, along x {mm(turning)}",
        at=0.68)  # fmt: skip
    x_ordinates(
        ax,
        [
            (0.0, 0.0, "nose tip (datum)"),
            (INSTRUMENT_PANEL_X_M, INSTRUMENT_PANEL_Z_M[0], "instrument panel"),
            (_NOSE_X, 0.0, "nose wheel"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M, "cabin front wall"),
            (SPONSON_SKIN_X_M[0], _SPONSON_MID_Z, "sponson front"),
            (CABIN_DOOR_M[0], CABIN_FLOOR_Z_M, "door front edge"),
            (CABIN_DOOR_M[1], CABIN_FLOOR_Z_M, "door aft edge"),
            (CABIN_X_M[1], CABIN_FLOOR_Z_M, "cabin aft wall"),
            (MAIN_GEAR_X_M, 0.0, "main wheel"),
            (SPONSON_SKIN_X_M[3], _SPONSON_MID_Z, "sponson aft"),
            (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M, "bumper, body end"),
        ],
        base=-1.9,
    )
    x_ordinates(
        ax,
        [
            (COWLING_SKIN_X_M[0], _ROOF, "cowling front"),
            (MGB_BOX_M[0], MGB_BOX_M[3], "gearbox front"),
            (ENGINE_X_M[0], ENGINE_Z_M, "engine front"),
            (MR_HUB_STATION_M, MR_HUB_HEIGHT_M, "rotor hub"),
            (MGB_BOX_M[1], MGB_BOX_M[3], "gearbox aft"),
            (ENGINE_X_M[1], ENGINE_Z_M, "engine aft"),
            (COWLING_SKIN_X_M[3], float(body_lines(COWLING_SKIN_X_M[3])[2][0]), "cowling aft"),
            (HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M, "stabiliser LE"),
            (*FIN_OUTLINE_M[0], "fin LE, root"),
            (*FIN_OUTLINE_M[1], "fin LE, tip"),
            (_TR_X, TAIL_HUB_HEIGHT_M, "tail hub"),
            (*FIN_OUTLINE_M[2], "fin TE"),
        ],
        base=5.6,
        up=True,
    )
    z_ordinates(
        ax,
        [
            (-1.5, 0.0, "ground line"),
            (2.6, _BELLY, "belly"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M, "cabin floor"),
            (CABIN_X_M[0], CABIN_FLOOR_Z_M + CABIN_HEIGHT_M, "ceiling"),
            (2.6, _ROOF, "roof"),
            (COWLING_SKIN_X_M[1], COWLING_BOX_M[4], "cowling top"),
            (MR_HUB_STATION_M, MR_HUB_HEIGHT_M, "rotor hub"),
        ],
        base=-1.6,
        left=True,
    )
    z_ordinates(
        ax,
        [
            (TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M, "bumper"),
            (HORIZONTAL_TAIL_LE_X_M, HORIZONTAL_TAIL_Z_M, "stabiliser"),
            (_TR_X, TAIL_HUB_HEIGHT_M, "tail hub"),
            (FIN_OUTLINE_M[2][0], FIN_OUTLINE_M[2][1], "fin tip"),
            (_TR_X, TAIL_HUB_HEIGHT_M + _TR_R, "tail-disc top"),
        ],
        base=max(18.95, _TR_X + _TR_R + 0.19),  # clear of the tail rotor disc
        left=False,
    )
    scale_bar(ax, 11.0, 0.35, 2.0)
    unit_note(fig)
    return save(fig, path)


def _plan(ax: Axes) -> None:
    """Plan view with y ordinates: body, sponsons, wheels, engines, cowling and tail."""
    half = body_lines(_BODY_X)[0]
    outer = sponson_lines(_SPONSON_X)[0]
    for s in (-1, 1):
        _fill(ax, _SPONSON_X, 0.0 * outer, s * outer, PART)
    _fill(ax, _BODY_X, -half, half, BODY)
    chord, span = stabiliser_planform_m()
    ax.add_patch(Rectangle((HORIZONTAL_TAIL_LE_X_M, -span / 2), chord, span, fc=PART, ec=NAVY))
    cowling = cowling_lines(_COWLING_X)[0]
    _fill(ax, _COWLING_X, -cowling, cowling, PART)
    e0, e1, r = *ENGINE_X_M, 0.5 * ENGINE_DIAMETER_M
    for s in (-1, 1):
        wheel = (MAIN_GEAR_X_M - WHEEL_RADIUS_M, s * MAIN_GEAR_TRACK_M / 2 - _WHEEL_W / 2)
        ax.add_patch(Rectangle(wheel, 2 * WHEEL_RADIUS_M, _WHEEL_W, fc=_TYRE))
        ax.add_patch(Rectangle((e0, s * ENGINE_Y_M - r), e1 - e0, 2 * r, fill=False, ec=TEAL))
    ax.plot([0.0, 18.9], [0.0, 0.0], color=GREY, lw=0.7, ls="-.")
    ax.plot([_TR_X - _TR_R, _TR_X + _TR_R], [-TAIL_LATERAL_OFFSET_M] * 2, color=ORANGE, lw=2.5)
    ax.plot(MR_HUB_STATION_M, 0.0, "+", color=NAVY, ms=10)
    z_ordinates(
        ax,
        [
            (_TR_X + _TR_R, -TAIL_LATERAL_OFFSET_M, "tail-rotor plane"),
            (18.9, 0.0, "centreline"),
            (e1, ENGINE_Y_M, "engine axis"),
            (COWLING_SKIN_X_M[2], COWLING_BOX_M[2], "cowling side"),
            (2.6, _HALF, "body side"),
            (HORIZONTAL_TAIL_LE_X_M + chord, span / 2, "stabiliser tip"),
            (MAIN_GEAR_X_M, MAIN_GEAR_TRACK_M / 2, "main wheel"),
            (SPONSON_SKIN_X_M[2], SPONSON_BOX_M[3], "sponson side"),
        ],
        base=19.4,
        left=False,
    )
    ax.text(0.2, 1.9, "starboard (+y)", color=GREY, fontsize=LABEL_PT, va="center")
    ax.text(0.2, -1.9, "port (−y)", color=GREY, fontsize=LABEL_PT, va="center")


def _body_section(ax: Axes) -> None:
    """Largest body section with sponsons, wheels, cowling, engines, gearbox and mast."""
    y, z = half_section(_HALF, _BELLY, _ROOF)
    cx, _, cz1 = COWLING_BOX_M[2:]
    ax.fill(*cowling_skin(COWLING_SKIN_X_M[1], 91)[0, :, 1:].T, fc=PART, ec=NAVY)
    y_out, z0, z1 = SPONSON_BOX_M[3:]
    sponson_y, sponson_z = sponson_skin(SPONSON_SKIN_X_M[1], 31)[0, :, 1:].T
    for s in (-1, 1):
        ax.fill(s * sponson_y, sponson_z, fc=PART, ec=NAVY)
    ax.fill(np.r_[y, -y[::-1]], np.r_[z, z[::-1]], fc=BODY, ec=NAVY)
    for s in (-1, 1):
        ax.add_patch(Rectangle((s * MAIN_GEAR_TRACK_M / 2 - _WHEEL_W / 2, 0.0), _WHEEL_W,
                               2 * WHEEL_RADIUS_M, fc=_TYRE))  # fmt: skip
        ax.add_patch(Circle((s * ENGINE_Y_M, ENGINE_Z_M), ENGINE_DIAMETER_M / 2, fill=False,
                            ec=TEAL, lw=1.2))  # fmt: skip
        ax.plot(s * ENGINE_Y_M, ENGINE_Z_M, "+", color=TEAL)
    cabin = (-0.5 * CABIN_WIDTH_M, CABIN_FLOOR_Z_M)
    ax.add_patch(Rectangle(cabin, CABIN_WIDTH_M, CABIN_HEIGHT_M, fill=False, ec=TEAL))
    ax.text(0.0, 2.2, "cabin", ha="center", color=TEAL, fontsize=LABEL_PT)
    ax.plot([0.0, 0.0], [cz1, MR_HUB_HEIGHT_M], color=NAVY, lw=4)
    ax.plot(0.0, MR_HUB_HEIGHT_M, "o", color=NAVY, ms=7)
    ax.plot([-2.4, 2.4], [0.0, 0.0], color=GREY, lw=0.8)
    z_ordinates(
        ax,
        [
            (-y_out, z0, "sponson bottom"),
            (-y_out, z1, "sponson top"),
            (-_HALF, _ROOF, "roof, cowling base"),
            (-ENGINE_Y_M, ENGINE_Z_M, "engine axis"),
            (0.0, cz1, "cowling top"),
            (0.0, MR_HUB_HEIGHT_M, "rotor hub"),
        ],
        base=-2.45,
        left=True,
    )
    dim(ax, (-y_out, -0.2), (y_out, -0.2), f"over sponsons {mm(2 * y_out)}")
    dim(ax, (-MAIN_GEAR_TRACK_M / 2, 0.42), (MAIN_GEAR_TRACK_M / 2, 0.42),
        f"track {mm(MAIN_GEAR_TRACK_M)}")  # fmt: skip
    dim(ax, (-_HALF, 1.0), (_HALF, 1.0), f"body {mm(2 * _HALF)}")
    dim(ax, (-cx, cz1 + 0.2), (cx, cz1 + 0.2), "")
    note(ax, cx + 0.12, cz1 + 0.2, f"cowling {mm(2 * cx)}", ha="left")


def _tail_view(ax: Axes) -> None:
    """Tail seen from aft: stabiliser span, tail-rotor plane to port, fin plane and bumper."""
    span = stabiliser_planform_m()[1]
    y, z = half_section(*(float(v[0]) for v in body_lines(FIN_OUTLINE_M[0][0])))
    ax.fill(np.r_[y, -y[::-1]], np.r_[z, z[::-1]], fc=BODY, ec=NAVY)
    ax.plot([-span / 2, span / 2], [HORIZONTAL_TAIL_Z_M] * 2, color=NAVY, lw=3.0)
    ax.plot([0.0, 0.0], [TAIL_BUMPER_Z_M, FIN_OUTLINE_M[1][1]], color=NAVY, lw=1.6)
    y_tr, z_tr = -TAIL_LATERAL_OFFSET_M, TAIL_HUB_HEIGHT_M
    ax.plot([y_tr] * 2, [z_tr - _TR_R, z_tr + _TR_R], color=ORANGE, lw=2.5)
    ax.plot(y_tr, TAIL_HUB_HEIGHT_M, "o", color=ORANGE, ms=6)
    ax.plot([-1.9, 1.9], [0.0, 0.0], color=GREY, lw=0.8)
    dim(ax, (-span / 2, 2.2), (span / 2, 2.2), f"span {mm(span)}", at=0.76)
    dim(ax, (y_tr, 3.95), (0.0, 3.95), mm(TAIL_LATERAL_OFFSET_M), (-24.0, 0.0))
    z_ordinates(
        ax,
        [
            (0.0, TAIL_BUMPER_Z_M, "bumper heel"),
            (y_tr, TAIL_HUB_HEIGHT_M - _TR_R, "tail-disc bottom"),
            (span / 2, HORIZONTAL_TAIL_Z_M, "stabiliser"),
            (y_tr, TAIL_HUB_HEIGHT_M, "tail hub"),
            (0.0, FIN_OUTLINE_M[1][1], "fin tip"),
            (y_tr, TAIL_HUB_HEIGHT_M + _TR_R, "tail-disc top"),
        ],
        base=1.95,
        left=False,
    )


def fig_cad_plan(data: dict[str, Any], path: Path) -> Path:
    """Plan view 1:100, section at the largest body station and tail from aft 1:50."""
    fig = sheet(257.0, 168.0)
    plan = view(fig, (0.0, 118.0), PLAN_SCALE, (-0.1, 19.4), (-2.25, 2.25), "Plan view (x, y)")
    _plan(plan)
    scale_bar(plan, 10.6, -1.7, 2.0)
    aft = "seen from aft, starboard on the right"
    body = view(
        fig, (38.0, 5.5), SECTION_SCALE, (-2.45, 2.45), (-0.35, 4.9), f"Body section, {aft}"
    )
    _body_section(body)
    tail = view(fig, (152.0, 5.5), SECTION_SCALE, (-1.95, 1.95), (-0.35, 4.9), f"Tail, {aft}")
    _tail_view(tail)
    scale_bar(tail, -1.9, 0.35, 1.0)
    unit_note(fig)
    return save(fig, path)


def fig_cad_body_plan(data: dict[str, Any], path: Path) -> Path:
    """Body plan 1:30: starboard half of every loft section, nose part and aft part apart."""
    fig = sheet(168.0, 111.0)
    xs = [s[0] for s in FUSELAGE_STATIONS_M]
    widest = next(i for i, s in enumerate(FUSELAGE_STATIONS_M) if s[1] == _HALF)
    for left, stations, title in (
        (14.0, xs[: widest + 1], "Nose part"),
        (96.0, xs[widest + 1 :], "Aft part"),
    ):
        ax = view(fig, (left, 17.0), BODY_SCALE, (0.0, 1.5), (0.5, 3.3), title)
        ax.set_axis_on()
        for i, x in enumerate(stations):
            a, zb, zt = (float(v[0]) for v in body_lines(x))
            color = plt.get_cmap("viridis")(0.92 * i / (len(stations) - 1))
            ax.plot(*half_section(a, zb, zt), color=color, lw=1.6)
            if a < 0.4:  # end sections: too narrow for a label on the line
                note(ax, a + 0.1, 0.5 * (zb + zt), f"x {mm(x)}", rotation=90)
            else:
                note(ax, min(0.3, 0.5 * a), zt if left < 50.0 else zb, f"x {mm(x)}")
        ax.set_xlabel("y, half-width (mm)", fontsize=LABEL_PT)
        ax.set_ylabel("z above the ground line (mm)" if left < 50.0 else "", fontsize=LABEL_PT)
        ax.set_xticks([0.0, 0.5, 1.0, 1.4])
        mm_axes(ax)
    unit_note(fig)
    return save(fig, path)
