"""Deck slides 12-22: fuel model, cruise speed, main rotor, tail rotor, CG and powerplant."""

from pathlib import Path
from typing import Any

import numpy as np

from rotorcraft.app.deck_content import f0, f1, f2, kt, pg
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    G_M_S2,
    KNOT_M_S,
    MR_BLADES,
    MR_HINGE_OFFSET_M,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    MR_TAPER_RATIO,
    MR_TIP_SWEEP_DEG,
    MR_TWIST_DEG,
    OEI2_TO_MCP,
    OEI30_TO_MCP,
    REV2_CRUISE_CAP_KT,
    TAIL_ARM_M,
    TAIL_LATERAL_OFFSET_M,
    TAIL_RPM,
    TOP_TO_MCP,
)
from rotorcraft.common.units import M_PER_FT, kg_to_lb, kgh_to_lbh, kw_to_hp, rpm_to_rad_s
from rotorcraft.core.aircraft import AircraftModel
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.oei import static_oei_mass_limit

__all__: list[str] = []  # builders are listed in deck.ORDER

Data = dict[str, Any]
Figs = dict[str, Path]


def s12_fuel_model(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Fuel-flow model check and Mission 2 sensitivity (instructor comment)."""
    fs = d["fuel_study"]
    s = k.slide(
        "Fuel · Law Sensitivity",
        f"The fuel law sits in the lecture SFC band; M2 keeps {f1(fs['reference']['margin_kg'])} kg up to "
        f"+{fs['zero_margin_flow_pct']:.1f} % flow",
        "Rotorcraft Propulsion - Engines slides 11, 37, 63 (SFC, referred flow) · EASA CT7 TCDS · rotorcraft.core.review",
    )
    k.picture(s, figs["psfc"], 0.83, 1.9, w=5.75)
    k.picture(s, figs["fuel_scenarios"], 6.85, 1.9, w=5.75)
    k.equations(s, 0.83, 5.55, ["sfc"], size=14)
    k.equations(s, 5.6, 5.55, ["sens"], size=14)
    k.text(
        s,
        5.6,
        6.15,
        6.9,
        0.7,
        [
            f"With the aircraft and tank fixed the margin closes at +{fs['zero_margin_flow_pct']:.2f} % flow "
            f"(Rev2: +0.10 %); slide {pg(d, 'e01_afdd_inputs')} re-closes the design instead. The law starts from "
            "the CT7 family's MCP fuel flow (RFP §6); an OEM part-load map for the -8A6 remains the open check."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: The two-engine law now passes through the selected engine's fuel flow at MCP, as RFP §6 allows: GE's "
        "published MCP SFC of the CT7 family, 0.452 lb/shp-h, with NASA NDARC's part-load shape. It stays inside the "
        "0.24-0.36 kg/kWh band of the lecture turboshaft data and rises at part load; the idle part scales with delta "
        "root theta. With the aircraft and tank "
        f"fixed, every +1 % of fuel flow costs {f1(fs['reference']['margin_kg'] - fs['flow_plus_1pct']['margin_kg'])} kg "
        "of reserve.\n"
        "TR: İki motor yasası artık RFP §6'nın izin verdiği gibi seçilen motorun MCP yakıt debisinden geçiyor: GE'nin "
        "CT7 ailesi için yayımladığı MCP SFC'si 0,452 lb/shp-h ve NASA NDARC kısmi yük biçimi. Ders notundaki "
        "0,24-0,36 kg/kWh bandında kalıyor, kısmi yükte artıyor; rölanti kısmı delta kök teta ile ölçekleniyor. Uçak ve "
        "tank sabitken yakıt debisindeki her +%1 rezervden "
        f"{f1(fs['reference']['margin_kg'] - fs['flow_plus_1pct']['margin_kg'])} kg götürüyor.",
    )


def s13_cruise(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """V_BE, V_BR and V_LRC per RFP; Rev3 flies V_LRC."""
    sp, fs = d["speeds"], d["fuel_study"]
    v = np.array(sp["speeds_m_s"])
    stall_lrc = float(np.interp(sp["vlrc_m_s"], v, sp["stall"]))
    cap = fs["cruise_cap_135"]
    mach = (d["hover"]["tip_speed_m_s"] + sp["vlrc_m_s"]) / hot_day(
        CRUISE_ALTITUDE_M
    ).sound_speed_m_s
    s = k.slide(
        "Fuel · Cruise Speed",
        f"We cruise at the RFP V_LRC of {kt(sp['vlrc_m_s'])} kt: f = {f2(stall_lrc)}, below static stall; the swept tip is at M_dd",
        "RFP §2.3 and Glossary (V_LRC) · Course notes 8 (Performance) pp. 8-9, 13 · NASA TP-2003-212265",
    )
    k.picture(s, figs["specific_range"], 0.83, 1.9, w=6.75)
    rows = [
        ["Speed at 1830 m (M1 cruise mass)", "kt", "f"],
        ["V_BE = V_y (min. fuel flow = climb)", kt(sp["vbe_m_s"]), ""],
        ["V_BR (max SR)", kt(sp["vbr_m_s"]), f2(float(np.interp(sp["vbr_m_s"], v, sp["stall"])))],
        ["V_LRC (0.99 SR_max, RFP) = flown", kt(sp["vlrc_m_s"]), f2(stall_lrc)],
        [
            "Rev2 cap (stall), now a sensitivity",
            f1(REV2_CRUISE_CAP_KT),
            f2(float(np.interp(REV2_CRUISE_CAP_KT * KNOT_M_S, v, sp["stall"]))),
        ],
        [
            f"Reserve: V_BR flown (optimum {kt(sp['reserve_vbr_m_s'])}) / V_BE",
            f"{kt(sp['reserve_flown_m_s'])} / {kt(sp['reserve_vbe_m_s'])}",
            "",
        ],
    ]
    k.table(s, 7.85, 1.95, [3.2, 0.95, 0.55], rows, size=11, row_h=0.34, tint_rows=(3,))
    k.equations(s, 7.85, 4.15, ["sr", "vlrc", "vbe"], size=14)
    k.text(
        s,
        7.85,
        5.75,
        4.7,
        1.0,
        [
            f"Advancing tip Mach at V_LRC {mach:.3f}; normal to the {MR_TIP_SWEEP_DEG:.0f}° swept tip "
            f"{mach * np.cos(np.radians(MR_TIP_SWEEP_DEG)):.3f}, 0.005 above the SC1095 M_dd 0.814 (Bousman). This aircraft capped at 135 KTAS: "
            f"M2 margin {cap['margin_kg']:+.1f} kg instead of {d['m2_ten']['margin_kg']:+.1f}, block {(cap['trip_time_s'] - d['m2']['trip_time_s']) / 60:+.0f} min."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP defines V_LRC as the speed above V_BR where fuel efficiency is 1 % worse. On our power curve that "
        f"is {kt(sp['vlrc_m_s'])} kt. Rev2 could not fly it because the retreating blade passed its static C_l limit, "
        f"so it capped cruise at 135 KTAS. The blade needs only f = {f2(stall_lrc)} at V_LRC at the M1 cruise mass of "
        f"{f0(sp['mass_kg'])} kg (0.90 at MGW), so we fly the "
        "RFP speed: Mission 2 is "
        f"{(cap['trip_time_s'] - d['m2']['trip_time_s']) / 60:.0f} min shorter and keeps a reserve. The advancing tip "
        "of a straight blade would pass the measured drag-divergence Mach of the SC1095; the adopted 20 degree swept tip "
        "brings the normal Mach number down to it, 0.819 against 0.814. Climb is flown at V_BE, where minimum fuel flow, minimum power and best climb "
        "coincide.\n"
        "TR: RFP V_LRC'yi V_BR'nin üstünde yakıt verimliliğinin %1 kötüleştiği hız olarak tanımlıyor. Güç eğrimizde bu "
        f"{kt(sp['vlrc_m_s'])} kt. Rev2 bunu uçamıyordu çünkü gerileyen pal statik C_l sınırını aşıyordu; seyir 135 "
        f"KTAS ile sınırlanmıştı. Rev3 palası V_LRC'de yalnız f = {f2(stall_lrc)} istiyor; artık RFP hızını uçuyoruz: "
        f"M2 {(cap['trip_time_s'] - d['m2']['trip_time_s']) / 60:.0f} dk kısa ve rezerv korunuyor. İlerleyen uç SC1095'in "
        "ölçülmüş sürükleme ıraksama Mach'ını düz palada geçerdi; seçilen 20 derece süpürmeli uç normal Mach'ı o "
        "değere indiriyor (0,819'a karşı 0,814). Tırmanış "
        "V_BE'de: minimum debi, minimum güç ve en iyi tırmanma aynı.",
    )


def s14_rotor(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 2: main rotor sizing."""
    h, fl = d["hover"], d["flapping"]
    rad = {r["radius_m"]: r for r in d["trades"]["radius"]}
    mach = h["tip_speed_m_s"] / hot_day(0.0).sound_speed_m_s
    s = k.slide(
        "DDN 2 · Main Rotor",
        f"Ø{f2(2 * MR_RADIUS_M)} m balances hover power against the deck margin",
        "Radius trade at fixed σ_e, 0.30 m tip gap · Leishman (2006) Ch. 6, Fig. 6.3 · RFP DDN 2",
    )
    k.picture(s, figs["radius"], 0.83, 1.9, w=6.6)
    rows = [
        ["DDN 2 item", "Value"],
        ["Rotors / diameter", f"1 × Ø{f2(2 * MR_RADIUS_M)} m"],
        [
            "Blades / planform",
            f"{MR_BLADES}; {f0(MR_TWIST_DEG)}° twist, taper {MR_TAPER_RATIO} from 0.75R",
        ],
        ["c_e, σ_e (σ_geo)", f"{f2(h['c_e_m'])} m, {h['sigma_e']:.3f} ({h['sigma_geo']:.3f})"],
        [
            "Disk loading",
            f"{f1(h['disk_loading_kg_m2'])} kg/m² ({f0(h['disk_loading_kg_m2'] * G_M_S2)} N/m²)",
        ],
        [
            "Tip speed / rpm / M_tip",
            f"{f1(h['tip_speed_m_s'])} m/s, {f0(d['drivetrain']['rotor_rpm'])} rpm, {mach:.2f}",
        ],
        ["Rotation", "counter-clockwise from above"],
        ["Hub", f"articulated, elastomeric, e = {MR_HINGE_OFFSET_M:.2f} m"],
        [
            "Flapping range / mast tilt",
            f"±10° (slide {pg(d, 's21_cg_flapping')}) / {f1(fl['mast_tilt_deg'])}° fwd",
        ],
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
            f"Ø16.80 m needs {f0(rad[8.4]['hover_kw'])} kW in hover against {f0(rad[8.2]['hover_kw'])} kW, but moves the tail "
            f"rotor aft and uses {f2(rad[8.4]['d_value_m'] - rad[8.2]['d_value_m'])} m of the deck margin."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: A larger rotor lowers disk loading and induced power, but the tail rotor must move aft to keep the 0.30 m "
        "gap, so the rotating length grows about twice as fast as the radius. The blade count and planform come from "
        "the sweep on the planform slide; the tip speed keeps the advancing tip below M 0.85 at 145 KTAS.\n"
        "TR: Büyük rotor disk yüklemesini ve indüklenmiş gücü düşürüyor ama kuyruk rotoru 0,30 m açıklığı korumak için "
        "geri gidiyor; dönen boy yarıçapın iki katı hızla büyüyor. Pal sayısı ve planform tarama slaytından geliyor.",
    )


def s15_hover(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Hover BEMT against the lecture closed form."""
    h = d["hover"]
    rpm = next(r for r in d["trades"]["rpm"] if r["rpm"] == 248.0)
    s = k.slide(
        "Hover",
        f"BEMT and the course-notes hover formula agree within {np.ceil(abs(100 * (rpm['cp_notes'] / h['cp'] - 1))):.0f} %",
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
            f0(h["shaft_kw"] * rpm["cp_notes"] / h["cp"]),
        ],
        ["Ideal power T v_i (kW)", f0(h["ideal_kw"]), ""],
        ["Installed (MR + TR)/0.97 + 45", f0(h["installed_kw"]), ""],
    ]
    k.table(s, 7.75, y + 0.05, [2.6, 1.05, 1.05], rows, size=11, row_h=0.29)
    k.equations(s, 0.83, 5.75, ["bemt"], size=13)
    k.notes(
        s,
        "EN: Annular BEMT with Prandtl tip and root loss, checked against the course-notes modified momentum theory "
        "with kappa 1.15 and Cd0 0.01 at our solidity. The rpm-trade points fall on the curve; C_P differs by "
        f"{abs(100 * (rpm['cp_notes'] / h['cp'] - 1)):.1f} %.\n"
        "TR: Prandtl uç ve kök kayıplı halka BEMT, ders notundaki kappa 1,15 ve Cd0 0,01'li modifiye momentum teorisiyle "
        f"kontrol edildi. Devir taraması noktaları eğrinin üstünde; C_P farkı %{abs(100 * (rpm['cp_notes'] / h['cp'] - 1)):.1f}.",
    )


def s16_blade(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Twist and taper: the Rev3 planform from the rotor sweep."""
    pts = [
        p
        for p in d["rev3"]["sweep"]
        if p["blades"] == MR_BLADES
        and p["radius_m"] == MR_RADIUS_M
        and p["rpm"] == d["drivetrain"]["rotor_rpm"]
    ]
    base = next(p for p in pts if p["twist_deg"] == -14.0 and p["taper"] == 0.82)
    s = k.slide(
        "DDN 2 · Planform",
        f"{f0(MR_TWIST_DEG)}° twist and taper {MR_TAPER_RATIO} cut the 145 KTAS stall ratio from "
        f"{f2(base['stall145'])} to {f2(next(p for p in pts if p['twist_deg'] == MR_TWIST_DEG and p['taper'] == MR_TAPER_RATIO)['stall145'])}",
        "rotorcraft.core.rotor_sweep (σ_e fixed) · Leishman (2006) Figs. 6.11-6.12 · Prouty Fig. 1.27 · course notes 6",
    )
    k.picture(s, figs["planform_pitch"], 0.83, 1.9, w=6.6)
    rows = [["Twist / taper", "Hover kW", "135 kt kW", "f 145 kt"]]
    for p in sorted(pts, key=lambda p: (p["twist_deg"], -p["taper"]), reverse=True):
        rows.append(
            [
                f"{f0(p['twist_deg'])}° / {p['taper']:.2f}",
                f0(p["hover_kw"]),
                f0(p["cruise135_kw"]),
                f2(p["stall145"]),
            ]
        )
    chosen = 1 + next(
        i
        for i, p in enumerate(
            sorted(pts, key=lambda p: (p["twist_deg"], -p["taper"]), reverse=True)
        )
        if p["twist_deg"] == MR_TWIST_DEG and p["taper"] == MR_TAPER_RATIO
    )
    k.table(
        s,
        7.75,
        1.95,
        [1.75, 1.0, 1.05, 0.95],
        rows,
        size=10.5,
        row_h=0.29,
        tint_rows=(chosen,),
        bold_rows=(chosen,),
    )
    k.equations(s, 7.75, 5.0, ["twist", "ce"], size=13)
    k.text(
        s,
        0.83,
        5.95,
        6.6,
        0.8,
        [
            "Twist flattens the inflow and unloads the retreating tip; taper moves area inboard at the same "
            "c_e. −18° is the end of the practical range in Leishman Fig. 6.11 (UH-60A uses about −18°)."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: Six blades, 8.20 m and 248 rpm held fixed; equivalent solidity fixed, so every row has the same "
        "thrust-weighted chord of 0.49 m. More taper lowers both hover and cruise power. More twist lowers hover power "
        "and costs about 9 kW at 135 KTAS; its main gain is the stall ratio at 145 KTAS, which falls well below 1. The AFDD weight of the wider inboard chord "
        "costs about 14 kg; the net MGW change is shown on the waterfall slide.\n"
        "TR: Altı pal, 8,20 m ve 248 rpm sabit; eşdeğer solidity sabit olduğu için her satırda itki ağırlıklı kord "
        "0,49 m. Daha fazla taper hem hover hem seyir gücünü düşürüyor. Daha fazla twist hover gücünü düşürüyor ama 135 "
        "KTAS'ta yaklaşık 9 kW'a mal oluyor; asıl kazancı 145 KTAS stall oranının 1'in belirgin altına inmesi. Geniş iç kordun AFDD kütlesi ~14 kg; net MGW etkisi şelale slaytında.",
    )


def s17_forward(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Forward-flight power components."""
    rows_sl = [r for r in d["power_curve"]["rows"] if r["h"] == 0.0]
    gap = {0.0: 0.0, CRUISE_ALTITUDE_M: 0.0}  # largest difference from 40 kt, %
    for r in d["power_curve"]["rows"]:
        if r["kt"] >= 40:
            bet = r["induced"] + r["profile"] + r["parasite"]
            gap[r["h"]] = max(gap[r["h"]], 100 * abs(sum(r["notes"].values()) / bet - 1.0))
    sl, cruise = gap.values()
    drag_area = d["drag"]["total_m2"] + d["clearance"]["mast_drag_m2"]
    s = k.slide(
        "Forward Flight",
        f"The notes' power equation stays within {f1(sl)} % of the trimmed BET at sea level and {f1(cruise)} % at 1,830 m from 40 kt",
        f"Course notes 4 (ADT Forward), 7 (Forward Flight), 8 (Performance) pp. 3, 8-9 · K = 4.65, f = {drag_area:.2f} m²",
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
                f"parasite power grows as V³. The notes' equation reads lower, most at 60-80 kt: "
                "it uses one section drag coefficient, while the BET adds drag with lift (0.011 C_l²).",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Solid lines are the trimmed blade-element model with three controls; dashed lines evaluate the course-notes "
        "equation with the trim thrust of each speed, the same solidity and the same flat-plate area with the mast. The bucket and slopes agree.\n"
        "TR: Düz çizgiler üç kumandalı trim edilmiş BET, kesikli çizgiler her hızın trim itkisi, aynı solidity ve direk dahil aynı f ile ders notu denklemi. "
        "Çanak ve eğimler uyumlu.",
    )


def s18_stall(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Blade count and stall screen."""
    cnt = d["rev3"]["sweep"]
    six = next(r for r in d["trades"]["count"] if r["blades"] == MR_BLADES and r["chord_m"] == 0.49)
    five = next(r for r in d["trades"]["count"] if r["blades"] == 5 and r["chord_m"] == 0.49)
    same = [r for r in d["trades"]["count"] if abs(r["sigma_e"] - six["sigma_e"]) < 1e-3]
    s = k.slide(
        "DDN 2 · Blade Count",
        f"Solidity, not blade count, sets stall margin: 6 blades give f = {f2(six['stall'])} at 135 KTAS",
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
                f"Five 0.49 m blades reach f = {f2(five['stall'])}, four do not trim. At equal σ_e every count gives "
                f"{f2(min(r['stall'] for r in same))}-{f2(max(r['stall'] for r in same))}; six blades keep the chord small "
                f"({len(cnt)}-point sweep, slide {pg(d, 'l05_sweep')}). At V_LRC the same stall number is {f2(five['stall_lrc'])} with five and {f2(six['stall_lrc'])} with six blades. "
                "Dynamic stall is not modelled.",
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


def s18_rbs(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Retreating-blade stall per airfoil panel: why the disc maximum bends near 125 kt."""
    rb = d["retreating_blade"]
    s = k.slide(
        "Aerodynamics · Retreating-Blade Stall",
        f"Stall margin shrinks smoothly with speed; at V_LRC the outer blade works at {f2(rb['f_lrc'])} of C_l,max",
        "Bousman (2003) NASA/TP-2003-212265, Table 3 · Leishman (2006) Ch. 4 · MGW, 1830 m, ISA+15",
    )
    k.picture(s, figs["rbs"], 0.83, 1.9, w=8.2, h=4.85)
    k.text(
        s,
        9.3,
        1.95,
        3.3,
        4.6,
        [
            ("Interpretation", {"size": 13, "color": GREY}),
            (
                "The blade has three airfoil panels. A single curve of the disc maximum bends near 125 kt because "
                "the critical section moves from the inner SC1095 panel to the outer one, not because the flow "
                "stalls suddenly. Read per panel, the outer curve is smooth and sets the speed limit. The "
                "yellow ring inboard is the edge of the reverse flow, where the local speed is near zero; the "
                "screen leaves it out. Static C_l,max; dynamic stall is not modelled.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The earlier chart showed one number per speed, the largest ratio anywhere on the disc. Below about 125 "
        "knots that is the inner panel, which levels off; above it the outer panel takes over and rises steadily. The "
        "bend was the change of location. All quoted limits come from the outer panel and are unchanged.\n"
        "TR: Önceki grafik her hız için diskteki en büyük oranı tek sayı olarak veriyordu. Yaklaşık 125 knot altında bu iç "
        "panel ve eğrisi düzleşiyor; üstünde dış panel öne geçip düzenli artıyor. Kırılma, kritik kesitin yer "
        "değiştirmesiydi. Verdiğimiz sınırların hepsi dış panelden geliyor ve değişmedi.",
    )


def s19_yaw(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Yaw authority at minimum and maximum weight."""
    y = d["yaw"]
    yc = d["rev3"]["yaw_candidates"]
    rev3, rev2 = yc["cases"]["Rev3 rotor, Ø3.38"], yc["cases"]["Rev2 rotor, Ø3.30"]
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
    k.text(
        s,
        10.6,
        2.0,
        2.0,
        3.2,
        [
            ("Ø3.38 m, Rev3", {"size": 12, "color": GREY}),
            (f"35 kt {rev3[0][-1] / 1000:+.2f} kN", {"size": 13}),
            (f"light wind {min(rev3[0]) / 1000:+.2f} kN", {"size": 13}),
            (f"low wt {min(rev3[1]) / 1000:+.2f} kN", {"size": 13}),
            ("Ø3.30 m, Rev2", {"size": 12, "color": GREY}),
            (f"light wind {min(rev2[0]) / 1000:+.2f} kN", {"size": 13}),
        ],
    )
    margin_tr = f"{min(rev3[0]) / 1000:.1f}".replace(".", ",")
    k.notes(
        s,
        "EN: The RFP asks for heading hold in a 35 kt OGE hover from any direction at minimum and maximum gross weight. "
        f"Low weight here is crew plus the M2 reserves, {f0(y['low_mass_kg'])} kg. At 35 kt the main rotor torque falls "
        "faster than the wind moment grows, so the worst case is light wind at MGW. At the Rev3 mass the 3.30 m tail "
        f"failed that case; at the lighter Rev3.9 MGW the 3.38 m tail keeps every wind positive, by at least "
        f"{min(rev3[0]) / 1000:.1f} kN.\n"
        f"TR: RFP her yönden 35 kt rüzgârda minimum ve maksimum ağırlıkta yön tutmayı istiyor. Düşük ağırlık mürettebat + M2 "
        f"rezervi, {f0(y['low_mass_kg'])} kg. 35 kt'ta ana rotor torku rüzgâr momentinden hızlı düşüyor; en kötü durum "
        "MGW'de hafif rüzgâr. Rev3 kütlesinde 3,30 m kuyruk bu durumu geçemiyordu; hafifleyen Rev3.9 MGW'sinde 3,38 m "
        f"kuyruk her rüzgârda en az {margin_tr} kN payla pozitif.",
    )


def s20_tail(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Tail rotor diameter decision."""
    y = d["yaw"]
    worst = max(y["mgw"]["worst_n"])
    tails = {t["diameter_m"]: t for t in y["tails"]}
    area_ft2 = np.pi * (MR_RADIUS_M / M_PER_FT) ** 2
    wa = kg_to_lb(d["mgw_kg"]) / area_ft2
    short = [f"Ø{f2(t['diameter_m'])} m" for t in y["tails"] if 0.75 * t["capacity_n"] < worst]
    short_en = f"{', '.join(short)} falls short" if short else "every candidate stays positive"
    short_tr = f"{', '.join(short).replace('.', ',')} yetmiyor" if short else "tüm adaylar pozitif"
    s = k.slide(
        "DDN 3 · Tail Rotor Candidates",
        f"Four diameters against the 35 kt wind and the 0.30 m gap rule; {short_en}",
        "Johnson, NDARC Theory release 1.6, §11-1, Fig. 11-1 · Leishman (2006) Ch. 6 · rotorcraft.core.trade_studies",
    )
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
    k.table(s, 0.83, 1.95, [1.3, 1.2, 1.5, 1.8, 1.9], rows, size=12, row_h=0.36, tint_rows=(3,))
    k.equations(s, 0.83, 4.35, ["tmax", "ndarc_tr"], size=13)
    k.text(
        s,
        8.85,
        1.95,
        3.9,
        4.8,
        [
            (
                f"NDARC regression: Ø{y['ndarc_diameter_m']:.3f} m for W/A = {wa:.2f} lb/ft². Tip speed "
                f"{f1(rpm_to_rad_s(TAIL_RPM) * 1.69)} m/s at {f0(TAIL_RPM)} rpm, 4 blades, "
                f"{f2(TAIL_LATERAL_OFFSET_M)} m left of the centre line (clears the boom side), {f2(TAIL_ARM_M)} m aft of the mast.",
                {"bold": False, "size": 11.5},
            ),
            (
                f"Kept from Rev3 (gap {f2(tails[3.38]['gap_m'])} m ≥ 0.30 m): the AFDD tail-rotor mass grows only "
                "with R_TR^0.09; Ø3.40 m adds margin but sits exactly on the 0.30 m gap rule.",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Capacity scales with the cube of the tail radius at fixed rpm, chord and blade count, so 3.38 m adds "
        f"{100 * ((3.38 / 3.30) ** 3 - 1):.1f} % thrust for a 0.04 m longer D-value. The chart shows the worst-heading "
        f"margin over wind for the candidates: at the Rev3.9 MGW {short_en}, and the 3.38 m "
        f"tail keeps a {(0.75 * tails[3.38]['capacity_n'] - worst) / 1000:.2f} kN margin and a gap above 0.30 m at almost no mass cost in the AFDD equation.\n"
        "TR: Sabit devir, kord ve pal sayısında kapasite yarıçapın küpüyle ölçekleniyor; 3,38 m "
        f"%{100 * ((3.38 / 3.30) ** 3 - 1):.1f} itki ekliyor, D-value 0,04 m uzuyor. Grafik adaylar için en kötü yön "
        f"payını rüzgâra göre gösteriyor: Rev3.9 MGW'sinde {short_tr}; 3,38 m kuyruk AFDD "
        "denkleminde neredeyse kütle maliyeti olmadan pozitif pay ve 0,30 m üstü aralık veriyor.",
    )


def s21_cg_flapping(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """CG band, flapping demand and mast tilt."""
    fl = d["flapping"]
    lo, hi = d["cg_x_band_m"]
    light = d["cg_minimum_weight"]
    s = k.slide(
        "Cyclic Authority",
        f"Flapping peaks at {f1(max(fl['aft_deg'], fl['cruise145_flap_aft_deg'], fl['lateral_deg']))}° "
        "over the CG range; the ±10° stops hold",
        "RFP §2.4 (cyclic authority, 35 kt any direction, min/max GW) · Johnson (2013) §6.21, Fig. 6.28 · DDN 2",
    )
    k.picture(s, figs["cg"], 0.83, 1.9, w=6.0)
    rows = [
        ["Case (mast tilt 4.5° fwd)", "Demand", "Stop"],
        ["Hover / 35 kt, aft flapping", f"{f1(fl['aft_deg'])}°", "10°"],
        ["Hover / 35 kt, forward", f"{f1(fl['forward_deg'])}°", "10°"],
        ["Hover / 35 kt, lateral", f"{f1(fl['lateral_deg'])}°", "10°"],
        ["Cruise 145 kt, aft flapping", f"{f1(fl['cruise145_flap_aft_deg'])}°", "10°"],
        ["Cyclic pitch at 145 kt", f"{f1(fl['cyclic145_deg'])}°", ""],
        ["Hub stiffness K_β", f"{f2(fl['hub_stiffness_nm_deg'] / 1000)} kN m/°", ""],
    ]
    k.table(s, 7.15, 1.95, [2.75, 1.25, 0.9], rows, size=11, row_h=0.31)
    k.equations(s, 7.15, 4.25, ["kbeta", "beta"], size=12)
    k.text(
        s,
        7.15,
        5.55,
        5.4,
        1.2,
        [
            f"Loaded CG x = {lo:.3f}-{hi:.3f} m (ahead of the 6.85 m mast); minimum weight "
            f"{f0(light['mass_kg'])} kg puts it at {light['x_min_m']:.3f} m, {f0(100 * (MR_HUB_STATION_M - light['x_min_m']))} cm ahead. Calm and 35 kt from 24 bearings "
            "at both weights; the fuselage rotates until hub moment and pendulum moment balance."
        ],
        size=11,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP asks us to confirm cyclic authority over the gross-weight and CG range in a 35 kt OGE hover. "
        "Rev. 3 solves the moment balance about the CG: the fuselage hangs below the hub like a pendulum and rotates "
        "until the hub moment of the offset hinges and the thrust moment cancel; the flapping relative to the shaft "
        "follows. Holding the fuselage level and adding the hub moment on top would count that moment "
        "twice. Empty and light, the CG moves to within a few centimetres of the mast, which we now trim with its own CG.\n"
        "TR: RFP 35 kt OGE hover'da ağırlık ve CG aralığında cyclic otoritesini istiyor. Rev. 3 CG etrafında moment "
        "dengesini çözüyor: gövde göbeğin altında sarkaç gibi asılı ve menteşe ofsetinin göbek momenti ile itki "
        "momenti dengelenene kadar dönüyor; şafta göre flapping buradan çıkıyor. Gövdeyi düz tutup göbek "
        "momentini üstüne eklemek bu momenti iki kez sayardı. Hafif ağırlıkta CG mastın birkaç cm önüne geliyor; bu durumu "
        "kendi CG'siyle trim ediyoruz.",
    )


def s22_powerplant(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 6: powerplant ratings and fuel flows."""
    r = d["ratings"]
    m1 = d["m1"]["segments"]
    one = r["mcp_aeo_kw"] / 2
    s = k.slide(
        "DDN 6 · Rating Table",
        "Every RFP rating and mission fuel flow in SI and US units, installed, SL ISA+15",
        "RFP DDN 6 (110 % / 137 % MCP, 4.5 % installation) · EASA TCDS IM.E.010 (CT7) · S-92A+ offshore data",
    )

    def row(name: str, kw: float, flow: float) -> list[str]:
        return [name, f0(kw), f0(kw_to_hp(kw)), f0(flow), f0(kgh_to_lbh(flow))]

    pp = Powerplant()
    oei2_kw = OEI2_TO_MCP * pp.installed_mcp_one_kw(0.0)

    def pp_flow(kw: float) -> float:
        return pp.fuel_flow_kg_h(kw, 0.0)

    rows = [
        ["Rating / speed (installed, SL ISA+15)", "kW", "hp", "kg/h", "lb/h"],
        [*row("Catalogue MCP, one engine (uninstalled)", pp.engine.mcp_kw, 0.0)[:3], "", ""],
        row("MCP, AEO (2 engines)", r["mcp_aeo_kw"], pp_flow(r["mcp_aeo_kw"])),
        row("5-min TOP, AEO = 1.10 MCP", r["top_aeo_kw"], pp_flow(r["top_aeo_kw"])),
        row(
            "2-min OEI, one engine = 1.263 MCP",
            oei2_kw,
            pp.fuel_flow_one_engine_kg_h(oei2_kw, 0.0),
        ),
        row(
            "30-s OEI, one engine = 1.37 MCP",
            r["oei30_kw"],
            pp.fuel_flow_one_engine_kg_h(r["oei30_kw"], 0.0),
        ),
        row(
            f"Cruise V_LRC {kt(m1[2]['tas_m_s'])} kt, 1830 m",
            m1[2]["power_kw"],
            m1[2]["fuel_flow_kg_h"],
        ),
        row("V_BR alternate, 915 m", m1[11]["power_kw"], m1[11]["fuel_flow_kg_h"]),
        row("V_BE final reserve, 915 m", m1[12]["power_kw"], m1[12]["fuel_flow_kg_h"]),
    ]
    k.table(s, 0.83, 1.95, [4.1, 0.9, 0.9, 0.9, 0.9], rows, size=11, row_h=0.34)
    k.equations(s, 0.83, 5.45, ["ratings", "install"], size=13)
    k.text(
        s,
        8.85,
        1.95,
        3.7,
        4.8,
        [
            ("Why CT7-8A6", {"size": 13, "color": GREY}),
            (
                f"S-92A+ offshore family; 245.9 kg dry; installed MCP {f0(one)} kW per engine, "
                f"{f0(r['mcp_aeo_kw'] - d['hover']['installed_kw'])} kW above the hover need. Fuel flows: GE CT7 "
                "MCP fuel flow with the NDARC part-load shape (RFP §6).",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The RFP fixes the rating structure: take-off 110 % and 30-s OEI 137 % of MCP, minus 4.5 % installation loss; "
        "without OEM lapse data every rating lapses with the lecture's theta-delta law, 0.930 at sea level ISA+15 and "
        "0.772 at 1,830 m. The DDN asks for the fuel flow at every rating and at V_LRC, V_BR and V_BE; the "
        "law starts from the CT7 family's fuel flow at MCP, and the OEI rows split the idle part per engine.\n"
        "TR: RFP güç yapısını sabitliyor: kalkış MCP'nin %110'u, 2 dk OEI %126,3'ü, 30 sn OEI %137'si, %4,5 kurulum kaybı; "
        "OEM lapse verisi olmadığından her rating dersin theta-delta yasasıyla düşüyor: deniz seviyesi ISA+15'te 0,930, "
        "1.830 m'de 0,772. DDN her rating ve V_LRC, V_BR, V_BE için yakıt debisi istiyor; yasa CT7 "
        "ailesinin MCP debisinden başlıyor, OEI satırlarında rölanti kısmı motor başına bölündü.",
    )


def s22_rating_basis(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 6: from the catalogue rating to the installed rating, and which 30 s value is used."""
    ac, pp = AircraftModel(), Powerplant()
    land = d["oei"]["landing"]
    lapse = d["ratings"]["mcp_aeo_kw"] / 2 / pp.engine.mcp_kw
    tcds = next(e for e in d["rev3"]["engines"] if e["name"] == pp.engine.name)["oei30_tcds_kw"]
    brief = d["ratings"]["oei30_kw"]
    s = k.slide(
        "DDN 6 · Rating Basis",
        f"One basis everywhere: installed, SL ISA+15, 30 s = 1.37 MCP = {f0(brief)} kW per engine",
        "RFP DDN 6 (110 % / 126.3 % / 137 % MCP, 4.5 % installation) · EASA TCDS IM.E.010 (CT7-8A6) · lecture lapse",
    )

    def oei(name: str, catalogue: str, kw: float, use: str) -> list[str]:
        limit = static_oei_mass_limit(ac, kw, 0.0)
        margins = [f"{kw - land[m]['hover_kw']:+.0f}" for m in ("m1", "m2")]
        return [name, catalogue, f0(kw), *margins, "> 12,000" if limit is None else f0(limit), use]

    mcp = pp.engine.mcp_kw
    rows = [
        [
            "Per engine, kW",
            "Catalogue",
            "Installed",
            "M1 margin",
            "M2 margin",
            "1-eng hover kg",
            "Use",
        ],
        ["MCP", f0(mcp), f0(mcp * lapse), "", "", "", "cruise, climb, hover (two engines)"],
        [
            "5-min TOP = 1.10 MCP",
            f0(TOP_TO_MCP * mcp),
            f0(TOP_TO_MCP * mcp * lapse),
            "",
            "",
            "",
            "take-off, landing",
        ],
        oei(
            "2-min OEI = 1.263 MCP", f0(OEI2_TO_MCP * mcp), OEI2_TO_MCP * mcp * lapse, "listed only"
        ),
        oei(
            "30-s OEI = 1.37 MCP (Brief)",
            f0(OEI30_TO_MCP * mcp),
            brief,
            "DESIGN BASIS, one engine out",
        ),
        oei("30-s OEI, type certificate", f0(tcds), tcds * lapse, "sensitivity check only"),
    ]
    k.table(
        s,
        0.83,
        1.95,
        [2.75, 1.0, 1.0, 1.05, 1.05, 1.4, 3.3],
        rows,
        size=12,
        row_h=0.42,
        right_cols=(1, 2, 3, 4, 5),
        tint_rows=(4,),
    )
    k.text(
        s,
        0.83,
        4.75,
        11.5,
        1.8,
        [
            ("Interpretation", {"size": 13, "color": GREY}),
            (
                f"Installed = catalogue × 0.955 (installation) × {lapse / 0.955:.3f} (lapse at SL ISA+15). Margin = installed "
                f"power minus the one-engine hover need at the FPSO approach mass ({f0(land['m1']['mass_kg'])} / "
                f"{f0(land['m2']['mass_kg'])} kg), no wind, out of ground effect. The Brief fixes 1.37 MCP, so every slide uses "
                "it. The real certificate rating is lower: with it the aircraft could not hold a one-engine hover at the "
                "approach mass and would need a running landing or less weight.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Three things were mixed in the talk: catalogue against installed power, one engine against two, and the "
        "Brief's thirty-second rule against the type certificate. This table separates them. The Brief value is the "
        "design basis; the certificate value is an honest sensitivity.\n"
        "TR: Sunumda üç şey karışmıştı: katalog ve kurulu güç, tek ve çift motor, Brief'in 30 saniye kuralı ve tip "
        "sertifikası. Bu tablo onları ayırıyor. Tasarım temeli Brief değeri; sertifika değeri yalnız duyarlılık kontrolü.",
    )
