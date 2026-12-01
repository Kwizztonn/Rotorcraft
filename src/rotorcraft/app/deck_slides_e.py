"""Rev3.1 slides: AFDD inputs, blade planform / tip / airfoil revision and its appendix."""

from pathlib import Path
from typing import Any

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
    MR_BLADES,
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
    inp, dy = d["mass"]["inputs"], d["dynamics"]
    s_body = inp["body_wetted_m2"] + inp["sponson_wetted_m2"]
    fixed = (AFDD_COCKPIT_CONTROLS_LB + AFDD_AFCS_LB + AFDD_HYDRAULIC_EQUIPMENT_LB) * KG_PER_LB
    s = k.slide(
        "Weight Check",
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
            f"2 × {f0(TANK_DESIGN_CAPACITY_L / 2)} L; K0 150 lb, K1 2",
            "NDARC typical",
        ],
        ["Cockpit, AFCS, hyd. equipment", f"{f0(fixed)} kg", "Table 19-20 mid"],
        [
            "Tip masses",
            f"{MR_BLADES} × {f1(dy['tip_mass_kg'])} kg",
            f"droop, slide {pg(d, 's24_inertia')}",
        ],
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
    k.picture(s, figs["tip_shapes"], 0.83, 1.85, w=7.3)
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
    adopted, swept = _cand(d, "Straight tip"), _cand(d, "20° sweep")
    sur = _cand(d, "Surrogate")
    s = k.slide(
        "Blade Design · Team 3",
        f"Measured airfoils add {f0(adopted['kw_lrc'] - sur['kw_lrc'])} kW at V_LRC; a 20° swept tip brings the "
        "tip below M_dd",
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
        size=10,
        row_h=0.33,
        tint_rows=(3, 6, 8),
    )
    k.text(
        s,
        8.75,
        1.9,
        3.9,
        4.9,
        [
            ("Decision", {"size": 12.5, "color": GREY}),
            (
                "Adopted: UH-60A airfoil layout (sourced), -18° / 0.68 planform, straight tip.",
                {"bold": False, "size": 11},
            ),
            (
                f"Priority candidate: 20° sweep from 0.93R. M_n {swept['mach_n_lrc']:.3f} clears M_dd, "
                f"{f0(adopted['kw_lrc'] - swept['kw_lrc'])} kW less at V_LRC: below the wave-drag law's "
                "uncertainty, and a.c. shift and pitch-link load need C_m data (PF2: ~1° blade overtwist).",
                {"bold": False, "size": 11},
            ),
            (
                f"Anhedral 20°: tip droop {f2(_cand(d, '20° anhedral')['droop_m'])} m; hover gain not modelled "
                "(Sikorsky UH-60A: +2 % TOGW).",
                {"bold": False, "size": 11},
            ),
            ("Model reach", {"size": 12.5, "color": GREY}),
            (
                f"Resolved: {bs['capability']['resolved']}. Not resolved: {bs['capability']['not_resolved']}.",
                {"bold": False, "size": 10},
            ),
        ],
        space_after=4,
    )
    k.notes(
        s,
        "EN: All candidates fly the same mass, thrust and conditions with the same thrust-weighted chord. Step 1 replaces "
        "the surrogate polar by the measured SC1095 and SC1094 R8 data: the stall ratio rises and the tip passes the "
        "measured drag-divergence Mach at V_LRC. Step 2 shows the planform choice is unchanged. Step 3 shows that a 20 "
        "degree swept tip, the UH-60A geometry, moves the normal Mach number below drag divergence; the power gain is "
        "small and inside the uncertainty of our wave-drag law, and the aerodynamic-centre shift needs pitching-moment "
        "data, so it stays the priority candidate. Sources: Bousman 2003 Table 3; Guillet and Philippe 1984 page 94-4.\n"
        "TR: Tüm adaylar aynı kütle, itki, koşul ve itki ağırlıklı veterle uçuyor. Adım 1 yaklaşık poların yerine "
        "ölçülmüş SC1095 ve SC1094 R8 verisini koyuyor: stall oranı artıyor ve uç V_LRC'de ölçülmüş sürükleme ıraksama "
        "Mach'ını geçiyor. Adım 2 planform seçiminin değişmediğini gösteriyor. Adım 3: UH-60A geometrisindeki 20 derece "
        "süpürmeli uç normal Mach'ı sürükleme ıraksamasının altına indiriyor; güç kazancı küçük ve dalga sürüklemesi "
        "yasamızın belirsizliği içinde, aerodinamik merkezin kayması yunuslama momenti verisi istiyor; öncelikli aday "
        "olarak kalıyor. Kaynak: Bousman 2003 Tablo 3; Guillet ve Philippe 1984 s. 94-4.",
    )


