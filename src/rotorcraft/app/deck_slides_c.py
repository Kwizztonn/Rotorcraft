"""Deck slides 23-32: OEI, graduate rotor task, cabin, fleet, Table XX, scenarios, summary."""

from collections import Counter
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, TEAL, DeckKit
from rotorcraft.common.constants import (
    DRIVELINE_EFFICIENCY,
    FUEL_DENSITY_KG_L,
    G_M_S2,
    MR_BLADES,
    MR_HINGE_OFFSET_M,
    MR_HUB_HEIGHT_M,
    MR_RADIUS_M,
    MR_TIP_MASS_STATION,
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
        f"OEI: one engine (30 s) hovers at both FPSO masses; CAT A landing keeps NR at {f0(100 * min(l1['nr_min'], l2['nr_min']))} %",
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
            f"LDP 24 m/s, {f1(l1['ldp_height_m'])} m above and {f0(l1['ldp_distance_m'])} m before the deck · OEI hover margin "
            f"{l1['hover_margin_kw']:+.0f} / {l2['hover_margin_kw']:+.0f} kW (M1/M2) · NR min {100 * l1['nr_min']:.1f} / {100 * l2['nr_min']:.1f} % · "
            f"continued flight: OEI climb {f1(o['oei_climb_80kt_m_s']['m1'])} m/s at 80 kt"
        ],
        size=10.5,
        bold=False,
        color=GREY,
    )
    k.notes(
        s,
        f"EN: Left, the static screen: at zero speed one engine at 30-s power holds {o['mass_limit_kg'][0] / 1000:.2f} t, "
        f"above both landing masses ({l1['mass_kg'] / 1000:.2f} and {l2['mass_kg'] / 1000:.2f} t), so the aircraft can hover "
        "out of ground effect at the deck on 30-s power; from 46.65 kt the limit is above 12 t. Right, the energy screen "
        f"required by the RFP: after a failure at the LDP the aircraft descends {f1(l1['ldp_height_m'])} m to the deck. The "
        "required power stays below the 30-s OEI power, so the screen never draws on rotor energy and NR stays at "
        f"{100 * min(l1['nr_min'], l2['nr_min']):.0f} %; the 0.75 m/s touchdown sink is the prescribed profile (RFP limit 0.91 m/s). "
        f"Continued flight from the LDP climbs at {f1(o['oei_climb_80kt_m_s']['m1'])} m/s at 80 kt, so the 35 m deck "
        "height is not used.\n"
        f"TR: Solda statik tarama: sıfır hızda tek motor 30 sn güçte {o['mass_limit_kg'][0] / 1000:.2f} t taşıyor; "
        f"iki iniş kütlesinin de ({l1['mass_kg'] / 1000:.2f} ve {l2['mass_kg'] / 1000:.2f} t) üstünde, yani uçak 30 sn "
        "güçte güverte üstünde OGE hover yapabiliyor; 46,65 kt'tan sonra sınır 12 t'nin üstünde. Sağda RFP'nin istediği "
        f"enerji analizi: LDP'de arızadan sonra uçak {f1(l1['ldp_height_m'])} m alçalıyor. Gereken güç 30 sn OEI gücünün "
        f"altında kaldığı için rotor enerjisine hiç başvurulmuyor, NR %{100 * min(l1['nr_min'], l2['nr_min']):.0f}'de kalıyor; "
        f"0,75 m/s temas hızı öngörülen profil (RFP sınırı 0,91 m/s). LDP'den devam eden uçuş 80 kt'ta {f1(o['oei_climb_80kt_m_s']['m1'])} m/s tırmanıyor; "
        "35 m güverte yüksekliği kullanılmıyor.",
    )


