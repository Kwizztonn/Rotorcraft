"""Deck slides 23-32: OEI, graduate rotor task, cabin, fleet, Table XX, scenarios, summary."""

from collections import Counter
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit
from rotorcraft.common.constants import (
    FUEL_DENSITY_KG_L,
    G_M_S2,
    H175_SCHEDULED_MH_PER_FH,
    MR_BLADES,
    MR_HUB_HEIGHT_M,
    MR_RADIUS_M,
    PAX_MASS_KG,
    REV31_HUB_HEIGHT_M,
    TAIL_BLADES,
    TAIL_CHORD_M,
    TAIL_DIAMETER_M,
)
from rotorcraft.common.units import kg_m2_to_slug_ft2, kg_to_lb, kw_to_hp, m_to_ft
from rotorcraft.core.layout import mast_extension_drag_m2

__all__: list[str] = []  # builders are listed in deck.ORDER

Data = dict[str, Any]
Figs = dict[str, Path]


def s23_oei(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """OEI static limit and the Category A landing after a failure at the LDP."""
    o, gl = d["oei"], d["cat_a"]["balked"]["m1"]["brief"]
    l1, l2 = o["landing"]["m1"], o["landing"]["m2"]
    nr1, nr2 = 100 * l1["nr_min"], 100 * l2["nr_min"]
    cert1, cert2 = 100 * l1["nr_min_certificate"], 100 * l2["nr_min_certificate"]
    peak, power = max(l1["required_kw"]), l1["available_kw"]
    ldp = f"{f1(l1['ldp_height_m'])} m above and {f0(l1['ldp_distance_m'])} m before"
    s = k.slide(
        "OEI · Category A",
        f"One engine (30 s) hovers at both FPSO masses; in the landing the rotor keeps {f0(nr1)} % of its speed",
        "RFP §2.4 (LDP, 35 m deck, 30-s OEI, sink ≤ 3 ft/s) · rotorcraft.core.oei energy method · J = blades only",
    )
    k.picture(s, figs["oei_static"], 0.83, 1.9, w=5.7, h=3.5)
    k.picture(s, figs["landing"], 6.95, 1.9, w=5.55, h=3.5)
    k.equations(s, 0.83, 5.5, ["static", "preq"], size=12, gap=0.08)
    k.equations(s, 6.95, 5.5, ["erotor", "nr"], size=12, gap=0.08)
    k.text(
        s,
        0.83,
        6.52,
        11.7,
        0.4,
        [
            f"LDP 24 m/s, {ldp} the deck · hover margin {l1['hover_margin_kw']:+.0f} / {l2['hover_margin_kw']:+.0f} kW "
            f"(M1/M2) · lowest NR {f1(nr1)} / {f1(nr2)} % with the Brief rating, {f1(cert1)} / {f1(cert2)} % with the "
            f"certificate rating (team limit 90 %) · fly away: at least {f1(gl['height_min_m'])} m above the deck"
        ],
        size=10.5,
        bold=False,
        color=GREY,
    )
    k.notes(
        s,
        f"EN: Left, the static limit: at zero speed one engine at 30-second power holds {o['mass_limit_kg'][0] / 1000:.2f} t, "
        f"above both landing masses ({l1['mass_kg'] / 1000:.2f} and {l2['mass_kg'] / 1000:.2f} t). Right, the landing after "
        f"an engine failure at the LDP. The flare needs up to {f0(peak)} kW in M1, but one engine gives {f0(power)} kW. The "
        f"rotor covers the difference with its stored energy, so its speed falls to {f0(nr1)} % in M1 and {f0(nr2)} % in M2, "
        f"above our limit of 90 %. With the certificate rating it falls to {f0(cert1)} % in M1, so the M1 landing is shown "
        "only for the 137 % rating of the Brief. The touchdown sink of 0.75 m/s is prescribed; the Brief allows 0.91 m/s. "
        f"The aircraft can also fly away from the LDP and stays {f1(gl['height_min_m'])} m above the deck.\n"
        f"TR: Solda statik sınır: sıfır hızda tek motor 30 saniyelik güçte {o['mass_limit_kg'][0] / 1000:.2f} t taşıyor, iki "
        f"iniş kütlesinin de ({l1['mass_kg'] / 1000:.2f} ve {l2['mass_kg'] / 1000:.2f} t) üstünde. Sağda LDP'de motor "
        f"arızasından sonraki iniş. M1'de flare {f0(peak)} kW istiyor, tek motor {f0(power)} kW veriyor. Farkı rotor kendi "
        f"dönme enerjisinden karşılıyor; devir M1'de %{f0(nr1)}, M2'de %{f0(nr2)} değerine düşüyor, %90 sınırımızın üstünde "
        f"kalıyor. Sertifika gücüyle M1'de %{f0(cert1)} oluyor; bu yüzden M1 inişini yalnızca Brief'in %137 gücü için "
        "gösteriyoruz. 0,75 m/s temas hızı bizim seçimimiz, Brief 0,91 m/s'ye izin veriyor. Uçak LDP'den uçuşa devam da "
        f"edebiliyor ve güvertenin en az {f1(gl['height_min_m'])} m üstünde kalıyor.",
    )


def s24_takeoff(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Category A take-off paths from the runway and the helideck."""
    c = d["cat_a"]
    cases = [
        path[rating]
        for path in (c["runway"], c["deck"]["m1"], c["deck"]["m2"])
        for rating in ("brief", "certificate")
    ]
    run, deck = c["runway"]["brief"], c["deck"]["m1"]["brief"]
    cert_deck = c["deck"]["m1"]["certificate"]
    s = k.slide(
        "OEI · Category A Take-off",
        "With the Brief rating the aircraft can stop or fly on after an engine failure at the take-off decision point",
        "14 CFR 29.59-29.62, 29.67 · point mass in a vertical plane · rotorcraft.core.cat_a_takeoff · SL ISA+15 · no wind, no ground effect",
    )
    k.picture(s, figs["takeoff"], 0.83, 1.9, w=6.5, h=4.9)
    rows = [["", "Runway", "Certif.", "Deck M1", "Certif.", "Deck M2", "Certif."]]
    for name, value in (
        ("TDP height (m)", lambda r: f1(r["tdp_height_m"])),
        ("Lowest height (m)", lambda r: f1(r["continued"]["height_min_m"])),
        ("NR, fly on (%)", lambda r: f1(100 * r["continued"]["nr_min"])),
        ("NR, stop (%)", lambda r: f1(100 * r["rejected"]["nr_min"])),
    ):
        rows.append([name, *(value(r) for r in cases)])
    k.table(s, 7.45, 1.95, [1.45, *[0.66] * 6], rows, size=9.5, row_h=0.4)
    k.bullets(
        s,
        7.45,
        4.2,
        5.3,
        2.6,
        [
            f"Runway: TDP at {f0(run['tdp_height_m'])} m and {f1(run['tdp_speed_m_s'])} m/s; stop within "
            f"{f0(run['rejected_distance_m'])} m, take-off distance {f0(run['takeoff_distance_m'])} m.",
            f"One engine climbs at {f1(c['climb_200ft_m_s'])} m/s at 200 ft and {f1(c['climb_1000ft_m_s'])} m/s at "
            "1,000 ft (rules 0.5 and 0.8 m/s).",
            f"Certificate rating, M1: the path sinks {f0(-cert_deck['continued']['height_min_m'])} m below the deck and "
            f"stays {f0(cert_deck['water_clearance_m'])} m above the sea.",
        ],
        size=13,
    )
    k.notes(
        s,
        "EN: The Brief asks for Category A take-offs. If an engine fails at the take-off decision point, the pilot must be "
        "able to land again or fly on. The solid lines use the 30-second power of the Brief, the dashed lines the certificate "
        f"rating. On the runway the aircraft sinks to {f1(run['continued']['height_min_m'])} m; the rule is 4.6 m. On the "
        f"helideck it goes straight up to {f1(deck['tdp_height_m'])} m in M1 and clears the deck edge by "
        f"{f1(deck['deck_clearance_m'])} m. We chose the speeds and accelerations. Wind, ground effect and the pilot are not "
        "modelled, so flight tests must confirm the paths.\n"
        "TR: Brief kalkışların Kategori A olmasını istiyor. Kalkış karar noktasında bir motor durursa pilot ya geri inebilmeli "
        "ya da uçuşa devam edebilmeli. Düz çizgiler Brief'in 30 saniyelik gücü, kesikli çizgiler sertifika gücü. Pistte uçak en "
        f"az {f1(run['continued']['height_min_m'])} m yüksekliğe iniyor, kural 4,6 m. Helikopter güvertesinde M1'de dik olarak "
        f"{f1(deck['tdp_height_m'])} m'ye çıkıyor ve güverte kenarını {f1(deck['deck_clearance_m'])} m açıklıkla geçiyor. Hızları "
        "ve ivmeleri biz seçtik. Rüzgâr, yer etkisi ve pilot modellenmedi; yolları uçuş testleri doğrulamalı.",
    )


def s26_cabin(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 4-5: inboard profile and plan view to scale."""
    s = k.slide(
        "DDN 4-5 · Cabin and Fuel",
        "Sixteen seats, a 1.47 m³ baggage bay and two crash-resistant sponson fuel cells",
        "Team 3 layout drawn to scale from rotorcraft.common.constants (body sections, cabin, seats, bay, tanks, "
        "gear, rotors) · RFP §2.4, DDN 4-5",
    )
    k.picture(s, figs["layout"], 0.83, 1.85, h=5.0)
    k.text(
        s,
        9.3,
        1.95,
        3.3,
        4.8,
        [
            ("Cockpit", {"size": 12, "color": GREY}),
            ("2 pilots, panel at x = 1.3 m", {"bold": False, "size": 11}),
            ("Cabin", {"size": 12, "color": GREY}),
            (
                "4.40 × 2.55 × 1.78 m, 4 × 4 seats, 0.89 m pitch, doors both sides",
                {"bold": False, "size": 11},
            ),
            ("Baggage", {"size": 12, "color": GREY}),
            ("1.47 m³ aft of the cabin, side door", {"bold": False, "size": 11}),
            ("Fuel", {"size": 12, "color": GREY}),
            (
                f"2 × {f0(d['tank_l'] / 2)} L needed; sponson cells hold 2 × {f0(d['packaging']['fuel_cell_usable_l'] / 2)} L",
                {"bold": False, "size": 11},
            ),
            ("Engines", {"size": 12, "color": GREY}),
            ("2 × CT7-8A6 beside the MGB under one cowling", {"bold": False, "size": 11}),
        ],
        space_after=3,
    )
    k.notes(
        s,
        "EN: The inboard profile and plan view are drawn to scale from the same constants the mass and CG model uses: "
        "body sections, cabin, the sixteen seats, the baggage bay, the sponsons with the two fuel cells, the "
        "aft-retracting main gear and the float packs, the engines beside the main gearbox and both rotors. The same body sections give "
        "the wetted area for the AFDD fuselage weight.\n"
        "TR: Yan iç görünüş ve plan görünüşü kütle ve CG modelinin kullandığı sabitlerden ölçekli çizildi: gövde kesitleri, "
        "kabin, 16 koltuk, bagaj bölmesi, iki yakıt hücresi, arkaya katlanan ana iniş takımı ve şamandıra "
        "paketlerinin olduğu sponsonlar, ana dişli kutusunun yanındaki motorlar ve iki rotor. Aynı gövde kesitleri AFDD gövde ağırlığı için "
        "ıslak alanı veriyor.",
    )


def s27_fleet(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Fleet size and mission cost factors."""
    fc, fx = d["fleet"]["calm"], d["fleet"]["cross35"]
    m1, m2 = d["m1"], d["m2"]

    def hm(seconds: float) -> str:
        return f"{int(seconds // 3600)} h {round(seconds % 3600 / 60):02d} min"

    s = k.slide(
        "Cost Factors",
        f"{fc['aircraft']} aircraft carry 400 passengers a day on {f0(fc['fuel_per_day_kg'] / 1000)} t of fuel",
        "RFP §2.4 mission cost factors (not dollarised) · 12 h/day, 40 min airport turn · Airbus H175 brochure (2016) p. 11",
    )
    rows = [
        ["Mission cost factor", "SI", "US"],
        ["Aircraft required (calm / 35 kt crosswind)", f"{fc['aircraft']} / {fx['aircraft']}", ""],
        ["Mission 1 time (block, incl. 15 min FPSO)", hm(m1["trip_time_s"]), ""],
        [
            "Mission 1 fuel: trip / loaded",
            f"{f0(m1['trip_kg'])} / {f0(m1['fuel_kg'])} kg",
            f"{f0(kg_to_lb(m1['trip_kg']))} / {f0(kg_to_lb(m1['fuel_kg']))} lb",
        ],
        ["Mission 2 time", hm(m2["trip_time_s"]), ""],
        [
            "Mission 2 fuel: trip / loaded",
            f"{f0(m2['trip_kg'])} / {f0(m2['fuel_kg'])} kg",
            f"{f0(kg_to_lb(m2['trip_kg']))} / {f0(kg_to_lb(m2['fuel_kg']))} lb",
        ],
        [
            "Fuel per day, all aircraft (13 M1 + 20 M2)",
            f"{f0(fc['fuel_per_day_kg'])} kg",
            f"{f0(kg_to_lb(fc['fuel_per_day_kg']))} lb",
        ],
        ["Flight hours per day, all aircraft", f"{f1(fc['flight_hours_per_day'])} h", ""],
        [
            "Maintenance hours per flight hour, H175 scheduled",
            f"{f1(H175_SCHEDULED_MH_PER_FH)} MH/FH ({f0(H175_SCHEDULED_MH_PER_FH * fc['flight_hours_per_day'])} h/day)",
            "",
        ],
        ["Aircraft empty weight", f"{f0(d['empty_kg'])} kg", f"{f0(kg_to_lb(d['empty_kg']))} lb"],
    ]
    k.table(
        s, 0.83, 1.95, [4.0, 2.7, 2.2], rows, size=12, row_h=0.4, tint_rows=(8,), right_cols=(1, 2)
    )
    k.equations(s, 9.95, 2.0, ["sorties", "day"], size=13)
    k.text(
        s,
        9.95,
        3.3,
        2.6,
        3.3,
        [
            ("Daily plan", {"size": 13, "color": GREY}),
            (
                ", ".join(
                    f"{n} × ({i} M1 + {j} M2)"
                    for (i, j), n in sorted(Counter(map(tuple, fc["plans"])).items())
                ),
                {"bold": False, "size": 12},
            ),
            (
                f"Crosswind case: 35 kt on every cruise leg, tank re-sized for {d['cross_scenario']['m2']['pax']} pax.",
                {"bold": False, "size": 12},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The RFP asks for mission cost factors instead of dollars. 200 passengers per mission per day need "
        f"{d['fleet']['calm']['sorties'][0]} M1 and {d['fleet']['calm']['sorties'][1]} M2 sorties; each aircraft flies at most 12 h "
        f"including the 40 min airport turn, which gives {d['fleet']['calm']['aircraft']} aircraft. "
        "For maintenance we use the NASA CTM statistical model, which gives cost per flight hour from empty weight and "
        f"take-off power: about {f0(d['maintenance_usd_1994_per_fh'])} 1994 dollars per flight hour. It is a cost, not "
        "man-hours. For man-hours we quote a comparable type, the H175: 1.2 per flight hour, scheduled tasks only. "
        "Sikorsky quoted 2.5 for the S-92 fleet average, with a wider scope.\n"
        "TR: RFP dolar yerine görev maliyet faktörleri istiyor. Görev başına günde 200 yolcu için "
        f"{d['fleet']['calm']['sorties'][0]} M1 ve {d['fleet']['calm']['sorties'][1]} M2 uçuşu gerekiyor; her uçak 40 dk havalimanı "
        f"dönüşü dahil en çok 12 saat uçuyor, sonuç {d['fleet']['calm']['aircraft']} uçak. Bakım için NASA CTM "
        "istatistik modelini kullanıyoruz: boş ağırlık ve kalkış gücünden uçuş saati başına yaklaşık "
        f"{f0(d['maintenance_usd_1994_per_fh'])} dolar (1994). Bu bir maliyet, adam-saat değil. Adam-saat "
        "için benzer uçak H175'in değerini veriyoruz: uçuş saati başına 1,2, yalnız planlı bakım. Sikorsky S-92 "
        "filosu için daha geniş kapsamlı 2,5 değerini açıklamıştı.",
    )


def s28_table_xx(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """RFP Table XX in SI and US units."""
    h, r, o = d["hover"], d["ratings"], d["oei"]
    blade_i = o["inertia_kg_m2"] / 6
    s = k.slide(
        "Table XX",
        "Final configuration parameters in SI and US units",
        "RFP Table XX (1-15) · empty = MGW − payload − fuel · I_b uniform from the hinge · c_e = 3∫c x² dx",
    )

    def kg(x: float) -> list[str]:
        return [f"{f1(x)} kg", f"{f0(kg_to_lb(x))} lb"]

    def kw(x: float) -> list[str]:
        return [f"{f1(x)} kW", f"{f0(kw_to_hp(x))} hp"]

    rows = [
        ["#", "Parameter", "SI", "US"],
        ["1", "Maximum gross weight", *kg(d["mgw_kg"])],
        ["2", "Empty weight", *kg(d["empty_kg"])],
        ["3", "Maximum usable fuel", *kg(d["tank_kg"])],
        ["4", "Passenger weight, M1 (16 × 115.6 kg)", *kg(16 * PAX_MASS_KG)],
        [
            "5",
            f"Passenger weight, M2 ({d['m2']['pax']} × 115.6 kg)",
            *kg(d["m2"]["pax"] * PAX_MASS_KG),
        ],
        ["6", "Installed MCP, SL ISA+15", *kw(r["mcp_aeo_kw"])],
        ["7", "Number of engines", "2", ""],
        ["8", "5-min TOP, SL ISA+15, installed", *kw(r["top_aeo_kw"])],
        ["9", "30-s OEI, SL ISA+15, installed", *kw(r["oei30_kw"])],
        [
            "10",
            "Rotor diameters, main / tail",
            f"{f2(2 * MR_RADIUS_M)} / {f2(TAIL_DIAMETER_M)} m",
            f"{m_to_ft(2 * MR_RADIUS_M):.1f} / {m_to_ft(TAIL_DIAMETER_M):.1f} ft",
        ],
        ["11", "Blades per rotor, main / tail", f"{MR_BLADES} / {TAIL_BLADES}", ""],
        [
            "12",
            "Blade moment of inertia, one blade",
            f"{f0(blade_i)} kg m²",
            f"{f0(kg_m2_to_slug_ft2(blade_i))} slug ft²",
        ],
        ["13", "Ideal hover power, MTOW, SL ISA+15", *kw(h["ideal_kw"])],
        ["14", "Hover figure of merit, SL ISA+15", f"{h['fm']:.3f}", ""],
        [
            "15",
            "Thrust-weighted chord, main / tail rotor",
            f"{f2(h['c_e_m'])} / {f2(TAIL_CHORD_M)} m",
            f"{m_to_ft(h['c_e_m']) * 12:.1f} / {m_to_ft(TAIL_CHORD_M) * 12:.1f} in",
        ],
    ]
    k.table(s, 0.83, 1.9, [0.45, 4.6, 2.2, 2.2], rows, size=12, row_h=0.305, right_cols=(2, 3))
    k.text(
        s,
        10.5,
        1.95,
        2.0,
        4.6,
        [
            ("Notes", {"size": 13, "color": GREY}),
            (
                f"Fuel volume {f0(d['tank_kg'] / FUEL_DENSITY_KG_L)} L at {FUEL_DENSITY_KG_L} kg/L (RFP).",
                {"bold": False, "size": 11},
            ),
            (
                f"Ideal power = T v_i, T = {d['hover']['thrust_n'] / (d['mgw_kg'] * G_M_S2):.3f} W (download, tail side force).",
                {"bold": False, "size": 11},
            ),
            (
                f"Rev3.9: −18° / 0.68 blade, swept anhedral tip, Ø3.38 m tail, CT7 fuel law, lecture lapse, AFDD masses, hub {MR_HUB_HEIGHT_M} m, sponson fuel, f {d['drag']['total_m2']:.2f} m² + {mast_extension_drag_m2(MR_HUB_HEIGHT_M - REV31_HUB_HEIGHT_M):.2f} m² taller mast.",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Table XX exactly as the RFP lists it, with both unit systems. Item 2 uses the RFP definition, MGW minus payload "
        "and fuel. Item 12 assumes uniform blade mass over the aerodynamic span; item 15 is the thrust-weighted chord.\n"
        "TR: Table XX RFP'deki sırayla, iki birim sisteminde. 2. madde RFP tanımı: MGW eksi faydalı yük ve yakıt. 12. madde "
        "pal kütlesinin aerodinamik açıklıkta üniform olduğunu varsayıyor; 15. madde itki ağırlıklı kord.",
    )


def s29_scenarios(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Design scenarios: team mass budget and crosswind sizing."""
    b, tm, cx = d, d["team_scenario"], d["cross_scenario"]
    s = k.slide(
        "Scenarios",
        f"With the Rev3 team mass budget MGW would be {f0(tm['mgw_kg'] - d['mgw_kg'])} kg higher; M2 still carries "
        f"{tm['m2']['pax']} passengers",
        "rotorcraft.core.sizing re-closure · team budget = Rev3 groups (mass_budget='team') · 35 kt crosswind on every "
        "cruise leg",
    )
    rows = [
        ["Re-closed design", "Rev3.9 (AFDD)", "Rev3 team budget", "35 kt crosswind"],
        ["Empty mass (kg)", f1(b["empty_kg"]), f1(tm["empty_kg"]), f1(cx["empty_kg"])],
        ["MGW (kg)", f1(b["mgw_kg"]), f1(tm["mgw_kg"]), f1(cx["mgw_kg"])],
        [
            "M1 FPSO touchdown (kg)",
            f0(b["m1"]["deck_kg"]),
            f0(tm["m1"]["deck_kg"]),
            f0(cx["m1"]["deck_kg"]),
        ],
        ["M2 passengers", str(b["m2"]["pax"]), str(tm["m2"]["pax"]), str(cx["m2"]["pax"])],
        [
            "M2 usable tank (kg)",
            f1(b["m2"]["fuel_kg"]),
            f1(tm["m2"]["fuel_kg"]),
            f1(cx["m2"]["fuel_kg"]),
        ],
        [
            "M2 reserve margin (kg)",
            f"{b['m2']['margin_kg']:+.1f}",
            f"{tm['m2']['margin_kg']:+.1f}",
            f"{cx['m2']['margin_kg']:+.1f}",
        ],
        [
            "M2 with 10 pax (kg)",
            f"{b['m2']['margin_kg']:+.1f}",
            f"{tm['m2_ten']['margin_kg']:+.1f}",
            f"{d['fuel_study']['cross35_10pax']['margin_kg']:+.1f} (fixed tank)",
        ],
    ]
    k.table(
        s,
        0.83,
        1.95,
        [3.6, 2.2, 2.9, 2.6],
        rows,
        size=13,
        row_h=0.42,
        tint_rows=(4,),
        right_cols=(1, 2, 3),
    )
    k.text(
        s,
        0.83,
        5.5,
        11.7,
        1.2,
        [
            ("Reading", {"size": 13, "color": GREY}),
            (
                "Every case keeps the deck mass below 12 t and the D-value unchanged; only MGW and the M2 reserve move. "
                "The team budget stays as the conservative bound until a component-level weight statement exists.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The team-budget scenario closes the same aircraft with the Rev3 group masses instead of the AFDD build-up; "
        "it is the conservative bound. The crosswind scenario flies every cruise leg in 35 kt of crosswind. Both keep "
        "the configuration and the ten passengers of Mission 2.\n"
        "TR: Takım bütçesi senaryosu aynı uçağı AFDD yerine Rev3 grup kütleleriyle kapatıyor; temkinli üst sınır. Yan "
        "rüzgâr senaryosunda tüm seyir 35 kt yan rüzgârda. İkisi de konfigürasyonu ve M2'nin on yolcusunu koruyor.",
    )


def s30_limits(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Model limitations."""
    fs, laws = d["fuel_study"], d["fuel_audit"]["laws"]
    per_pct = fs["reference"]["margin_kg"] - fs["flow_plus_1pct"]["margin_kg"]
    stall135 = d["rev3"]["airfoil"]["Rev3_nominal"]["stall135"]
    s = k.slide(
        "Limitations",
        "Our models change margins, not the configuration",
        "Team 3 calculation notes · rotorcraft package README",
    )
    rows = [
        ["Limitation", "Affects", "Likely effect"],
        [
            "Separate hover and forward solvers (0-0.5 kt step)",
            "tail Ø",
            "light-wind demand may be ~0.3 kN high",
        ],
        [
            "Static stall only, no dynamic stall",
            "blade count, cruise speed",
            f"real margin at 135 KTAS below f = {f2(stall135)}; V_LRC is closer",
        ],
        [
            "Fuel law: CT7-family MCP SFC + NDARC shape, no -8A6 map",
            "M2 reserve",
            f"±1 % flow = ∓{f1(per_pct)} kg reserve; team law {laws['team']['mgw_kg'] - d['mgw_kg']:+.0f} kg MGW",
        ],
        [
            "AFDD regressions (6-23 % avg. error) and assumed body geometry",
            "MGW, M2",
            f"±{f0(d['mass']['uncertainty_kg'])} kg empty (RSS); team budget +{f0(d['team_scenario']['mgw_kg'] - d['mgw_kg'])} kg MGW",
        ],
        [
            "Swept anhedral tip: normal Mach and a flight-test hover credit; no a.c. shift or C_m",
            "tip loads",
            "pitch-link load and torsion need SC1095 C_m data",
        ],
        [
            "Fuselage/stabiliser moments not in the flapping trim",
            "mast tilt",
            "cruise attitude is an upper bound",
        ],
        [
            f"Soft in-plane lag: regressive mode {f1(d['dynamics']['regressive_lag_hz'])} Hz",
            "lag dampers, gear",
            "gear-mode frequencies not yet known",
        ],
        [
            "Category A paths prescribed; no wind or ground effect",
            "OEI",
            "calculated paths, not a certified procedure",
        ],
        [
            "Single assumed numbers: tail η, wave-drag law (f now from the Prouty build-up)",
            "power, tail Ø",
            "not derived from geometry",
        ],
    ]
    k.table(s, 0.83, 1.95, [5.0, 2.6, 4.1], rows, size=12, row_h=0.42)
    k.notes(
        s,
        "EN: Each limitation is tied to the result it can move. None of them changes the layout; the ones that matter "
        "most are the weight regressions and the fuel map, because both move MGW and the M2 reserve, and the section "
        "pitching moment that the swept tip needs for its loads.\n"
        "TR: Her eksik etkileyebileceği sonuçla eşleştirildi. Hiçbiri yerleşimi değiştirmiyor; en önemlileri ağırlık "
        "regresyonları ve yakıt haritası, çünkü MGW'yi ve M2 rezervini oynatıyorlar; ve süpürmeli ucun yükleri için "
        "gereken kesit yunuslama momenti verisi.",
    )


def s31_summary(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Summary and next steps."""
    lighter = d["rev3"]["waterfall"][3]["mgw_kg"] - d["mgw_kg"]
    s = k.slide(
        "Summary",
        f"Rev3.9 closes at {f0(d['mgw_kg'])} kg with sponson fuel, the Prouty drag build-up and 5 % hover download (ADR 0034)",
        "Team 3 · design freeze Rev3.9 · github.com/Kwizztonn/Rotorcraft",
    )
    stats = [
        (f"{f1(d['mgw_kg'])} kg", "maximum gross weight"),
        (
            f"Ø{f2(2 * MR_RADIUS_M)} m × {MR_BLADES}",
            f"main rotor, {f0(d['drivetrain']['rotor_rpm'])} rpm, −18° / 0.68",
        ),
        (f"{f0(d['hover']['installed_kw'])} kW", "installed OGE hover"),
        (
            f"{f2(d['turning_d_value_m'])} m",
            f"D-value, {f2(20.88 - d['turning_d_value_m'])} m margin",
        ),
        (f"{d['m2']['pax']} pax, +{f1(d['m2']['margin_kg'])} kg", "Mission 2 at 362 km"),
        (f"{d['fleet']['calm']['aircraft']} aircraft", "for 400 pax per day"),
    ]
    for i, (value, label) in enumerate(stats):
        k.stat(
            s,
            0.83 + (i % 3) * 3.0,
            1.95 + (i // 3) * 1.3,
            value,
            label,
            color=ORANGE if i == 4 else TEAL if i == 5 else NAVY,
        )
    k.picture(s, assets / "renders" / "team3_exterior.png", 9.65, 2.0, w=3.1)
    k.text(s, 0.83, 4.65, 11.7, 0.35, ["Next two weeks"], size=14, color=GREY)
    k.bullets(
        s,
        0.83,
        5.0,
        11.7,
        1.8,
        [
            "Swept anhedral tip: SC1095 C_m data, pitch-link load and tip-cap stress; then 240-244 rpm trade",
            "Component weight statement for the fuselage and drive to replace the AFDD regressions",
            "OEM CT7-8A6 data (hot-day lapse, part-power fuel map) to replace the lecture lapse and NDARC shape",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: The configuration and rotor diameter hold. Rev. 3 set the -18 degree, 0.68 taper blade and the 3.38 m tail. "
        "Rev. 3.1 corrected three calculations: the fuel law now starts from the CT7 fuel flow at MCP, the airfoils use "
        "measured SC1095 and SC1094 R8 data, and the empty mass comes from the AFDD equations. Rev. 3.2 raises the hub "
        "0.50 m for blade clearance and fixes the blade-weight chord and the H-force work in the profile power. Rev. "
        "3.3 freezes the sizing: the lecture power-lapse law replaces our two hot-day factors, and the tip masses go "
        "with the struck §2.5 droop requirement. Rev. 3.4 adopts the UH-60A tip, 20 degrees of sweep and 20 degrees "
        "of anhedral: the tip reaches drag divergence only at V_LRC and the hover power drops, which widens the OEI margin. The "
        f"aircraft is {f0(lighter)} kg lighter than Rev. 3; the open items are the tip loads, the part-power SFC and the "
        "regression uncertainty of the weights.\n"
        "TR: Konfigürasyon ve rotor çapı geçerli. Rev. 3 -18 derece, 0,68 taper'lı palayı ve 3,38 m kuyruğu getirdi. Rev. "
        "3.1 üç hesabı düzeltti: yakıt yasası CT7'nin MCP debisinden başlıyor, profiller ölçülmüş SC1095 ve SC1094 R8 "
        "verisini kullanıyor, boş kütle AFDD denklemlerinden geliyor. Rev. 3.2 pala açıklığı için göbeği 0,50 m "
        "yükseltiyor; pala ağırlığındaki veteri ve profil gücündeki H-kuvveti işini düzeltiyor. Rev. 3.3 boyutlandırmayı "
        "donduruyor: dersin güç düşüş yasası iki sıcak gün çarpanımızın yerini alıyor, uç kütleleri §2.5 droop şartıyla "
        "birlikte kalkıyor. Rev. 3.4 UH-60A ucunu, 20 derece süpürme ve 20 derece anhedralı alıyor: uç sürükleme "
        "ıraksamasına ancak V_LRC'de ulaşıyor, hover gücü düşüyor ve OEI payı büyüyor. Uçak Rev. 3'ten "
        f"{f0(lighter)} kg hafif; açık noktalar uç yükleri, kısmi güç SFC'si ve ağırlıkların regresyon belirsizliği.",
    )


def s32_references(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """List the references and the reproduction command."""
    s = k.slide("References", "Sources and reproduction", "Full citations in docs/references.bib")
    refs = [
        "Bell / VFS, 44th Annual Student Design Competition RFP, Rev. 2, 19 Nov 2026; RFI responses Round 1",
        "ITU UUM 527E lecture notes 1-9, BET_A, ADT answers; Rotorcraft Propulsion - Engines (SFC, referred flow)",
        "J. G. Leishman, Principles of Helicopter Aerodynamics, 2nd ed., Cambridge University Press, 2006",
        "W. Johnson, NDARC Theory 1.6 (NASA Ames, 2012): Ch. 18 RPTEM, §19 AFDD weights; NASA/TP-20220000355 App. A",
        "W. Johnson, Rotorcraft Aeromechanics, Cambridge University Press, 2013 (Fig. 3.17, §6.21, Fig. 6.28)",
        "R. W. Prouty, Helicopter Performance, Stability, and Control (Fig. 1.27, Ch. 4 drag build-up, App. A); J. Seddon, S. Newman, Basic Helicopter "
        "Aerodynamics, 3rd ed. (Fig. 3.6); Bramwell, Done, Balmford, Bramwell's Helicopter Dynamics (Figs. 6.31-6.32)",
        "W. G. Bousman, Aerodynamic Characteristics of SC1095 and SC1094 R8 Airfoils, NASA/TP-2003-212265",
        "EASA TCDS IM.E.010 (CT7), E.009 (RTM322, Aneto), E.006 (Makila 2), IM.E.022 (PT6C); IM.R.001 (S-92A)",
        "OEM data AW189, H175, H225, H160, AW139, Bell 525; Lockheed S-92A+ Offshore TI (2023); NASA CR-3580 (group weights)",
        "F. D. Harris and M. P. Scully, Rotorcraft Cost Too Much, JAHS 43(1), 1998",
        "GE T700/T6A datasheet (MCP SFC); H. G. Donohie, W. W. Rostron, T700/CT7 Derivative Growth Engine, 12th ERF, "
        "paper 84, 1986; EASA CS-29 (§29.303, §29.337)",
        "F. Guillet, J. J. Philippe, Flight tests of a sweptback parabolic tip on a Dauphin 365 N, 10th ERF, paper 94, "
        "1984; K. Robinson, A. Brocklehurst, BERP IV, 34th ERF, 2008; A. Brocklehurst, BERP blade, NASA NTRS 19900058803",
        "B. Edwards, C. Cox, S.I.L.E.N.T., NASA/CR-2002-211650; Recent Sikorsky R&D progress, NASA N88-16659; "
        "Airbus Helicopters SPN 3684-P-00 (2021); S. Ramanujan, Q. J. Math. 45, 1914; D. B. Schwinn, P. Weiand, M. Buchwald, Rotorcraft fuselage mass assessment in early design stages, CEAS Aeronaut. J. 12, 307–329, 2021",
    ]
    k.bullets(s, 0.83, 1.85, 11.7, 4.0, refs, size=10.5)
    k.text(
        s,
        0.83,
        6.15,
        11.7,
        0.75,
        [
            ("Reproduce every number and figure:", {"size": 12, "color": GREY}),
            ("pip install -e .  ·  python -m rotorcraft.app.cli all  ·  pytest", {"size": 14}),
        ],
    )
    k.notes(
        s,
        "EN: The GitHub repository holds the calculation package, tests and the deck builder.\n"
        "TR: GitHub deposu hesap paketini, testleri ve sunum üreticisini içeriyor.",
    )
