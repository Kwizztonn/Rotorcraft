"""Deck slides 1-11: review response, requirements, configuration, mass and drive."""

from pathlib import Path
from typing import Any

from pptx.enum.text import PP_ALIGN

from rotorcraft.app.deck_content import f0, f1, f2, kt, panel, pg
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit
from rotorcraft.common.constants import (
    DECK_MASS_LIMIT_KG,
    FUEL_FLOW_INTERCEPT_KG_H,
    FUEL_FLOW_SLOPE_KG_KWH,
)
from rotorcraft.common.units import rpm_to_rad_s

__all__: list[str] = []  # builders are listed in deck.ORDER

Data = dict[str, Any]
Figs = dict[str, Path]


def s01_title(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Title slide on the ITU title layout."""
    s = k.title_slide()
    k.text(s, 1.0, 2.2, 11.33, 0.7, ["Offshore Rotorcraft Design"], size=32, align=PP_ALIGN.CENTER)
    k.text(
        s,
        1.0,
        2.95,
        11.33,
        0.45,
        ["Preliminary Design Review · Rev. 3.4 · Team 3"],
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
        "EN: Rev. 3 re-optimised the blade and adopted the 3.38 m tail rotor. Rev. 3.1 rebuilds the fuel law from "
        "the CT7's own fuel flow at MCP, checks every weight group against the NASA AFDD equations, uses measured "
        "airfoil data and adds the blade-tip study. Rev. 3.2 raises the rotor hub 0.50 m so that a blade at the "
        "flapping stop clears the cabin, and fixes two model errors found in an independent re-check: the blade-weight "
        "chord and the H-force work in the profile power. Rev. 3.3 freezes the sizing: the engine ratings use the lecture power lapse, the blade tip masses are removed and the graduate rotor-dynamics task (§2.5) is out of scope. Rev. 3.4 adopts a 20° swept, 20° anhedral blade tip and adds the hydraulics and ditching slides. All numbers come from the rotorcraft Python package on GitHub "
        "(python -m rotorcraft.app.cli all). Cover: Team 3 render.\n"
        "TR: Rev. 3 palayı yeniden optimize etti ve Ø3,38 m kuyruk rotorunu aldı. Rev. 3.1 yakıt yasasını CT7'nin "
        "MCP'deki kendi debisinden kuruyor, her ağırlık grubunu NASA AFDD denklemleriyle kontrol ediyor, ölçülmüş "
        "profil verisini kullanıyor ve pala ucu çalışmasını ekliyor. Rev. 3.2 göbeği 0,50 m yükseltiyor; flap "
        "stopundaki pala kabine çarpmıyor. Bağımsız kontrolde bulunan iki model hatasını da düzeltiyor: pala ağırlığındaki "
        "veter ve profil gücündeki H-kuvveti işi. Rev. 3.3 boyutlandırmayı donduruyor: motor güçleri ders notundaki güç düşüş formülünü kullanıyor, pala ucu kütleleri kaldırıldı ve §2.5 rotor dinamiği görevi kapsam dışı. Rev. 3.4 20° süpürmeli, 20° anhedrallı pala ucunu alıyor; hidrolik ve suya iniş slaytlarını ekliyor. Tüm sayılar GitHub'daki rotorcraft Python "
        "paketinden geliyor. Kapak: Team 3 görseli.",
    )


def s02_response(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Answers to the instructor's comments."""
    fr = d["mass"]["fractions"]
    s = k.slide(
        "Review Response",
        "Each instructor comment is answered with a calculation",
        "Instructor notes, 26 Nov review · Team 3 package rotorcraft v0.5",
    )
    rows = [
        ["Comment", "What we did", "Result", "Slide"],
        [
            "~25 % weight: drive system weight and share",
            "AFDD82/83 drive (MCP, hp/rpm, x_hub = 10.2 m) now in the baseline; lecture regression; two denominators",
            f"Drive {f0(fr['ndarc_drive']['kg'])} kg; drive + engines = {f1(fr['ndarc_propulsion']['pct_mgw'])} % MGW, {f1(fr['ndarc_propulsion']['pct_empty'])} % empty",
            pg(d, "s09_propulsion"),
        ],
        [
            "Gearbox number",
            "Drive layout drawn with speed and torque at each box",
            "3 gearboxes (MGB, IGB, TGB) + 2 shafts; NDARC N_gb = 3",
            pg(d, "s10_drivetrain"),
        ],
        [
            "Numerical weight check",
            "Every group with an AFDD equation recomputed from the design; fixed groups checked against NDARC ranges",
            f"Team budget {f0(d['mass']['team_sum_kg'] - d['mass']['group_sum_kg'])} kg heavy; {f2(d['empty_kg'])} + {f2(d['payload_m1_kg'])} + {f2(d['m1']['fuel_kg'])} = {f2(d['mgw_kg'])} kg",
            pg(d, "s08_weights"),
        ],
        [
            "Re-evaluate the fuel calculation",
            "Fuel law rebuilt from the CT7's MCP fuel flow (RFP §6, GE data) with the NDARC part-load shape; δ√θ term",
            f"MGW with the team law: {d['fuel_audit']['laws']['team']['mgw_kg'] - d['mgw_kg']:+.0f} kg (the CT7 law burns more at part power); M2 closes with {d['m2']['pax']} pax, +{f1(d['m2']['margin_kg'])} kg",
            pg(d, "s12_fuel_model", "f02_fuel_laws", "f03_fuel_ledger_audit"),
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
                "flapping demand · CAT A energy screen · blade inertia; §2.5 rotor task struck in the course brief",
                {"size": 14, "bold": False},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The four comments from the last review are listed with what we changed and the resulting number. "
        "For the fuel comment we now build the fuel law from the selected engine's own fuel flow at MCP, as RFP §6 "
        "allows, and the NASA NDARC part-load shape; the weight check now uses the AFDD equations for every group "
        "that has one.\n"
        "TR: Son incelemedeki dört not, yaptığımız iş ve çıkan sayı ile birlikte. Yakıt notu için yakıt yasasını RFP §6'nın "
        "izin verdiği gibi seçilen motorun MCP yakıt debisinden ve NDARC kısmi yük biçiminden kuruyoruz; ağırlık kontrolü "
        "artık denklemi olan her grup için AFDD denklemlerini kullanıyor.",
    )


def _adopted(d: Data) -> dict[str, Any]:
    """Blade-study row of the adopted blade (UH-60A layout, swept anhedral tip)."""
    return next(c for c in d["blade_study"]["candidates"] if c["label"].startswith("20° sweep + "))


def s03_compliance(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Design Brief compliance matrix."""
    o = d["oei"]
    yc = d["rev3"]["yaw_candidates"]["cases"]["Rev3 rotor, Ø3.38"]
    s = k.slide(
        "Design Brief",
        "RFP met: the swept anhedral tip clears M_dd at V_LRC; MH/FH given as CTM cost; §2.5 out of scope",
        "Bell/VFS 44th SDC RFP Rev. 2 §§2.2-2.5, DDN 1-6, Table XX",
    )
    rows = [
        ["Requirement (RFP)", "Required", "Team 3", "Status", "Slide"],
        [
            "D-value, rotors turning (§2.2)",
            "≤ 20.88 m",
            f"{f2(d['turning_d_value_m'])} m, tip gap {f2(d['tip_gap_m'])} m",
            "Met",
            pg(d, "s05_benchmarks", "s20_tail"),
        ],
        [
            "Mass on FPSO deck (§2.2)",
            "≤ 12,000 kg",
            f"{f0(d['m1']['deck_kg'])} / {f0(d['m2']['deck_kg'])} kg",
            "Met",
            pg(d, "s11_mission"),
        ],
        [
            "M1: 16 pax, 193 km, no refuel (§2.3)",
            "sets MGW",
            f"MGW {f1(d['mgw_kg'])} kg, reserve 0.0 kg",
            "Met",
            pg(d, "s07_closure", "s11_mission"),
        ],
        [
            "M2: 362 km, full tanks (§2.3)",
            "max pax",
            f"{d['m2']['pax']} pax, reserve +{f1(d['m2']['margin_kg'])} kg",
            "Met",
            pg(d, "s11_mission"),
        ],
        [
            "Cruise at V_LRC (§2.3)",
            "V_LRC",
            f"V_LRC {kt(d['speeds']['vlrc_m_s'])} kt flown; tip M_n {_adopted(d)['mach_n_lrc']:.3f} vs M_dd 0.814",
            "Met",
            pg(d, "s13_cruise"),
        ],
        [
            "Yaw, 35 kt any direction, min/max GW (§2.4)",
            "margin ≥ 0",
            f"min over 0-35 kt {min(yc[0]) / 1000:+.2f} / {min(yc[1]) / 1000:+.2f} kN (MGW / min GW)",
            "Met",
            pg(d, "s19_yaw", "s20_tail"),
        ],
        [
            "Cyclic / flapping authority, CG range (§2.4)",
            "show authority",
            f"{f1(d['flapping']['aft_deg'])}° aft, {f1(d['flapping']['lateral_deg'])}° lat.; cyclic 145 kt {f1(d['flapping']['cyclic145_deg'])}°",
            "Met (stops ±10°)",
            pg(d, "s21_cg_flapping", "f08_mast"),
        ],
        [
            "OEI at FPSO: LDP, sink ≤ 0.9144 m/s (§2.4)",
            "safe landing",
            f"NR ≥ {100 * o['landing']['m1']['nr_min']:.1f} %, touchdown 0.75 m/s",
            "Met (screen)",
            pg(d, "s23_oei"),
        ],
        [
            "Ditching: floats, rafts, upright/inverted egress (§2.4)",
            "describe",
            f"floats {f1(d['ditching']['total_m3'])} m³, roof floats against inversion",
            "Met (notional)",
            pg(d, "h01_hydraulics", "h02_ditching"),
        ],
        [
            "Graduate rotor task: 1-s droop, fan plot (§2.5)",
            "struck in course brief",
            f"no tip masses; rigid flap {d['dynamics']['flap_per_rev']:.3f}/rev, lag {d['dynamics']['lag_per_rev']:.3f}/rev",
            "Out of scope",
            "",
        ],
        [
            "Fleet and mission cost factors (§2.4)",
            "table",
            f"{d['fleet']['calm']['aircraft']} aircraft, {f0(d['fleet']['calm']['fuel_per_day_kg'])} kg fuel/day, "
            f"${f0(d['maintenance_usd_1994_per_fh'])}/FH (1994)",
            "Met; MH/FH open",
            pg(d, "s27_fleet"),
        ],
        [
            "Table XX, SI and US units",
            "table",
            "15 items incl. blade inertia and c_e",
            "Met",
            pg(d, "s28_table_xx"),
        ],
    ]
    k.table(
        s,
        0.83,
        1.9,
        [3.9, 1.35, 4.2, 1.6, 0.65],
        rows,
        size=11,
        row_h=0.34,
        tint_rows=(10,),
    )
    k.notes(
        s,
        "EN: The matrix maps each 'shall' of the RFP to our number. With the AFDD masses the aircraft is lighter, "
        "so the yaw margins are comfortable. The course version of the brief strikes the graduate rotor task (§2.5), "
        "so the droop tip masses are gone and the elastic modes are not analysed. The 20 degree swept, 20 degree "
        "anhedral tip brings the normal Mach number at V_LRC below the drag-divergence Mach of the SC1095. Maintenance "
        "is given as the NASA CTM cost per flight hour; a man-hour figure has no verified source.\n"
        "TR: Matris RFP'deki her 'shall' maddesini sayımızla eşleştiriyor. AFDD kütleleriyle uçak hafifledi, yaw "
        "payları rahat. Ders sürümündeki brief §2.5 rotor görevini çıkarıyor; droop için konan uç kütleleri kalktı, "
        "elastik modlar incelenmiyor. 20 derece süpürmeli, 20 derece anhedrallı uç V_LRC'de normal Mach'ı SC1095'in "
        "sürükleme ıraksama Mach'ının altına indiriyor. Bakım, NASA CTM modelinin uçuş saati başına maliyetiyle "
        "veriliyor; adam-saat için doğrulanmış kaynak yok.",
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
                f"and a tail gearbox, three gearboxes in total (slide {pg(d, 's10_drivetrain')}).",
                {"bold": False},
            ),
            (
                f"Known penalty: the tail rotor takes {f0(100 * d['hover']['tail_kw'] / d['hover']['installed_kw'])} % of "
                f"installed hover power ({f0(d['hover']['tail_kw'])} kW of {f0(d['hover']['installed_kw'])} kW).",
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
            ["Cruise", "1,830 m at V_LRC"],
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
            ["Empty mass", "AFDD groups (NDARC §19)"],
            ["Drag area f", "3.4 m² (assumed)"],
            ["Download", "3 % W in hover"],
            [
                "Fuel flow",
                f"{f0(FUEL_FLOW_INTERCEPT_KG_H)} δ√θ + {FUEL_FLOW_SLOPE_KG_KWH:.3f} P kg/h",
            ],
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
            [
                "Tip speed",
                f"{f0(d['hover']['tip_speed_m_s'])} m/s ({f0(d['drivetrain']['rotor_rpm'])} rpm)",
            ],
            ["Root cut-out", "0.20 R, Prandtl loss"],
            ["Airfoils", "SC1095 / SC1094 R8 (UH-60A)"],
            ["Drive, accessories", "η = 0.97, 45 kW"],
            ["Tail rotor", "(C_T/σ)max 0.12, η 0.75"],
            ["Engine", "2 × CT7-8A6, −4.5 %, lecture lapse"],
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
            "Three inputs are assumed single numbers (f, tail η, section polar); "
            f"slide {pg(d, 's30_limits')} shows what each can move."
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
            "m_E grows with MGW through the AFDD body, gear and control equations",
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
    """Weight check: team budget against the AFDD build-up (instructor comment)."""
    m = d["mass"]
    gap = m["team_sum_kg"] - m["group_sum_kg"]
    s = k.slide(
        "Weight Check",
        f"AFDD equations put the empty mass at {f0(d['empty_kg'])} kg; the team budget was {f0(gap)} kg heavy",
        "Johnson, NDARC Theory 1.6 §19 (AFDD82/83/84, Tables 19-20, 19-21) · team budget at the same MGW · "
        "render: team 3-D model, labels from the AFDD groups",
    )
    rows = [["Empty-mass group", "Team", "AFDD", "± avg. error", "NDARC range"]]
    for g in m["groups"]:
        rng = f"{f0(g['range_kg'][0])}-{f0(g['range_kg'][1])}" if g["range_kg"] else ""
        err = f"±{f0(g['error_kg'])}" if g["error_kg"] > 0 else "fixed"
        rows.append([g["name"], f0(g["team_kg"]), f0(g["mass_kg"]), err, rng])
    rows.append(
        [
            "Empty mass",
            f0(m["team_sum_kg"]),
            f0(m["group_sum_kg"]),
            f"±{f0(m['uncertainty_kg'])}",
            "",
        ]
    )
    k.table(
        s,
        0.83,
        1.9,
        [3.55, 0.75, 0.75, 0.95, 1.05],
        rows,
        size=10,
        row_h=0.32,
        bold_rows=(13,),
        tint_rows=(13,),
        right_cols=(1, 2, 3, 4),
    )
    k.picture(s, figs["exploded"], 8.05, 1.9, w=4.7)
    by = {g["name"].split(" ")[0]: g for g in m["groups"]}
    delta = {
        n: by[n]["mass_kg"] - by[n]["team_kg"] for n in ("Fuselage,", "MGB,", "Tail", "Avionics,")
    }
    k.bullets(
        s,
        8.05,
        4.4,
        4.7,
        2.4,
        [
            f"Fuselage {f0(delta['Fuselage,'])} kg: AFDD84 body with the drawn wetted area, n_z = 5.25",
            f"Drive +{f0(delta['MGB,'])} kg: AFDD83 boxes with mast and brake, 10.2 m tail shaft",
            f"Tail rotor {f0(delta['Tail'])} kg; avionics/APU raised +{f0(delta['Avionics,'])} kg to the NDARC minimum",
            f"Gap {f0(gap)} kg ≫ ±{f0(m['uncertainty_kg'])} kg (RSS of AFDD errors): AFDD adopted",
        ],
        size=11,
    )
    k.notes(
        s,
        "EN: The instructor asked for a numerical weight check. The twelve team groups had no source, so every group "
        "with an AFDD equation in NASA NDARC is now computed from the design: body from its wetted area, length and "
        "the CS-29 load factor, drive from power and speeds, controls from blade chord and tip speed. Fixed groups "
        "keep the team value inside the NDARC Table 19-20 range; the avionics group was below it and moves to the "
        f"minimum. At the same MGW the team budget is {f0(gap)} kg heavier, seven times the combined AFDD error, "
        "mostly in the fuselage; the drive goes the other way. The render labels are redrawn from these numbers.\n"
        "TR: Hoca sayısal ağırlık kontrolü istedi. Takımın 12 grubunun kaynağı yoktu; NDARC'ta AFDD denklemi olan her "
        "grup artık tasarımdan hesaplanıyor: gövde ıslak alan, boy ve CS-29 yük katsayısından; aktarma güç ve devirden; "
        "kumandalar pala veteri ve uç hızından. Sabit gruplar NDARC Tablo 19-20 aralığında takım değerini koruyor; "
        f"aviyonik aralığın altındaydı, alt sınıra çekildi. Aynı MGW'de takım bütçesi {f0(gap)} kg ağır; bu AFDD "
        "hatalarının toplamının yedi katı, çoğu gövdede; aktarma ters yönde. Render etiketleri bu sayılarla yeniden yazıldı.",
    )


def s09_propulsion(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Propulsion-group fraction against the lecture's 25 %."""
    fr, dr = d["mass"]["fractions"], d["mass"]["drive"]["x_hub_10_20"]
    s = k.slide(
        "Propulsion Weight",
        f"With the AFDD drive, propulsion is {f0(fr['ndarc_propulsion']['pct_mgw'])} % of MGW, below the ~25 % mean",
        "Rotorcraft Propulsion - Engines pp. 1, 7-9 · Johnson, NDARC Appendix A §29-7.4 (AFDD82/83)",
    )
    k.picture(s, figs["propulsion"], 0.83, 1.9, w=5.9)
    k.equations(s, 0.83, 5.72, ["afdd83", "afdd82"], size=12, gap=0.08)
    rows = [["Item", "kg", "% empty", "% MGW"]] + [
        [n, f0(fr[key]["kg"]), f1(fr[key]["pct_empty"]), f1(fr[key]["pct_mgw"])]
        for n, key in (
            ("Team drive budget (Rev3)", "team_drive"),
            ("AFDD drive (adopted)", "ndarc_drive"),
            ("Team drive + engines", "team_propulsion"),
            ("AFDD drive + engines", "ndarc_propulsion"),
        )
    ]
    k.table(s, 7.4, 1.95, [2.4, 0.7, 0.85, 0.85], rows, size=11, row_h=0.32, tint_rows=(2, 4))
    k.text(
        s,
        7.4,
        3.65,
        5.1,
        0.6,
        [
            f"AFDD: {f0(dr['gearbox_kg'])} kg boxes + rotor shaft, {f0(dr['shafts_kg'])} kg shafts, "
            f"{f0(dr['brake_kg'])} kg brake (P = AEO MCP {f0(d['ratings']['mcp_aeo_kw'])} kW, "
            f"{f0(d['drivetrain']['engine_rpm'])} → {f0(d['drivetrain']['rotor_rpm'])} rpm, N_gb = 3)"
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
            f"Lecture regression gives {f0(fr['lecture_transmission']['kg'])} kg, close to AFDD: the team's "
            f"{f0(fr['team_drive']['kg'])} kg drive budget was the outlier; the AFDD drive is now in the baseline."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The lecture quotes about 25 % for engines, transmission, gearboxes and lubricants without a denominator, "
        f"so we show both. The AFDD drive is {f0(fr['ndarc_drive']['kg'])} kg and is now the baseline; with the engine "
        f"group the propulsion share is {f1(fr['ndarc_propulsion']['pct_mgw'])} % of MGW or "
        f"{f1(fr['ndarc_propulsion']['pct_empty'])} % of empty mass.\n"
        "TR: Ders notu motor, transmisyon, dişli kutuları ve yağlayıcılar için paydasız ~%25 veriyor; iki oranı birden "
        f"gösteriyoruz. AFDD aktarma {f0(fr['ndarc_drive']['kg'])} kg ve artık baz tasarımda; motor grubu ile tahrik "
        f"payı MGW'nin %{f1(fr['ndarc_propulsion']['pct_mgw'])}'i, boş kütlenin %{f1(fr['ndarc_propulsion']['pct_empty'])}'i.",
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
    k.box(s, 4.55, 1.95, 1.9, 0.55, f"Main rotor {f0(t['rotor_rpm'])} rpm", size=12)
    k.arrow(s, 5.5, 2.95, 5.5, 2.5)
    k.box(s, 6.9, 3.2, 1.3, 0.65, "shaft 1", size=11)
    k.box(s, 8.5, 3.15, 1.2, 0.75, "IGB", fill=TEAL, color=NAVY, size=13)
    k.box(s, 9.95, 3.2, 1.3, 0.65, "shaft 2", size=11)
    k.box(s, 11.45, 3.15, 1.1, 0.75, "TGB", fill=TEAL, size=13)
    k.box(s, 11.25, 1.95, 1.5, 0.55, f"Tail rotor {f0(t['tail_rpm'])} rpm", size=11)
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
            f0(t["rotor_rpm"]),
            f"{t['mast_torque_mcp_nm'] / 1000:.0f} / {t['mast_torque_top_nm'] / 1000:.0f}",
        ],
        [
            f"Tail rotor (hover, {f0(d['hover']['tail_kw'])} kW)",
            f0(t["tail_rpm"]),
            f2(d["hover"]["tail_kw"] / rpm_to_rad_s(t["tail_rpm"])),
        ],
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
        f"Both missions land on the FPSO {(DECK_MASS_LIMIT_KG - max(m1['deck_kg'], m2['deck_kg'])) / 1000:.1f} t "
        "or more below the deck limit; M2 sizes the tank",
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
        f"with zero spare because it sized MGW; M2 closes with {m2['pax']} passengers and {f1(m2['margin_kg'])} kg spare.\n"
        "TR: Her bölüm orta kütlesindeki güçle yakıt yakıyor, sonraki bölüm yeni kütleden başlıyor. M1 MGW'yi "
        f"belirlediği için sıfır payla, M2 {m2['pax']} yolcu ve {f1(m2['margin_kg'])} kg payla kapanıyor.",
    )
