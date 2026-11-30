"""Deck slides 1-11: review response, requirements, configuration, mass and drive."""

from pathlib import Path
from typing import Any

from pptx.enum.text import PP_ALIGN

from rotorcraft.app.deck_content import f0, f1, f2, panel
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit

__all__ = ["SLIDES_A"]

Data = dict[str, Any]
Figs = dict[str, Path]


def s01_title(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Title slide."""
    s = k.title_slide()
    k.text(s, 1.0, 2.2, 11.33, 0.7, ["Offshore Rotorcraft Design"], size=32, align=PP_ALIGN.CENTER)
    k.text(
        s,
        1.0,
        2.95,
        11.33,
        0.45,
        ["Preliminary Design Review · Rev. 3 · Team 3"],
        size=18,
        bold=False,
        color=GREY,
        align=PP_ALIGN.CENTER,
    )
    k.picture(s, assets / "render_assembled.jpg", 4.19, 3.5, h=2.9)
    k.text(
        s,
        1.0,
        6.6,
        11.33,
        0.4,
        ["ITU · UUM 527E Rotorcraft Design · 30 November 2026"],
        size=13,
        align=PP_ALIGN.CENTER,
    )
    k.notes(
        s,
        "EN: Rev. 3 answers the four comments from the last review and adds every Design Brief item that was "
        "still missing. All numbers come from the rotorcraft Python package on GitHub (python -m rotorcraft.app.cli all).\n"
        "TR: Rev. 3 son incelemedeki dört hoca notunu yanıtlıyor ve brief'te eksik kalan maddeleri ekliyor. "
        "Tüm sayılar GitHub'daki rotorcraft Python paketinden geliyor.",
    )


def s02_response(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Answers to the instructor's comments."""
    fr = d["mass"]["fractions"]
    s = k.slide(
        "Review Response",
        "Each instructor comment is answered with a calculation",
        "Instructor notes, 26 Nov review · Team 3 package rotorcraft v0.3",
    )
    rows = [
        ["Comment", "What we did", "Result", "Slide"],
        [
            "~25 % weight: drive system weight and share",
            "Corrected NDARC AFDD82/83 (MCP, hp/rpm, x_hub = 10.2 m); lecture regression; two denominators",
            f"Drive {f0(fr['ndarc_drive']['kg'])} kg; drive + engines = {f1(fr['ndarc_propulsion']['pct_mgw'])} % MGW, {f1(fr['ndarc_propulsion']['pct_empty'])} % empty",
            "9",
        ],
        [
            "Gearbox number",
            "Drive layout drawn with speed and torque at each box",
            "3 gearboxes (MGB, IGB, TGB) + 2 shafts; NDARC N_gb = 3",
            "10",
        ],
        [
            "Numerical weight check",
            "12 groups re-summed, RFP empty-weight definition, AFDD cross-check, CG of every item",
            f"{f2(d['empty_kg'])} + {f2(d['payload_m1_kg'])} + {f2(d['m1']['fuel_kg'])} = {f2(d['mgw_kg'])} kg",
            "8",
        ],
        [
            "Re-evaluate the fuel calculation",
            "Fuel model vs lecture SFC; V_BE, V_BR, V_LRC per RFP; fuel-flow and wind sensitivity",
            "M2 reserve +1.8 kg is lost at +0.1 % fuel flow; V_LRC = 154 kt exceeds static stall",
            "11-13",
        ],
    ]
    k.table(s, 0.83, 1.95, [2.6, 4.2, 4.2, 0.7], rows, size=12, row_h=0.62)
    k.text(
        s,
        0.83,
        5.35,
        11.7,
        1.2,
        [
            ("Added from the Design Brief", {"size": 14, "color": GREY}),
            (
                "Table XX in SI and US units · mission cost factors and fleet · V_LRC check · yaw at minimum and maximum weight · "
                "flapping demand · CAT A energy screen · rotor inertia and 1-s droop · fan plot",
                {"size": 14, "bold": False},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The four comments from the last review are listed with what we changed and the resulting number. "
        "The fuel comment led to the most important finding: Mission 2 closes with only 1.8 kg spare, so the fuel model "
        "accuracy now drives the passenger count.\n"
        "TR: Son incelemedeki dört not, yaptığımız iş ve çıkan sayı ile birlikte. Yakıt notu en önemli bulguyu verdi: "
        "M2 yalnız 1,8 kg payla kapanıyor; yakıt modelinin doğruluğu yolcu sayısını belirliyor.",
    )


def s03_compliance(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Design Brief compliance matrix."""
    y, o = d["yaw"], d["oei"]
    cap = [0.75 * t["capacity_n"] for t in y["tails"]]
    s = k.slide(
        "Design Brief",
        "Every RFP requirement is met or has a sized fix, except the thin M2 margin",
        "Bell/VFS 44th SDC RFP Rev. 2 §§2.2-2.5, DDN 1-6, Table XX",
    )
    rows = [
        ["Requirement (RFP)", "Required", "Team 3", "Status", "Slide"],
        [
            "D-value, rotors turning (§2.2)",
            "≤ 20.88 m",
            f"{f2(d['turning_d_value_m'])} m (Ø3.30) / 20.09 m (Ø3.38)",
            "Met",
            "5, 20",
        ],
        [
            "Mass on FPSO deck (§2.2)",
            "≤ 12,000 kg",
            f"{f0(d['m1']['deck_kg'])} / {f0(d['m2']['deck_kg'])} kg",
            "Met",
            "11",
        ],
        [
            "M1: 16 pax, 193 km, no refuel (§2.3)",
            "sets MGW",
            f"MGW {f1(d['mgw_kg'])} kg, reserve 0.0 kg",
            "Met",
            "7, 11",
        ],
        [
            "M2: 362 km, full tanks (§2.3)",
            "max pax",
            f"{d['m2']['pax']} pax, reserve +{f1(d['m2']['margin_kg'])} kg",
            "Met, thin",
            "11-13",
        ],
        [
            "Cruise at V_LRC (§2.3)",
            "V_LRC",
            "135 KTAS cap; V_LRC 154 kt has f > 1",
            "Deviation, justified",
            "13",
        ],
        [
            "Yaw, 35 kt any direction, min/max GW (§2.4)",
            "margin ≥ 0",
            f"35 kt +{(cap[1] - y['mgw']['worst_n'][-1]) / 1000:.2f} / +{(cap[1] - y['low']['worst_n'][-1]) / 1000:.2f} kN; calm {(cap[1] - y['mgw']['worst_n'][0]) / 1000:+.2f} kN",
            "Ø3.38 m closes",
            "19-20",
        ],
        [
            "Cyclic / flapping authority, CG range (§2.4)",
            "show authority",
            f"demand {f1(d['flapping']['aft_deg'])}° aft, {f1(d['flapping']['lateral_deg'])}° lateral",
            "Met (stops ±10°)",
            "21",
        ],
        [
            "OEI at FPSO: LDP, sink ≤ 0.9144 m/s (§2.4)",
            "safe landing",
            f"NR ≥ {100 * o['landing']['m1']['nr_min']:.1f} %, touchdown 0.75 m/s",
            "Met (screen)",
            "23",
        ],
        [
            "1-s droop after OEI in TOP climb (§2.5)",
            "NR ≥ 90 %",
            f"{100 * o['droop']['k3'][-1]:.1f} % (Ω³ load); {100 * o['droop']['k0'][-1]:.1f} % frozen power",
            "Marginal",
            "24",
        ],
        [
            "Fleet and mission cost factors (§2.4)",
            "table",
            f"{d['fleet']['calm']['aircraft']} aircraft, {f0(d['fleet']['calm']['fuel_per_day_kg'])} kg fuel/day",
            "Met",
            "27",
        ],
        ["Table XX, SI and US units", "table", "15 items incl. blade inertia and c_e", "Met", "28"],
    ]
    k.table(
        s, 0.83, 1.9, [3.9, 1.35, 4.2, 1.6, 0.65], rows, size=11, row_h=0.4, tint_rows=(4, 5, 9)
    )
    k.notes(
        s,
        "EN: The matrix maps each 'shall' of the RFP to our number. Three rows need attention: the Mission 2 margin "
        "is thin, cruise is capped at 135 KTAS instead of V_LRC because the retreating blade would exceed the static "
        "stall limit, and the light-wind yaw case needs the 3.38 m tail rotor.\n"
        "TR: Matris RFP'deki her 'shall' maddesini sayımızla eşleştiriyor. Üç satır dikkat istiyor: M2 payı ince, seyir "
        "V_LRC yerine 135 KTAS'ta çünkü gerileyen pal statik stall sınırını aşıyor ve hafif rüzgârda yaw için 3,38 m kuyruk rotoru gerekiyor.",
    )


def s04_configuration(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 1: configuration choice (gearbox wording corrected)."""
    s = k.slide(
        "DDN 1 · Configuration",
        "A conventional twin with one main and one tail rotor fits the mission best",
        "Course notes 1 (Introduction) pp. 24, 27 · first progress review matrix",
    )
    rows = [
        ["Criterion", "Conv.", "Tandem", "Tilt", "Comp."],
        ["Fits the 20.88 m rotating envelope", "0", "0", "-1", "0"],
        ["M2 cruise potential", "0", "0", "+1", "+1"],
        ["Category A / OEI precedent", "+1", "+1", "0", "0"],
        ["16 seats within the mass budget", "+1", "+1", "0", "0"],
        ["Technology maturity", "+1", "+1", "-1", "-1"],
        ["Cost and maintenance simplicity", "+1", "0", "-1", "-1"],
        ["Daily cycle speed", "0", "0", "+1", "+1"],
        ["Unweighted total", "+4", "+3", "-1", "0"],
    ]
    k.table(
        s,
        0.83,
        1.95,
        [3.4, 0.75, 0.85, 0.7, 0.8],
        rows,
        size=12,
        row_h=0.38,
        bold_rows=(8,),
        tint_rows=(8,),
    )
    k.picture(s, assets / "notes_configurations_p27.png", 7.6, 1.95, w=4.9)
    k.text(
        s,
        0.83,
        5.55,
        11.7,
        1.2,
        [
            (
                "Precedent: AW189, H175, H225, Bell 525 and S-92A fly this role with this layout.",
                {"bold": False},
            ),
            (
                "Drive path (corrected): one main gearbox combines both engines; the tail drive runs through an intermediate "
                "and a tail gearbox, three gearboxes in total (slide 10).",
                {"bold": False},
            ),
            (
                "Known penalty: the tail rotor takes about 10 % of hover power (233 kW of 2,467 kW in our model).",
                {"bold": False},
            ),
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: Scores are team judgement (+1/0/-1), so we read them as a ranking. The last review flagged our phrase "
        "'one gearbox'; the correct statement is one main gearbox plus an intermediate and a tail gearbox.\n"
        "TR: Puanlar ekip kararı, sıralama olarak okunmalı. Geçen incelemede 'one gearbox' ifadesi işaretlenmişti; doğrusu "
        "bir ana dişli kutusu artı ara ve kuyruk dişli kutusu, toplam üç kutu.",
    )


def s05_benchmarks(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Benchmarks and the first geometry."""
    s = k.slide(
        "Configuration",
        "Five offshore references bound the main rotor below about 17.3 m",
        "EASA TCDS and OEM data: AW189, EC175B, Bell 525, EC225, S-92A · D-value as published",
    )
    k.picture(s, figs["benchmark"], 0.83, 1.95, w=6.9)
    panel(
        k,
        s,
        8.1,
        1.95,
        4.4,
        ["dvalue", "kd", "dl"],
        [
            "ℓ_TR main-tail hub distance 10.20 m",
            "R_TR tail radius, y_TR offset 0.25 m",
            "DL disk loading; refs 42.9-54.1 kg/m²",
        ],
        f"Team 3 sits on the heavy side of the trend: D = {f2(d['turning_d_value_m'])} m with a "
        f"{f2(20.88 - d['turning_d_value_m'])} m margin, DL = {f1(d['hover']['disk_loading_kg_m2'])} kg/m².",
    )
    k.notes(
        s,
        "EN: Across the five references the rotating length is 1.21 times the main rotor diameter, so the deck limit "
        "caps the diameter near 17.3 m. Our D-value uses the real stations instead of the ratio.\n"
        "TR: Beş emsalde dönen boy ana rotor çapının 1,21 katı; güverte sınırı çapı ~17,3 m'de kesiyor. Kendi D-value "
        "değerimiz oran yerine gerçek istasyonlardan hesaplandı.",
    )


def s06_conditions(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the calculation chain and the fixed conditions."""
    s = k.slide(
        "Method",
        "Every result uses one chain of models and one set of conditions",
        "Design Brief §§2.2-2.5 · rotorcraft.core (atmosphere, hover, forward, aircraft, mission, sizing)",
    )
    steps = [
        "Requirements",
        "Benchmarks",
        "Mass loop\n(MGW)",
        "Mission fuel\nM1 / M2",
        "Main rotor\nBEMT / BET",
        "Tail rotor\nyaw sweep",
        "Checks\nCG, OEI, deck",
    ]
    for i, label in enumerate(steps):
        k.box(s, 0.83 + i * 1.7, 1.95, 1.45, 0.75, label, size=12)
        if i:
            k.arrow(s, 0.83 + i * 1.7 - 0.25, 2.33, 0.83 + i * 1.7, 2.33)
    k.text(
        s,
        0.83,
        2.8,
        11.7,
        0.3,
        ["↺ the mass loop repeats until the M1 reserve margin is zero"],
        size=12,
        bold=False,
        color=GREY,
    )
    common = {"size": 11.0, "row_h": 0.3}
    k.table(
        s,
        0.83,
        3.25,
        [1.6, 2.2],
        [
            ["Atmosphere, mission", ""],
            ["Atmosphere", "ISA+15 °C"],
            ["Hover", "SL, OGE, ρ = 1.164"],
            ["Cruise", "1,830 m, ≤ 135 KTAS"],
            ["FPSO stop", "15 min at 10 % MCP"],
            ["Reserve", "50 km + 30 min, 915 m"],
            ["Take-off / landing", "1 min AEO TOP each"],
        ],
        **common,
    )  # type: ignore[arg-type]
    k.table(
        s,
        4.85,
        3.25,
        [1.6, 2.2],
        [
            ["Masses, airframe", ""],
            ["Crew", "2 × 90.7 kg"],
            ["Passenger + bag", "115.6 kg"],
            ["Empty mass", "12 groups + gear 4.0 % MGW"],
            ["Drag area f", "3.4 m² (assumed)"],
            ["Download", "3 % W in hover"],
            ["Fuel flow", "95 + 0.29 P kg/h"],
        ],
        **common,
    )  # type: ignore[arg-type]
    k.table(
        s,
        8.87,
        3.25,
        [1.6, 2.1],
        [
            ["Rotor, engine", ""],
            ["Tip speed", "213 m/s (248 rpm)"],
            ["Root cut-out", "0.20 R, Prandtl loss"],
            ["Stall screen", "static C_l,max(M)"],
            ["Drive, accessories", "η = 0.97, 45 kW"],
            ["Tail rotor", "(C_T/σ)max 0.12, η 0.75"],
            ["Engine", "2 × CT7-8A6, −4.5 %, 0.96"],
        ],
        **common,
    )  # type: ignore[arg-type]
    k.equations(s, 0.83, 5.85, ["rho"], size=15)
    k.text(
        s,
        5.2,
        5.9,
        7.3,
        0.9,
        [
            "Three inputs are assumed single numbers (f, tail η, section polar); slide 30 shows what each can move."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The chain on top is the order of the work; the three tables are the fixed conditions. Performance is at "
        "ISA+15 everywhere, as the RFP requires.\n"
        "TR: Üstteki zincir iş sırası, tablolar sabit koşullar. RFP'nin istediği gibi tüm performans ISA+15'te.",
    )


def s07_closure(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """MGW closure."""
    h = d["closure_history"]
    s = k.slide(
        "Mass Closure",
        f"The gross mass converges to {f1(d['mgw_kg'])} kg in seven fixed-point steps",
        "rotorcraft.core.sizing (Brent root on the M1 reserve) · RFP §2.3",
    )
    k.picture(s, figs["closure"], 0.83, 1.95, w=6.9)
    panel(
        k,
        s,
        8.1,
        1.95,
        4.4,
        ["mto", "margin", "fixed", "gear"],
        [
            "m_E grows with MGW through the gear fraction",
            "payload: 2 × 90.7 + 16 × 115.6 = 2,031 kg",
        ],
        f"The zero-fuel mass is already {f0(d['empty_kg'] + d['payload_m1_kg'])} kg. The shortfall falls "
        f"{f0(-h[0][1])} → {f0(-h[1][1])} → {f0(-h[2][1])} kg; Brent's method gives the same root.",
        eq_size=14,
    )
    k.notes(
        s,
        "EN: Starting at 9.1 t, each step adds the M1 fuel shortfall to the gross mass; because the gear scales with "
        "MGW the empty mass grows too. The iteration settles on the same value as the root finder.\n"
        "TR: 9,1 t'dan başlayınca her adım M1 yakıt eksiğini brüt kütleye ekliyor; iniş takımı MGW ile büyüdüğü için boş "
        "kütle de artıyor. İterasyon kök bulucu ile aynı değere oturuyor.",
    )


def s08_weights(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Numerical weight check (instructor comment)."""
    m = d["mass"]
    s = k.slide(
        "Weight Check",
        "The twelve groups add up to the empty mass and close MGW exactly",
        "Team estimate per group · AFDD equations: Johnson, NDARC Theory §19-7 · RFP Table XX note 2",
    )
    rows = [["Empty-mass group", "kg", "% empty", "x (m)"]]
    for g in sorted(m["groups"], key=lambda g: -g["mass_kg"]):
        rows.append(
            [g["name"], f1(g["mass_kg"]), f1(100 * g["mass_kg"] / d["empty_kg"]), f2(g["x_m"])]
        )
    rows.append(["Empty mass", f2(d["empty_kg"]), "100.0", ""])
    k.table(
        s,
        0.83,
        1.9,
        [3.9, 0.9, 0.9, 0.8],
        rows,
        size=10.5,
        row_h=0.32,
        bold_rows=(13,),
        tint_rows=(13,),
    )
    k.equations(s, 7.75, 1.95, ["me", "cg"], size=14)
    k.text(
        s,
        7.75,
        3.45,
        4.8,
        1.1,
        [
            ("Closure check, Mission 1", {"size": 13, "color": GREY}),
            (
                f"{f2(d['empty_kg'])} + {f2(d['payload_m1_kg'])} + {f2(d['m1']['fuel_kg'])}",
                {"size": 14},
            ),
            (
                f"= {f2(d['mgw_kg'])} kg  (empty / MGW = {d['empty_kg'] / d['mgw_kg']:.3f})",
                {"size": 14},
            ),
        ],
    )
    afdd = [
        ["AFDD cross-check", "Team", "AFDD"],
        ["Main rotor blades + hub", "880", f0(m["afdd_blades_kg"] + m["afdd_hub_kg"])],
        ["Drive (MGB, shafts, brake)", "625", f0(m["drive"]["x_hub_10_20"]["total_kg"])],
    ]
    k.table(s, 7.75, 4.75, [2.6, 0.9, 0.9], afdd, size=11, row_h=0.32)
    k.text(
        s,
        7.75,
        5.85,
        4.8,
        0.9,
        [
            "Open: the drive group is the one estimate AFDD contradicts (slide 9); the 165 kg allowance must not double-count kits."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: This is the numerical weight check the instructor asked for. Group masses are team estimates, the gear "
        "is 4.0 % of MGW. The arithmetic closes to the gram; the open point is the drive group.\n"
        "TR: Hocanın istediği sayısal ağırlık kontrolü. Grup kütleleri ekip tahmini, iniş takımı MGW'nin %4,0'ı. "
        "Aritmetik tam kapanıyor; açık nokta aktarma grubu.",
    )


def s09_propulsion(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Propulsion-group fraction against the lecture's 25 %."""
    fr, dr = d["mass"]["fractions"], d["mass"]["drive"]["x_hub_10_20"]
    s = k.slide(
        "Propulsion Weight",
        "With the NDARC drive, propulsion is 16 % of MGW, below the ~25 % mean",
        "Rotorcraft Propulsion - Engines pp. 1, 7-9 · Johnson, NDARC Appendix A §29-7.4 (AFDD82/83)",
    )
    k.picture(s, figs["propulsion"], 0.83, 1.9, w=5.9)
    k.equations(s, 0.83, 5.72, ["afdd83", "afdd82"], size=12, gap=0.08)
    rows = [["Item", "kg", "% empty", "% MGW"]] + [
        [n, f0(fr[key]["kg"]), f1(fr[key]["pct_empty"]), f1(fr[key]["pct_mgw"])]
        for n, key in (
            ("Team drive budget", "team_drive"),
            ("NDARC drive", "ndarc_drive"),
            ("Team drive + engines", "team_propulsion"),
            ("NDARC drive + engines", "ndarc_propulsion"),
        )
    ]
    k.table(s, 7.4, 1.95, [2.4, 0.7, 0.85, 0.85], rows, size=11, row_h=0.32, tint_rows=(4,))
    k.text(
        s,
        7.4,
        3.65,
        5.1,
        0.6,
        [
            f"NDARC: {f0(dr['gearbox_kg'])} kg boxes + rotor shafts, {f0(dr['shafts_kg'])} kg shafts, "
            f"{f0(dr['brake_kg'])} kg brake (P = AEO MCP 3,183 kW, 21,945 → 248 rpm, N_gb = 3)"
        ],
        size=11,
        bold=False,
        color=GREY,
    )
    k.equations(s, 7.4, 4.35, ["lecture_tx", "fraction"], size=13)
    k.text(
        s,
        7.4,
        5.55,
        5.1,
        1.2,
        [
            "Lecture regression gives 1,010 kg, within 1 % of NDARC: our 625 kg drive budget is the outlier, "
            "not the propulsion total."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The lecture quotes about 25 % for engines, transmission, gearboxes and lubricants without a denominator, "
        "so we show both. The corrected NDARC drive is 1,020 kg; with the 650 kg engine group the propulsion share is "
        "16.1 % of MGW or 23.8 % of empty mass. The 25 Nov value 1,137 kg used TOP power and a wrong shaft term.\n"
        "TR: Ders notu motor, transmisyon, dişli kutuları ve yağlayıcılar için paydasız ~%25 veriyor; iki oranı birden "
        "gösteriyoruz. Düzeltilmiş NDARC aktarma 1.020 kg; 650 kg motor grubu ile tahrik payı MGW'nin %16,1'i, boş kütlenin "
        "%23,8'i. 25 Kasım'daki 1.137 kg TOP gücü ve hatalı mil terimiyle bulunmuştu.",
    )


def s10_drivetrain(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Drive train with three gearboxes."""
    t = d["drivetrain"]
    s = k.slide(
        "Drive Train",
        "Three gearboxes carry the power: MGB, intermediate and tail gearbox",
        "NDARC Table 29-13 (N_gb, N_ds) · EASA CT7 TCDS (output speed) · Propulsion notes p. 8",
    )
    for i, y in enumerate((2.15, 3.85)):
        k.box(s, 0.83, y, 1.7, 0.8, f"CT7-8A6 #{i + 1}\n{f0(t['engine_rpm'])} rpm", size=12)
        k.box(s, 2.85, y + 0.12, 1.25, 0.56, "freewheel", size=11)
        k.arrow(s, 2.53, y + 0.4, 2.85, y + 0.4)
        k.arrow(s, 4.1, y + 0.4, 4.55, 3.3 + (0.0 if i == 0 else 0.4))
    k.box(s, 4.55, 2.95, 1.9, 1.15, f"MGB\n{t['ratio_main']:.1f} : 1", fill=ORANGE, size=14)
    k.box(s, 4.55, 1.95, 1.9, 0.55, "Main rotor 248 rpm", size=12)
    k.arrow(s, 5.5, 2.95, 5.5, 2.5)
    k.box(s, 6.9, 3.2, 1.3, 0.65, "shaft 1", size=11)
    k.box(s, 8.5, 3.15, 1.2, 0.75, "IGB", fill=TEAL, color=NAVY, size=13)
    k.box(s, 9.95, 3.2, 1.3, 0.65, "shaft 2", size=11)
    k.box(s, 11.45, 3.15, 1.1, 0.75, "TGB", fill=TEAL, size=13)
    k.box(s, 11.25, 1.95, 1.5, 0.55, "Tail rotor 1,200 rpm", size=11)
    for a, b in ((6.45, 6.9), (8.2, 8.5), (9.7, 9.95), (11.25, 11.45)):
        k.arrow(s, a, 3.52, b, 3.52)
    k.arrow(s, 12.0, 3.15, 12.0, 2.5)
    rows = [
        ["Station", "Speed (rpm)", "Torque (kN m)"],
        [
            "Engine output, each (AEO MCP)",
            f0(t["engine_rpm"]),
            f2(t["engine_torque_mcp_nm"] / 1000),
        ],
        [
            "Mast, AEO MCP / TOP",
            "248",
            f"{t['mast_torque_mcp_nm'] / 1000:.0f} / {t['mast_torque_top_nm'] / 1000:.0f}",
        ],
        ["Tail rotor (hover, 233 kW)", "1,200", f2(233.4 / (1200 * 3.14159265 / 30))],
    ]
    k.table(s, 0.83, 5.05, [3.1, 1.3, 1.4], rows, size=11, row_h=0.32, right_cols=(1, 2))
    k.equations(s, 7.0, 5.1, ["torque", "mast_q"], size=14)
    k.notes(
        s,
        "EN: The last review asked for the gearbox number. Our drive has three gearboxes: the main gearbox that "
        "combines both engines through freewheel units, an intermediate gearbox at the tail-boom bend and the tail gearbox; "
        "two intermediate shafts connect them. These are the N_gb = 3 and N_ds = 2 inputs of the NDARC weight equation. "
        "Stage count and ratios inside the MGB are detail design.\n"
        "TR: Geçen incelemede kutu sayısı sorulmuştu. Aktarmada üç dişli kutusu var: iki motoru serbest tekerlekler "
        "üzerinden birleştiren ana kutu, kuyruk bumu kıvrımındaki ara kutu ve kuyruk kutusu; iki ara mil bunları bağlıyor. "
        "NDARC ağırlık denklemindeki N_gb = 3 ve N_ds = 2 bunlar. MGB içindeki kademe sayısı detay tasarım.",
    )


def s11_mission(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Mission profile and fuel ledger."""
    m1, m2 = d["m1"], d["m2"]
    s = k.slide(
        "Mission Fuel",
        "Both missions land on the FPSO 2 t below the deck limit; M2 sizes the tank",
        "RFP §2.3 segment list · rotorcraft.core.mission ledger (13 segments, mid-mass iteration)",
    )
    k.picture(s, figs["mission"], 0.83, 1.9, w=6.8)
    rows = [
        ["Fuel and mass (kg)", "M1 · 16 pax", f"M2 · {m2['pax']} pax"],
        ["Loaded at take-off", f1(m1["fuel_kg"]), f1(m2["fuel_kg"])],
        ["Trip (11 segments)", f1(m1["trip_kg"]), f1(m2["trip_kg"])],
        ["Alternate 50 km at V_BR", f1(m1["alternate_kg"]), f1(m2["alternate_kg"])],
        ["Final reserve 30 min at V_BE", f1(m1["final_kg"]), f1(m2["final_kg"])],
        ["Spare after reserves", f1(abs(m1["margin_kg"])), f"+{f1(m2['margin_kg'])}"],
        ["FPSO touchdown mass", f0(m1["deck_kg"]), f0(m2["deck_kg"])],
        ["Block time (min)", f1(m1["trip_time_s"] / 60), f1(m2["trip_time_s"] / 60)],
    ]
    k.table(s, 7.85, 1.95, [2.55, 1.05, 1.05], rows, size=11, row_h=0.31, tint_rows=(5,))
    k.equations(s, 7.85, 4.6, ["burn", "ff", "roc"], size=14)
    k.notes(
        s,
        "EN: Each segment burns fuel at the power of its mid-mass; the next segment starts from the new mass. M1 closes "
        "with zero spare because it sized MGW; M2 closes with 10 passengers and 1.8 kg spare.\n"
        "TR: Her bölüm orta kütlesindeki güçle yakıt yakıyor, sonraki bölüm yeni kütleden başlıyor. M1 MGW'yi "
        "belirlediği için sıfır payla, M2 10 yolcu ve 1,8 kg payla kapanıyor.",
    )


SLIDES_A = [
    s01_title,
    s02_response,
    s03_compliance,
    s04_configuration,
    s05_benchmarks,
    s06_conditions,
    s07_closure,
    s08_weights,
    s09_propulsion,
    s10_drivetrain,
    s11_mission,
]
