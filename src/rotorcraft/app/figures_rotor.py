"""Review figures: rotor sizing, hover, forward flight, yaw, OEI and dynamics."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from rotorcraft.app.plotstyle import GREY, LIGHT, NAVY, ORANGE, RED, TEAL, save
from rotorcraft.common.constants import (
    DECK_MASS_LIMIT_KG,
    ROTOR_DROOP_LIMIT,
    TAIL_WIND_EFFECTIVENESS,
)
from rotorcraft.common.units import m_s_to_kt
from rotorcraft.core.closed_form import hover_cp

__all__ = [
    "fig_blade",
    "fig_droop",
    "fig_fan",
    "fig_hover",
    "fig_landing",
    "fig_oei_static",
    "fig_power_curve",
    "fig_radius",
    "fig_stall",
    "fig_tilt",
    "fig_yaw_polar",
    "fig_yaw_wind",
]

Data = dict[str, Any]


def fig_radius(d: Data, path: Path) -> Path:
    """Radius sweep at fixed equivalent solidity: D-value and hover power."""
    rows = d["trades"]["radius"]
    dia = np.array([2 * r["radius_m"] for r in rows])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.6))
    a1.plot(dia, [r["d_value_m"] for r in rows], "-o", color=NAVY)
    a1.axhline(20.88, color=RED, lw=1.3)
    a1.text(15.6, 20.93, "limit 20.88 m", color=RED, fontsize=10)
    for r in rows:
        a1.annotate(
            f"{r['margin_m']:.2f}",
            (2 * r["radius_m"], r["d_value_m"]),
            xytext=(-6, 8),
            textcoords="offset points",
            fontsize=9,
            color=GREY,
        )
    a1.set_xlabel("Main rotor diameter (m)")
    a1.set_ylabel("D-value (m)")
    a2.plot(dia, [r["hover_kw"] for r in rows], "-o", color=TEAL)
    a2.plot([16.4], [rows[2]["hover_kw"]], "*", ms=16, color=ORANGE)
    a2.set_xlabel("Main rotor diameter (m)")
    a2.set_ylabel("Installed OGE hover power (kW)")
    fig.tight_layout()
    return save(fig, path)


def fig_hover(d: Data, path: Path) -> Path:
    """BEMT points on the lecture modified-momentum curve."""
    sigma = d["hover"]["sigma_e"]
    ct = np.linspace(0.006, 0.0125, 60)
    cp = hover_cp(ct, sigma)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.6))
    a1.plot(ct * 1e3, cp * 1e3, "--", color=GREY, label=r"notes: $\kappa$=1.15, $C_{d0}$=0.01")
    pts = d["trades"]["rpm"]
    a1.plot(
        [p["ct"] * 1e3 for p in pts],
        [p["cp"] * 1e3 for p in pts],
        "o",
        color=NAVY,
        label="BEMT, 230-262 rpm",
    )
    a1.plot(
        [d["hover"]["ct"] * 1e3],
        [d["hover"]["cp"] * 1e3],
        "*",
        ms=16,
        color=ORANGE,
        label="design 248 rpm",
    )
    a1.set_xlabel(r"$C_T \times 10^3$")
    a1.set_ylabel(r"$C_P \times 10^3$")
    a1.legend(loc="upper left", fontsize=9)
    fm = ct**1.5 / np.sqrt(2.0) / cp
    a2.plot(ct * 1e3, fm, "--", color=GREY)
    a2.plot(
        [p["ct"] * 1e3 for p in pts],
        [p["ct"] ** 1.5 / np.sqrt(2) / p["cp"] for p in pts],
        "o",
        color=NAVY,
    )
    a2.plot([d["hover"]["ct"] * 1e3], [d["hover"]["fm"]], "*", ms=16, color=ORANGE)
    a2.set_xlabel(r"$C_T \times 10^3$")
    a2.set_ylabel("Figure of merit FM")
    a2.set_ylim(0.6, 0.8)
    fig.tight_layout()
    return save(fig, path)


def fig_blade(d: Data, path: Path) -> Path:
    """Twist effect on the hover inflow and the tapered planform."""
    tr = d["trades"]
    x = np.array(tr["x"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.6))
    styles = {0.0: (GREY, ":"), -14.0: (NAVY, "-"), -20.0: (ORANGE, "--")}
    for row in tr["twist"]:
        if row["twist_deg"] in styles:
            c, ls = styles[row["twist_deg"]]
            a1.plot(
                x,
                row["inflow"],
                ls,
                color=c,
                label=f"{row['twist_deg']:.0f}°/R, {row['hover_kw']:,.0f} kW",
            )
    a1.set_xlabel("r/R")
    a1.set_ylabel(r"Inflow ratio $\lambda = v_i/\Omega R$")
    a1.legend(loc="upper left", fontsize=9)
    chord = np.array(tr["chord_m"])
    a2.plot(x, chord, color=NAVY, label="Team 3: constant, taper 0.82 from 0.75R")
    ideal = chord[np.argmin(abs(x - 0.75))] * 0.75 / x
    a2.plot(x, ideal, "--", color=GREY, label=r"ideal hover $c \propto 1/r$")
    a2.axhline(
        d["hover"]["c_e_m"],
        color=ORANGE,
        lw=1.2,
        ls=":",
        label=f"$c_e$ = {d['hover']['c_e_m']:.2f} m",
    )
    a2.set_ylim(0.3, 1.0)
    a2.set_xlabel("r/R")
    a2.set_ylabel("Chord (m)")
    a2.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    return save(fig, path)


def fig_power_curve(d: Data, path: Path) -> Path:
    """Sea-level power components: trimmed BET (solid) and lecture equation (dashed)."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] == 0.0]
    kt = np.array([r["kt"] for r in rows])
    notes = d["power_curve"]["notes"]
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    for key, color, label in (
        ("induced", NAVY, "induced"),
        ("profile", TEAL, "profile"),
        ("parasite", ORANGE, "parasite"),
    ):
        ax.plot(kt, [r[key] for r in rows], color=color, label=label)
        ax.plot(kt, notes[key], "--", color=color, lw=1.3)
    ax.plot(
        kt,
        [r["installed"] for r in rows],
        color=GREY,
        lw=2.4,
        label="installed (incl. tail, 0.97, 45 kW)",
    )
    total_notes = (
        np.array(notes["induced"])
        + np.array(notes["profile"])
        + np.array(notes["parasite"])
        + np.array([r["tail"] for r in rows])
    ) / 0.97 + 45.0
    ax.plot(kt, total_notes, "--", color=GREY, lw=1.6, label="lecture equation (dashed)")
    ax.set_xlabel("True airspeed, sea level ISA+15, MGW (kt)")
    ax.set_ylabel("Power (kW)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=9)
    ax.set_ylim(0, 2800)
    return save(fig, path)


def fig_stall(d: Data, path: Path) -> Path:
    """Blade count / solidity stall screen and the 6-blade disc map at 135 KTAS."""
    rows = d["trades"]["count"]
    fig = plt.figure(figsize=(7.2, 3.6))
    a1 = fig.add_subplot(1, 2, 1)
    labels = [f"{r['blades']}x{r['chord_m']:.2f}" for r in rows]
    vals = [min(r["stall"], 1.6) for r in rows]
    colors = [
        RED if r["stall"] > 1.0 or not r["trim"] else (ORANGE if r["blades"] == 6 else LIGHT)
        for r in rows
    ]
    a1.bar(np.arange(len(rows)), vals, color=colors, edgecolor=NAVY, lw=0.6)
    for i, r in enumerate(rows):
        a1.text(
            i,
            vals[i] + 0.03,
            "no trim" if not r["trim"] else f"{r['stall']:.2f}",
            ha="center",
            fontsize=9,
            color=NAVY,
        )
    a1.axhline(1.0, color=RED, lw=1.2)
    a1.set_xticks(np.arange(len(rows)), labels, rotation=30, fontsize=9)
    a1.set_ylabel(r"peak $C_l/C_{l,max}$, 135 KTAS")
    a1.set_xlabel(r"$N_b \times c$ (m)")
    a1.grid(axis="x", visible=False)
    a2 = fig.add_subplot(1, 2, 2, projection="polar")
    sm = d["trades"]["stall_map"]
    psi = np.radians(np.array(sm["psi_deg"]))
    x = np.array(sm["x"])
    load = np.array(sm["load"])
    pc = a2.pcolormesh(psi, x, load, cmap="viridis", vmin=0.2, vmax=1.1, shading="auto")
    a2.contour(psi, x, load, levels=[1.0], colors=[RED], linewidths=1.2)
    a2.set_theta_zero_location("S")
    a2.set_theta_direction(1)
    a2.set_xticks(np.radians([0, 90, 180, 270]), ["0°", "90°", "180°", "270°"], fontsize=9)
    a2.set_yticklabels([])
    a2.set_title("6 blades, $C_l/C_{l,max}$ (advancing side right)", fontsize=10, color=NAVY)
    fig.colorbar(pc, ax=a2, shrink=0.8, pad=0.14)
    fig.tight_layout()
    return save(fig, path)


def fig_yaw_wind(d: Data, path: Path) -> Path:
    """Worst-heading tail thrust demand against wind speed at MGW and low weight."""
    y = d["yaw"]
    kt = [m_s_to_kt(w) for w in y["winds_m_s"]]
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    ax.plot(
        kt,
        np.array(y["mgw"]["worst_n"]) / 1000.0,
        "-o",
        color=NAVY,
        ms=4,
        label=f"MGW {d['mgw_kg']:,.0f} kg",
    )
    ax.plot(
        kt,
        np.array(y["low"]["worst_n"]) / 1000.0,
        "-s",
        color=TEAL,
        ms=4,
        label=f"low weight {y['low_mass_kg']:,.0f} kg",
    )
    for tail, color in zip(y["tails"][1:3], (RED, ORANGE), strict=True):
        cap = TAIL_WIND_EFFECTIVENESS * tail["capacity_n"] / 1000.0
        ax.axhline(cap, color=color, ls="--", lw=1.4)
        ax.text(
            20.5,
            cap + 0.06,
            f"0.75 $T_{{max}}$, Ø{tail['diameter_m']:.2f} m",
            color=color,
            fontsize=10,
        )
    ax.set_xlabel("Wind speed, worst heading (kt)")
    ax.set_ylabel("Required tail thrust (kN)")
    ax.legend(loc="lower left")
    return save(fig, path)


def fig_yaw_polar(d: Data, path: Path) -> Path:
    """Tail thrust demand against wind bearing at 35 kt."""
    y = d["yaw"]
    fig = plt.figure(figsize=(4.0, 4.0))
    ax = fig.add_subplot(projection="polar")
    for key, color in (("mgw", NAVY), ("low", TEAL)):
        b, t = np.array(y[key]["polar35"]).T
        b, t = np.append(b, b[0]), np.append(t, t[0])
        ax.plot(
            np.radians(b), t / 1000.0, color=color, label="MGW" if key == "mgw" else "low weight"
        )
    th = np.linspace(0, 2 * np.pi, 100)
    cap = TAIL_WIND_EFFECTIVENESS * y["tails"][1]["capacity_n"] / 1000.0
    ax.plot(th, np.full_like(th, cap), "--", color=RED, lw=1.2, label="0.75 $T_{max}$ Ø3.30")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_rlim(0, 9)
    ax.set_title("35 kt wind from bearing (kN)", fontsize=10, color=NAVY)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.28), fontsize=9, ncol=2)
    return save(fig, path)


