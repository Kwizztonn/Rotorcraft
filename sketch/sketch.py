"""Conceptual three-view of the Team 3 baseline, drawn to scale from team3_baseline.json.

    python sketch/sketch.py                      # writes sketch/out/team3_three_view.png and .svg
    python sketch/sketch.py other_config.json    # any config with the same keys
    python sketch/sketch.py --slide              # larger labels for a slide -> team3_three_view_slide.png

Fuselage contours are conceptual. Rotor, tail rotor, gear, cabin and envelope
dimensions are the sized values given in the config.
"""
import json
import sys
from math import hypot
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle, Ellipse

HERE = Path(__file__).resolve().parent
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
SLIDE = "--slide" in sys.argv    # larger labels, no title block, for a slide
K = 1.45 if SLIDE else 1.0
CFG = Path(ARGS[0]) if ARGS else HERE / "team3_baseline.json"
OUT = HERE / "out"
c = json.loads(CFG.read_text(encoding="utf-8"))

mr, tr, fu, ca, ge, en, em = (c[k] for k in ("main_rotor", "tail_rotor", "fuselage", "cabin", "gear", "engines", "empennage"))
R, RT = mr["diameter"] / 2, tr["diameter"] / 2
XH, ZH = mr["x_hub"], mr["z_hub"]
XT, ZT, YT = XH + tr["arm"], tr["z_hub"], tr["y_offset"]
L = fu["length"]
x_front, x_rear = XH - R, XT + RT
D = R + hypot(tr["arm"] + RT, YT)              # planform turning envelope (D-value)
gap = tr["arm"] - R - RT                        # main rotor tip to tail disc, longitudinal
LIMIT = c["deck"]["d_value_limit"]

LW, THIN = 1.2, 0.7
ROTOR = dict(color="C0", lw=1.6)
TR_STYLE = dict(color="C3", lw=1.4)


def dim(ax, p0, p1, text, off=0.0, horizontal=True, fs=8, color="k"):
    """Dimension line with arrows and extension ticks."""
    (x0, y0), (x1, y1) = p0, p1
    if horizontal:
        y = y0 + off
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=THIN, color=color, shrinkA=0, shrinkB=0))
        for x, yy in ((x0, y0), (x1, y1)):
            ax.plot([x, x], [yy, y], lw=0.4, color=color, ls=":")
        ax.text((x0 + x1) / 2, y + 0.12, text, ha="center", va="bottom", fontsize=fs*K, color=color)
    else:
        x = x0 + off
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=THIN, color=color, shrinkA=0, shrinkB=0))
        for xx, y in ((x0, y0), (x1, y1)):
            ax.plot([xx, x], [y, y], lw=0.4, color=color, ls=":")
        ax.text(x + 0.12, (y0 + y1) / 2, text, ha="left", va="center", fontsize=fs*K, color=color, rotation=90)


def side(ax):
    # Fuselage profile (conceptual contour through the sized stations)
    prof = [(0.0, 1.45), (0.25, 1.95), (0.9, 2.45), (2.0, 2.95), (6.0, 3.0), (6.2, 3.45), (9.4, 3.45), (9.9, 3.0),
            (11.5, 2.75), (15.6, 2.55), (16.2, 3.95), (17.0, 3.95), (L, 2.6), (L - 0.4, 2.15), (13.0, 2.05),
            (10.2, 1.25), (9.6, 0.62), (1.2, 0.55), (0.3, 0.9)]
    ax.add_patch(Polygon(prof, closed=True, fc="0.93", ec="k", lw=LW))
    # Windscreen and cabin windows
    ax.plot([0.9, 1.9], [2.45, 2.92], color="k", lw=THIN)
    for x in ca["seat_rows_x"]:
        ax.add_patch(Rectangle((x - 0.22, 1.85), 0.44, 0.45, fc="white", ec="k", lw=THIN))
    # Sponson
    ax.add_patch(Polygon([(7.0, 0.7), (7.4, 1.3), (9.7, 1.3), (10.1, 0.85), (9.6, 0.62)], fc="0.85", ec="k", lw=THIN))
    # Engine intake/exhaust marks
    ax.add_patch(Rectangle((en["x"] - en["length"] / 2, 3.05), en["length"], 0.32, fc="0.8", ec="k", lw=THIN))
    # Gear
    for x, d in ((ge["x_nose"], ge["tyre_nose"]), (ge["x_main"], ge["tyre_main"])):
        ax.add_patch(Circle((x, d / 2), d / 2, fc="0.3", ec="k", lw=THIN))
        ax.plot([x, x], [d / 2, 0.75], color="k", lw=LW)
    # Horizontal tail (edge on)
    ax.plot([em["htail_x"] - em["htail_chord"] / 2, em["htail_x"] + em["htail_chord"] / 2], [2.62, 2.62], color="k", lw=2.2)
    # Mast and main rotor (blade plane edge on)
    ax.plot([XH, XH], [3.45, ZH], color="k", lw=2.0)
    ax.plot([XH - R, XH + R], [ZH, ZH], **ROTOR)
    ax.plot(XH, ZH, "ko", ms=3)
    # Tail rotor disc (in x-z plane, seen face on)
    ax.add_patch(Circle((XT, ZT), RT, fill=False, **TR_STYLE))
    ax.plot(XT, ZT, "o", color="C3", ms=3)
    ax.axhline(0, color="k", lw=0.6)
    # Dimensions
    dim(ax, (x_front, ZH), (XH + R, ZH), f"Main rotor Ø{mr['diameter']:.2f} m, {mr['blades']} blades", off=0.55)
    dim(ax, (XH, ZH), (XT, ZT), f"l$_{{TR}}$ = {tr['arm']:.2f} m", off=1.65, fs=8)
    dim(ax, (XH + R, ZH), (XT - RT, ZT), f"gap {gap:.2f} m", off=-0.9 if False else 0.0, fs=7)
    dim(ax, (0, 0), (L, 0), f"Fuselage {L:.2f} m", off=-1.05)
    dim(ax, (x_front, 0), (x_rear, 0), f"Turning envelope D = {D:.2f} m  (limit {LIMIT:.2f} m, margin {LIMIT - D:.2f} m)", off=-1.9)
    dim(ax, (ge["x_nose"], 0), (ge["x_main"], 0), f"wheelbase {ge['x_main'] - ge['x_nose']:.2f} m", off=-0.35, fs=7)
    dim(ax, (XT + RT, ZT - RT), (XT + RT, ZT + RT), f"Ø{tr['diameter']:.2f}", horizontal=False, off=0.35, fs=7)
    dim(ax, (x_front - 0.3, 0), (x_front - 0.3, ZH), f"{ZH:.2f} m", horizontal=False, off=-0.35, fs=7)
    ax.text(XH + 0.2, 3.6, "mast x = %.2f m" % XH, ha="left", va="bottom", fontsize=7*K)
    ax.set_title("Side view", loc="left", fontsize=10*K)