_TIP_ROWS = (
    ("Straight", "baseline", "—", "adopted"),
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
        "computed: M_n",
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
        "attached flow outboard of notch (Brocklehurst 1990); IV vs III hover > +5 %, high W/σ "
        "-10-15 % power (Robinson 2008)",
        "mechanism only",
    ),
    (
        "Anhedral",
        "hover FM (vortex miss)",
        "UH-60A tip caps: +2 % TOGW, -2 dB hover noise (Sikorsky, NASA N88-16659)",
        "geometry only",
    ),
    (
        "Blue Edge, double swept",
        "BVI noise on approach",
        "H160 result includes Fenestron and variable NR (Airbus SPN 3684-P-00, p. 7)",
        "mechanism only",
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
        "Each tip family targets one problem; only sweep has a model we can trust here",
        "Bousman 2003 · Guillet & Philippe 1984 (10th ERF, 94) · Brocklehurst 1990 (NASA NTRS 19900058803) · "
        "Robinson & Brocklehurst 2008 (34th ERF) · NASA N88-16659 · Airbus SPN 3684-P-00 · NASA/CR-2002-211650",
    )
    rows = [["Family", "Problem targeted", "Evidence (source)", "Team 3"]]
    rows += [list(r) for r in _TIP_ROWS]
    k.table(s, 0.83, 1.85, [2.2, 2.2, 5.8, 1.6], rows, size=10, row_h=0.52)
    k.notes(
        s,
        "EN: The table separates evidence from our calculation. Only the swept tip enters our solver, through the normal "
        "Mach number; PF2, BERP, anhedral, Blue Edge, ogee and sub-wing results come from their own blades and aircraft "
        "and are not transferred to ours. The H160 noise result belongs to the whole aircraft, not to the blade alone.\n"
        "TR: Tablo kanıtı kendi hesabımızdan ayırıyor. Çözücümüze yalnız süpürmeli uç normal Mach üzerinden giriyor; "
        "PF2, BERP, anhedral, Blue Edge, ogee ve sub-wing sonuçları kendi pala ve uçaklarına ait, bizimkine "
        "aktarılmıyor. H160 gürültü sonucu yalnız palaya değil, tüm uçağa ait.",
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
    spread = max(abs(c["kw_145"] - ref["kw_145"]) for c in conv) / ref["kw_145"]
    k.text(
        s,
        7.75,
        4.15,
        4.8,
        2.5,
        [
            (
                f"Mesh: every resolution is within {100 * spread:.3f} % of the 42 × 96 baseline at 145 KTAS "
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
        "EN: The trace follows one station, 0.9R, around the disk at V_LRC: the angle of attack and the stall ratio peak "
        "on the retreating side near 270 degrees, the Mach number on the advancing side near 90 degrees; the dashed line "
        "is the tip, which passes the SC1095 drag-divergence Mach. Halving or doubling the radial and azimuthal stations "
        "moves the results by hundredths of a percent, so the discretisation is not a source of error. This is "
        "verification; validation against measured UH-60A airloads remains open.\n"
        "TR: İz, V_LRC'de diskte 0,9R istasyonunu izliyor: hücum açısı ve stall oranı gerileyen tarafta 270 derece "
        "civarında, Mach ilerleyen tarafta 90 derece civarında tepe yapıyor; kesikli çizgi uç, SC1095'in sürükleme "
        "ıraksama Mach'ını geçiyor. Radyal ve azimut istasyonlarını yarıya indirmek ya da ikiye katlamak sonuçları "
        "yüzde binde birler düzeyinde değiştiriyor; ayrıklaştırma hata kaynağı değil. Bu doğrulama; ölçülmüş UH-60A "
        "yükleriyle geçerleme açık kaldı.",
    )


def e06_prouty_cards(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Appendix: production rotor data cards."""
    s = k.slide(
        "Appendix · Reference Rotors",
        "Production rotors: twist -6° to -20°, J/(m R²) 0.012-0.018; Team 3 blades sit with the UH-60A",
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
        "its sign is not printed. Our six-blade rotor without tip masses has the same inertia ratio as the UH-60A; the "
        "tip masses for the RFP droop put it at the top of the range.\n"
        "TR: Veri kartları üretim helikopterlerinin pala sayısı, yarıçap, solidity, uç hızı, twist, profil ve rotor "
        "kutupsal ataletini veriyor; değerler basıldığı gibi alındı, Westland 30'un twist'i işareti basılmadığı için "
        "alınmadı. Uç kütlesiz altı palalı rotorumuz UH-60A ile aynı atalet oranında; RFP düşüşü için konan uç kütleleri "
        "onu aralığın üst ucuna taşıyor.",
    )
