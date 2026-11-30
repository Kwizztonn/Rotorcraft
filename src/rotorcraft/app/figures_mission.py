"""Review figures: benchmarks, mass, mission, fuel and CG."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from rotorcraft.app.benchmarks import BENCHMARKS
from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import D_VALUE_LIMIT_M, MR_HUB_STATION_M
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.engine import Powerplant

__all__ = [
    "fig_benchmark",
    "fig_cg",
    "fig_closure",
    "fig_fuel_scenarios",
    "fig_mass_groups",
    "fig_mission",
    "fig_propulsion",
    "fig_psfc",
    "fig_specific_range",
]

Data = dict[str, Any]


def fig_benchmark(d: Data, path: Path) -> Path:
    """Rotors-turning length against main rotor diameter."""
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    dia = np.array([b.main_d_m for b in BENCHMARKS])
    dval = np.array([b.d_value_m for b in BENCHMARKS])
    k_d = float(np.mean(dval / dia))
    xs = np.linspace(14.0, 17.6, 10)
    ax.plot(xs, k_d * xs, "--", color=GREY, lw=1.2, label=f"mean $k_D$ = {k_d:.3f}")
    ax.scatter(dia, dval, s=46, color=NAVY, zorder=3, label="offshore references")
    for b in BENCHMARKS:
        ax.annotate(
            b.name,
            (b.main_d_m, b.d_value_m),
            xytext=(6, -12),
            textcoords="offset points",
            fontsize=10,
            color=GREY,
        )
    ax.scatter(
        [16.40], [d["turning_d_value_m"]], marker="*", s=260, color=ORANGE, zorder=4, label="Team 3"
    )
    ax.axhline(D_VALUE_LIMIT_M, color=RED, lw=1.4)
    ax.text(14.05, D_VALUE_LIMIT_M + 0.08, "RFP D-value limit 20.88 m", color=RED, fontsize=10)
    ax.set_xlabel("Main rotor diameter (m)")
    ax.set_ylabel("Rotors-turning length D (m)")
    ax.set_ylim(17.0, 21.5)
    ax.legend(loc="lower right")
    return save(fig, path)


def fig_closure(d: Data, path: Path) -> Path:
    """Fixed-point view of the MGW closure."""
    hist = np.array(d["closure_history"])
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    k = np.arange(len(hist))
    ax.plot(k, hist[:, 0] / 1000.0, "-o", color=NAVY, label="gross mass iterate")
    ax.axhline(
        d["mgw_kg"] / 1000.0,
        color=ORANGE,
        lw=1.4,
        ls="--",
        label=f"converged MGW {d['mgw_kg']:,.1f} kg",
    )
    for i, off in zip(range(3), ((12, 4), (10, -16), (10, -16)), strict=True):
        ax.annotate(
            f"shortfall {-hist[i, 1]:,.0f} kg",
            (k[i], hist[i, 0] / 1000.0),
            xytext=off,
            textcoords="offset points",
            fontsize=10,
            color=GREY,
        )
    zero_fuel = (d["empty_kg"] + d["payload_m1_kg"]) / 1000.0
    ax.axhline(zero_fuel, color=RED, lw=1.2)
    ax.text(
        3.0, zero_fuel + 0.03, f"zero-fuel mass {zero_fuel * 1000:,.0f} kg", color=RED, fontsize=10
    )
    ax.set_xlabel("Iteration k")
    ax.set_ylabel("Gross mass (t)")
    ax.legend(loc="center right")
    return save(fig, path)


def _profile(segments: list[Data]) -> tuple[list[float], list[float], list[float]]:
    t, h, m = [0.0], [0.0], [segments[0]["mass_start_kg"]]
    for s in segments[:11]:
        t.append(t[-1] + s["time_s"] / 60.0)
        m.append(s["mass_end_kg"])
        h.append({"CL": 1830.0, "LRC": 1830.0}.get(s["kind"], 0.0))
    return t, h, m


def fig_mission(d: Data, path: Path) -> Path:
    """Altitude and mass against time for both missions."""
    fig, (a1, a2) = plt.subplots(
        2, 1, figsize=(6.8, 4.2), sharex=True, gridspec_kw={"height_ratios": [1, 2]}
    )
    for key, color, label in (
        ("m1", NAVY, "M1: 16 pax, 193 km"),
        ("m2", ORANGE, "M2: 10 pax, 362 km"),
    ):
        t, h, m = _profile(d[key]["segments"])
        a1.plot(t, h, color=color, lw=1.6)
        a2.plot(t, np.array(m) / 1000.0, color=color, label=label)
        deck_t = t[5]
        a2.plot([deck_t], [d[key]["deck_kg"] / 1000.0], "v", color=color, ms=10)
        a2.annotate(
            f"FPSO {d[key]['deck_kg']:,.0f} kg",
            (deck_t, d[key]["deck_kg"] / 1000.0),
            xytext=(6, 8),
            textcoords="offset points",
            fontsize=10,
            color=color,
        )
    a1.set_ylabel("Altitude (m)")
    a1.set_yticks([0, 915, 1830])
    a2.set_ylabel("Mass (t)")
    a2.set_xlabel("Time from take-off (min)")
    a2.legend(loc="upper right")
    a2.text(
        0.01, 0.04, "deck limit 12 t (off scale)", transform=a2.transAxes, color=RED, fontsize=10
    )
    return save(fig, path)


def fig_mass_groups(d: Data, path: Path) -> Path:
    """Empty-mass groups with the AFDD cross-checks."""
    groups = d["mass"]["groups"]
    names = [g["name"] for g in groups]
    kg = np.array([g["mass_kg"] for g in groups])
    order = np.argsort(kg)
    fig, ax = plt.subplots(figsize=(6.9, 4.4))
    ax.barh(
        np.arange(len(kg)), kg[order], color=LIGHT, edgecolor=NAVY, lw=0.6, label="team estimate"
    )
    ax.set_yticks(np.arange(len(kg)), [names[i] for i in order], fontsize=10)
    afdd = {
        1: d["mass"]["afdd_blades_kg"] + d["mass"]["afdd_hub_kg"],
        3: d["mass"]["drive"]["x_hub_10_20"]["total_kg"],
    }
    pos = {int(i): n for n, i in enumerate(order)}
    for idx, val in afdd.items():
        ax.plot(val, pos[idx], "D", color=ORANGE, ms=9, zorder=3)
        ax.annotate(
            f"AFDD {val:,.0f}",
            (val, pos[idx]),
            xytext=(16, 6),
            textcoords="offset points",
            fontsize=10,
            color=ORANGE,
        )
    for n, i in enumerate(order):
        ax.text(kg[i] + 15, n - 0.3, f"{kg[i]:,.0f}", fontsize=9, color=GREY)
    ax.set_xlabel("Mass (kg)")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 2600)
    return save(fig, path)


def fig_propulsion(d: Data, path: Path) -> Path:
    """Propulsion-group mass fractions against the lecture's ~25 %."""
    fr = d["mass"]["fractions"]
    keys = [
        "team_drive",
        "ndarc_drive",
        "lecture_transmission",
        "team_propulsion",
        "ndarc_propulsion",
    ]
    labels = [
        "Team drive\n625 kg",
        "NDARC drive\n(AFDD82/83)",
        "Lecture\nregression",
        "Team drive\n+ engines",
        "NDARC drive\n+ engines",
    ]
    x = np.arange(len(keys))
    fig, ax = plt.subplots(figsize=(6.8, 3.9))
    ax.bar(x - 0.18, [fr[k]["pct_mgw"] for k in keys], 0.36, color=NAVY, label="% of MGW")
    ax.bar(
        x + 0.18,
        [fr[k]["pct_empty"] for k in keys],
        0.36,
        color=LIGHT,
        edgecolor=NAVY,
        lw=0.6,
        label="% of empty mass",
    )
    for i, k in enumerate(keys):
        ax.text(
            i - 0.18,
            fr[k]["pct_mgw"] + 0.4,
            f"{fr[k]['pct_mgw']:.1f}",
            ha="center",
            fontsize=9,
            color=NAVY,
        )
        ax.text(
            i + 0.18,
            fr[k]["pct_empty"] + 0.4,
            f"{fr[k]['pct_empty']:.1f}",
            ha="center",
            fontsize=9,
            color=GREY,
        )
    ax.axhline(25.0, color=RED, ls="--", lw=1.4)
    ax.text(1.55, 25.6, "lecture average ~25 % (engines + transmission)", color=RED, fontsize=10)
    ax.set_xticks(x, labels, fontsize=10)
    ax.set_ylabel("Mass fraction (%)")
    ax.set_ylim(0, 30)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86))
    ax.grid(axis="x", visible=False)
    return save(fig, path)