def top(ax):
    w = fu["cabin_width"] / 2
    bw = fu["boom_width"] / 2
    plan = [(0.0, 0.0), (0.35, 0.75), (1.2, w * 0.95), (2.2, w), (9.6, w), (11.0, bw), (16.6, 0.18), (L, 0.12),
            (L, -0.12), (16.6, -0.18), (11.0, -bw), (9.6, -w), (2.2, -w), (1.2, -w * 0.95), (0.35, -0.75)]
    ax.add_patch(Polygon(plan, closed=True, fc="0.93", ec="k", lw=LW))
    # Sponsons and h-tail
    for s in (1, -1):
        ax.add_patch(Polygon([(7.0, s * w), (7.5, s * (ge["track"] / 2 + 0.15)), (9.7, s * (ge["track"] / 2 + 0.15)), (10.1, s * w)],
                             fc="0.85", ec="k", lw=THIN))
    hs = em["htail_span"] / 2
    ax.add_patch(Rectangle((em["htail_x"] - em["htail_chord"] / 2, -hs), em["htail_chord"], 2 * hs, fc="0.85", ec="k", lw=THIN))
    # Seats, pilots, baggage, aisle
    for x in ca["seat_rows_x"]:
        for y in ca["seat_y"]:
            ax.add_patch(Rectangle((x - ca["seat_d"] / 2, y - ca["seat_w"] / 2), ca["seat_d"], ca["seat_w"], fc="white", ec="C2", lw=THIN))
    for y in ca["pilots_y"]:
        ax.add_patch(Rectangle((ca["pilots_x"] - 0.25, y - 0.24), 0.5, 0.48, fc="0.4", ec="k", lw=THIN))
    bx0, bx1 = ca["baggage_x"]
    ax.add_patch(Rectangle((bx0, -w + 0.15), bx1 - bx0, 2 * w - 0.3, fc="none", ec="C1", lw=THIN, hatch="///"))
    ax.text((bx0 + bx1) / 2, 0, "bags\n%.1f m³" % ca["baggage_volume_m3"], ha="center", va="center", fontsize=6.5)
    # Engines
    for y in en["y"]:
        ax.add_patch(Rectangle((en["x"] - en["length"] / 2, y - 0.2), en["length"], 0.4, fc="0.75", ec="k", lw=THIN))
    # Rotor discs
    ax.add_patch(Circle((XH, 0), R, fill=False, ls="--", **ROTOR))
    ax.plot(XH, 0, "ko", ms=3)
    ax.plot([XT - RT, XT + RT], [YT, YT], **TR_STYLE)
    # Gear
    for y in (ge["track"] / 2, -ge["track"] / 2):
        ax.add_patch(Rectangle((ge["x_main"] - 0.39, y - 0.12), 0.78, 0.24, fc="0.3", ec="k", lw=THIN))
    ax.add_patch(Rectangle((ge["x_nose"] - 0.31, -0.1), 0.62, 0.2, fc="0.3", ec="k", lw=THIN))
    # Dimensions
    dim(ax, (fu["cabin_x0"], w), (fu["cabin_x1"], w), f"Net cabin {fu['cabin_x1'] - fu['cabin_x0']:.2f} m, 2 + 16 seats", off=1.0, fs=7)
    dim(ax, (ge["x_main"], -ge["track"] / 2), (ge["x_main"], ge["track"] / 2), f"track {ge['track']:.2f}", horizontal=False, off=2.6, fs=7)
    dim(ax, (1.0, -w), (1.0, w), f"{fu['cabin_width']:.2f}", horizontal=False, off=-2.2, fs=7)
    ax.text(XH + 0.74 * R, -0.74 * R, f" Ø{mr['diameter']:.2f} m disc", ha="left", va="top", fontsize=7*K, color="C0")
    ax.set_title("Top view", loc="left", fontsize=10*K)


