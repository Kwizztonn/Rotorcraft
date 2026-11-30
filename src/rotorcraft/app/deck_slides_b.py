"""Deck slides 12-22: fuel model, cruise speed, main rotor, tail rotor, CG and powerplant."""

from pathlib import Path
from typing import Any

import numpy as np

from rotorcraft.app.deck_content import f0, f1, f2, kt
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.common.units import kgh_to_lbh, kw_to_hp
from rotorcraft.core.engine import Powerplant

__all__ = ["SLIDES_B"]

Data = dict[str, Any]
Figs = dict[str, Path]


def s12_fuel_model(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Fuel-flow model check and Mission 2 sensitivity (instructor comment)."""
    fs = d["fuel_study"]
    s = k.slide(
        "Fuel Re-evaluation",
        "The fuel model matches lecture SFC, but M2 is lost at +0.1 % fuel flow",
        "Rotorcraft Propulsion - Engines pp. 11, 14-16 (SFC) · EASA CT7 TCDS · rotorcraft.core.review fuel_study",
    )
    k.picture(s, figs["psfc"], 0.83, 1.9, w=5.75)
    k.picture(s, figs["fuel_scenarios"], 6.85, 1.9, w=5.75)
    k.equations(s, 0.83, 5.55, ["ff", "sfc"], size=14)
    k.equations(s, 5.6, 5.55, ["sens"], size=14)
    k.text(
        s,
        5.6,
        6.15,
        6.9,
        0.7,
        [
            f"Margin closes at +{fs['zero_margin_flow_pct']:.3f} % flow: the passenger count, not the model, "
            "is uncertain. Decision: keep 10 pax only with an OEM fuel map; otherwise 9 pax (+100 kg spare)."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: The linear two-engine model gives 0.29 kg/kWh per engine at MCP, inside the 0.24-0.36 band of the lecture "
        "turboshaft data, and rises at part load as the lecture's RTM322 example does. The problem is sensitivity, not "
        "the shape: with the aircraft and tank fixed, every +1 % of fuel flow costs 18.8 kg of reserve, and the +8 kg raft "
        "pack alone already removes the 1.8 kg margin.\n"
        "TR: Doğrusal iki motor modeli MCP'de motor başına 0,29 kg/kWh veriyor; ders notundaki 0,24-0,36 bandının içinde "
        "ve notlardaki RTM322 örneği gibi kısmi yükte artıyor. Sorun eğri değil, duyarlılık: uçak ve tank sabitken yakıt "
        "debisindeki her +%1 rezervden 18,8 kg götürüyor; +8 kg sal paketi bile 1,8 kg payı siliyor.",
    )


def s13_cruise(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """V_BE, V_BR, V_LRC per RFP and the 135 KTAS cap."""
    sp, fs = d["speeds"], d["fuel_study"]
    sr = np.array(sp["sr_m_kg"])
    v = np.array(sp["speeds_m_s"])
    sr135 = float(np.interp(135 * 0.5144444444444445, v, sr))
    stall_lrc = float(np.interp(sp["vlrc_m_s"], v, sp["stall"]))
    s = k.slide(
        "Fuel Re-evaluation",
        "V_LRC from the RFP needs f > 1; 135 KTAS keeps 99.6 % of best range",
        "RFP §2.3 and Glossary (V_LRC) · Course notes 8 (Performance) pp. 8-9, 13 · NASA TP-2003-212265",
    )
    k.picture(s, figs["specific_range"], 0.83, 1.9, w=6.75)
    rows = [
        ["Speed at 1830 m (M1 cruise mass)", "kt", "f"],
        ["V_BE = V_y (min. fuel flow = climb)", kt(sp["vbe_m_s"]), ""],
        ["V_BR (max SR)", kt(sp["vbr_m_s"]), f2(float(np.interp(sp["vbr_m_s"], v, sp["stall"])))],
        ["V_LRC (0.99 SR_max, RFP)", kt(sp["vlrc_m_s"]), f2(stall_lrc)],
        [
            f"Flown: 135 KTAS cap ({100 * sr135 / sr.max():.1f} % SR_max)",
            "135.0",
            f2(float(np.interp(135 * 0.5144444444444445, v, sp["stall"]))),
        ],
        [
            "Reserve at 915 m: V_BR / V_BE",
            f"{kt(sp['reserve_vbr_m_s'])} / {kt(sp['reserve_vbe_m_s'])}",
            "",
        ],
    ]
    k.table(s, 7.85, 1.95, [3.2, 0.95, 0.55], rows, size=11, row_h=0.34, tint_rows=(4,))
    k.equations(s, 7.85, 4.15, ["sr", "vlrc", "vbe"], size=14)
    nc = fs["no_cruise_cap"]
    k.text(
        s,
        7.85,
        5.75,
        4.7,
        1.0,
        [
            f"Flying V_LRC: M2 {nc['margin_kg']:+.1f} kg reserve, block time "
            f"{(nc['trip_time_s'] - d['m2']['trip_time_s']) / 60:+.0f} min; M1 {fs['m1_no_cruise_cap']['margin_kg']:+.1f} kg."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP defines V_LRC as the speed above V_BR where fuel efficiency is 1 % worse. On our power curve that "
        "is 154 kt, where the retreating blade needs C_l above its static limit (f > 1). We therefore cap cruise at 135 KTAS, "
        "which is 2-3 % slower than V_BR but keeps 99.6 % of the best specific range and a 10 % stall margin. Flying V_LRC "
        "would save 16 min per M2 sortie but burn more fuel and lose the M2 reserve. Climb is flown at V_BE because, "
        "with fuel flow linear in power, minimum fuel flow, minimum power and best rate of climb coincide.\n"
        "TR: RFP V_LRC'yi V_BR'nin üstünde yakıt verimliliğinin %1 kötüleştiği hız olarak tanımlıyor. Güç eğrimizde bu "
        "154 kt ve orada gerileyen pal statik sınırın üstünde C_l istiyor (f > 1). Bu yüzden seyri 135 KTAS ile sınırladık: "
        "V_BR'den %2-3 yavaş ama en iyi özgül menzilin %99,6'sını ve %10 stall payını koruyor. V_LRC ile uçmak M2'de 16 dk "
        "kazandırır ama daha çok yakıt yakar ve M2 rezervini kaybettirir. Tırmanış V_BE'de: yakıt debisi güce doğrusal "
        "olduğundan minimum debi, minimum güç ve en iyi tırmanma hızı aynı.",
    )


def s14_rotor(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 2: main rotor sizing."""
    h = d["hover"]
    s = k.slide(
        "DDN 2 · Main Rotor",
        "Ø16.40 m balances hover power against the deck margin",
        "Rev2 radius trade at fixed σ_e · Leishman (2006) Ch. 6, Fig. 6.3 · RFP DDN 2",
    )
    k.picture(s, figs["radius"], 0.83, 1.9, w=6.6)
    rows = [
        ["DDN 2 item", "Value"],
        ["Rotors / diameter", "1 × Ø16.40 m"],
        ["Blades / planform", "6; constant chord, taper 0.82 from 0.75R"],
        ["c_e, σ_e (σ_geo)", f"{f2(h['c_e_m'])} m, {h['sigma_e']:.3f} ({h['sigma_geo']:.3f})"],
        [
            "Disk loading",
            f"{f1(h['disk_loading_kg_m2'])} kg/m² ({f0(h['disk_loading_kg_m2'] * 9.80665)} N/m²)",
        ],
        ["Tip speed / rpm / M_tip", f"{f1(h['tip_speed_m_s'])} m/s, 248 rpm, 0.61"],
        ["Rotation", "counter-clockwise from above"],
        ["Hub", "articulated, elastomeric, e = 0.38 m"],
        ["Flapping range / mast tilt", "±10° (slide 21) / 4.5° fwd"],
    ]
    k.table(s, 7.75, 1.95, [1.9, 2.85], rows, size=11, row_h=0.34)
    k.equations(s, 7.75, 5.15, ["pideal", "sigma"], size=14)
    k.text(
        s,
        0.83,
        5.75,
        6.6,
        0.9,
        [
            "Ø16.80 m saves only 13 kW (0.5 %) but halves the deck margin: every 0.1 m of radius also moves the tail rotor aft."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: A larger rotor lowers disk loading and induced power, but the tail rotor must move aft to keep the 0.35 m gap, "
        "so the rotating length grows about twice as fast as the radius. Six blades come from the stall screen on slide 18; "
        "the tip speed keeps the advancing tip below M 0.86 at 135 KTAS.\n"
        "TR: Büyük rotor disk yüklemesini ve indüklenmiş gücü düşürüyor ama kuyruk rotoru 0,35 m açıklığı korumak için "
        "geri gidiyor; dönen boy yarıçapın iki katı hızla büyüyor. Altı pal 18. slayttaki stall taramasından geliyor.",
    )


def s15_hover(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Hover BEMT against the lecture closed form."""
    h = d["hover"]
    rpm = next(r for r in d["trades"]["rpm"] if r["rpm"] == 248.0)
    s = k.slide(
        "Hover",
        "BEMT and the course-notes hover formula agree within 1 %",
        "Course notes 2 (ADT Hover) pp. 21, 27; 6 (BEMT) · Leishman (2006) Ch. 3 · SL OGE, MGW, ISA+15",
    )
    k.picture(s, figs["hover"], 0.83, 1.9, w=6.6)
    y = k.equations(s, 7.75, 1.95, ["ctcp", "notes_cp", "fm"], size=14)
    rows = [
        ["Hover, MGW", "BEMT", "Notes"],
        ["C_T", f"{h['ct']:.5f}", ""],
        ["C_P", f"{h['cp']:.6f}", f"{rpm['cp_notes']:.6f}"],
        ["FM", f"{h['fm']:.3f}", f"{h['ct'] ** 1.5 / 2**0.5 / rpm['cp_notes']:.3f}"],
        [
            "Main rotor shaft (kW)",
            f0(h["shaft_kw"]),
            f0(
                rpm["cp_notes"]
                * h["density"]
                * 3.14159265
                * 8.2**2
                * h["tip_speed_m_s"] ** 3
                / 1000
            ),
        ],
        ["Ideal power T v_i (kW)", f0(h["ideal_kw"]), ""],
        ["Installed (MR + TR)/0.97 + 45", f0(h["installed_kw"]), ""],
    ]
    k.table(s, 7.75, y + 0.05, [2.6, 1.05, 1.05], rows, size=11, row_h=0.29)
    k.equations(s, 0.83, 5.75, ["bemt"], size=13)
    k.notes(
        s,
        "EN: Annular BEMT with Prandtl tip and root loss, checked against the course-notes modified momentum theory "
        "with kappa 1.15 and Cd0 0.01 at our solidity. The rpm-trade points fall on the curve; C_P differs by 0.5 %.\n"
        "TR: Prandtl uç ve kök kayıplı halka BEMT, ders notundaki kappa 1,15 ve Cd0 0,01'li modifiye momentum teorisiyle "
        "kontrol edildi. Devir taraması noktaları eğrinin üstünde; C_P farkı %0,5.",
    )


def s16_blade(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Twist and taper."""
    tw = {r["twist_deg"]: r["hover_kw"] for r in d["trades"]["twist"]}
    tp = d["trades"]["taper"]
    s = k.slide(
        "DDN 2 · Planform",
        "−14° twist and 0.82 outboard taper follow the notes' ideal rotor",
        "Course notes 6 (BEMT) pp. 15, 17, 22 · RFP Table XX item 15 (thrust-weighted chord)",
    )
    k.picture(s, figs["blade"], 0.83, 1.9, w=6.6)
    y = k.equations(s, 7.75, 1.95, ["twist", "ce", "ideal_c"], size=15)
    rows = [
        ["Blade", "Hover (kW)", "f, 135 KTAS"],
        ["0° twist", f0(tw[0.0]), ""],
        ["−14°/R, rectangular", f0(tp[0]["hover_kw"]), f"{tp[0]['stall']:.3f}"],
        ["−14°/R, taper 0.82", f0(tp[1]["hover_kw"]), f"{tp[1]['stall']:.3f}"],
        ["−14°/R, taper 0.70", f0(tp[2]["hover_kw"]), f"{tp[2]['stall']:.3f}"],
        ["−20°/R", f0(tw[-20.0]), ""],
    ]
    k.table(s, 7.75, y + 0.05, [2.4, 1.15, 1.15], rows, size=11, row_h=0.31)
    k.text(
        s,
        0.83,
        6.05,
        11.7,
        0.8,
        [
            "Twist flattens λ(r); beyond −18°/R hover gains stop. The ideal c ∝ 1/r is unbuildable at the root, "
            "so only the outboard 25 % tapers: 12 kW saved, stall margin unchanged."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: Left: inflow along the blade for three twists; right: our planform against the ideal hover rotor. "
        "The thrust-weighted chord of the tapered blade equals 0.49 m by construction, which is item 15 of Table XX.\n"
        "TR: Solda üç twist için pal boyunca inflow, sağda planformumuz ve ideal hover rotoru. Taperlı palın itki ağırlıklı "
        "kordu tanım gereği 0,49 m; Table XX'in 15. maddesi.",
    )


def s17_forward(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Forward-flight power components."""
    rows_sl = [r for r in d["power_curve"]["rows"] if r["h"] == 0.0]
    s = k.slide(
        "Forward Flight",
        "The notes' power equation follows the trimmed BET within 3 %",
        "Course notes 4 (ADT Forward), 7 (Forward Flight), 8 (Performance) pp. 3, 8-9 · K = 4.65, f = 3.4 m²",
    )
    k.picture(s, figs["power_curve"], 0.83, 1.9, w=6.6)
    y = k.equations(s, 7.75, 1.95, ["mu", "pinst"], size=14)
    y = k.equations(s, 7.75, y, ["perf"], size=11)
    vmin = min(rows_sl, key=lambda r: r["installed"])
    k.text(
        s,
        7.75,
        y + 0.1,
        4.75,
        2.6,
        [
            ("Interpretation", {"size": 13, "color": GREY}),
            (
                f"Minimum power {f0(vmin['installed'])} kW near {vmin['kt']} kt (V_BE at SL). Induced power falls with speed, "
                "parasite power grows as V³; the notes' equation reads slightly low because it has no stall, compressibility "
                "or tail-rotor profile terms.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Solid lines are the trimmed blade-element model with three controls; dashed lines evaluate the course-notes "
        "equation with the same thrust, solidity and flat-plate area. The bucket and slopes agree.\n"
        "TR: Düz çizgiler üç kumandalı trim edilmiş BET, kesikli çizgiler aynı itki, solidity ve f ile ders notu denklemi. "
        "Çanak ve eğimler uyumlu.",
    )


def s18_stall(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Blade count and stall screen."""
    s = k.slide(
        "DDN 2 · Blade Count",
        "Solidity, not blade count, sets stall margin: 6 blades give f = 0.91",
        "Course notes 7 (Forward Flight) pp. 8-11 · Leishman (2006) Fig. 6.8 · 1830 m, MGW, 135 KTAS",
    )
    k.picture(s, figs["stall"], 0.83, 1.9, w=7.4)
    k.equations(s, 8.6, 1.95, ["stall_f", "ctsig"], size=15)
    k.text(
        s,
        8.6,
        3.35,
        3.9,
        3.2,
        [
            ("Interpretation", {"size": 13, "color": GREY}),
            (
                "Five 0.49 m blades fail (1.19), four do not trim. At equal σ_e every count gives about 0.92; six blades keep the "
                "chord small. Values above 1 appear only next to the reverse-flow circle (r/R < μ = 0.33), where dynamic pressure "
                "is small. Dynamic stall is not modelled.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: We divide the demanded section lift coefficient by its Mach-dependent static limit (SC1095 1.19 at M 0.4). "
        "The disc map shows where the limit is approached: the retreating side outboard.\n"
        "TR: Talep edilen kesit C_l'yi Mach'a bağlı statik sınırına bölüyoruz (SC1095, M 0,4'te 1,19). Disk haritası "
        "sınıra nerede yaklaşıldığını gösteriyor: gerileyen tarafta dış bölge.",
    )


def s19_yaw(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Yaw authority at minimum and maximum weight."""
    y = d["yaw"]
    s = k.slide(
        "DDN 3 · Yaw Control",
        "Yaw demand peaks in light wind at MGW, not at 35 kt or low weight",
        "RFP §2.4 (35 kt any direction, min and max GW) · 13 wind speeds × 72 headings · η = 0.75 (assumed)",
    )
    k.picture(s, figs["yaw_wind"], 0.83, 1.9, w=6.3)
    k.picture(s, figs["yaw_polar"], 7.35, 1.85, w=3.1)
    k.equations(s, 7.35, 5.55, ["tmax"], size=12)
    k.equations(s, 0.83, 5.7, ["ttr"], size=14)
    k.equations(s, 4.2, 5.85, ["margin_y"], size=14)
    cap = [0.75 * t["capacity_n"] / 1000 for t in y["tails"]]
    k.text(
        s,
        10.6,
        2.0,
        2.0,
        3.0,
        [
            ("35 kt margin", {"size": 12, "color": GREY}),
            (f"MGW {cap[1] - y['mgw']['worst_n'][-1] / 1000:+.2f} kN", {"size": 13}),
            (f"low wt {cap[1] - y['low']['worst_n'][-1] / 1000:+.2f} kN", {"size": 13}),
            ("Light wind, MGW", {"size": 12, "color": GREY}),
            (f"Ø3.30 {cap[1] - max(y['mgw']['worst_n']) / 1000:+.2f} kN", {"size": 13}),
            (f"Ø3.38 {cap[2] - max(y['mgw']['worst_n']) / 1000:+.2f} kN", {"size": 13}),
        ],
    )
    k.notes(
        s,
        "EN: The RFP asks for heading hold in a 35 kt OGE hover from any direction at minimum and maximum gross weight. "
        f"Low weight here is crew plus the M2 reserves, {f0(y['low_mass_kg'])} kg. At 35 kt the main rotor torque falls "
        "faster than the wind moment grows, so the worst case is light wind at MGW; there the model switches from the "
        "hover to the forward-flight solver, so part of the step is numerical.\n"
        f"TR: RFP her yönden 35 kt rüzgârda minimum ve maksimum ağırlıkta yön tutmayı istiyor. Düşük ağırlık mürettebat + M2 "
        f"rezervi, {f0(y['low_mass_kg'])} kg. 35 kt'ta ana rotor torku rüzgâr momentinden hızlı düşüyor; en kötü durum "
        "MGW'de hafif rüzgâr. Orada model hover çözücüsünden ileri uçuşa geçiyor, sıçramanın bir kısmı sayısal.",
    )


def s20_tail(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Tail rotor diameter decision."""
    y = d["yaw"]
    worst = max(y["mgw"]["worst_n"])
    s = k.slide(
        "DDN 3 · Tail Rotor",
        "Ø3.38 m closes every wind case and matches the NDARC regression",
        "Johnson, NDARC Theory release 1.6, §11-2, Fig. 11-1 · Leishman (2006) Ch. 6",
    )
    k.picture(s, assets / "ndarc_fig11_1_team3.png", 0.83, 1.9, w=4.9)
    rows = [["Tail Ø (m)", "Gap (m)", "D-value (m)", "0.75 T_max (kN)", "Worst margin (kN)"]]
    for t in y["tails"]:
        rows.append(
            [
                f2(t["diameter_m"]),
                f2(t["gap_m"]),
                f2(t["d_value_m"]),
                f2(0.75 * t["capacity_n"] / 1000),
                f"{(0.75 * t['capacity_n'] - worst) / 1000:+.3f}",
            ]
        )
    k.table(s, 6.05, 1.95, [1.1, 1.0, 1.25, 1.45, 1.6], rows, size=11, row_h=0.33, tint_rows=(3,))
    k.equations(s, 6.05, 3.85, ["tmax", "ndarc_tr"], size=13)
    k.text(
        s,
        6.05,
        5.05,
        6.4,
        1.7,
        [
            (
                f"NDARC regression: Ø{y['ndarc_diameter_m']:.3f} m for W/A = 10.06 lb/ft². Tip speed 207.3 → 212.4 m/s at 1,200 rpm, "
                "4 blades, vertical disc, left side 0.25 m, 10.20 m aft of the mast.",
                {"bold": False, "size": 12},
            ),
            (
                "Proposed: pusher on the left of the fin, bottom blade forward; fin, stabiliser and flare angle are open DDN 3 items. "
                "The mass case keeps Ø3.30 m until the light-wind solver step is removed.",
                {"bold": False, "size": 12},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Capacity scales with the cube of the tail radius at fixed rpm, chord and blade count, so 3.38 m adds 7.4 % "
        "thrust for a 0.04 m longer D-value and a 0.31 m static tip gap. Two independent routes, our yaw balance and the "
        "NDARC statistics, land on the same diameter.\n"
        "TR: Sabit devir, kord ve pal sayısında kapasite yarıçapın küpüyle ölçekleniyor; 3,38 m %7,4 itki ekliyor, D-value "
        "0,04 m uzuyor, statik uç açıklığı 0,31 m. Yaw dengemiz ve NDARC istatistiği aynı çapa çıkıyor.",
    )


def s21_cg_flapping(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """CG band, flapping demand and mast tilt."""
    fl = d["flapping"]
    lo, hi = d["cg_x_band_m"]
    s = k.slide(
        "Cyclic Authority",
        "The CG stays 5-22 cm ahead of the mast; flapping demand is below 7.5°",
        "RFP §2.4 (cyclic authority, 35 kt any direction, min/max GW) · DDN 2 (flapping range, mast tilt) · course notes 4 p. 6",
    )
    k.picture(s, figs["cg"], 0.83, 1.9, w=6.0)
    rows = [
        ["Flapping relative to the mast", "Demand", "Proposed stop"],
        ["Forward", f"{f1(fl['forward_deg'])}°", "10°"],
        ["Aft", f"{f1(fl['aft_deg'])}°", "10°"],
        ["Lateral", f"{f1(fl['lateral_deg'])}°", "10°"],
        ["Hub stiffness K_β", f"{f2(fl['hub_stiffness_nm_deg'] / 1000)} kN m/deg", ""],
    ]
    k.table(s, 7.15, 1.95, [2.6, 1.35, 1.35], rows, size=11, row_h=0.33)
    k.equations(s, 7.15, 3.85, ["kbeta", "beta", "tilt"], size=13)
    k.text(
        s,
        7.15,
        5.8,
        5.4,
        0.9,
        [
            f"CG band x = {lo:.3f}-{hi:.3f} m over every seating and fuel state; 35 kt from 24 bearings at "
            "MGW and low weight; fuselage held level (bound). Mast tilt 4.5° fwd = tan⁻¹(D/W) at 135 KTAS."
        ],
        size=11,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP asks us to confirm cyclic authority over the gross-weight and CG range in a 35 kt OGE hover. "
        "We trim every case with the fuselage held level and convert the residual hub moment into flapping through "
        "the hinge-offset stiffness; the 4.5° forward mast tilt adds aft flapping in hover. The worst demand is 7.3° "
        "lateral, so ±10° stops leave margin.\n"
        "TR: RFP 35 kt OGE hover'da ağırlık ve CG aralığında cyclic otoritesini istiyor. Her durumu gövde düz tutularak "
        "trim ettik ve kalan göbek momentini menteşe ofseti rijitliğiyle flapping'e çevirdik; 4,5° öne mast eğimi hover'da "
        "geriye flapping ekliyor. En kötü talep 7,3° yanal; ±10° stoplar pay bırakıyor.",
    )


def s22_powerplant(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 6: powerplant ratings and fuel flows."""
    r = d["ratings"]
    m1 = d["m1"]["segments"]
    one = r["mcp_aeo_kw"] / 2
    margin = r["mcp_aeo_kw"] - d["hover"]["installed_kw"]
    s = k.slide(
        "DDN 6 · Powerplant",
        f"Two CT7-8A6 engines give {f0(margin)} kW hover margin and {f0(r['oei30_kw'])} kW OEI for 30 s",
        "RFP DDN 6 (110 % / 137 % MCP, 4.5 % installation) · EASA TCDS IM.E.010 (CT7) · S-92A+ offshore data",
    )

    def row(name: str, kw: float, flow: float) -> list[str]:
        return [name, f0(kw), f0(kw_to_hp(kw)), f0(flow), f0(kgh_to_lbh(flow))]

    pp = Powerplant()
    pp_flow = pp.fuel_flow_kg_h
    rows = [
        ["Rating / speed (installed, SL ISA+15)", "kW", "hp", "kg/h", "lb/h"],
        [*row("Catalogue MCP, one engine (uninstalled)", 1736.0, 0.0)[:3], "", ""],
        row("MCP, AEO (2 engines)", r["mcp_aeo_kw"], pp_flow(r["mcp_aeo_kw"])),
        row("5-min TOP, AEO = 1.10 MCP", r["top_aeo_kw"], pp_flow(r["top_aeo_kw"])),
        row(
            "30-s OEI, one engine = 1.37 MCP",
            r["oei30_kw"],
            pp.fuel_flow_one_engine_kg_h(r["oei30_kw"]),
        ),
        row("Cruise 135 KTAS (V_LRC capped), 1830 m", m1[2]["power_kw"], m1[2]["fuel_flow_kg_h"]),
        row("V_BR alternate, 915 m", m1[11]["power_kw"], m1[11]["fuel_flow_kg_h"]),
        row("V_BE final reserve, 915 m", m1[12]["power_kw"], m1[12]["fuel_flow_kg_h"]),
    ]
    k.table(s, 0.83, 1.95, [4.1, 0.9, 0.9, 0.9, 0.9], rows, size=11, row_h=0.36)
    k.equations(s, 8.85, 1.95, ["ratings", "install"], size=14)
    k.text(
        s,
        8.85,
        3.2,
        3.7,
        3.4,
        [
            ("Why CT7-8A6", {"size": 13, "color": GREY}),
            (
                f"Same family as the S-92A+ offshore fleet; dry mass 245.9 kg each; installed MCP {f0(one)} kW per engine. "
                f"AEO MCP exceeds the {f0(d['hover']['installed_kw'])} kW hover need by {f0(r['mcp_aeo_kw'] - d['hover']['installed_kw'])} kW. "
                "Seven engines were screened in the 25 Nov package.",
                {"bold": False, "size": 12},
            ),
            (
                "Open: OEM fuel map at part load and the MGB torque limit.",
                {"bold": False, "size": 12},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The RFP fixes the rating structure: take-off 110 % and 30-s OEI 137 % of MCP, minus 4.5 % installation loss; "
        "we add a 0.96 hot-day factor. Fuel flows use the linear model with the intercept split per engine for the OEI row.\n"
        "TR: RFP güç yapısını sabitliyor: kalkış MCP'nin %110'u, 30 sn OEI %137'si, %4,5 kurulum kaybı; biz 0,96 sıcak gün "
        "çarpanı ekliyoruz. Yakıt debileri doğrusal modelden; OEI satırında sabit terim motor başına bölündü.",
    )


SLIDES_B = [
    s12_fuel_model,
    s13_cruise,
    s14_rotor,
    s15_hover,
    s16_blade,
    s17_forward,
    s18_stall,
    s19_yaw,
    s20_tail,
    s21_cg_flapping,
    s22_powerplant,
]