def fig_psfc(d: Data, path: Path) -> Path:
    """Implied per-engine SFC of the linear fuel model and mission points."""
    pp = Powerplant()
    install = (1.0 - pp.installation_loss) * pp.hot_day_factor
    p_inst = np.linspace(300.0, 3600.0, 200)
    per_engine = p_inst / (pp.count * install)
    sfc = pp.fuel_flow_kg_h(p_inst) / pp.count / per_engine  # type: ignore[arg-type]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.axhspan(0.24, 0.36, xmin=0.0, xmax=1.0, color=LIGHT, alpha=0.35, lw=0)
    ax.text(1000, 0.37, "lecture turboshaft SFC band 0.24-0.36", fontsize=10, color=GREY)
    ax.plot(per_engine, sfc, color=NAVY, label=r"$\dot m_F/2$ over catalogue-equivalent power")
    seg = d["m1"]["segments"]
    points = {
        "FPSO idle 10 % MCP": seg[5]["power_kw"],
        "descent": seg[3]["power_kw"],
        "cruise 135 KTAS": seg[2]["power_kw"],
        "AEO MCP": d["ratings"]["mcp_aeo_kw"],
        "AEO TOP": d["ratings"]["top_aeo_kw"],
    }
    for label, p in points.items():
        x = p / (pp.count * install)
        y = pp.fuel_flow_kg_h(p) / pp.count / x
        ax.plot(x, y, "o", color=ORANGE, ms=7, zorder=3)
        offset = (-10, -16) if label == "AEO TOP" else (6, 6)
        ax.annotate(
            label, (x, y), xytext=offset, textcoords="offset points", fontsize=10, color=GREY
        )
    ax.set_xlabel("Power per engine, catalogue equivalent (kW)")
    ax.set_ylabel("SFC (kg/kWh)")
    ax.set_ylim(0.2, 0.65)
    ax.legend(loc="upper right")
    return save(fig, path)


