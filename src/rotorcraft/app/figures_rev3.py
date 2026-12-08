"""Figures of the Rev3 studies: fuel audit, blade sweep, tail, mast, selection."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import (
    MR_BLADES,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_TAPER_RATIO,
    MR_TAPER_START,
    MR_TWIST_DEG,
    REV2_TAPER_RATIO,
    REV2_TWIST_DEG,
    S92A_AVERAGE_FUEL_FLOW_KG_H,
)
from rotorcraft.core.rotor import RotorDesign, planform_geometry

__all__ = [
    "fig_engines",
    "fig_fuel_laws",
    "fig_helicopters",
    "fig_mast",
    "fig_planform_pitch",
    "fig_sweep",
    "fig_waterfall",
    "fig_yaw_candidates",
]

Data = dict[str, Any]
_LAW_STYLE = {
    "ct7_family": (NAVY, "CT7 MCP flow + NDARC shape (adopted)"),
    "team": (GREY, "team law (Rev3)"),
    "lecture_rtm322": (TEAL, "lecture RTM322 chart"),
    "ndarc_typical": (ORANGE, "NDARC RPTEM typical"),
}


def fig_fuel_laws(d: Data, path: Path) -> Path:
    """Two-engine fuel flow of the four laws at 1830 m and the S-92A+ check."""
    fa = d["fuel_audit"]
    p = np.array(fa["curve_powers_kw"])
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for key, (color, label) in _LAW_STYLE.items():
        ax.plot(p, fa["curves"][key]["1830"], color=color, label=label)
    ax.plot(
        p, fa["curves"]["ct7_family"]["0"], color=NAVY, ls=":", lw=1.3, label="adopted, sea level"
    )
    for row in fa["s92_check"]:
        ax.plot(row["power_kw"], row["flow_kg_h"], "o", color=RED, ms=6, zorder=3)
        ax.annotate(
            f"{row['mass_kg'] / 1000:.1f} t",
            (row["power_kw"], row["flow_kg_h"]),
            xytext=(10, -4),
            textcoords="offset points",
            fontsize=8.5,
            color=RED,
        )
    ax.axhline(S92A_AVERAGE_FUEL_FLOW_KG_H, color=RED, ls="--", lw=1.1)
    ax.text(
        320, S92A_AVERAGE_FUEL_FLOW_KG_H + 18, "S-92A+ average 576 kg/h", color=RED, fontsize=9.5
    )
    seg = d["m1"]["segments"]
    for i, label in ((2, "cruise V_LRC"), (12, "final reserve")):
        ax.axvline(seg[i]["power_kw"], color=GREY, lw=0.8, ls="--")
        ax.text(
            seg[i]["power_kw"] + 25, 180, label, color=GREY, fontsize=9, rotation=90, va="bottom"
        )
    ax.set_xlabel("Installed power, both engines (kW)")
    ax.set_ylabel("Fuel flow at 1830 m (kg/h)")
    ax.set_xlim(p[0], p[-1])
    ax.legend(loc="upper left", fontsize=9)
    return save(fig, path)


def fig_waterfall(d: Data, path: Path) -> Path:
    """MGW from Rev2 through Rev3, Rev3.1, Rev3.2 and Rev3.3 to the Rev3.4 closure step by step."""
    steps = d["rev3"]["waterfall"]
    labels = [
        "Rev2",
        "referred\nfuel law",
        "tail\nØ3.38 m",
        "blade\n−18°/0.68",
        "cruise\nV_LRC",
        "CT7 MCP\nfuel flow",
        "Bousman\nairfoils",
        "AFDD\nmasses",
        "hub\n+0.50 m",
        "Rev3.4\ntip",
    ]
    values = [d["rev2_mgw_kg"], *(s["mgw_kg"] for s in steps)]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for i in range(len(values)):
        if i == 0:
            ax.bar(i, values[0], color=GREY, width=0.6)
            continue
        delta = values[i] - values[i - 1]
        ax.bar(i, delta, bottom=values[i - 1], color=TEAL if delta < 0 else ORANGE, width=0.6)
        ax.text(i, max(values[i], values[i - 1]) + 8, f"{delta:+.1f}", ha="center", fontsize=9)
    ax.bar(len(values), values[-1], color=NAVY, width=0.6)
    ax.text(len(values), values[-1] + 4, f"{values[-1]:,.1f}", ha="center", fontsize=10, color=NAVY)
    ax.text(0, values[0] + 4, f"{values[0]:,.1f}", ha="center", fontsize=10, color=GREY)
    ax.set_xticks(range(len(values) + 1), [*labels, "Rev3.4"], fontsize=8)
    ax.set_ylim(min(values) - 120, max(values) + 60)
    ax.set_ylabel("MGW (kg)")
    ax.grid(axis="x", visible=False)
    return save(fig, path)


def fig_sweep(d: Data, path: Path) -> Path:
    """Stall ratio at 145 KTAS against 135 KTAS power for every swept rotor."""
    pts = d["rev3"]["sweep"]
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    marks = {5: "^", 6: "o", 7: "s"}
    colors = {-10.0: LIGHT, -14.0: TEAL, -18.0: NAVY}
    for p in pts:
        bad = p["mach145"] > 0.85
        ax.scatter(
            p["cruise135_kw"],
            p["stall145"],
            marker=marks[p["blades"]],
            s=14,
            color="#C9D3DC" if bad else colors[p["twist_deg"]],
            alpha=0.85,
            lw=0,
        )
    for twist, color in colors.items():
        ax.scatter([], [], color=color, s=20, label=f"twist {twist:.0f}°")
    for nb, m in marks.items():
        ax.scatter([], [], marker=m, color=GREY, s=20, label=f"{nb} blades")
    ax.scatter([], [], color="#C9D3DC", s=20, label="M_adv > 0.85")

    def pick(twist: float, taper: float) -> dict[str, Any]:
        return next(
            p
            for p in pts
            if p["blades"] == MR_BLADES
            and p["radius_m"] == MR_RADIUS_M
            and p["rpm"] == d["drivetrain"]["rotor_rpm"]
            and p["twist_deg"] == twist
            and p["taper"] == taper
        )

    for p, label, color in (
        (pick(REV2_TWIST_DEG, REV2_TAPER_RATIO), "Rev2", ORANGE),
        (pick(MR_TWIST_DEG, MR_TAPER_RATIO), "Rev3", RED),
    ):
        ax.scatter(p["cruise135_kw"], p["stall145"], s=90, facecolor="none", edgecolor=color, lw=2)
        ax.annotate(
            label,
            (p["cruise135_kw"], p["stall145"]),
            xytext=(10, -14),
            textcoords="offset points",
            color=color,
        )
    ax.axhline(1.0, color=RED, ls="--", lw=1.1)
    ax.set_xlabel("Installed power at 135 KTAS, 1830 m (kW)")
    ax.set_ylabel("Static stall ratio f at 145 KTAS")
    ax.legend(loc="upper right", fontsize=8.5, ncol=2)
    return save(fig, path)


def fig_planform_pitch(d: Data, path: Path) -> Path:
    """Chord and hover pitch along the blade, Rev2 against Rev3."""
    x = np.linspace(MR_ROOT_CUT, 1.0, 200)
    sweep = [
        p
        for p in d["rev3"]["sweep"]
        if p["blades"] == MR_BLADES
        and p["radius_m"] == MR_RADIUS_M
        and p["rpm"] == d["drivetrain"]["rotor_rpm"]
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.5))
    for twist, taper, color, label in (
        (REV2_TWIST_DEG, REV2_TAPER_RATIO, ORANGE, "Rev2 −14° / 0.82"),
        (MR_TWIST_DEG, MR_TAPER_RATIO, NAVY, "Rev3 −18° / 0.68"),
    ):
        g = planform_geometry(RotorDesign(twist_deg=twist, taper=taper))
        chord = np.where(
            x <= MR_TAPER_START,
            g.root_chord_m,
            g.root_chord_m
            + (g.tip_chord_m - g.root_chord_m) * (x - MR_TAPER_START) / (1 - MR_TAPER_START),
        )
        a1.plot(x, chord, color=color, label=label)
        theta75 = next(p for p in sweep if p["twist_deg"] == twist and p["taper"] == taper)[
            "hover_collective_deg"
        ]
        a2.plot(x, theta75 + twist * (x - 0.75), color=color, label=label)
    a1.axhline(0.49, color=GREY, ls=":", lw=1.1)
    a1.text(0.22, 0.492, "c_e = 0.49 m (both)", color=GREY, fontsize=9, va="bottom")
    a1.set_xlabel("r / R")
    a1.set_ylabel("Chord (m)")
    a2.set_xlabel("r / R")
    a2.set_ylabel("Hover blade pitch at MGW (°)")
    a1.legend(fontsize=9, loc="lower left")
    return save(fig, path)


def fig_yaw_candidates(d: Data, path: Path) -> Path:
    """Worst-heading tail thrust margin over wind for the tail / rpm candidates."""
    yc = d["rev3"]["yaw_candidates"]
    winds = yc["winds_kt"]
    styles = {
        "Rev2 rotor, Ø3.30": (ORANGE, "--"),
        "Rev3 rotor, Ø3.30": (ORANGE, "-"),
        "Rev3 rotor, Ø3.38": (NAVY, "-"),
        "Rev3 244 rpm, Ø3.38": (TEAL, "--"),
        "Rev3 238 rpm, Ø3.38": (TEAL, ":"),
    }
    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    for name, (color, ls) in styles.items():
        ax.plot(
            winds,
            np.array(yc["cases"][name][0]) / 1000.0,
            color=color,
            ls=ls,
            marker="o",
            ms=3,
            label=name,
        )
    ax.axhline(0.0, color=RED, lw=1.1)
    ax.set_xlabel("Wind speed, worst heading (kt)")
    ax.set_ylabel("0.75 T_max − T_TR at MGW (kN)")
    ax.legend(fontsize=8.5, loc="upper left")
    return save(fig, path)


def fig_mast(d: Data, path: Path) -> Path:
    """Flapping and fuselage attitude against mast tilt."""
    st = d["flapping"]["study"]
    tau = [r["mast_tilt_deg"] for r in st]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(
        tau,
        [r["aft_deg"] for r in st],
        color=NAVY,
        marker="o",
        ms=4,
        label="hover/35 kt aft flapping",
    )
    ax.plot(
        tau,
        [r["cruise145_flap_aft_deg"] for r in st],
        color=TEAL,
        marker="s",
        ms=4,
        label="145 KTAS aft flapping",
    )
    ax.plot(
        tau,
        [r["hover_pitch_max_deg"] for r in st],
        color=ORANGE,
        ls="--",
        label="hover nose-up attitude (max)",
    )
    ax.plot(
        tau, [r["cruise135_pitch_deg"] for r in st], color=ORANGE, ls=":", label="135 KTAS attitude"
    )
    ax.axvline(d["flapping"]["mast_tilt_deg"], color=RED, lw=1.1)
    ax.axhline(0.0, color=GREY, lw=0.8)
    ax.set_xlabel("Forward mast tilt τ (°)")
    ax.set_ylabel("Angle (°)")
    ax.legend(fontsize=9, loc="center right", bbox_to_anchor=(1.0, 0.42))
    return save(fig, path)


def fig_engines(d: Data, path: Path) -> Path:
    """One-engine power margin at 12 t and 46.65 kt, RFP and TCDS ratings."""
    eng = d["rev3"]["engines"]
    y = np.arange(len(eng))[::-1]
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    ax.barh(
        y + 0.18,
        [e["heavy_rfp_margin_kw"] for e in eng],
        height=0.34,
        color=NAVY,
        label="RFP: 1.37 MCP",
    )
    ax.barh(
        y - 0.18,
        [e["heavy_tcds_margin_kw"] for e in eng],
        height=0.34,
        color=TEAL,
        label="TCDS 30 s",
    )
    ax.plot(
        [e["ldp_rfp_margin_kw"] for e in eng],
        y,
        "D",
        color=ORANGE,
        ms=5,
        label="M1 approach mass, RFP",
    )
    ax.axvline(0.0, color=RED, lw=1.1)
    ax.set_yticks(y, [e["name"] for e in eng])
    ax.set_xlabel("One-engine power margin at 46.65 kt (kW), 12 t unless marked")
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(axis="y", visible=False)
    return save(fig, path)


def fig_helicopters(d: Data, path: Path) -> Path:
    """Plot the reference helicopters: D-value against diameter, disk loading against MTOW."""
    hs = [h for h in d["rev3"]["helicopters"] if h["d_value_m"] is not None]
    team_d, team_dl = d["turning_d_value_m"], d["hover"]["disk_loading_kg_m2"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.5))
    k_d = float(np.mean([h["d_ratio"] for h in hs]))
    dia = np.linspace(13.0, 17.5, 10)
    a1.plot(dia, k_d * dia, color=GREY, ls="--", lw=1.1, label=f"D = {k_d:.3f} Ø (mean)")
    a1.axhline(20.88, color=RED, lw=1.1, label="RFP 20.88 m")
    for h in hs:
        a1.plot(h["rotor_diameter_m"], h["d_value_m"], "o", color=TEAL, ms=5)
        a1.annotate(
            h["name"],
            (h["rotor_diameter_m"], h["d_value_m"]),
            xytext=(4, -9),
            textcoords="offset points",
            fontsize=8,
        )
    a1.plot(2 * MR_RADIUS_M, team_d, "*", color=ORANGE, ms=13, label="Team 3")
    a1.set_xlabel("Main rotor diameter (m)")
    a1.set_ylabel("D-value (m)")
    a1.legend(fontsize=8.5, loc="upper left")
    for h in hs:
        a2.plot(h["mtow_kg"] / 1000.0, h["disk_loading_kg_m2"], "o", color=TEAL, ms=5)
        a2.annotate(
            h["name"],
            (h["mtow_kg"] / 1000.0, h["disk_loading_kg_m2"]),
            xytext=(4, 3),
            textcoords="offset points",
            fontsize=8,
        )
    a2.plot(d["mgw_kg"] / 1000.0, team_dl, "*", color=ORANGE, ms=13)
    a2.set_xlabel("MTOW (t)")
    a2.set_ylabel("Disk loading (kg/m²)")
    return save(fig, path)