def fig_tilt(d: Data, path: Path) -> Path:
    """Forward tilt of the thrust vector in level flight at 1830 m."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] == 1830.0 and r["kt"] > 0]
    fig, ax = plt.subplots(figsize=(5.4, 3.5))
    ax.plot(
        [r["kt"] for r in rows],
        [r["pitch_deg"] for r in rows],
        color=NAVY,
        label=r"$\tan^{-1}(D/W)$, f = 3.4 m$^2$",
    )
    ax.axhline(4.5, color=ORANGE, ls="--", lw=1.4)
    ax.text(5, 4.65, "proposed mast tilt 4.5° fwd", color=ORANGE, fontsize=10)
    ax.axvline(135, color=GREY, lw=1.0, ls=":")
    ax.set_xlabel("True airspeed at 1830 m (kt)")
    ax.set_ylabel("Thrust tilt forward (deg)")
    ax.legend(loc="upper left")
    return save(fig, path)


def fig_oei_static(d: Data, path: Path) -> Path:
    """Largest mass held by one engine at its 30-s rating, against airspeed."""
    o = d["oei"]
    kt = np.array(o["speeds_kt"])
    mass = np.array([np.nan if m is None else m / 1000.0 for m in o["mass_limit_kg"]])
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(kt, mass, "-o", color=NAVY, label="static OEI 30-s mass limit")
    capped = np.isnan(mass)
    ax.plot(
        kt[capped],
        np.full(capped.sum(), 12.0),
        "^",
        color=NAVY,
        ms=8,
        label="limit ≥ 12 t (search ceiling)",
    )
    for key, color in (("m1", ORANGE), ("m2", TEAL)):
        m = o["landing"][key]["mass_kg"] / 1000.0
        ax.axhline(m, color=color, ls="--", lw=1.3)
        ax.text(
            62, m + 0.04, f"{key.upper()} approach {m * 1000:,.0f} kg", color=color, fontsize=10
        )
    ax.axvline(m_s_to_kt(o["ldp_speed_m_s"]), color=RED, lw=1.2)
    ax.text(m_s_to_kt(o["ldp_speed_m_s"]) + 1, 11.6, "LDP 46.65 kt", color=RED, fontsize=10)
    ax.axhline(DECK_MASS_LIMIT_KG / 1000.0, color=GREY, lw=0.8)
    ax.set_xlabel("Airspeed at sea level ISA+15 (kt)")
    ax.set_ylabel("Mass (t)")
    ax.set_ylim(9.0, 12.3)
    ax.legend(loc="upper left")
    return save(fig, path)


def fig_landing(d: Data, path: Path) -> Path:
    """CAT A rejected landing after an engine failure at the LDP (M1 approach mass)."""
    ld = d["oei"]["landing"]["m1"]
    t = np.array(ld["time_s"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 4.2), sharex=True)
    a1.plot(t, ld["required_kw"], color=NAVY, label=r"$P_{req}=P_{level}+k\,m g w+m V\dot V$")
    a1.axhline(ld["available_kw"], color=ORANGE, ls="--", label="OEI 30-s net available")
    a1.set_ylabel("Shaft power (kW)")
    a1.legend(loc="upper left", fontsize=9)
    a1.set_ylim(500, 2600)
    a2.plot(t, 100 * np.array(ld["nr"]), color=TEAL, label="rotor speed NR")
    a2.axhline(100 * ROTOR_DROOP_LIMIT, color=RED, lw=1.2)
    a2.set_ylabel("NR (%)")
    a2.set_ylim(85, 101)
    a2.set_xlabel("Time after engine failure at LDP (s)")
    a3 = a2.twinx()
    a3.plot(t, ld["height_m"], ":", color=GREY, label="height above deck")
    a3.set_ylabel("Height (m)", color=GREY)
    a3.grid(False)
    a3.spines["right"].set_visible(True)
    fig.tight_layout()
    return save(fig, path)


def fig_droop(d: Data, path: Path) -> Path:
    """Rotor speed in the first second after an engine failure in a TOP climb."""
    o = d["oei"]
    t = np.array(o["droop_t_s"])
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ax.plot(
        t,
        100 * np.array(o["droop"]["k3"]),
        color=NAVY,
        label=r"$P_{load}\propto\Omega^3$ (controls fixed)",
    )
    ax.plot(t, 100 * np.array(o["droop"]["k0"]), "--", color=ORANGE, label="frozen power (bound)")
    ax.axhline(100 * ROTOR_DROOP_LIMIT, color=RED, lw=1.3)
    ax.text(0.02, 90.4, "RFP §2.5: NR ≥ 90 % at 1 s", color=RED, fontsize=10)
    ax.set_xlabel("Time after failure (s)")
    ax.set_ylabel("NR (%)")
    ax.set_ylim(80, 101)
    ax.legend(loc="lower left", fontsize=9)
    return save(fig, path)


def fig_fan(d: Data, path: Path) -> Path:
    """Fan plot of the rigid flap and lag modes with 1-6/rev excitation."""
    dyn = d["dynamics"]
    nr = np.linspace(0.0, 1.15, 50)
    hz = nr * dyn["rotor_hz"]
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    for n in range(1, 7):
        ax.plot(100 * nr, n * hz, color=LIGHT if n not in (1, 6) else GREY, lw=1.0)
        ax.text(116, n * hz[-1], f"{n}/rev", fontsize=9, color=GREY, va="center")
    ax.plot(
        100 * nr,
        dyn["flap_per_rev"] * hz,
        color=NAVY,
        label=f"rigid flap {dyn['flap_per_rev']:.3f}/rev",
    )
    ax.plot(
        100 * nr,
        dyn["lag_per_rev"] * hz,
        color=ORANGE,
        label=f"rigid lag {dyn['lag_per_rev']:.3f}/rev",
    )
    ax.axvline(100, color=RED, lw=1.2)
    ax.set_xlabel("Rotor speed (% of 248 rpm)")
    ax.set_ylabel("Frequency (Hz)")
    ax.set_xlim(0, 125)
    ax.legend(loc="upper left", fontsize=9)
    return save(fig, path)
