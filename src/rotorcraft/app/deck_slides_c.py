"""Deck slides 23-32: OEI, graduate rotor task, cabin, fleet, Table XX, scenarios, summary."""

from collections import Counter
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit
from rotorcraft.common.constants import FUEL_DENSITY_KG_L, PAX_MASS_KG
from rotorcraft.common.units import kg_m2_to_slug_ft2, kg_to_lb, kw_to_hp, m_to_ft

__all__ = ["SLIDES_C"]

Data = dict[str, Any]
Figs = dict[str, Path]


def s23_oei(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """OEI static limit and the CAT A rejected-landing energy screen."""
    o = d["oei"]
    l1, l2 = o["landing"]["m1"], o["landing"]["m2"]
    s = k.slide(
        "OEI · Category A",
        "OEI: no hover at the FPSO, but a CAT A landing keeps NR above 98 %",
        "RFP §2.4 (LDP, 35 m deck, 30-s OEI, sink ≤ 3 ft/s) · rotorcraft.core.oei energy screen · J = blades only",
    )
    k.picture(s, figs["oei_static"], 0.83, 1.9, w=5.9)
    k.picture(s, figs["landing"], 6.95, 1.9, w=5.55)
    k.equations(s, 0.83, 5.5, ["static", "preq"], size=12, gap=0.08)
    k.equations(s, 6.95, 5.5, ["erotor", "nr"], size=12, gap=0.08)
    k.text(
        s,
        0.83,
        6.62,
        11.7,
        0.3,
        [
            f"LDP 24 m/s, {f1(l1['ldp_height_m'])} m above and {f0(l1['ldp_distance_m'])} m before the deck · hover deficit "
            f"{f0(-l1['hover_margin_kw'])} / {f0(-l2['hover_margin_kw'])} kW (M1/M2) · NR min {100 * l1['nr_min']:.1f} / {100 * l2['nr_min']:.1f} % · "
            f"continued flight: OEI climb {f1(o['oei_climb_80kt_m_s']['m1'])} m/s at 80 kt"
        ],
        size=10.5,
        bold=False,
        color=GREY,
    )
    k.notes(
        s,
        "EN: Left, the static screen: at zero speed one engine at 30-s power holds only 9.46 t, below both approach "
        "masses, so the FPSO approach must keep speed to the landing decision point; from 46.65 kt the limit is above 12 t. "
        "Right, the energy screen required by the RFP: after a failure at the LDP the aircraft decelerates over 9 s and "
        "descends 16.4 m; the power deficit near touchdown is drawn from rotor energy and NR stays above 98 %, with a 0.75 m/s "
        "touchdown sink. Continued flight from the LDP climbs at 8 m/s at 80 kt, so the 35 m deck height is not used.\n"
        "TR: Solda statik tarama: sıfır hızda tek motor 30 sn güçte yalnız 9,46 t taşıyor; iki yaklaşma kütlesinin de altında, "
        "bu yüzden FPSO yaklaşması LDP'ye kadar hızı korumalı. Sağda RFP'nin istediği enerji analizi: LDP'de arızadan sonra "
        "uçak 9 sn'de yavaşlıyor ve 16,4 m alçalıyor; temas öncesi güç açığı rotor enerjisinden karşılanıyor, NR %98'in üstünde, "
        "temas hızı 0,75 m/s. LDP'den devam eden uçuş 80 kt'ta 8 m/s tırmanıyor; 35 m güverte yüksekliği kullanılmıyor.",
    )


def s24_inertia(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Graduate task: rotor inertia and the 1-s droop."""
    o = d["oei"]
    need, have = o["required_inertia"], o["inertia_kg_m2"]
    s = k.slide(
        "§2.5 · Rotor Inertia",
        "Blade inertia meets the 10 % droop limit only if the load falls with Ω³",
        "RFP §2.5 (OEI in a 5-min TOP climb, controls fixed 1 s) · AFDD blade mass, uniform from 0.2R to R",
    )
    k.picture(s, figs["droop"], 0.83, 1.9, w=6.0)
    rows = [
        ["Load model after failure", "I needed (kg m²)", "NR at 1 s"],
        ["Frozen power (k = 0, bound)", f0(need["k0"]), f"{100 * o['droop']['k0'][-1]:.1f} %"],
        ["P ∝ Ω² (k = 2)", f0(need["k2"]), ""],
        ["P ∝ Ω³ (k = 3, fixed pitch)", f0(need["k3"]), f"{100 * o['droop']['k3'][-1]:.1f} %"],
        ["Available: 6 blades (AFDD 442.9 kg)", f0(have), ""],
    ]
    k.table(s, 7.15, 1.95, [2.85, 1.35, 1.1], rows, size=11, row_h=0.34, tint_rows=(4,))
    k.equations(s, 7.15, 3.85, ["droop", "ireq", "ib"], size=13)
    tip = (need["k2"] - have) / (6 * 7.9**2)
    k.text(
        s,
        0.83,
        5.85,
        11.7,
        0.8,
        [
            f"Option: {tip:.1f} kg of tip mass per blade at 0.96R lifts I to the k = 2 requirement "
            f"(frozen power would need {(need['k0'] - have) / (6 * 7.9**2):.1f} kg); hub and drive inertia are not yet counted."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP asks that NR drops by less than 10 % in the first second after an engine failure in a take-off-power "
        "climb with controls fixed. The deficit is TOP minus 30-s OEI power, 1,281 kW net. If the load were frozen the rotor "
        "would need 20,000 kg m²; with fixed pitch the aerodynamic torque falls with Omega squared, and our 12,310 kg m² gives "
        "90.4 % at one second. Hub and drivetrain inertia add margin but are not yet estimated.\n"
        "TR: RFP kalkış gücünde tırmanışta motor arızasında, kumandalar 1 sn sabitken NR düşüşünün %10'un altında kalmasını "
        "istiyor. Açık TOP eksi 30 sn OEI, net 1.281 kW. Yük sabit kalsaydı 20.000 kg m² gerekirdi; sabit hatvede aerodinamik "
        "tork Ω² ile düşüyor ve 12.310 kg m² ile 1. saniyede NR %90,4. Göbek ve aktarma ataleti henüz eklenmedi.",
    )


def s25_dynamics(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Graduate task: fan plot of the rigid modes."""
    dy = d["dynamics"]
    s = k.slide(
        "§2.5 · Blade Dynamics",
        "Rigid flap/lag modes clear 1-6/rev; elastic modes need section data",
        "RFP §2.5 (modes up to N/rev) · Leishman (2006) Ch. 4 · Johnson (2013) Rotorcraft Aeromechanics",
    )
    k.picture(s, figs["fan"], 0.83, 1.9, w=6.0)
    k.equations(s, 7.15, 1.95, ["nub", "lock"], size=15)
    rows = [
        ["Quantity", "Value"],
        ["Hinge offset e = 0.382 m / R", f"{dy['hinge_offset']:.4f}"],
        ["Rigid flap ν_β", f"{dy['flap_per_rev']:.3f} /rev"],
        ["Rigid lag ν_ζ", f"{dy['lag_per_rev']:.3f} /rev"],
        ["Lock number γ", f"{dy['lock_number']:.2f}"],
        ["1/rev and 6/rev", f"{dy['rotor_hz']:.2f} / {6 * dy['rotor_hz']:.1f} Hz"],
    ]
    k.table(s, 7.15, 3.6, [3.1, 1.9], rows, size=11, row_h=0.33)
    k.text(
        s,
        7.15,
        5.7,
        5.4,
        1.0,
        [
            "Lag at 0.27/rev is soft in-plane: lag dampers and a ground-resonance check are required. "
            "Bending and torsion modes need EI, GJ and the spanwise mass (open)."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: For an articulated blade the rigid flap and lag frequencies follow from the hinge offset alone. Flap sits "
        "just above 1/rev, lag at 0.27/rev; both are far from the 2-6/rev excitation. The elastic modes the RFP asks for "
        "need a composite section model, which is the main open graduate item.\n"
        "TR: Mafsallı palda rijit flap ve lag frekansları yalnız menteşe ofsetinden çıkıyor. Flap 1/rev'in hemen üstünde, "
        "lag 0,27/rev; ikisi de 2-6/rev uyarılarından uzak. RFP'nin istediği elastik modlar için kompozit kesit modeli gerekiyor.",
    )


def s26_cabin(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 4-5 and OGP kits."""
    s = k.slide(
        "DDN 4-5 · Cabin and Fuel",
        "Sixteen seats, a 1.47 m³ baggage bay and two crash-resistant tanks",
        "RFP §2.4 (OGP kits, ditching), DDN 4-5 · Honeywell RDR-7000 · Survitec 18R liferaft · Sunumatik render",
    )
    k.picture(s, assets / "render_systems.jpg", 0.83, 1.9, w=5.6)
    rows = [
        ["Item", "Concept"],
        ["Cockpit / cabin", "2 pilots; 4 rows × 4, 0.89 m pitch, 2.55 m wide"],
        ["Baggage bay", "aft of cabin, x = 8.52 m, 1.47 m³, 16 × 13.6 kg"],
        [
            "Fuel",
            f"2 tanks × {f0(d['tank_l'] / 2)} L under the floor, x = 6.80 m; boost pump per tank, crossfeed",
        ],
        ["Crashworthiness", "50-ft drop: breakaway valves, frangible mounts, flexible lines"],
        [
            "OGP kits (385 kg group)",
            "floats, 2 × 18-person rafts (~48 kg each), auto ELT, weather radar, egress lighting, A/C",
        ],
    ]
    k.table(s, 6.7, 1.95, [1.8, 4.0], rows, size=11, row_h=0.48)
    k.equations(s, 0.83, 5.45, ["bag", "tank"], size=14)
    k.text(
        s,
        6.7,
        5.0,
        5.8,
        1.8,
        [
            ("Ditching (calm sea)", {"size": 13, "color": GREY}),
            (
                "Floats deploy → aircraft upright → exits and push-out windows on both sides → rafts boarded from either side. "
                "Inverted: floats keep the cabin at the surface, egress lighting leads to the push-outs.",
                {"bold": False, "size": 12},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The baggage volume uses 0.08 m³ per bag plus 15 % packing. The tank volume is the M2 usable fuel divided "
        "by the fuel density; unusable fuel and tank structure are still to be added. The fuel CG at 6.80 m is ahead of the "
        "mast, so burn-off moves the CG aft only slightly (slide 21).\n"
        "TR: Bagaj hacmi bavul başına 0,08 m³ ve %15 yerleşim payı. Tank hacmi M2 kullanılabilir yakıtı bölü yakıt yoğunluğu; "
        "kullanılamayan yakıt ve tank yapısı eklenecek. Yakıt CG'si 6,80 m'de, mastın önünde; yakıt azaldıkça CG az geri gidiyor.",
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
        "RFP §2.4 mission cost factors (not dollarised) · 12 h/day, 40 min airport turn · Harris & Scully (1998)",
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
        ["Maintenance hours per flight hour", "open: no verified source", ""],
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
                "Crosswind case: 35 kt on every cruise leg, tank re-sized for 9 pax.",
                {"bold": False, "size": 12},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The RFP asks for mission cost factors instead of dollars. 200 passengers per mission per day need 13 M1 and "
        "20 M2 sorties; each aircraft flies at most 12 h including the 40 min airport turn, which gives 10 aircraft. "
        "We have no verified source for maintenance man-hours per flight hour, so we leave it open rather than guess.\n"
        "TR: RFP dolar yerine görev maliyet faktörleri istiyor. Görev başına günde 200 yolcu için 13 M1 ve 20 M2 uçuşu "
        "gerekiyor; her uçak 40 dk havalimanı dönüşü dahil en çok 12 saat uçuyor, sonuç 10 uçak. Uçuş saati başına bakım "
        "adam-saati için doğrulanmış kaynak bulamadık; tahmin yerine açık bırakıyoruz.",
    )


def s28_table_xx(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """RFP Table XX in SI and US units."""
    h, r, o = d["hover"], d["ratings"], d["oei"]
    blade_i = o["inertia_kg_m2"] / 6
    s = k.slide(
        "Table XX",
        "Final configuration parameters in SI and US units",
        "RFP Table XX (items 1-15) · empty weight = MGW − payload − fuel · I_b uniform 0.2R-R · c_e = 3∫c x² dx",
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
            "16.40 / 3.30 m",
            f"{m_to_ft(16.4):.1f} / {m_to_ft(3.3):.1f} ft",
        ],
        ["11", "Blades per rotor, main / tail", "6 / 4", ""],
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
            "Thrust-weighted chord, main rotor",
            f"{f2(h['c_e_m'])} m",
            f"{m_to_ft(h['c_e_m']) * 12:.1f} in",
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
                f"Fuel volume {f0(d['tank_kg'] / FUEL_DENSITY_KG_L)} L at 0.815 kg/L.",
                {"bold": False, "size": 11},
            ),
            ("Ideal power = T v_i with T = 1.03 W (download).", {"bold": False, "size": 11}),
            (
                "Tail rotor Ø3.38 m is the adopted candidate (slide 20); this table is the Ø3.30 m mass case.",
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
    """Design scenarios: NDARC drive mass and crosswind sizing."""
    b, dr, cx = d, d["drive_scenario"], d["cross_scenario"]
    s = k.slide(
        "Scenarios",
        "NDARC drive mass adds 450 kg to MGW and drops M2 to 9 passengers",
        "rotorcraft.core.sizing re-closure · drive increment = NDARC − team budget · 35 kt crosswind on every cruise leg",
    )
    rows = [
        [
            "Re-closed design",
            "Baseline",
            f"NDARC drive (+{f0(d['mass']['drive_increment_kg'])} kg)",
            "35 kt crosswind",
        ],
        ["Empty mass (kg)", f1(b["empty_kg"]), f1(dr["empty_kg"]), f1(cx["empty_kg"])],
        ["MGW (kg)", f1(b["mgw_kg"]), f1(dr["mgw_kg"]), f1(cx["mgw_kg"])],
        [
            "M1 FPSO touchdown (kg)",
            f0(b["m1"]["deck_kg"]),
            f0(dr["m1"]["deck_kg"]),
            f0(cx["m1"]["deck_kg"]),
        ],
        ["M2 passengers", str(b["m2"]["pax"]), str(dr["m2"]["pax"]), str(cx["m2"]["pax"])],
        [
            "M2 usable tank (kg)",
            f1(b["m2"]["fuel_kg"]),
            f1(dr["m2"]["fuel_kg"]),
            f1(cx["m2"]["fuel_kg"]),
        ],
        [
            "M2 reserve margin (kg)",
            f"{b['m2']['margin_kg']:+.1f}",
            f"{dr['m2']['margin_kg']:+.1f}",
            f"{cx['m2']['margin_kg']:+.1f}",
        ],
        [
            "M2 with 10 pax (kg)",
            f"{b['m2']['margin_kg']:+.1f}",
            f"{dr['m2_ten']['margin_kg']:+.1f}",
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
                "Every case keeps the deck mass below 12 t and the D-value unchanged; only the M2 passenger count moves. "
                "Decision for Rev. 4: adopt the NDARC drive mass (two independent estimates agree within 1 %) and re-close MGW.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The drive scenario adds the 395 kg gap between NDARC and our budget to the empty mass and re-closes the "
        "aircraft, including the gear. The crosswind scenario flies every cruise leg in 35 kt of crosswind. Both keep the "
        "configuration; they move the passenger count of Mission 2.\n"
        "TR: Aktarma senaryosu NDARC ile bütçemiz arasındaki 395 kg'ı boş kütleye ekleyip iniş takımı dahil uçağı yeniden "
        "kapatıyor. Yan rüzgâr senaryosunda tüm seyir 35 kt yan rüzgârda. İkisi de konfigürasyonu değiştirmiyor, M2 yolcu sayısını kaydırıyor.",
    )


def s30_limits(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Model limitations."""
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
            "blade count, cruise cap",
            "real margin at 135 KTAS below f = 0.91",
        ],
        [
            "Linear fuel model, no OEM part-load map",
            "M2 passengers",
            "±1 % flow = ∓18.8 kg reserve",
        ],
        ["Empty-mass groups are team estimates", "MGW, M2", "NDARC drive: MGW +450 kg, M2 → 9 pax"],
        ["Rigid blades, no section model", "§2.5", "only rigid flap/lag modes shown"],
        [
            "CAT A path prescribed, no engine spool-up",
            "OEI",
            "energy screen, not a certified procedure",
        ],
        ["Single assumed numbers: f, tail η, polar", "power, tail Ø", "not derived from geometry"],
    ]
    k.table(s, 0.83, 1.95, [5.0, 2.6, 4.1], rows, size=13, row_h=0.47)
    k.notes(
        s,
        "EN: Each limitation is tied to the result it can move. None of them changes the layout; the two that matter "
        "most for the next two weeks are the fuel model and the drive mass, because both move the M2 passenger count.\n"
        "TR: Her eksik etkileyebileceği sonuçla eşleştirildi. Hiçbiri yerleşimi değiştirmiyor; önümüzdeki iki hafta için en "
        "önemlisi yakıt modeli ve aktarma kütlesi, çünkü ikisi de M2 yolcu sayısını kaydırıyor.",
    )


def s31_summary(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Summary and next steps."""
    s = k.slide(
        "Summary",
        "Baseline holds; next we fix the drive mass and the fuel map",
        "Team 3 Rev. 3 · github.com/Kwizztonn/Rotorcraft",
    )
    stats = [
        (f"{f1(d['mgw_kg'])} kg", "maximum gross weight"),
        ("Ø16.40 m × 6", "main rotor, 248 rpm"),
        (f"{f0(d['hover']['installed_kw'])} kW", "installed OGE hover"),
        (f"{f2(d['turning_d_value_m'])} m", "D-value, 0.83 m margin"),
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
    k.picture(s, assets / "render_plan.jpg", 9.95, 2.0, w=2.6)
    k.text(s, 0.83, 4.65, 11.7, 0.35, ["Next two weeks"], size=14, color=GREY)
    k.bullets(
        s,
        0.83,
        5.0,
        11.7,
        1.8,
        [
            "Adopt the NDARC drive mass and re-close MGW (≈ 10.82 t); decide 9 or 10 M2 passengers with an OEM part-load fuel map",
            "One hover-to-forward solver; then freeze the Ø3.38 m tail rotor in the mass case",
            "Composite section model: EI, GJ, spanwise mass → elastic fan plot and blade inertia with tip mass",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: The configuration and rotor sizes hold. The two thinnest margins, M2 fuel and the light-wind yaw case, "
        "have a clear next step each.\n"
        "TR: Konfigürasyon ve rotor boyutları geçerli. En ince iki pay, M2 yakıtı ve hafif rüzgâr yaw durumu, her biri "
        "için net bir sonraki adım var.",
    )


def s32_references(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """List the references and the reproduction command."""
    s = k.slide("References", "Sources and reproduction", "Full citations in docs/references.bib")
    refs = [
        "Bell / VFS, 44th Annual Student Design Competition RFP, Rev. 2, 19 Nov 2026; RFI responses Round 1",
        "ITU UUM 527E lecture notes 1-8, BET_A, ADT answers; Rotorcraft Propulsion - Engines",
        "J. G. Leishman, Principles of Helicopter Aerodynamics, 2nd ed., Cambridge University Press, 2006",
        "W. Johnson, NDARC Theory, release 1.6 (NASA Ames, 2012) and NASA/TP-20220000355 Appendix A (AFDD weights)",
        "W. Johnson, Rotorcraft Aeromechanics, Cambridge University Press, 2013",
        "W. G. Bousman, Aerodynamic Characteristics of SC1095 and SC1094 R8 Airfoils, NASA/TP-2003-212265",
        "EASA TCDS IM.E.010 (GE CT7 series); EASA TCDS IM.R.001 (S-92A); OEM data AW189, H175, H225, Bell 525",
        "F. D. Harris and M. P. Scully, Rotorcraft Cost Too Much, JAHS 43(1), 1998",
    ]
    k.bullets(s, 0.83, 1.95, 11.7, 3.6, refs, size=13)
    k.text(
        s,
        0.83,
        5.75,
        11.7,
        0.9,
        [
            ("Reproduce every number and figure:", {"size": 13, "color": GREY}),
            ("pip install -e .  ·  python -m rotorcraft.app.cli all  ·  pytest", {"size": 14}),
        ],
    )
    k.notes(
        s,
        "EN: The GitHub repository holds the calculation package, tests and the deck builder.\n"
        "TR: GitHub deposu hesap paketini, testleri ve sunum üreticisini içeriyor.",
    )


SLIDES_C = [
    s23_oei,
    s24_inertia,
    s25_dynamics,
    s26_cabin,
    s27_fleet,
    s28_table_xx,
    s29_scenarios,
    s30_limits,
    s31_summary,
    s32_references,
]