def s24_inertia(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Graduate task: rotor inertia, tip masses and the 1-s droop."""
    o, dy = d["oei"], d["dynamics"]
    need, have = o["required_inertia"], o["inertia_kg_m2"]
    r = d["ratings"]
    deficit = (r["top_aeo_kw"] - r["oei30_kw"]) * DRIVELINE_EFFICIENCY
    arm2 = (MR_TIP_MASS_STATION * MR_RADIUS_M) ** 2
    blades_only = have - MR_BLADES * dy["tip_mass_kg"] * arm2
    ratio = blades_only / (d["mgw_kg"] * MR_RADIUS_M**2)
    cards = sorted(c["ratio"] for c in d["prouty_cards"] if c["name"] != "A109")
    uh60 = next(c["ratio"] for c in d["prouty_cards"] if c["name"] == "UH-60A")
    s = k.slide(
        "§2.5 · Rotor Inertia",
        f"A {f1(dy['tip_mass_kg'])} kg tip mass per blade meets the 10 % droop limit with P ∝ Ω³",
        "RFP §2.5 (OEI in a 5-min TOP climb, controls fixed 1 s) · AFDD blade mass uniform from the hinge + tip mass "
        "at 0.96R · Prouty App. A data cards (J of production rotors)",
    )
    k.picture(s, figs["droop"], 0.83, 1.9, w=6.0)
    rows = [
        ["Load model after failure", "I needed (kg m²)", "NR at 1 s"],
        ["Frozen power (k = 0, bound)", f0(need["k0"]), f"{100 * o['droop']['k0'][-1]:.1f} %"],
        ["P ∝ Ω² (k = 2)", f0(need["k2"]), ""],
        ["P ∝ Ω³ (k = 3, fixed pitch)", f0(need["k3"]), f"{100 * o['droop']['k3'][-1]:.1f} %"],
        [f"{MR_BLADES} blades alone ({f1(dy['blade_mass_kg'])} kg each)", f0(blades_only), ""],
        [f"Available, with {MR_BLADES} × {f1(dy['tip_mass_kg'])} kg tip masses", f0(have), ""],
    ]
    k.table(s, 7.15, 1.95, [2.85, 1.35, 1.1], rows, size=11, row_h=0.33, tint_rows=(5,))
    k.equations(s, 7.15, 4.05, ["droop", "jratio"], size=12.5)
    k.text(
        s,
        0.83,
        6.0,
        11.7,
        0.85,
        [
            f"Blades alone give J/(m R²) = {ratio:.4f}, inside the {cards[0]:.4f}-{cards[-1]:.4f} range of 13 production "
            f"rotors (A109 aside; UH-60A {uh60:.4f}); the RFP droop needs more, so the tip masses "
            f"(+{f0(MR_BLADES * dy['tip_mass_kg'])} kg, in the rotor group) bring it. Hub and drive inertia add margin."
        ],
        size=12.5,
        bold=False,
    )
    k.notes(
        s,
        "EN: The RFP asks that NR drops by less than 10 % in the first second after an engine failure in a take-off-power "
        f"climb with controls fixed. The deficit is TOP minus 30-s OEI power, {f0(deficit)} kW net. With fixed pitch the "
        "aerodynamic torque falls with Omega squared (k = 3 in power). One blade model now serves inertia, hub stiffness "
        "and Lock number: the AFDD blade mass spread from the hinge to the tip. That rotor is as heavy in inertia as a "
        f"UH-60A for its weight, but it needs {f0(need['k3'])} kg m², so each blade carries a "
        f"{f1(dy['tip_mass_kg'])} kg tip mass; NR is then {100 * o['droop']['k3'][-1]:.1f} % at one second.\n"
        "TR: RFP kalkış gücünde tırmanışta motor arızasında, kumandalar 1 sn sabitken NR düşüşünün %10'un altında kalmasını "
        f"istiyor. Açık TOP eksi 30 sn OEI, net {f0(deficit)} kW. Sabit hatvede aerodinamik tork Ω² ile düşüyor (güçte k = 3). "
        "Artık tek pala modeli atalet, göbek rijitliği ve Lock sayısına hizmet ediyor: AFDD pala kütlesi menteşeden uca "
        "yayılı. Bu rotorun ataleti ağırlığına göre bir UH-60A kadar, ama RFP "
        f"{f0(need['k3'])} kg m² istiyor; her palaya {f1(dy['tip_mass_kg'])} kg uç kütlesi kondu, 1. saniyede NR "
        f"%{100 * o['droop']['k3'][-1]:.1f}.",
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
        "EN: For an articulated blade the rigid flap and lag frequencies follow from the hinge offset and the blade's "
        "first moment and inertia about the hinge (the same blade model, with tip masses, as the hub stiffness). Flap "
        f"sits just above 1/rev, lag at {f2(dy['lag_per_rev'])}/rev; both are far from the 2-6/rev excitation. The "
        "elastic modes the RFP asks for need a composite section model, which is the main open graduate item.\n"
        "TR: Mafsallı palda rijit flap ve lag frekansları menteşe ofsetinden ve palın menteşeye göre birinci momenti ile "
        "ataletinden çıkıyor (göbek rijitliğiyle aynı, uç kütleli pal modeli). Flap 1/rev'in hemen üstünde, lag "
        f"{f2(dy['lag_per_rev']).replace('.', ',')}/rev; ikisi de 2-6/rev uyarılarından uzak. RFP'nin istediği elastik "
        "modlar için kompozit kesit modeli gerekiyor.",
    )


def s26_cabin(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """DDN 4-5: inboard profile and plan view to scale."""
    s = k.slide(
        "DDN 4-5 · Cabin and Fuel",
        "Sixteen seats, a 1.47 m³ baggage bay and two crash-resistant tanks",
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
            (f"2 × {f0(d['tank_l'] / 2)} L under the floor", {"bold": False, "size": 11}),
            ("Engines", {"size": 12, "color": GREY}),
            ("2 × CT7-8A6 beside the MGB under one cowling", {"bold": False, "size": 11}),
        ],
        space_after=3,
    )
    k.notes(
        s,
        "EN: The inboard profile and plan view are drawn to scale from the same constants the mass and CG model uses: "
        "body sections, cabin, the sixteen seats, the baggage bay, the two underfloor tanks, the sponsons with the "
        "retracted main gear and floats, the engines beside the main gearbox and both rotors. The same body sections give "
        "the wetted area for the AFDD fuselage weight.\n"
        "TR: Yan iç görünüş ve plan görünüşü kütle ve CG modelinin kullandığı sabitlerden ölçekli çizildi: gövde kesitleri, "
        "kabin, 16 koltuk, bagaj bölmesi, taban altındaki iki tank, geri çekilmiş ana iniş takımı ve şamandıraların olduğu "
        "sponsonlar, ana dişli kutusunun yanındaki motorlar ve iki rotor. Aynı gövde kesitleri AFDD gövde ağırlığı için "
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
        "RFP Table XX (1-15) · empty = MGW − payload − fuel · I_b uniform from hinge + tip mass · c_e = 3∫c x² dx",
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
                f"Fuel volume {f0(d['tank_kg'] / FUEL_DENSITY_KG_L)} L at {FUEL_DENSITY_KG_L} kg/L (RFP).",
                {"bold": False, "size": 11},
            ),
            (
                f"Ideal power = T v_i, T = {d['hover']['thrust_n'] / (d['mgw_kg'] * G_M_S2):.3f} W (download, tail side force).",
                {"bold": False, "size": 11},
            ),
            (
                f"Rev3.2: −18° / 0.68 blade, Ø3.38 m tail, CT7 fuel law, AFDD masses, hub {MR_HUB_HEIGHT_M} m.",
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
        ["Re-closed design", "Rev3.2 (AFDD)", "Rev3 team budget", "35 kt crosswind"],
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
            "Swept tip: normal Mach only, no a.c. shift or C_m",
            "tip choice",
            "pitch-link load and torsion unknown; candidate only",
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
        [
            "Single assumed numbers: f, tail η, wave-drag law",
            "power, tail Ø",
            "not derived from geometry",
        ],
    ]
    k.table(s, 0.83, 1.95, [5.0, 2.6, 4.1], rows, size=12, row_h=0.42)
    k.notes(
        s,
        "EN: Each limitation is tied to the result it can move. None of them changes the layout; the ones that matter "
        "most are the weight regressions and the fuel map, because both move MGW and the M2 reserve, and the section "
        "pitching moment that a swept tip would need.\n"
        "TR: Her eksik etkileyebileceği sonuçla eşleştirildi. Hiçbiri yerleşimi değiştirmiyor; en önemlileri ağırlık "
        "regresyonları ve yakıt haritası, çünkü MGW'yi ve M2 rezervini oynatıyorlar; ve süpürmeli ucun ihtiyaç duyduğu "
        "kesit yunuslama momenti verisi.",
    )


def s31_summary(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Summary and next steps."""
    lighter = d["rev3"]["waterfall"][3]["mgw_kg"] - d["mgw_kg"]
    s = k.slide(
        "Summary",
        f"Rev3.2 closes at {f0(d['mgw_kg'])} kg with a 0.50 m higher hub; next: swept tip and lower rotor speed",
        "Team 3 Rev. 3.2 · github.com/Kwizztonn/Rotorcraft",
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
            "Swept tip (20° from 0.93R): SC1095 C_m data and pitch-link load before adoption; then 240-244 rpm trade",
            "Component weight statement for the fuselage and drive to replace the AFDD regressions; OEM -8A6 fuel map",
            "Composite section model: EI, GJ, spanwise mass with tip masses → elastic fan plot",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: The configuration and rotor diameter hold. Rev. 3 set the -18 degree, 0.68 taper blade and the 3.38 m tail. "
        "Rev. 3.1 corrected three calculations: the fuel law now starts from the CT7 fuel flow at MCP, the airfoils use "
        "measured SC1095 and SC1094 R8 data, and the empty mass comes from the AFDD equations. Rev. 3.2 raises the hub "
        "0.50 m for blade clearance and fixes the blade-weight chord and the H-force work in the profile power. The "
        f"aircraft is {f0(lighter)} kg lighter than Rev. 3; the open items are the advancing tip past drag divergence at "
        "V_LRC, the part-power SFC and the regression uncertainty of the weights.\n"
        "TR: Konfigürasyon ve rotor çapı geçerli. Rev. 3 -18 derece, 0,68 taper'lı palayı ve 3,38 m kuyruğu getirdi. Rev. "
        "3.1 üç hesabı düzeltti: yakıt yasası CT7'nin MCP debisinden başlıyor, profiller ölçülmüş SC1095 ve SC1094 R8 "
        "verisini kullanıyor, boş kütle AFDD denklemlerinden geliyor. Rev. 3.2 pala açıklığı için göbeği 0,50 m "
        "yükseltiyor; pala ağırlığındaki veteri ve profil gücündeki H-kuvveti işini düzeltiyor. Uçak Rev. 3'ten "
        f"{f0(lighter)} kg hafif; açık noktalar V_LRC'de sürükleme ıraksamasını geçen ilerleyen uç, kısmi güç SFC'si ve "
        "ağırlıkların regresyon belirsizliği.",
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
        "GE T700/T6A datasheet (MCP SFC); H. G. Donohie, W. W. Rostron, T700/CT7 Derivative Growth Engine, 12th ERF, "
        "paper 84, 1986; EASA CS-29 (§29.303, §29.337)",
        "F. Guillet, J. J. Philippe, Flight tests of a sweptback parabolic tip on a Dauphin 365 N, 10th ERF, paper 94, "
        "1984; K. Robinson, A. Brocklehurst, BERP IV, 34th ERF, 2008; A. Brocklehurst, BERP blade, NASA NTRS 19900058803",
        "B. Edwards, C. Cox, S.I.L.E.N.T., NASA/CR-2002-211650; Recent Sikorsky R&D progress, NASA N88-16659; "
        "Airbus Helicopters SPN 3684-P-00 (2021); S. Ramanujan, Q. J. Math. 45, 1914",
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
