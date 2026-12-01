"""Deck slides 23-32: OEI, graduate rotor task, cabin, fleet, Table XX, scenarios, summary."""

from collections import Counter
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit
from rotorcraft.common.constants import (
    DRIVELINE_EFFICIENCY,
    FUEL_DENSITY_KG_L,
    MR_BLADES,
    MR_HINGE_OFFSET_M,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    PAX_MASS_KG,
    TAIL_BLADES,
    TAIL_DIAMETER_M,
)
from rotorcraft.common.units import kg_m2_to_slug_ft2, kg_to_lb, kw_to_hp, m_to_ft

__all__: list[str] = []  # builders are listed in deck.ORDER

Data = dict[str, Any]
Figs = dict[str, Path]


def s23_oei(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """OEI static limit and the CAT A rejected-landing energy screen."""
    o = d["oei"]
    l1, l2 = o["landing"]["m1"], o["landing"]["m2"]
    s = k.slide(
        "OEI · Category A",
        f"OEI: no hover at the FPSO, but a CAT A landing keeps NR above {f0(100 * min(l1['nr_min'], l2['nr_min']) - 0.5)} %",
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
        f"EN: Left, the static screen: at zero speed one engine at 30-s power holds only {o['mass_limit_kg'][0] / 1000:.2f} t, "
        "below both approach masses, so the FPSO approach must keep speed to the landing decision point; from 46.65 kt the "
        "limit is above 12 t. Right, the energy screen required by the RFP: after a failure at the LDP the aircraft "
        f"descends {f1(l1['ldp_height_m'])} m to the deck; the power deficit near touchdown is drawn from rotor energy and NR "
        f"stays above {100 * min(l1['nr_min'], l2['nr_min']):.1f} %, with a 0.75 m/s touchdown sink (RFP limit 0.91 m/s). "
        f"Continued flight from the LDP climbs at {f1(o['oei_climb_80kt_m_s']['m1'])} m/s at 80 kt, so the 35 m deck "
        "height is not used.\n"
        f"TR: Solda statik tarama: sıfır hızda tek motor 30 sn güçte yalnız {o['mass_limit_kg'][0] / 1000:.2f} t taşıyor; "
        "iki yaklaşma kütlesinin de altında, bu yüzden FPSO yaklaşması LDP'ye kadar hızı korumalı. Sağda RFP'nin istediği "
        f"enerji analizi: LDP'de arızadan sonra uçak {f1(l1['ldp_height_m'])} m alçalıyor; temas öncesi güç açığı rotor "
        f"enerjisinden karşılanıyor, NR %{100 * min(l1['nr_min'], l2['nr_min']):.1f}'in üstünde, temas hızı 0,75 m/s "
        f"(RFP sınırı 0,91 m/s). LDP'den devam eden uçuş 80 kt'ta {f1(o['oei_climb_80kt_m_s']['m1'])} m/s tırmanıyor; "
        "35 m güverte yüksekliği kullanılmıyor.",
    )


def s24_inertia(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Graduate task: rotor inertia and the 1-s droop."""
    o = d["oei"]
    need, have = o["required_inertia"], o["inertia_kg_m2"]
    r = d["ratings"]
    deficit = (r["top_aeo_kw"] - r["oei30_kw"]) * DRIVELINE_EFFICIENCY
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
        [f"Available: {MR_BLADES} blades (AFDD, uniform)", f0(have), ""],
    ]
    k.table(s, 7.15, 1.95, [2.85, 1.35, 1.1], rows, size=11, row_h=0.34, tint_rows=(4,))
    k.equations(s, 7.15, 3.85, ["droop", "ireq", "ib"], size=13)
    r_tip2 = MR_BLADES * (0.96 * MR_RADIUS_M) ** 2
    tip = (need["k2"] - have) / r_tip2
    e = d["dynamics"]["hinge_offset"]  # blade mass uniform from the hinge, as in the hub stiffness
    from_hinge = have * (1.0 + e + e * e) / (1.0 + MR_ROOT_CUT + MR_ROOT_CUT**2)
    k.text(
        s,
        0.83,
        6.0,
        11.7,
        0.85,
        [
            f"Option: {tip:.1f} kg of tip mass per blade at 0.96R lifts I to the k = 2 requirement "
            f"(frozen power would need {(need['k0'] - have) / r_tip2:.1f} kg); hub and drive inertia are not yet counted. "
            f"With the blade mass uniform from the hinge instead, I = {f0(from_hinge)} kg m² and k = 3 needs "
            f"{max(0.0, (need['k3'] - from_hinge) / r_tip2):.1f} kg per blade."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP asks that NR drops by less than 10 % in the first second after an engine failure in a take-off-power "
        f"climb with controls fixed. The deficit is TOP minus 30-s OEI power, {f0(deficit)} kW net. If the load were frozen "
        f"the rotor would need {f0(need['k0'])} kg m²; with fixed pitch the aerodynamic torque falls with Omega squared, "
        f"and our {f0(have)} kg m² gives {100 * o['droop']['k3'][-1]:.1f} % at one second. Hub and drivetrain inertia add "
        "margin but are not yet estimated.\n"
        "TR: RFP kalkış gücünde tırmanışta motor arızasında, kumandalar 1 sn sabitken NR düşüşünün %10'un altında kalmasını "
        f"istiyor. Açık TOP eksi 30 sn OEI, net {f0(deficit)} kW. Yük sabit kalsaydı {f0(need['k0'])} kg m² gerekirdi; sabit "
        f"hatvede aerodinamik tork Ω² ile düşüyor ve {f0(have)} kg m² ile 1. saniyede NR %{100 * o['droop']['k3'][-1]:.1f}. "
        "Göbek ve aktarma ataleti henüz eklenmedi.",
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
        [f"Hinge offset e = {MR_HINGE_OFFSET_M} m / R", f"{dy['hinge_offset']:.4f}"],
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
            f"Lag at {dy['lag_per_rev']:.2f}/rev is soft in-plane: lag dampers and a ground-resonance check are required. "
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
                f"Crosswind case: 35 kt on every cruise leg, tank re-sized for {d['cross_scenario']['m2']['pax']} pax.",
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
                "Rev3 baseline: −18° / 0.68 blade, Ø3.38 m tail, referred fuel law.",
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
        f"NDARC drive mass adds {f0(d['drive_scenario']['mgw_kg'] - d['mgw_kg'])} kg to MGW; M2 still carries "
        f"{d['drive_scenario']['m2']['pax']} passengers",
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
                "Decision for Rev. 4: adopt the NDARC drive mass (NDARC and the lecture regression agree) and re-close MGW.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.notes(
        s,
        f"EN: The drive scenario adds the {f0(d['mass']['drive_increment_kg'])} kg gap between NDARC and our budget to the empty mass and re-closes the "
        "aircraft, including the gear. The crosswind scenario flies every cruise leg in 35 kt of crosswind. Both keep the "
        "configuration; they move the passenger count of Mission 2.\n"
        f"TR: Aktarma senaryosu NDARC ile bütçemiz arasındaki {f0(d['mass']['drive_increment_kg'])} kg'ı boş kütleye ekleyip iniş takımı dahil uçağı yeniden "
        "kapatıyor. Yan rüzgâr senaryosunda tüm seyir 35 kt yan rüzgârda. İkisi de konfigürasyonu değiştirmiyor, M2 yolcu sayısını kaydırıyor.",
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
            "Linear fuel law, no OEM part-load map",
            "M2 passengers",
            f"±1 % flow = ∓{f1(per_pct)} kg reserve; NDARC law −{f0(d['mgw_kg'] - laws['ndarc_typical']['mgw_kg'])} kg MGW",
        ],
        [
            "Empty-mass groups are team estimates",
            "MGW, M2",
            f"NDARC drive: MGW +{f0(d['drive_scenario']['mgw_kg'] - d['mgw_kg'])} kg, M2 {d['drive_scenario']['m2']['pax']} pax",
        ],
        [
            "Fuselage/stabiliser moments not in the flapping trim",
            "mast tilt",
            "cruise attitude is an upper bound",
        ],
        ["Rigid blades, no section model", "§2.5", "only rigid flap/lag modes shown"],
        [
            "CAT A path prescribed, no engine spool-up",
            "OEI",
            "energy screen, not a certified procedure",
        ],
        ["Single assumed numbers: f, tail η, polar", "power, tail Ø", "not derived from geometry"],
    ]
    k.table(s, 0.83, 1.95, [5.0, 2.6, 4.1], rows, size=12.5, row_h=0.44)
    k.notes(
        s,
        "EN: Each limitation is tied to the result it can move. None of them changes the layout; the two that matter "
        "most for the next two weeks are an OEM fuel map and the drive mass, because both move the M2 reserve.\n"
        "TR: Her eksik etkileyebileceği sonuçla eşleştirildi. Hiçbiri yerleşimi değiştirmiyor; önümüzdeki iki hafta için en "
        "önemlisi yakıt modeli ve aktarma kütlesi, çünkü ikisi de M2 yolcu sayısını kaydırıyor.",
    )


def s31_summary(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Summary and next steps."""
    s = k.slide(
        "Summary",
        "Rev3 closes with a better blade and tail; next we fix the drive mass and the fuel map",
        "Team 3 Rev. 3 · github.com/Kwizztonn/Rotorcraft",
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
    k.picture(s, assets / "render_plan.jpg", 9.95, 2.0, w=2.6)
    k.text(s, 0.83, 4.65, 11.7, 0.35, ["Next two weeks"], size=14, color=GREY)
    k.bullets(
        s,
        0.83,
        5.0,
        11.7,
        1.8,
        [
            f"Adopt the NDARC drive mass and re-close MGW (≈ {d['drive_scenario']['mgw_kg'] / 1000:.2f} t); confirm the fuel law with an OEM part-load map",
            "One hover-to-forward solver; size the horizontal stabiliser and fin with the mast-tilt trim",
            "Composite section model: EI, GJ, spanwise mass → elastic fan plot and blade inertia with tip mass",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: The configuration and rotor diameter hold. Rev. 3 changes the blade to -18 degrees and 0.68 taper, "
        "adopts the 3.38 m tail rotor and adds the altitude term to the fuel law. The thinnest remaining margins are "
        "the light-wind yaw case and the 1-s droop, each with a clear next step.\n"
        "TR: Konfigürasyon ve rotor çapı geçerli. Rev. 3 palayı -18 derece ve 0,68 taper'a çeviriyor, 3,38 m kuyruk "
        "rotorunu alıyor ve yakıt yasasına irtifa terimini ekliyor. En ince kalan paylar hafif rüzgâr yaw durumu ve "
        "1 sn devir düşümü; her biri için net bir sonraki adım var.",
    )


def s32_references(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """List the references and the reproduction command."""
    s = k.slide("References", "Sources and reproduction", "Full citations in docs/references.bib")
    refs = [
        "Bell / VFS, 44th Annual Student Design Competition RFP, Rev. 2, 19 Nov 2026; RFI responses Round 1",
        "ITU UUM 527E lecture notes 1-8, BET_A, ADT answers; Rotorcraft Propulsion - Engines (SFC, referred flow)",
        "J. G. Leishman, Principles of Helicopter Aerodynamics, 2nd ed., Cambridge University Press, 2006",
        "W. Johnson, NDARC Theory 1.6 (NASA Ames, 2012): Ch. 18 RPTEM, §19 AFDD weights; NASA/TP-20220000355 App. A",
        "W. Johnson, Rotorcraft Aeromechanics, Cambridge University Press, 2013 (Fig. 3.17, §6.21, Fig. 6.28)",
        "R. W. Prouty, Helicopter Performance, Stability, and Control (Fig. 1.27); J. Seddon, S. Newman, Basic Helicopter "
        "Aerodynamics, 3rd ed. (Fig. 3.6); Bramwell, Done, Balmford, Bramwell's Helicopter Dynamics (Figs. 6.31-6.32)",
        "W. G. Bousman, Aerodynamic Characteristics of SC1095 and SC1094 R8 Airfoils, NASA/TP-2003-212265",
        "EASA TCDS IM.E.010 (CT7), E.009 (RTM322, Aneto), E.006 (Makila 2), IM.E.022 (PT6C); IM.R.001 (S-92A)",
        "OEM data AW189, H175, H225, H160, AW139, Bell 525; Lockheed S-92A+ Offshore TI (2023); NASA CR-3580 (group weights)",
        "F. D. Harris and M. P. Scully, Rotorcraft Cost Too Much, JAHS 43(1), 1998",
    ]
    k.bullets(s, 0.83, 1.95, 11.7, 3.7, refs, size=12)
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