def front(ax):
    w = fu["cabin_width"] / 2
    body = [(-w, 0.75), (-w, 2.55), (-w + 0.35, 2.95), (-0.75, 3.0), (-0.75, 3.45), (0.75, 3.45), (0.75, 3.0),
            (w - 0.35, 2.95), (w, 2.55), (w, 0.75), (w - 0.25, 0.55), (-w + 0.25, 0.55)]
    # Tail rotor (edge on, behind fuselage)
    ax.plot([YT, YT], [ZT - RT, ZT + RT], **TR_STYLE)
    # Fin behind
    ax.add_patch(Rectangle((-0.12, 2.55), 0.24, 1.4, fc="0.85", ec="k", lw=THIN))
    ax.plot([-em["htail_span"] / 2, em["htail_span"] / 2], [2.62, 2.62], color="k", lw=1.6)
    ax.add_patch(Polygon(body, closed=True, fc="0.93", ec="k", lw=LW))
    for s in (1, -1):
        ax.add_patch(Polygon([(s * w, 0.7), (s * (ge["track"] / 2 + 0.15), 0.85), (s * (ge["track"] / 2 + 0.15), 1.25), (s * w, 1.35)],
                             fc="0.85", ec="k", lw=THIN))
        ax.add_patch(Rectangle((s * ge["track"] / 2 - 0.12, 0), 0.24, ge["tyre_main"], fc="0.3", ec="k", lw=THIN))
    ax.add_patch(Rectangle((-0.1, 0), 0.2, ge["tyre_nose"], fc="0.3", ec="k", lw=THIN))
    ax.add_patch(Ellipse((0, 2.15), 1.6, 0.7, fc="white", ec="k", lw=THIN))
    ax.plot([0, 0], [3.45, ZH], color="k", lw=2.0)
    ax.plot([-R, R], [ZH, ZH], **ROTOR)
    ax.axhline(0, color="k", lw=0.6)
    dim(ax, (-R, ZH), (R, ZH), f"Ø{mr['diameter']:.2f} m", off=0.5, fs=7)
    dim(ax, (-ge["track"] / 2, 0), (ge["track"] / 2, 0), f"track {ge['track']:.2f} m", off=-1.0, fs=7)
    ax.set_title("Front view", loc="left", fontsize=10*K)


fig = plt.figure(figsize=(11.5, 9.6) if SLIDE else (15, 11.5))
gs = fig.add_gridspec(2, 2, width_ratios=[1.22, 1.0], height_ratios=[0.95, 1.25], wspace=0.12, hspace=0.12)
a_side, a_top, a_front = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
side(a_side); top(a_top); front(a_front)
a_side.set_xlim(-2.0, 20.0); a_side.set_ylim(-2.6, 6.6)
a_top.set_xlim(-1.8, 19.2); a_top.set_ylim(-8.7, 8.7)
a_front.set_xlim(-8.8, 8.8); a_front.set_ylim(-1.6, 6.2)
for a in (a_side, a_top, a_front):
    a.set_aspect("equal")
    a.tick_params(labelsize=7)
    a.grid(True, lw=0.3, alpha=0.5)
a_side.set_ylabel("z (m)", fontsize=8*K); a_top.set_ylabel("y (m)", fontsize=8*K); a_top.set_xlabel("x from nose (m)", fontsize=8*K)
a_front.set_xlabel("y (m)", fontsize=8*K)
if not SLIDE:
  fig.suptitle(f"Team 3 baseline, conceptual three-view to scale. Main rotor Ø{mr['diameter']:.2f} m, tail rotor Ø{tr['diameter']:.2f} m, "
             f"D = {D:.3f} m", x=0.01, ha="left", fontsize=11*K)
if not SLIDE:
  fig.text(0.01, 0.01, "Sized: rotors, l_TR, mast and gear stations, seat grid, track, D-value. Assumed for the sketch: fuselage contour, "
         "hub height, cabin cross-section, empennage.", fontsize=7.5*K)
OUT.mkdir(exist_ok=True)
for ext in ("png", "svg"):
    fig.savefig(OUT / f"team3_three_view{'_slide' if SLIDE else ''}.{ext}", dpi=200, bbox_inches="tight")
print(f"D-value {D:.3f} m, margin {LIMIT - D:.3f} m, gap {gap:.3f} m -> {OUT}")
