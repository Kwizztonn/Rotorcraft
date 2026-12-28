"""Rev3.1 slides: AFDD inputs, blade planform / tip / airfoil revision and its appendix."""

from pathlib import Path
from typing import Any

import numpy as np

from rotorcraft.app.deck_content import f0, f1, f2, pg
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.common.constants import (
    AFDD_AFCS_LB,
    AFDD_COCKPIT_CONTROLS_LB,
    AFDD_HYDRAULIC_EQUIPMENT_LB,
    CT7_8A6_DRY_MASS_KG,
    HORIZONTAL_TAIL_AREA_M2,
    HORIZONTAL_TAIL_ASPECT,
    LIMIT_MANOEUVRE_LOAD_FACTOR,
    TANK_DESIGN_CAPACITY_L,
    ULTIMATE_FACTOR_OF_SAFETY,
    VERTICAL_TAIL_AREA_M2,
    VERTICAL_TAIL_ASPECT,
)
from rotorcraft.common.units import KG_PER_LB

__all__: list[str] = []  # builders are listed in deck.ORDER

Data = dict[str, Any]
Figs = dict[str, Path]


def e01_afdd_inputs(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the stated inputs of the AFDD build-up."""
    inp = d["mass"]["inputs"]
    s_body = inp["body_wetted_m2"] + inp["sponson_wetted_m2"]
    fixed = (AFDD_COCKPIT_CONTROLS_LB + AFDD_AFCS_LB + AFDD_HYDRAULIC_EQUIPMENT_LB) * KG_PER_LB
    s = k.slide(
        "Weight Check · AFDD Inputs",
        "Every AFDD input is a stated design quantity, not a fitted number",
        "Johnson, NDARC Theory 1.6 §19-2 to §19-11 · EASA CS-29.303, 29.337 · EASA TCDS IM.E.010 · team layout "
        f"(slide {pg(d, 's26_cabin')})",
    )
    rows = [
        ["Input", "Value", "Source"],
        ["W = W_SD", f"{f1(d['mgw_kg'])} kg", "closed MGW (sizing loop)"],
        [
            "n_z, ultimate",
            f"{ULTIMATE_FACTOR_OF_SAFETY} × {LIMIT_MANOEUVRE_LOAD_FACTOR} = "
            f"{ULTIMATE_FACTOR_OF_SAFETY * LIMIT_MANOEUVRE_LOAD_FACTOR:.2f}",
            "CS 29.303, 29.337",
        ],
        ["S_body (body + sponsons)", f"{f1(s_body)} m²", "drawn sections, rounded"],
        ["Body length", f"{f2(inp['body_length_m'])} m", "drawn sections"],
        ["Cowling wetted area", f"{f1(inp['cowling_wetted_m2'])} m²", "drawn cowling"],
        [
            "Tails S, A",
            f"HT {HORIZONTAL_TAIL_AREA_M2} m², {HORIZONTAL_TAIL_ASPECT:.0f}; "
            f"VT {VERTICAL_TAIL_AREA_M2} m², {VERTICAL_TAIL_ASPECT}",
            "team sizing; TR on fin",
        ],
        ["Drive limit P_DS", f"{f0(inp['drive_power_kw'])} kW", "AEO MCP, installed"],
        ["Mean geometric chord", f"{inp['mean_chord_m']:.3f} m", "NDARC Table 19-3"],
        ["Engines", f"2 × {CT7_8A6_DRY_MASS_KG} kg", "EASA TCDS"],
        [
            "Tanks, plumbing",
            f"2 × {f0(TANK_DESIGN_CAPACITY_L / 2)} L (need {f0(d['tank_l'] / 2)}, hold "
            f"{f0(d['packaging']['fuel_cell_usable_l'] / 2)}); K0 150 lb, K1 2",
            "NDARC typical",
        ],
        ["Cockpit, AFCS, hyd. equipment", f"{f0(fixed)} kg", "Table 19-20 mid"],
    ]
    k.table(s, 0.83, 1.9, [2.9, 2.75, 2.3], rows, size=10.5, row_h=0.36, right_cols=())
    y = k.equations(s, 9.0, 1.95, ["afdd84", "afdd_tr", "gear"], size=11, gap=0.12)
    k.text(
        s,
        9.0,
        y + 0.1,
        3.6,
        2.5,
        [
            ("Average errors (NDARC Table 19-21)", {"size": 12, "color": GREY}),
            (
                "body 6.5 %, blades 7.7 %, hub 10.2 %, gearbox 7.7 %, gear 8.4 %, tail rotor 16.7 %, tails "
                f"22-23 %. Root-sum-square on the empty mass: ±{f0(d['mass']['uncertainty_kg'])} kg.",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The AFDD equations are regressions over existing helicopters, so their inputs must be physical quantities "
        "of our design. The body uses the wetted area and length of the drawn sections, the CS-29 ultimate load factor "
        "and the retractable gear factors; drive and tail rotor use installed power and tip speed; controls use the "
        "mean geometric blade chord. Fixed items take the middle of the NDARC typical ranges. Sources: NDARC Theory "
        "release 1.6, chapter 19, pages 155-172.\n"
        "TR: AFDD denklemleri mevcut helikopterlerden türetilmiş regresyonlar; girdileri tasarımımızın fiziksel "
        "büyüklükleri olmalı. Gövde çizilen kesitlerin ıslak alanını ve boyunu, CS-29 nihai yük katsayısını ve içeri "
        "çekilen iniş takımı çarpanlarını kullanıyor; aktarma ve kuyruk rotoru kurulu güç ve uç hızını; kumandalar "
        "ortalama geometrik pala veterini. Sabit kalemler NDARC tipik aralıklarının ortası. Kaynak: NDARC Theory 1.6, "
        "bölüm 19, s. 155-172.",
    )


def _cand(d: Data, label: str) -> dict[str, Any]:
    return next(c for c in d["blade_study"]["candidates"] if c["label"].startswith(label))


def e02_blade_inputs(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Focus slide 1: planform, tip and airfoil as separate inputs."""
    bs = d["blade_study"]
    s = k.slide(
        "Blade Design · Inputs",
        "Planform, tip and airfoil are now three separate blade inputs",
        "Bousman (2003) NASA/TP-2003-212265 Table 3 p. 6, Tables 7-10 · Guillet & Philippe (1984) ERF paper 94 · "
        "Edwards & Cox (2002) NASA/CR-2002-211650 §3.1.4 · BERP and double-swept outlines are schematic",
    )
    k.picture(s, figs["tip_shapes"], 0.83, 1.85, w=7.3, h=2.7)
    k.picture(s, figs["airfoil_data"], 8.35, 1.85, w=4.3)
    k.bullets(
        s,
        0.83,
        4.65,
        7.3,
        2.2,
        [
            f"Planform: c(r), θ(r) at fixed c_e = {bs['c_eq_m']:.2f} m, so σ_e and disk loading stay equal "
            f"(slides {pg(d, 'f05_sweep', 's16_blade')})",
            "Airfoil: segments along r/R with measured C_l,max(0.4) and M_dd; default the UH-60A layout",
            "Tip: start station, quarter-chord sweep, anhedral; mast tilt, disk tilt and twist stay separate inputs",
            "Model: sweep acts through M_n = M cos Λ; 3-D relief, a.c. shift, dynamic stall and BVI are not modelled",
        ],
        size=11.5,
    )
    k.notes(
        s,
        "EN: The blade is now described by three independent inputs. The planform sets chord and twist; the airfoil "
        "layout says which section sits where, with the wind-tunnel means of the SC1095 and SC1094 R8 from Bousman "
        "(Tables 7 to 10); the tip adds sweep and anhedral outboard of a start station. The left panel shows the tip "
        "families from the literature, not to scale; the BERP and double-swept outlines are drawn in the style of "
        "those families, not their real geometry. Sources: Bousman 2003 page 6 and pages 28-33; Guillet and Philippe "
        "1984 pages 94-3 to 94-5; SILENT report section 3.1.4, page 3-8.\n"
        "TR: Pala artık üç bağımsız girdiyle tanımlanıyor. Planform veter ve twist'i, profil dağılımı hangi kesitin "
        "nerede olduğunu Bousman'ın SC1095 ve SC1094 R8 rüzgâr tüneli ortalamalarıyla (Tablo 7-10), uç ise bir başlangıç "
        "istasyonunun dışında süpürme ve anhedralı veriyor. Soldaki uç aileleri ölçeksiz; BERP ve çift süpürmeli "
        "çizimler bu ailelerin tarzında, gerçek geometrileri değil. Kaynak: Bousman 2003 s. 6 ve 28-33; Guillet ve "
        "Philippe 1984 s. 94-3 ile 94-5; SILENT raporu §3.1.4, s. 3-8.",
    )


def e03_blade_compare(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Focus slide 2: Team 3 comparison at equal mass and conditions."""
    bs = d["blade_study"]
    adopted, straight = _cand(d, "20° sweep + "), _cand(d, "Straight tip")
    thin, naca = _cand(d, "Thin 8 %"), _cand(d, "NACA 0012")
    s = k.slide(
        "Blade Design · Team 3",
        f"A 20° swept, 20° anhedral tip saves {f0(straight['hover_kw'] - adopted['hover_kw'])} kW in hover and "
        "brings the tip to M_dd",
        f"rotorcraft.core.blade_study · MGW {f0(d['mgw_kg'])} kg hover SL OGE; 1,830 m at V_LRC "
        f"{bs['v_lrc_m_s'] / 0.514444:.1f} kt, {f0(bs['cruise_mass_kg'])} kg; ISA+15 · c_e = 0.49 m held",
    )
    rows = [["Step / candidate", "FM", "Hover kW", "V_LRC kW", "f", "M_n tip", "to M_dd"]]
    for c in bs["candidates"]:
        rows.append(
            [
                f"{c['step']} · {c['label']}",
                f"{c['fm']:.3f}",
                f0(c["hover_kw"]),
                f0(c["kw_lrc"]),
                f2(c["stall_lrc"]),
                f"{c['mach_n_lrc']:.3f}",
                f"{c['mdd_margin_lrc']:+.3f}",
            ]
        )
    k.table(
        s,
        0.83,
        1.85,
        [3.4, 0.6, 0.85, 0.85, 0.55, 0.75, 0.75],
        rows,
        size=9.5,
        row_h=0.31,
        tint_rows=(5, 8, 13),
    )
    k.text(
        s,
        8.75,
        1.9,
        3.9,
        4.9,
        [
            ("Decision (Rev3.4)", {"size": 12.5, "color": GREY}),
            (
                "UH-60A airfoil layout, -18° / 0.68 planform, UH-60A tip: 20° sweep and 20° anhedral from 0.93R.",
                {"bold": False, "size": 10.5},
            ),
            (
                f"Sweep: M_n {adopted['mach_n_lrc']:.3f} is {-adopted['mdd_margin_lrc']:.3f} above M_dd, {f0(straight['kw_lrc'] - adopted['kw_lrc'])} kW "
                f"less at V_LRC. Anhedral: hover {f0(straight['hover_kw'] - adopted['hover_kw'])} kW less "
                "(flight-test credit), droop "
                f"{f2(adopted['droop_m'])} m. Open: C_m data and pitch-link load (PF2: ~1° overtwist).",
                {"bold": False, "size": 10.5},
            ),
            (
                f"Airfoils: NACA 0012 leaves {f0(100 * (1 - naca['stall_lrc']))} % to stall (f {f2(naca['stall_lrc'])}); a thin 8 % tip section (estimate) gains "
                f"{f0(adopted['kw_lrc'] - thin['kw_lrc'])} kW but raises f to {f2(thin['stall_lrc'])}: not adopted.",
                {"bold": False, "size": 10.5},
            ),
            ("Model reach", {"size": 12.5, "color": GREY}),
            (
                f"Resolved: {bs['capability']['resolved']}. Not resolved: {bs['capability']['not_resolved']}.",
                {"bold": False, "size": 9.5},
            ),
        ],
        space_after=4,
    )
    k.notes(
        s,
        "EN: All candidates fly the same mass, thrust and conditions with the same thrust-weighted chord; steps 1 and 2 "
        "fly the adopted tip. Step 1 tests airfoils: the measured SC1095 and SC1094 R8 layout stays; NACA 0012 stalls "
        "early, and a thin 8 percent tip section, estimated from Prouty's thickness trends, trims cruise power but "
        "stalls sooner, which costs us the turn margin. Step 2 keeps the planform. Step 3 adopts the UH-60A tip: sweep "
        "moves the normal Mach number to drag divergence, and anhedral earns the measured hover gain of 2 percent "
        "lift at the same main-rotor power. Sources: Bousman 2003 Table 3; Leishman Fig. 7.47; Prouty Figs. 6.18 and "
        "6.28; Sikorsky NASA N88-16659.\n"
        "TR: Tüm adaylar aynı kütle, itki, koşul ve itki ağırlıklı veterle uçuyor; adım 1 ve 2 seçilen ucu kullanıyor. "
        "Adım 1 profilleri deniyor: ölçülmüş SC1095 ve SC1094 R8 dağılımı kalıyor; NACA 0012 erken stall oluyor; "
        "Prouty'nin kalınlık eğilimlerinden tahmin ettiğimiz yüzde 8 kalınlıktaki ince uç kesiti seyir gücünü biraz "
        "düşürüyor ama daha erken stall oluyor, dönüş payını yiyor. Adım 2 planformu koruyor. Adım 3 UH-60A ucunu "
        "seçiyor: süpürme normal Mach'ı sürükleme ıraksamasına indiriyor, anhedral ölçülmüş hover kazancını, "
        "aynı ana rotor gücünde yüzde 2 fazla kaldırmayı getiriyor.",
    )


_TIP_ROWS = (
    ("Straight", "baseline", "—", "Rev3.3"),
    (
        "Tapered planform",
        "hover FM, tip loss",
        "Prouty Fig. 1.27 (2:1 taper gain); Leishman Fig. 6.11",
        "computed (sweep)",
    ),
    (
        "Swept, UH-60A",
        "advancing-blade Mach",
        "20° from 0.929R (Bousman 2003, Table 3)",
        "adopted: M_n computed",
    ),
    (
        "Parabolic PF2",
        "advancing-blade shocks",
        "SA 365 N flight: power -1 to -6 %, hover -3.2 %; ~1° overtwist (Guillet 1984)",
        "mechanism only",
    ),
    (
        "BERP III / IV",
        "retreating stall, transonic",
        "attached flow outboard of notch (Brocklehurst 1990); IV vs III hover power about -5 %, high W/σ "
        "-10-15 %, stall +12 kt; gains mix airfoils, twist, 25° anhedral (Robinson 2008)",
        "proprietary; not separable",
    ),
    (
        "Anhedral",
        "hover FM (vortex miss)",
        "YEH-60B flight: hover +2 % GW at constant MR power, level flight no change (Sikorsky, N88-16659)",
        "adopted: hover credit",
    ),
    (
        "Blue Edge, double swept",
        "BVI noise on approach",
        "noise only: H160 result includes Fenestron and variable NR (Airbus SPN 3684-P-00, p. 7)",
        "rejected: no performance gain",
    ),
    (
        "Ogee, sub-wing",
        "BVI (vortex diffusion)",
        "SILENT §3.1.4, Figs. 3-6 to 3-8 (Edwards & Cox 2002)",
        "mechanism only",
    ),
)


def e04_tip_sources(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Appendix: which tip targets which problem, with the evidence."""
    s = k.slide(
        "Appendix · Tip Families",
        "Each tip family targets one problem; we adopt sweep plus anhedral, both with flight data",
        "Bousman 2003 · Guillet & Philippe 1984 (10th ERF, 94) · Brocklehurst 1990 (NASA NTRS 19900058803) · "
        "Robinson & Brocklehurst 2008 (34th ERF) · NASA N88-16659 · Airbus SPN 3684-P-00 · NASA/CR-2002-211650",
    )
    rows = [["Family", "Problem targeted", "Evidence (source)", "Team 3"]]
    rows += [list(r) for r in _TIP_ROWS]
    k.table(s, 0.83, 1.85, [2.2, 2.2, 5.8, 1.6], rows, size=10, row_h=0.52)
    k.notes(
        s,
        "EN: The table separates evidence from our calculation. Sweep enters our solver through the normal Mach number; "
        "anhedral enters as the measured UH-60A hover gain, 2 percent more lift at the same main-rotor power, with no "
        "credit in forward flight where the flight test saw no difference. BERP gains mix new airfoils, twist and "
        "anhedral on a proprietary blade, so we cannot separate them; Blue Edge targets noise only; PF2, ogee and "
        "sub-wing results stay with their own aircraft.\n"
        "TR: Tablo kanıtı kendi hesabımızdan ayırıyor. Süpürme çözücümüze normal Mach üzerinden giriyor; anhedral, "
        "UH-60A'da ölçülen hover kazancıyla giriyor: aynı ana rotor gücünde yüzde 2 fazla kaldırma; uçuş testinde "
        "fark görülmediği için ileri uçuşta kazanç yok. BERP kazançları yeni profil, twist ve anhedralın karışımı ve "
        "pala tescilli, ayıramıyoruz; Blue Edge yalnız gürültü hedefliyor; PF2, ogee ve sub-wing sonuçları kendi "
        "uçaklarında kalıyor.",
    )


def e05_blade_trace(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Appendix: azimuth trace at 0.9R and mesh convergence."""
    conv = d["blade_study"]["convergence"]
    ref = next(c for c in conv if c["radial"] == 42 and c["azimuth"] == 96)
    s = k.slide(
        "Appendix · Blade Check",
        "The retreating side sets f, the advancing tip sets M; the mesh is converged",
        "rotorcraft.core.blade_study · BET at V_LRC, M1 cruise mass, 1,830 m ISA+15 · Gauss radial, uniform azimuth",
    )
    k.picture(s, figs["blade_trace"], 0.83, 1.85, w=6.6)
    rows = [["Radial × azimuth", "Hover kW", "145 kt kW", "f 145"]]
    for c in conv:
        rows.append(
            [
                f"{c['radial']} × {c['azimuth']}",
                f"{c['hover_kw']:.2f}",
                f"{c['kw_145']:.2f}",
                f"{c['stall_145']:.4f}",
            ]
        )
    k.table(s, 7.75, 1.9, [1.6, 1.05, 1.1, 0.85], rows, size=10.5, row_h=0.32)
    keys = ("hover_kw", "kw_145", "stall_145")
    spread = max(abs(c[k_] / ref[k_] - 1.0) for c in conv for k_ in keys)
    k.text(
        s,
        7.75,
        4.15,
        4.8,
        2.5,
        [
            (
                f"Mesh: every resolution is within {np.ceil(1e4 * spread) / 100:.2f} % of the 42 × 96 baseline "
                "(numerical check, not validation).",
                {"bold": False, "size": 11.5},
            ),
            (
                "Validation against UH-60A flight airloads is not done: the NASA counter data were "
                "downloaded but matching μ, C_T/σ and the measured section loads is the next step.",
                {"bold": False, "size": 11.5},
            ),
        ],
        space_after=6,
    )
    k.notes(
        s,
        "EN: The trace follows one station, 0.9R, around the disk at V_LRC: the angle of attack peaks near 264 degrees "
        "and the stall ratio near 242 degrees, both on the retreating side, the Mach number on the advancing side near 90 degrees; the dashed line "
        "is the tip, which passes the SC1095 drag-divergence Mach. Halving or doubling the radial and azimuthal stations "
        "moves the results by hundredths of a percent, so the discretisation is not a source of error. This is "
        "verification; validation against measured UH-60A airloads remains open.\n"
        "TR: İz, V_LRC'de diskte 0,9R istasyonunu izliyor: hücum açısı 264, stall oranı 242 derece civarında, ikisi de gerileyen tarafta, "
        "Mach ilerleyen tarafta 90 derece civarında tepe yapıyor; kesikli çizgi uç, SC1095'in sürükleme "
        "ıraksama Mach'ını geçiyor. Radyal ve azimut istasyonlarını yarıya indirmek ya da ikiye katlamak sonuçları "
        "yüzdenin yüzde biri düzeyinde (en çok %0,02) değiştiriyor; ayrıklaştırma hata kaynağı değil. Bu doğrulama; ölçülmüş UH-60A "
        "yükleriyle geçerleme açık kaldı.",
    )


def e06_prouty_cards(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Appendix: production rotor data cards."""
    s = k.slide(
        "Appendix · Reference Rotors",
        "Production rotors: twist -6° to -20°, J/(m R²) 0.012-0.018; Team 3 blades near the top",
        "Prouty, Helicopter Performance, Stability, and Control, App. A data cards, printed pp. 684-701 (PDF pp. 1-18) · "
        "tip geometry is not printed on any card",
    )
    rows = [["Type", "b", "R (m)", "σ", "ΩR m/s", "Twist", "Airfoil"]]
    for c in d["prouty_cards"]:
        tip_speed = c["tip_speed"] * (0.3048 if c["us"] else 1.0)
        twist = "n/p" if c["twist_deg"] is None else f"{c['twist_deg']:.1f}°"
        rows.append(
            [
                f"{c['name']} (p. {c['page_printed']})",
                str(c["blades"]),
                f2(c["radius_m"]),
                f"{c['solidity']:.3f}",
                f0(tip_speed),
                twist,
                c["airfoil"],
            ]
        )
    k.table(s, 0.83, 1.8, [1.95, 0.35, 0.6, 0.6, 0.75, 0.65, 2.4], rows, size=8.5, row_h=0.31)
    k.picture(s, figs["prouty_inertia"], 8.25, 1.85, w=4.35)
    k.notes(
        s,
        "EN: The data cards give blade count, radius, solidity, tip speed, twist, airfoil and the rotor polar inertia "
        "of production helicopters; values are transcribed as printed, and the Westland 30 twist is left out because "
        "its sign is not printed. Our six-blade rotor, without tip masses since the course brief struck the §2.5 "
        "droop, has an inertia ratio of 0.0172 against 0.0143 for the UH-60A, near the top of the range.\n"
        "TR: Veri kartları üretim helikopterlerinin pala sayısı, yarıçap, solidity, uç hızı, twist, profil ve rotor "
        "kutupsal ataletini veriyor; değerler basıldığı gibi alındı, Westland 30'un twist'i işareti basılmadığı için "
        "alınmadı. Ders brief'i §2.5 droop şartını çıkardığı için uç kütlesiz kalan altı palalı rotorumuz "
        "0,0172 atalet oranında; UH-60A'nınki 0,0143, yani aralığın üst ucundayız.",
    )
