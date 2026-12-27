"""Airframe in cruise: surface pressure and streamlines of the potential flow (SI: m, m/s, deg).

The case is V_LRC with the trimmed fuselage pitch at 1,830 m and the M1 approach mass. The model
and its limits are in ``core.body_flow``: no separation, rotor wake, hub, fins, stabiliser or gear.
"""

from functools import lru_cache
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize

from rotorcraft.app.figures_layout import body_plan, body_side, fairings_side
from rotorcraft.app.figures_packaging import cruise_pitch_deg
from rotorcraft.app.plotstyle import GREY, NAVY, save
from rotorcraft.common.constants import COWLING_SKIN_X_M, KNOT_M_S
from rotorcraft.common.types import FloatArray
from rotorcraft.core.body_flow import (
    PanelFlow,
    airframe_grid,
    ring_seeds,
    solve_flow,
    streamlines,
)
from rotorcraft.core.skin import cowling_lines

__all__ = ["cruise_flow", "fig_body_flow"]

_TEXT_PT = 9.5  # 8 pt on paper when the 7.4 in wide figure is printed 160 mm wide
_CMAP = "RdBu_r"
_CP_RANGE = Normalize(-0.8, 0.8)  # white is the free-stream pressure
# Streamline seeds: equal steps around the starboard section with cabin, sponson and cowling, m
_SEED_X_M, _SEED_COUNT, _SEED_GAP_M = 6.9, 26, 0.07
_LENGTHS_M, _STEP_M, _GAP_M = (8.2, 12.0), 0.1, 0.05
_SIDE_Z_M, _PLAN_Y_M = (-0.2, 4.1), (-2.35, 2.35)  # limits of the two views
_LIFT_M = 0.15  # draws a line over the panels next to it


@lru_cache(maxsize=1)
def _solved(pitch_deg: float) -> tuple[PanelFlow, FloatArray]:
    grid = airframe_grid()
    flow = solve_flow(grid, pitch_deg)
    seeds = ring_seeds(grid, _SEED_X_M, _SEED_COUNT, _SEED_GAP_M)
    return flow, streamlines(flow, seeds, _LENGTHS_M, _STEP_M, _GAP_M)


def cruise_flow(data: dict[str, Any]) -> tuple[float, float, PanelFlow, FloatArray]:
    """Speed (m/s), pitch (deg), starboard panels and streamlines (line, point, x y z Cp)."""
    speed_kt = data["advance_ratio"]["v_lrc_kt"]
    pitch_deg = cruise_pitch_deg(data, speed_kt)
    return speed_kt * KNOT_M_S, pitch_deg, *_solved(pitch_deg)


def _view(ax: Axes, flow: PanelFlow, lines: FloatArray, across: FloatArray, depth: int) -> None:
    """Panels coloured by Cp and the lines over them, drawn from far to near.

    ``across`` turns (y, z) into the vertical axis of the page; ``depth`` is the axis that points
    to the viewer (1 = y, 2 = z), negative when it points away from the viewer.
    """
    axis, sign = abs(depth), np.sign(depth)
    facing = sign * flow.normals[:, axis] > 0.0
    segments = np.stack([lines[:, :-1, :3], lines[:, 1:, :3]], axis=2).reshape(-1, 2, 3)
    solids = [*flow.corners[facing], *segments]
    near = sign * np.r_[flow.centres[facing, axis], segments[..., axis].mean(axis=1)]
    near[facing.sum() :] += _LIFT_M
    face = plt.get_cmap(_CMAP)(_CP_RANGE(flow.cp[facing]))
    edge = np.r_[face, np.tile([0.1, 0.1, 0.1, 1.0], (len(segments), 1))]
    width = np.r_[np.full(len(face), 0.3), np.full(len(segments), 0.6)]
    order = np.argsort(near)
    ax.add_collection(
        PolyCollection(
            [np.c_[solids[i][:, 0], solids[i][:, 1:] @ across] for i in order],
            facecolors=np.r_[face, np.zeros((len(segments), 4))][order],
            edgecolors=edge[order],
            linewidths=width[order],
            capstyle="round",
            zorder=2,
        )
    )


def _outlines(side: Axes, plan: Axes) -> None:
    """Outlines of ``core.skin``: silhouettes behind the panels, the cowling foot over them."""
    behind: dict[str, Any] = {"fill": False, "ec": NAVY, "lw": 1.6, "zorder": 1}
    body_side(side, **behind)
    fairings_side(side, **behind)
    body_plan(plan, behind, behind)
    x = np.linspace(COWLING_SKIN_X_M[0], COWLING_SKIN_X_M[3], 300)
    half, foot, _ = cowling_lines(x)
    side.plot(x, foot, color=NAVY, lw=0.8, zorder=3)
    plan.plot(x, half, color=NAVY, lw=0.8, zorder=3)


def _label(side: Axes, plan: Axes, speed_m_s: float, pitch_deg: float) -> None:
    title: dict[str, Any] = {"fontsize": _TEXT_PT + 0.5, "color": NAVY, "loc": "left"}
    side.set_title(
        f"Side view at {speed_m_s / KNOT_M_S:.0f} kt ({speed_m_s:.1f} m/s), "
        f"nose {-pitch_deg:.1f}\N{DEGREE SIGN} down: the air comes from above the body axis",
        **title,
    )
    plan.set_title("Half plan views: seen from above (top) and from below (bottom)", **title)
    side.set_ylabel("Height z (m)", fontsize=_TEXT_PT)
    plan.set_ylabel("Half width y (m)", fontsize=_TEXT_PT)
    plan.set_xlabel("Distance from the nose x (m)", fontsize=_TEXT_PT)
    plan.set_yticks([-2, -1, 0, 1, 2], ["2", "1", "0", "1", "2"])
    side.set(xlim=(-1.3, 18.9), ylim=_SIDE_Z_M, xticks=range(0, 19, 2))
    plan.set_ylim(_PLAN_Y_M)
    for ax in (side, plan):
        ax.set_aspect("equal")
        ax.grid(False)
        ax.tick_params(labelsize=_TEXT_PT)


def fig_body_flow(data: dict[str, Any], path: Path) -> Path:
    """Side view and half plan views from above and below: Cp on the skin and streamlines."""
    speed, pitch, flow, lines = cruise_flow(data)
    heights = [np.ptp(_SIDE_Z_M), np.ptp(_PLAN_Y_M)]  # one scale for both views
    fig, axes = plt.subplots(
        2, 1, figsize=(7.4, 5.1), sharex=True, layout="constrained", height_ratios=heights
    )
    side, plan = axes
    _view(side, flow, lines, np.array([0.0, 1.0]), 1)
    _view(plan, flow, lines, np.array([1.0, 0.0]), 2)
    _view(plan, flow, lines, np.array([-1.0, 0.0]), -2)
    _outlines(side, plan)
    _label(side, plan, speed, pitch)
    bar = fig.colorbar(
        ScalarMappable(_CP_RANGE, _CMAP),
        ax=axes,
        location="bottom",
        extend="both",
        aspect=50,
        pad=0.03,
    )
    bar.set_label("pressure coefficient Cp (-)", size=_TEXT_PT)
    bar.ax.tick_params(labelsize=_TEXT_PT)
    fig.supxlabel(
        "potential flow, no separation, no rotor wake, no hub, fins or gear",
        fontsize=_TEXT_PT,
        color=GREY,
    )
    return save(fig, path)