def fig_fuel_scenarios(d: Data, path: Path) -> Path:
    """Mission 2 reserve margin for fixed MGW and tank under perturbations."""
    fs = d["fuel_study"]
    rows = [
        ("Reference", fs["reference"]),
        ("+8 kg kit", fs["kit_plus_8kg"]),
        ("Fly V_LRC", fs["no_cruise_cap"]),
        ("Flow +1 %", fs["flow_plus_1pct"]),
        ("35 kt cross, 9 pax", fs["cross35_9pax"]),
        ("35 kt cross", fs["cross35_10pax"]),
        ("Flow +5 %", fs["flow_plus_5pct"]),
    ]
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    vals = [r[1]["margin_kg"] for r in rows]
    y = np.arange(len(rows))[::-1]
    ax.barh(y, vals, color=[TEAL if v >= 0 else RED for v in vals])
    ax.set_yticks(y, [r[0] for r in rows], fontsize=11)
    for yi, v in zip(y, vals, strict=True):
        ax.text(
            v + (2 if v >= 0 else -2),
            yi,
            f"{v:+.1f} kg",
            va="center",
            ha="left" if v >= 0 else "right",
            fontsize=10,
            color=NAVY,
        )
    ax.axvline(0.0, color=GREY, lw=1.0)
    ax.set_xlim(-120, 30)
    ax.set_xlabel("M2 reserve margin after 50 km + 30 min (kg)")
    ax.grid(axis="y", visible=False)
    return save(fig, path)


def fig_specific_range(d: Data, path: Path) -> Path:
    """Specific range and retreating-blade stall ratio at 1830 m."""
    sp = d["speeds"]
    kt = np.array([m_s_to_kt(v) for v in sp["speeds_m_s"]])
    sr = np.array(sp["sr_m_kg"]) / 1000.0
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    ax.plot(kt, sr, color=NAVY, label="specific range SR = V / $\\dot m_F$")
    ax.axhline(0.99 * sr.max(), color=GREY, ls=":", lw=1.2)
    ax.text(62, 0.99 * sr.max() - 0.012, "0.99 SR$_{max}$", fontsize=10, color=GREY)
    marks = (
        ("$V_{BR}$", sp["vbr_m_s"], TEAL),
        ("$V_{LRC}$", sp["vlrc_m_s"], RED),
        ("cap 135 KTAS", 135 * 0.5144444444, ORANGE),
    )
    for label, v, c in marks:
        x = m_s_to_kt(v)
        ax.axvline(x, color=c, lw=1.3, ls="--")
        ax.text(x - 1.0, 0.205, label, rotation=90, color=c, fontsize=10, ha="right", va="bottom")
    ax.set_xlabel("True airspeed at 1830 m, ISA+15 (kt)")
    ax.set_ylabel("Specific range (km/kg)")
    ax.set_ylim(0.2, 0.47)
    ax2 = ax.twinx()
    ax2.plot(kt, sp["stall"], color=ORANGE, lw=1.6, label="peak $C_l/C_{l,max}$")
    ax2.axhline(1.0, color=RED, lw=1.0)
    ax2.set_ylabel("Retreating-blade $f = C_l/C_{l,max}$", color=ORANGE)
    ax2.set_ylim(0.6, 1.1)
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="lower center")
    return save(fig, path)


def fig_cg(d: Data, path: Path) -> Path:
    """Longitudinal CG band over all seatings along each mission."""
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for key, color, label in (
        ("m1", NAVY, "M1, 16 pax (one seating)"),
        ("m2", ORANGE, "M2, 10 pax, band over all seatings"),
    ):
        pts = d["cg"][key][:12]
        m = np.array([p["mass_kg"] for p in pts]) / 1000.0
        lo, hi = np.array([p["x_min_m"] for p in pts]), np.array([p["x_max_m"] for p in pts])
        ax.fill_betweenx(m, lo, hi, color=color, alpha=0.30, lw=0)
        ax.plot(lo, m, "-o", color=color, ms=4, lw=1.4, label=label)
        ax.plot(hi, m, "-o", color=color, ms=4, lw=1.4)
    ax.axvline(MR_HUB_STATION_M, color=RED, lw=1.5)
    ax.text(MR_HUB_STATION_M + 0.005, 8.75, "mast x = 6.85 m", color=RED, fontsize=10)
    ax.set_xlabel("Longitudinal CG x from the nose (m)")
    ax.set_ylabel("Aircraft mass (t)")
    ax.set_xlim(6.55, 6.95)
    ax.legend(loc="lower left")
    return save(fig, path)
